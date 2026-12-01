use std::collections::{BTreeSet, HashMap};

use crate::{AuthorizationEffect, PermissionEpoch, Timestamp};

#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub struct DecisionCacheKey {
    pub tenant: String,
    pub principal: String,
    pub actor: String,
    pub action: String,
    pub resource: String,
    pub audience: String,
    pub policy_version: String,
    pub environment: String,
    pub purpose: String,
    pub scopes: BTreeSet<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum DecisionCacheError {
    EmptyDimension,
    EmptyScope,
    IndeterminateNotCacheable,
}

impl DecisionCacheKey {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        tenant: String,
        principal: String,
        actor: String,
        action: String,
        resource: String,
        audience: String,
        policy_version: String,
        environment: String,
        purpose: String,
        scopes: BTreeSet<String>,
    ) -> Result<Self, DecisionCacheError> {
        if [
            &tenant,
            &principal,
            &actor,
            &action,
            &resource,
            &audience,
            &policy_version,
            &environment,
            &purpose,
        ]
        .iter()
        .any(|value| value.is_empty())
        {
            return Err(DecisionCacheError::EmptyDimension);
        }

        if scopes.is_empty() {
            return Err(DecisionCacheError::EmptyDimension);
        }

        if scopes.iter().any(String::is_empty) {
            return Err(DecisionCacheError::EmptyScope);
        }

        Ok(Self {
            tenant,
            principal,
            actor,
            action,
            resource,
            audience,
            policy_version,
            environment,
            purpose,
            scopes,
        })
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CacheEntryValidity {
    pub decision_expires_at: Timestamp,
    pub credential_expires_at: Timestamp,
    pub delegation_expires_at: Option<Timestamp>,
    pub policy_expires_at: Timestamp,
}

impl CacheEntryValidity {
    pub fn effective_expiry(&self) -> &Timestamp {
        let mut earliest = &self.decision_expires_at;

        if self.credential_expires_at < *earliest {
            earliest = &self.credential_expires_at;
        }

        if let Some(expiry) = &self.delegation_expires_at {
            if expiry < earliest {
                earliest = expiry;
            }
        }

        if self.policy_expires_at < *earliest {
            earliest = &self.policy_expires_at;
        }

        earliest
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CachedDecisionEffect {
    Allow,
    Deny,
}

#[derive(Clone, Debug)]
struct CacheEntry {
    effect: CachedDecisionEffect,
    epoch: PermissionEpoch,
    validity: CacheEntryValidity,
    corrupt: bool,
}

#[derive(Default)]
pub struct AuthorizationDecisionCache {
    entries: HashMap<DecisionCacheKey, CacheEntry>,
}

impl AuthorizationDecisionCache {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn insert(
        &mut self,
        key: DecisionCacheKey,
        effect: AuthorizationEffect,
        epoch: PermissionEpoch,
        validity: CacheEntryValidity,
    ) -> Result<(), DecisionCacheError> {
        let effect = match effect {
            AuthorizationEffect::Allow => CachedDecisionEffect::Allow,
            AuthorizationEffect::Deny => CachedDecisionEffect::Deny,
            AuthorizationEffect::Indeterminate => {
                return Err(DecisionCacheError::IndeterminateNotCacheable);
            }
        };

        self.entries.insert(
            key,
            CacheEntry {
                effect,
                epoch,
                validity,
                corrupt: false,
            },
        );

        Ok(())
    }

    pub fn lookup(
        &self,
        key: &DecisionCacheKey,
        current_epoch: PermissionEpoch,
        now: &Timestamp,
    ) -> Option<CachedDecisionEffect> {
        let entry = self.entries.get(key)?;

        if entry.corrupt || entry.epoch != current_epoch || now >= entry.validity.effective_expiry()
        {
            return None;
        }

        Some(entry.effect)
    }

    pub fn mark_corrupt(&mut self, key: &DecisionCacheKey) {
        if let Some(entry) = self.entries.get_mut(key) {
            entry.corrupt = true;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn key() -> DecisionCacheKey {
        DecisionCacheKey::new(
            "tenant".into(),
            "principal".into(),
            "actor".into(),
            "read".into(),
            "resource".into(),
            "audience".into(),
            "policy-v1".into(),
            "production".into(),
            "purpose".into(),
            ["scope-a".to_string(), "scope-b".to_string()]
                .into_iter()
                .collect(),
        )
        .unwrap()
    }

    fn timestamp(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn validity() -> CacheEntryValidity {
        CacheEntryValidity {
            decision_expires_at: timestamp("2027-01-01T00:00:00Z"),
            credential_expires_at: timestamp("2027-02-01T00:00:00Z"),
            delegation_expires_at: Some(timestamp("2027-03-01T00:00:00Z")),
            policy_expires_at: timestamp("2027-04-01T00:00:00Z"),
        }
    }

    #[test]
    fn decision_cache_rejects_missing_dimension() {
        assert_eq!(
            DecisionCacheKey::new(
                String::new(),
                "p".into(),
                "a".into(),
                "action".into(),
                "r".into(),
                "aud".into(),
                "v1".into(),
                "env".into(),
                "purpose".into(),
                ["scope".to_string()].into_iter().collect(),
            ),
            Err(DecisionCacheError::EmptyDimension)
        );
    }

    #[test]
    fn decision_cache_scope_order_is_insensitive() {
        let first = key();
        let mut second = first.clone();
        second.scopes = ["scope-b".to_string(), "scope-a".to_string()]
            .into_iter()
            .collect();
        assert_eq!(first, second);
        let mut third = first.clone();
        third.tenant = "principal".into();
        third.principal = "tenant".into();
        assert_ne!(first, third);
    }

    #[test]
    fn decision_cache_uses_minimum_expiry() {
        let value = validity();
        assert_eq!(value.effective_expiry(), &timestamp("2027-01-01T00:00:00Z"));
    }

    #[test]
    fn decision_cache_epoch_advance_invalidates() {
        let mut cache = AuthorizationDecisionCache::new();
        let cache_key = key();
        cache
            .insert(
                cache_key.clone(),
                AuthorizationEffect::Allow,
                PermissionEpoch(1),
                validity(),
            )
            .unwrap();

        assert_eq!(
            cache.lookup(
                &cache_key,
                PermissionEpoch(2),
                &timestamp("2026-06-01T00:00:00Z")
            ),
            None
        );
    }

    #[test]
    fn decision_cache_stores_deny_but_rejects_indeterminate() {
        let mut cache = AuthorizationDecisionCache::new();
        let cache_key = key();

        cache
            .insert(
                cache_key.clone(),
                AuthorizationEffect::Deny,
                PermissionEpoch(1),
                validity(),
            )
            .unwrap();

        assert_eq!(
            cache.lookup(
                &cache_key,
                PermissionEpoch(1),
                &timestamp("2026-06-01T00:00:00Z")
            ),
            Some(CachedDecisionEffect::Deny)
        );

        assert_eq!(
            cache.insert(
                cache_key,
                AuthorizationEffect::Indeterminate,
                PermissionEpoch(1),
                validity(),
            ),
            Err(DecisionCacheError::IndeterminateNotCacheable)
        );
    }

    #[test]
    fn decision_cache_corruption_forces_miss() {
        let mut cache = AuthorizationDecisionCache::new();
        let cache_key = key();

        cache
            .insert(
                cache_key.clone(),
                AuthorizationEffect::Allow,
                PermissionEpoch(1),
                validity(),
            )
            .unwrap();

        cache.mark_corrupt(&cache_key);

        assert_eq!(
            cache.lookup(
                &cache_key,
                PermissionEpoch(1),
                &timestamp("2026-06-01T00:00:00Z")
            ),
            None
        );
    }
}
