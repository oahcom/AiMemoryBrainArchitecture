//! Executable contract for `09-security-governance/principal-actor-and-authorization-contract.md`
//! section 5: per-domain monotonic epochs and invalidation sequences, high-water marks, recheck.

use crate::{PermissionEpoch, Timestamp};
use std::cmp::Ordering;
use std::collections::BTreeMap;
use std::sync::{Mutex, MutexGuard};

/// Failure modes; `Indeterminate` is the fail-closed answer whenever currency is unprovable.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EpochRegistryError {
    InvalidDomain,
    UnknownDomain,
    EpochRegression,
    ClockRegression,
    EpochStale,
    Indeterminate,
}

/// Policy domain of an epoch: at minimum tenant + subject/grant domain.
#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct EpochDomain {
    tenant: String,
    grant_domain: String,
}

impl EpochDomain {
    pub fn new(
        tenant: impl Into<String>,
        grant_domain: impl Into<String>,
    ) -> Result<Self, EpochRegistryError> {
        let (tenant, grant_domain) = (tenant.into(), grant_domain.into());
        if tenant.trim().is_empty() || grant_domain.trim().is_empty() {
            return Err(EpochRegistryError::InvalidDomain);
        }
        Ok(Self {
            tenant,
            grant_domain,
        })
    }

    pub fn tenant(&self) -> &str {
        &self.tenant
    }

    pub fn grant_domain(&self) -> &str {
        &self.grant_domain
    }
}

/// Monotonic invalidation sequence published on every epoch advance.
#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct InvalidationSeq(u64);

impl InvalidationSeq {
    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Currency of a decision epoch under the declared consistency profile.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EpochAssessment {
    Current,
    Stale,
    Indeterminate,
}

struct DomainState {
    epoch: PermissionEpoch,
    last_seq: u64,
    observed_at: Option<Timestamp>,
    indeterminate: bool,
}

#[derive(Default)]
struct Inner {
    domains: BTreeMap<EpochDomain, DomainState>,
    published_seq: u64,
}

/// Shared, thread-safe registry of permission epochs.
#[derive(Default)]
pub struct PermissionEpochRegistry {
    inner: Mutex<Inner>,
}

impl PermissionEpochRegistry {
    pub fn new() -> Self {
        Self::default()
    }

    fn lock(&self) -> Result<MutexGuard<'_, Inner>, EpochRegistryError> {
        self.inner
            .lock()
            .map_err(|_| EpochRegistryError::Indeterminate)
    }

    pub fn current_epoch(
        &self,
        domain: &EpochDomain,
    ) -> Result<PermissionEpoch, EpochRegistryError> {
        let inner = self.lock()?;
        inner
            .domains
            .get(domain)
            .map(|state| state.epoch)
            .ok_or(EpochRegistryError::UnknownDomain)
    }

    /// Advances the epoch by one and publishes an invalidation sequence.
    pub fn advance(
        &self,
        domain: &EpochDomain,
        observed_at: &Timestamp,
    ) -> Result<(PermissionEpoch, InvalidationSeq), EpochRegistryError> {
        self.mutate(domain, None, observed_at)
    }

    /// Reconciles to `target`: lower targets regress, equal targets publish nothing.
    pub fn advance_to(
        &self,
        domain: &EpochDomain,
        target: PermissionEpoch,
        observed_at: &Timestamp,
    ) -> Result<(PermissionEpoch, InvalidationSeq), EpochRegistryError> {
        self.mutate(domain, Some(target), observed_at)
    }

    fn mutate(
        &self,
        domain: &EpochDomain,
        explicit: Option<PermissionEpoch>,
        observed_at: &Timestamp,
    ) -> Result<(PermissionEpoch, InvalidationSeq), EpochRegistryError> {
        let mut inner = self.lock()?;
        let next_seq = inner
            .published_seq
            .checked_add(1)
            .ok_or(EpochRegistryError::Indeterminate)?;
        let result = {
            let state = inner.domains.entry(domain.clone()).or_insert(DomainState {
                epoch: PermissionEpoch::new(0),
                last_seq: 0,
                observed_at: None,
                indeterminate: false,
            });
            if state.indeterminate {
                return Err(EpochRegistryError::Indeterminate);
            }
            let next = state
                .epoch
                .value()
                .checked_add(1)
                .ok_or(EpochRegistryError::Indeterminate)?;
            let target = explicit.unwrap_or(PermissionEpoch::new(next));
            if target < state.epoch {
                return Err(EpochRegistryError::EpochRegression);
            }
            if target == state.epoch {
                return Ok((state.epoch, InvalidationSeq(state.last_seq)));
            }
            let backwards = state
                .observed_at
                .as_ref()
                .is_some_and(|at| observed_at < at);
            if backwards {
                state.indeterminate = true;
                return Err(EpochRegistryError::ClockRegression);
            }
            state.epoch = target;
            state.last_seq = next_seq;
            state.observed_at = Some(observed_at.clone());
            (target, InvalidationSeq(next_seq))
        };
        inner.published_seq = next_seq;
        Ok(result)
    }

    /// Fail-closed currency check. `subscriber_last_seen` must equal the domain's published
    /// sequence, otherwise a gap makes currency unprovable.
    pub fn assess(
        &self,
        domain: &EpochDomain,
        decision_epoch: PermissionEpoch,
        subscriber_last_seen: Option<InvalidationSeq>,
    ) -> EpochAssessment {
        let Ok(inner) = self.inner.lock() else {
            return EpochAssessment::Indeterminate;
        };
        let Some(state) = inner.domains.get(domain) else {
            return EpochAssessment::Indeterminate;
        };
        let gap = subscriber_last_seen.is_some_and(|seen| seen.0 != state.last_seq);
        if state.indeterminate || gap {
            return EpochAssessment::Indeterminate;
        }
        match decision_epoch.cmp(&state.epoch) {
            Ordering::Less => EpochAssessment::Stale,
            Ordering::Equal => EpochAssessment::Current,
            Ordering::Greater => EpochAssessment::Indeterminate,
        }
    }

    /// Reauthorization at the final linearization point (contract section 5, para 3).
    pub fn recheck_at_linearization_point(
        &self,
        domain: &EpochDomain,
        decision_epoch: PermissionEpoch,
        subscriber_last_seen: Option<InvalidationSeq>,
    ) -> Result<(), EpochRegistryError> {
        match self.assess(domain, decision_epoch, subscriber_last_seen) {
            EpochAssessment::Current => Ok(()),
            EpochAssessment::Stale => Err(EpochRegistryError::EpochStale),
            EpochAssessment::Indeterminate => Err(EpochRegistryError::Indeterminate),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;
    use std::thread;
    use EpochRegistryError::*;

    const T0: &str = "2026-12-01T00:00:00Z";
    const T1: &str = "2026-12-01T00:00:01Z";
    const T2: &str = "2026-12-01T00:00:02Z";
    const T5: &str = "2026-12-01T00:00:05Z";
    const T10: &str = "2026-12-01T00:00:10Z";
    fn ts(value: &str) -> Timestamp {
        Timestamp::new(value).expect("valid timestamp")
    }

    fn dom(tenant: &str, grant: &str) -> EpochDomain {
        EpochDomain::new(tenant, grant).expect("valid domain")
    }

    fn setup() -> (PermissionEpochRegistry, EpochDomain) {
        (
            PermissionEpochRegistry::new(),
            dom("tenant-a", "subject-grants"),
        )
    }

    fn cur(registry: &PermissionEpochRegistry, domain: &EpochDomain) -> PermissionEpoch {
        registry.current_epoch(domain).expect("current")
    }

    fn adv(registry: &PermissionEpochRegistry, domain: &EpochDomain, at: &str) -> (u64, u64) {
        let (epoch, seq) = registry.advance(domain, &ts(at)).expect("advance");
        (epoch.value(), seq.value())
    }

    fn at_now(
        registry: &PermissionEpochRegistry,
        domain: &EpochDomain,
        seen: Option<InvalidationSeq>,
    ) -> EpochAssessment {
        registry.assess(domain, cur(registry, domain), seen)
    }

    #[test]
    fn epoch_advance_is_monotonic_and_rejects_regression() {
        let (r, d) = setup();
        assert_eq!(adv(&r, &d, T0), (1, 1));
        assert_eq!(adv(&r, &d, T1), (2, 2));
        let regressed = r.advance_to(&d, PermissionEpoch::new(1), &ts(T2));
        assert_eq!(regressed, Err(EpochRegression));
        assert_eq!(cur(&r, &d).value(), 2);
    }

    #[test]
    fn epoch_domains_are_isolated() {
        let (r, subject) = setup();
        let other_grant = dom("tenant-a", "resource-grants");
        let untouched = dom("tenant-b", "subject-grants");
        for at in [T0, T1, T2] {
            adv(&r, &subject, at);
        }
        adv(&r, &other_grant, T0);
        assert_eq!(cur(&r, &subject).value(), 3);
        assert_eq!(cur(&r, &other_grant).value(), 1);
        let untouched_epoch = r.current_epoch(&untouched);
        assert_eq!(untouched_epoch, Err(EpochRegistryError::UnknownDomain));
    }

    #[test]
    fn epoch_high_water_mark_classifies_stale_and_current() {
        let (r, d) = setup();
        adv(&r, &d, T0);
        let decision = cur(&r, &d);
        assert_eq!(r.assess(&d, decision, None), EpochAssessment::Current);
        adv(&r, &d, T1);
        assert_eq!(r.assess(&d, decision, None), EpochAssessment::Stale);
        assert_eq!(at_now(&r, &d, None), EpochAssessment::Current);
        let ahead = PermissionEpoch::new(cur(&r, &d).value() + 1);
        assert_eq!(r.assess(&d, ahead, None), EpochAssessment::Indeterminate);
    }

    #[test]
    fn epoch_invalidation_sequences_are_strictly_increasing() {
        let (r, first) = setup();
        let second = dom("tenant-b", "subject-grants");
        let bump = |domain: &EpochDomain, at: &str| r.advance(domain, &ts(at)).expect("advance").1;
        let seqs = [
            bump(&first, T0),
            bump(&second, T0),
            bump(&first, T1),
            bump(&second, T1),
            bump(&first, T2),
            bump(&second, T2),
        ]
        .map(InvalidationSeq::value);
        assert_eq!(seqs, [1, 2, 3, 4, 5, 6], "reused or non-increasing");
    }

    #[test]
    fn epoch_partition_gap_is_indeterminate() {
        let (r, d) = setup();
        let seen = InvalidationSeq(adv(&r, &d, T0).1);
        assert_eq!(at_now(&r, &d, Some(seen)), EpochAssessment::Current);
        adv(&r, &d, T1);
        assert_eq!(at_now(&r, &d, Some(seen)), EpochAssessment::Indeterminate);
        assert_eq!(at_now(&r, &d, None), EpochAssessment::Current);
        let unknown = dom("tenant-z", "subject-grants");
        let pending = PermissionEpoch::new(1);
        assert_eq!(
            r.assess(&unknown, pending, None),
            EpochAssessment::Indeterminate
        );
    }

    #[test]
    fn epoch_linearization_recheck_rejects_advanced_epoch() {
        let (r, d) = setup();
        let (admission, seen) = r.advance(&d, &ts(T0)).expect("admission");
        assert_eq!(
            r.recheck_at_linearization_point(&d, admission, Some(seen)),
            Ok(())
        );
        adv(&r, &d, T1);
        let gap = r.recheck_at_linearization_point(&d, admission, Some(seen));
        assert_eq!(gap, Err(EpochRegistryError::Indeterminate));
        let stale = r.recheck_at_linearization_point(&d, admission, None);
        assert_eq!(stale, Err(EpochRegistryError::EpochStale));
    }

    #[test]
    fn epoch_clock_regression_is_indeterminate() {
        let (r, d) = setup();
        adv(&r, &d, T10);
        assert_eq!(r.advance(&d, &ts(T5)), Err(ClockRegression));
        let epoch = cur(&r, &d);
        assert_eq!(r.assess(&d, epoch, None), EpochAssessment::Indeterminate);
        let recheck = r.recheck_at_linearization_point(&d, epoch, None);
        assert_eq!(recheck, Err(EpochRegistryError::Indeterminate));
    }

    #[test]
    fn epoch_concurrent_advance_keeps_max_watermark() {
        const THREADS: u64 = 4;
        const STEPS: u64 = 250;
        let (registry, domain) = setup();
        let registry = Arc::new(registry);
        let handles: Vec<_> = (0..THREADS)
            .map(|_| {
                let (registry, domain) = (Arc::clone(&registry), domain.clone());
                thread::spawn(move || {
                    for _ in 0..STEPS {
                        adv(&registry, &domain, T0);
                        let _ = cur(&registry, &domain);
                    }
                })
            })
            .collect();
        for handle in handles {
            handle.join().expect("thread joins");
        }
        assert_eq!(cur(&registry, &domain).value(), THREADS * STEPS);
    }
}
