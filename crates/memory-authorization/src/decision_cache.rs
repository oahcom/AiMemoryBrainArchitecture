//! §4 (line 210), §4.2 and §5 of the authorization contract, executable: an
//! entry is bound to every dimension and to `min(decision, credential,
//! delegation, policy)`; anything unknown is a miss that reauthorizes.
use crate::AuthorizationEffect;
use memory_domain::is_rfc3339_utc;
use std::sync::Mutex;
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum CacheError {
    IncompleteBinding(&'static str),
    ValidityUnknown(&'static str),
    ValidityInvalid(&'static str),
    IndeterminateNotCacheable,
    InvalidCapacity,
}
/// RFC3339 UTC → fixed-width chronological form, or `None` (undecidable).
fn instant(value: &str) -> Option<String> {
    let body = value.strip_suffix('Z').filter(|_| is_rfc3339_utc(value))?;
    let (seconds, fraction) = body.split_once('.').unwrap_or((body, ""));
    let mut fraction = fraction.to_string();
    fraction.truncate(9);
    Some(format!("{seconds}.{fraction:0<9}Z"))
}
fn require(label: &'static str, value: &str) -> Result<(), CacheError> {
    if value.trim().is_empty() {
        return Err(CacheError::IncompleteBinding(label));
    }
    Ok(())
}
/// One length-prefixed canonical form over all bound dimensions (mirrors the
/// planned `scope_binding` fingerprint; self-contained until it merges).
/// Construction is the write gate: a missing dimension is refused, not stored.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DecisionCacheKey {
    fingerprint: String,
    permission_epoch: u64,
}
impl DecisionCacheKey {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        principal: impl Into<String>,
        operation: impl Into<String>,
        resource: impl Into<String>,
        ownership_scope: impl Into<String>,
        applicability_scopes: Vec<String>,
        audience: impl Into<String>,
        purpose: impl Into<String>,
        permission_epoch: u64,
        delegation_chain_ref: impl Into<String>,
        environment: impl Into<String>,
    ) -> Result<Self, CacheError> {
        if applicability_scopes.is_empty() {
            return Err(CacheError::IncompleteBinding("applicability_scopes"));
        }
        let mut scopes = Vec::with_capacity(applicability_scopes.len());
        for scope in &applicability_scopes {
            require("applicability_scopes", scope)?;
            scopes.push(scope.to_string());
        }
        scopes.sort();
        scopes.dedup();
        let mut fingerprint = String::new();
        for (label, value) in [
            ("principal", principal.into()),
            ("operation", operation.into()),
            ("resource", resource.into()),
            ("ownership_scope", ownership_scope.into()),
            ("audience", audience.into()),
            ("purpose", purpose.into()),
            ("delegation_chain_ref", delegation_chain_ref.into()),
            ("environment", environment.into()),
        ] {
            require(label, &value)?;
            fingerprint.push_str(&format!("{label}:{}:{value}\n", value.len()));
        }
        for scope in &scopes {
            fingerprint.push_str(&format!("scope:{}:{scope}\n", scope.len()));
        }
        fingerprint.push_str(&format!("epoch:{permission_epoch}"));
        Ok(Self {
            fingerprint,
            permission_epoch,
        })
    }
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CacheEntry {
    effect: AuthorizationEffect,
    decision_ref: String,
    expires_at: String,
}
impl CacheEntry {
    pub fn new(effect: AuthorizationEffect, decision_ref: &str) -> Result<Self, CacheError> {
        if effect == AuthorizationEffect::Indeterminate {
            return Err(CacheError::IndeterminateNotCacheable);
        }
        require("decision_ref", decision_ref)?;
        Ok(Self {
            effect,
            decision_ref: decision_ref.to_string(),
            expires_at: String::new(), // filled by `insert` with the minimum validity
        })
    }
}
/// The four validity bounds of §4 line 210. `None` — unknown — means no cache.
#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct ValidityWindow {
    pub decision: Option<String>,
    pub credential: Option<String>,
    pub delegation: Option<String>,
    pub policy: Option<String>,
}
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum CacheLookup {
    Hit(CacheEntry),
    Miss,
    Stale,
}
/// Bounded, epoch-aware decision cache: the least-recently-used entry is evicted
/// when full, so the store never grows past `capacity`.
pub struct DecisionCache {
    capacity: usize,
    entries: Mutex<Vec<(DecisionCacheKey, CacheEntry)>>,
}
impl DecisionCache {
    pub fn new(capacity: usize) -> Result<Self, CacheError> {
        if capacity == 0 {
            return Err(CacheError::InvalidCapacity);
        }
        Ok(Self {
            capacity,
            entries: Mutex::new(Vec::new()),
        })
    }
    /// Write path: anything uncertain is `Err`, so no caller can turn a partial
    /// decision into a cached ALLOW.
    pub fn insert(
        &self,
        key: DecisionCacheKey,
        entry: CacheEntry,
        validities: &ValidityWindow,
        now: &str,
    ) -> Result<(), CacheError> {
        let now = instant(now).ok_or(CacheError::ValidityInvalid("now"))?;
        let mut earliest: Option<String> = None;
        for (label, value) in [
            ("decision", &validities.decision),
            ("credential", &validities.credential),
            ("delegation", &validities.delegation),
            ("policy", &validities.policy),
        ] {
            let Some(value) = value else {
                return Err(CacheError::ValidityUnknown(label));
            };
            let expiry = instant(value).ok_or(CacheError::ValidityInvalid(label))?;
            if expiry <= now {
                return Err(CacheError::ValidityInvalid(label));
            }
            earliest = match earliest {
                Some(current) if current <= expiry => Some(current),
                _ => Some(expiry),
            };
        }
        let mut entry = entry;
        entry.expires_at = earliest.ok_or(CacheError::ValidityUnknown("decision"))?;
        let mut entries = self
            .entries
            .lock()
            .map_err(|_| CacheError::ValidityUnknown("state"))?;
        entries.retain(|(cached, _)| cached != &key);
        entries.push((key, entry));
        while entries.len() > self.capacity {
            entries.remove(0);
        }
        Ok(())
    }
    /// Read path: `Miss` and `Stale` both mean "reauthorize"; only a live,
    /// fully bound, current-epoch entry returns `Hit`.
    pub fn lookup(&self, key: &DecisionCacheKey, current_epoch: u64, now: &str) -> CacheLookup {
        let Some(now) = instant(now) else {
            return CacheLookup::Miss;
        };
        let Ok(mut entries) = self.entries.lock() else {
            return CacheLookup::Miss;
        };
        let Some(position) = entries.iter().position(|(cached, _)| cached == key) else {
            return CacheLookup::Miss;
        };
        let (_, entry) = entries.remove(position);
        if key.permission_epoch != current_epoch {
            return CacheLookup::Stale;
        }
        let Some(expiry) = instant(&entry.expires_at) else {
            return CacheLookup::Miss;
        };
        if entry.effect == AuthorizationEffect::Indeterminate || entry.decision_ref.is_empty() {
            return CacheLookup::Miss;
        }
        if expiry <= now {
            return CacheLookup::Stale;
        }
        entries.push((key.clone(), entry.clone()));
        CacheLookup::Hit(entry)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    const NOW: &str = "2026-12-01T00:00:00Z";
    fn build(
        scopes: Vec<String>,
        purpose: &str,
        epoch: u64,
    ) -> Result<DecisionCacheKey, CacheError> {
        DecisionCacheKey::new(
            "principal-1",
            "memory.read",
            "memory-1",
            "owner-scope-1",
            scopes,
            "audience-1",
            purpose,
            epoch,
            "delegation-1",
            "env-1",
        )
    }
    fn with(dims: &[&str; 8]) -> Result<DecisionCacheKey, CacheError> {
        DecisionCacheKey::new(
            dims[0],
            dims[1],
            dims[2],
            dims[3],
            vec!["scope-a".to_string()],
            dims[4],
            dims[5],
            1,
            dims[6],
            dims[7],
        )
    }
    fn key(epoch: u64) -> DecisionCacheKey {
        build(vec!["scope-b".into(), "scope-a".into()], "purpose-1", epoch).unwrap()
    }
    fn key_for(purpose: &str) -> DecisionCacheKey {
        build(vec!["scope-a".into()], purpose, 1).unwrap()
    }
    fn validities() -> ValidityWindow {
        ValidityWindow {
            decision: Some("2026-12-02T00:00:00Z".into()),
            credential: Some("2026-12-03T00:00:00Z".into()),
            delegation: Some("2026-12-04T00:00:00Z".into()),
            policy: Some("2026-12-05T00:00:00Z".into()),
        }
    }
    fn allow() -> CacheEntry {
        CacheEntry::new(AuthorizationEffect::Allow, "decision-1").unwrap()
    }
    #[test]
    fn decision_cache_rejects_incomplete_binding() {
        let base = ["p", "op", "res", "own", "aud", "pur", "del", "env"];
        for index in 0..base.len() {
            let mut dims = base;
            dims[index] = "";
            assert!(matches!(with(&dims), Err(CacheError::IncompleteBinding(_))));
        }
        let refused = Err(CacheError::IncompleteBinding("applicability_scopes"));
        assert_eq!(build(Vec::new(), "p", 1), refused);
        assert_eq!(build(vec![String::new()], "p", 1), refused);
    }
    #[test]
    fn decision_cache_key_is_order_insensitive_and_dimension_sensitive() {
        let reordered = build(vec!["scope-a".into(), "scope-b".into()], "purpose-1", 1).unwrap();
        assert_eq!(key(1), reordered);
        assert_eq!(key(1).fingerprint, reordered.fingerprint);
        let swapped = DecisionCacheKey::new(
            "audience-1",
            "memory.read",
            "memory-1",
            "owner-scope-1",
            vec!["scope-a".into(), "scope-b".into()],
            "principal-1",
            "purpose-1",
            1,
            "delegation-1",
            "env-1",
        )
        .unwrap();
        assert_ne!(swapped, key(1));
        assert_ne!(swapped.fingerprint, key(1).fingerprint);
    }
    #[test]
    fn decision_cache_expiry_is_the_minimum_of_all_validities() {
        for slot in 0..4 {
            let mut bounds = validities();
            let early = Some("2026-12-01T06:00:00Z".to_string());
            match slot {
                0 => bounds.decision = early,
                1 => bounds.credential = early,
                2 => bounds.delegation = early,
                _ => bounds.policy = early,
            }
            let cache = DecisionCache::new(4).unwrap();
            cache.insert(key(1), allow(), &bounds, NOW).unwrap();
            let live = cache.lookup(&key(1), 1, "2026-12-01T05:59:59Z");
            assert!(matches!(live, CacheLookup::Hit(_)));
            assert_eq!(
                cache.lookup(&key(1), 1, "2026-12-01T06:00:00Z"),
                CacheLookup::Stale
            );
        }
    }
    #[test]
    fn decision_cache_unknown_or_elapsed_validity_is_not_stored() {
        let cache = DecisionCache::new(4).unwrap();
        for slot in 0..4 {
            let mut bounds = validities();
            match slot {
                0 => bounds.decision = None,
                1 => bounds.credential = None,
                2 => bounds.delegation = None,
                _ => bounds.policy = None,
            }
            let unknown = cache.insert(key(1), allow(), &bounds, NOW);
            assert!(matches!(unknown, Err(CacheError::ValidityUnknown(_))));
        }
        let mut elapsed = validities();
        elapsed.policy = Some("2026-11-30T00:00:00Z".into());
        let refused = Err(CacheError::ValidityInvalid("policy"));
        assert_eq!(cache.insert(key(1), allow(), &elapsed, NOW), refused);
        assert_eq!(cache.lookup(&key(1), 1, NOW), CacheLookup::Miss);
    }
    #[test]
    fn decision_cache_epoch_advance_invalidates_old_entries() {
        let cache = DecisionCache::new(4).unwrap();
        cache.insert(key(7), allow(), &validities(), NOW).unwrap();
        assert_eq!(cache.lookup(&key(7), 8, NOW), CacheLookup::Stale);
        assert_eq!(cache.lookup(&key(7), 7, NOW), CacheLookup::Miss);
    }
    #[test]
    fn decision_cache_caches_deny_but_never_indeterminate() {
        let cache = DecisionCache::new(4).unwrap();
        let deny = CacheEntry::new(AuthorizationEffect::Deny, "decision-deny").unwrap();
        cache.insert(key(1), deny, &validities(), NOW).unwrap();
        match cache.lookup(&key(1), 1, NOW) {
            CacheLookup::Hit(entry) => assert_eq!(entry.effect, AuthorizationEffect::Deny),
            other => panic!("expected deny hit, got {other:?}"),
        }
        let indeterminate = CacheEntry::new(AuthorizationEffect::Indeterminate, "decision-x");
        assert_eq!(indeterminate, Err(CacheError::IndeterminateNotCacheable));
        let other = cache.lookup(&key_for("purpose-2"), 1, NOW);
        assert_eq!(other, CacheLookup::Miss);
    }
    #[test]
    fn decision_cache_capacity_evicts_least_recently_used() {
        let cache = DecisionCache::new(2).unwrap();
        let (first, second) = (key_for("purpose-a"), key_for("purpose-b"));
        cache
            .insert(first.clone(), allow(), &validities(), NOW)
            .unwrap();
        cache
            .insert(second.clone(), allow(), &validities(), NOW)
            .unwrap();
        assert!(matches!(cache.lookup(&first, 1, NOW), CacheLookup::Hit(_)));
        let third = key_for("purpose-c");
        cache
            .insert(third.clone(), allow(), &validities(), NOW)
            .unwrap();
        assert!(matches!(cache.lookup(&first, 1, NOW), CacheLookup::Hit(_)));
        assert_eq!(cache.lookup(&second, 1, NOW), CacheLookup::Miss);
        assert!(matches!(cache.lookup(&third, 1, NOW), CacheLookup::Hit(_)));
        let zero = DecisionCache::new(0);
        assert_eq!(zero.err(), Some(CacheError::InvalidCapacity));
    }
    #[test]
    fn decision_cache_corruption_and_unreadable_state_are_miss() {
        let cache = std::sync::Arc::new(DecisionCache::new(2).unwrap());
        cache.insert(key(1), allow(), &validities(), NOW).unwrap();
        let broken = CacheEntry {
            effect: AuthorizationEffect::Allow,
            decision_ref: String::new(),
            expires_at: "not-a-time".into(),
        };
        cache.entries.lock().unwrap().push((key(2), broken));
        assert_eq!(cache.lookup(&key(2), 2, NOW), CacheLookup::Miss);
        assert_eq!(cache.lookup(&key(1), 1, "yesterday"), CacheLookup::Miss);
        let poisoned = std::sync::Arc::clone(&cache);
        let _ = std::thread::spawn(move || {
            let _guard = poisoned.entries.lock().unwrap();
            panic!("poison the cache");
        })
        .join();
        assert_eq!(cache.lookup(&key(1), 1, NOW), CacheLookup::Miss);
    }
}
