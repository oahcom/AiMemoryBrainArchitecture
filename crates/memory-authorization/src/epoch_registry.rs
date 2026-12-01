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

/// Policy domain of an epoch, partitioned by tenant, grant domain and issuer.
#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct EpochDomain {
    tenant: String,
    grant_domain: String,
    issuer: String,
}

impl EpochDomain {
    pub fn new(
        tenant: impl Into<String>,
        grant_domain: impl Into<String>,
        issuer: impl Into<String>,
    ) -> Result<Self, EpochRegistryError> {
        let (tenant, grant_domain, issuer) = (tenant.into(), grant_domain.into(), issuer.into());

        if tenant.trim().is_empty() || grant_domain.trim().is_empty() || issuer.trim().is_empty() {
            return Err(EpochRegistryError::InvalidDomain);
        }

        Ok(Self {
            tenant,
            grant_domain,
            issuer,
        })
    }

    pub fn tenant(&self) -> &str {
        &self.tenant
    }

    pub fn grant_domain(&self) -> &str {
        &self.grant_domain
    }

    pub fn issuer(&self) -> &str {
        &self.issuer
    }
}

/// Local invalidation sequence, scoped to exactly one epoch domain.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct InvalidationSeq {
    domain: EpochDomain,
    value: u64,
}

impl InvalidationSeq {
    pub(crate) fn new(domain: &EpochDomain, value: u64) -> Self {
        Self {
            domain: domain.clone(),
            value,
        }
    }

    pub const fn value(&self) -> u64 {
        self.value
    }

    pub fn belongs_to(&self, domain: &EpochDomain) -> bool {
        self.domain == *domain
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
    published_seq: u64,
    observed_at: Option<Timestamp>,
    indeterminate: bool,
}

#[derive(Default)]
struct Inner {
    domains: BTreeMap<EpochDomain, DomainState>,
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

    /// Authoritative watermark of a domain: the current epoch together with the
    /// invalidation sequence published alongside it.
    ///
    /// This is the query behind
    /// [`AuthorizationAuthority::permission_epoch_high_watermark`](crate::AuthorizationAuthority::permission_epoch_high_watermark).
    /// It fails closed: an unknown domain is
    /// `UnknownDomain`, and a domain quarantined by clock regression is
    /// `Indeterminate`, because neither state proves currency.
    pub fn watermark(
        &self,
        domain: &EpochDomain,
    ) -> Result<(PermissionEpoch, InvalidationSeq), EpochRegistryError> {
        let inner = self.lock()?;

        let state = inner
            .domains
            .get(domain)
            .ok_or(EpochRegistryError::UnknownDomain)?;

        if state.indeterminate {
            return Err(EpochRegistryError::Indeterminate);
        }

        Ok((
            state.epoch,
            InvalidationSeq::new(domain, state.published_seq),
        ))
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

        let state = inner.domains.entry(domain.clone()).or_insert(DomainState {
            epoch: PermissionEpoch::new(0),
            published_seq: 0,
            observed_at: None,
            indeterminate: false,
        });

        if state.indeterminate {
            return Err(EpochRegistryError::Indeterminate);
        }

        let next_epoch = state
            .epoch
            .value()
            .checked_add(1)
            .ok_or(EpochRegistryError::Indeterminate)?;

        let target = explicit.unwrap_or(PermissionEpoch::new(next_epoch));

        if target < state.epoch {
            return Err(EpochRegistryError::EpochRegression);
        }

        if target == state.epoch {
            return Ok((
                state.epoch,
                InvalidationSeq::new(domain, state.published_seq),
            ));
        }

        let backwards = state
            .observed_at
            .as_ref()
            .is_some_and(|at| observed_at < at);

        if backwards {
            state.indeterminate = true;
            return Err(EpochRegistryError::ClockRegression);
        }

        let next_seq = state
            .published_seq
            .checked_add(1)
            .ok_or(EpochRegistryError::Indeterminate)?;

        state.epoch = target;
        state.published_seq = next_seq;
        state.observed_at = Some(observed_at.clone());

        Ok((target, InvalidationSeq::new(domain, next_seq)))
    }

    /// Fail-closed currency check. `subscriber_last_seen` must belong to the same domain and
    /// equal the domain's published sequence, otherwise a gap makes currency unprovable.
    pub fn assess(
        &self,
        domain: &EpochDomain,
        decision_epoch: PermissionEpoch,
        subscriber_last_seen: Option<&InvalidationSeq>,
    ) -> EpochAssessment {
        let Ok(inner) = self.inner.lock() else {
            return EpochAssessment::Indeterminate;
        };

        let Some(state) = inner.domains.get(domain) else {
            return EpochAssessment::Indeterminate;
        };

        let gap = subscriber_last_seen
            .is_some_and(|seen| !seen.belongs_to(domain) || seen.value() != state.published_seq);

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
        subscriber_last_seen: Option<&InvalidationSeq>,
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

    fn dom_with_issuer(tenant: &str, grant: &str, issuer: &str) -> EpochDomain {
        EpochDomain::new(tenant, grant, issuer).expect("valid domain")
    }

    fn dom(tenant: &str, grant: &str) -> EpochDomain {
        dom_with_issuer(tenant, grant, "issuer-a")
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
        seen: Option<&InvalidationSeq>,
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
    fn epoch_invalidation_sequences_are_partitioned_by_domain() {
        let (r, first) = setup();
        let second = dom("tenant-b", "subject-grants");

        let bump =
            |domain: &EpochDomain, at: &str| r.advance(domain, &ts(at)).expect("advance").1.value();

        let seqs = [
            bump(&first, T0),
            bump(&second, T0),
            bump(&first, T1),
            bump(&second, T1),
            bump(&first, T2),
            bump(&second, T2),
        ];

        assert_eq!(seqs, [1, 1, 2, 2, 3, 3]);
    }

    #[test]
    fn epoch_partition_gap_is_indeterminate() {
        let (r, d) = setup();
        let (_, seen) = r.advance(&d, &ts(T0)).expect("advance");
        assert_eq!(at_now(&r, &d, Some(&seen)), EpochAssessment::Current);
        adv(&r, &d, T1);
        assert_eq!(at_now(&r, &d, Some(&seen)), EpochAssessment::Indeterminate);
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
            r.recheck_at_linearization_point(&d, admission, Some(&seen)),
            Ok(())
        );
        adv(&r, &d, T1);
        let gap = r.recheck_at_linearization_point(&d, admission, Some(&seen));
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
    fn epoch_concurrent_advance_keeps_partition_watermark() {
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

    #[test]
    fn epoch_domain_requires_non_empty_issuer() {
        assert_eq!(
            EpochDomain::new("tenant-a", "subject-grants", "   "),
            Err(InvalidDomain)
        );
        assert_eq!(
            EpochDomain::new("tenant-a", "subject-grants", ""),
            Err(InvalidDomain)
        );
        let domain = dom_with_issuer("tenant-a", "subject-grants", "issuer-b");
        assert_eq!(domain.issuer(), "issuer-b");
    }

    #[test]
    fn epoch_domains_are_isolated_by_issuer() {
        let (r, issuer_a) = setup();
        let issuer_b = dom_with_issuer("tenant-a", "subject-grants", "issuer-b");
        for at in [T0, T1, T2] {
            adv(&r, &issuer_a, at);
        }
        assert_eq!(adv(&r, &issuer_b, T0), (1, 1));
        assert_eq!(cur(&r, &issuer_a).value(), 3);
        assert_eq!(cur(&r, &issuer_b).value(), 1);
    }

    #[test]
    fn epoch_sequence_from_another_issuer_is_indeterminate() {
        let (r, issuer_a) = setup();
        let issuer_b = dom_with_issuer("tenant-a", "subject-grants", "issuer-b");
        let (_, seq_a) = r.advance(&issuer_a, &ts(T0)).expect("advance a");
        r.advance(&issuer_b, &ts(T0)).expect("advance b");
        assert_eq!(
            at_now(&r, &issuer_b, Some(&seq_a)),
            EpochAssessment::Indeterminate
        );
        let recheck = r.recheck_at_linearization_point(&issuer_b, cur(&r, &issuer_b), Some(&seq_a));
        assert_eq!(recheck, Err(EpochRegistryError::Indeterminate));
    }

    #[test]
    fn epoch_sequence_from_another_domain_is_indeterminate() {
        let (r, tenant_a) = setup();
        let tenant_b = dom("tenant-b", "subject-grants");
        let (_, seq_a) = r.advance(&tenant_a, &ts(T0)).expect("advance a");
        r.advance(&tenant_b, &ts(T0)).expect("advance b");
        assert_eq!(
            at_now(&r, &tenant_b, Some(&seq_a)),
            EpochAssessment::Indeterminate
        );
    }

    #[test]
    fn epoch_decision_ahead_of_current_is_indeterminate() {
        let (r, d) = setup();
        r.advance(&d, &ts(T0)).expect("advance");
        let ahead = PermissionEpoch::new(cur(&r, &d).value() + 1);
        assert_eq!(r.assess(&d, ahead, None), EpochAssessment::Indeterminate);
        assert_eq!(
            r.recheck_at_linearization_point(&d, ahead, None),
            Err(EpochRegistryError::Indeterminate)
        );
    }

    #[test]
    fn epoch_equal_advance_to_does_not_publish_sequence() {
        let (r, d) = setup();
        r.advance(&d, &ts(T0)).expect("advance");
        r.advance(&d, &ts(T1)).expect("advance");
        let (epoch, seq) = r
            .advance_to(&d, cur(&r, &d), &ts(T2))
            .expect("equal target");
        assert_eq!(epoch, cur(&r, &d));
        assert_eq!(seq.value(), 2);
        let (epoch, seq) = r.advance(&d, &ts(T2)).expect("advance");
        assert_eq!((epoch.value(), seq.value()), (3, 3));
    }

    #[test]
    fn epoch_regression_does_not_publish_sequence() {
        let (r, d) = setup();
        r.advance(&d, &ts(T0)).expect("advance");
        r.advance(&d, &ts(T1)).expect("advance");
        assert_eq!(
            r.advance_to(&d, PermissionEpoch::new(1), &ts(T2)),
            Err(EpochRegression)
        );
        let (epoch, seq) = r.advance(&d, &ts(T2)).expect("advance");
        assert_eq!((epoch.value(), seq.value()), (3, 3));
    }

    #[test]
    fn epoch_clock_regression_quarantines_only_its_domain() {
        let (r, issuer_a) = setup();
        let issuer_b = dom_with_issuer("tenant-a", "subject-grants", "issuer-b");
        r.advance(&issuer_a, &ts(T10)).expect("advance a");
        assert_eq!(r.advance(&issuer_a, &ts(T5)), Err(ClockRegression));
        assert_eq!(adv(&r, &issuer_b, T0), (1, 1));
        assert_eq!(
            r.assess(&issuer_a, cur(&r, &issuer_a), None),
            EpochAssessment::Indeterminate
        );
        assert_eq!(at_now(&r, &issuer_b, None), EpochAssessment::Current);
    }

    #[test]
    fn epoch_sequence_overflow_fails_closed() {
        let (r, d) = setup();
        r.advance(&d, &ts(T0)).expect("advance");
        {
            let mut inner = r.inner.lock().expect("lock");
            let state = inner.domains.get_mut(&d).expect("state");
            state.published_seq = u64::MAX;
        }
        assert_eq!(r.advance(&d, &ts(T1)), Err(Indeterminate));
        assert_eq!(cur(&r, &d).value(), 1);
    }

    #[test]
    fn epoch_unknown_domain_is_indeterminate() {
        let (r, _) = setup();
        let unknown = dom("tenant-z", "subject-grants");
        assert_eq!(
            r.assess(&unknown, PermissionEpoch::new(1), None),
            EpochAssessment::Indeterminate
        );
        assert_eq!(
            r.recheck_at_linearization_point(&unknown, PermissionEpoch::new(1), None),
            Err(EpochRegistryError::Indeterminate)
        );
    }

    #[test]
    fn epoch_watermark_returns_epoch_with_its_sequence() {
        let (r, d) = setup();
        adv(&r, &d, T0);
        adv(&r, &d, T1);

        let (epoch, seq) = r.watermark(&d).expect("watermark");

        assert_eq!(epoch.value(), 2);
        assert_eq!(seq.value(), 2);
        assert!(seq.belongs_to(&d));
    }

    #[test]
    fn epoch_watermark_unknown_domain_fails_closed() {
        let (r, d) = setup();
        adv(&r, &d, T0);

        let unknown = dom("tenant-z", "subject-grants");

        assert_eq!(
            r.watermark(&unknown),
            Err(EpochRegistryError::UnknownDomain)
        );
    }

    #[test]
    fn epoch_watermark_quarantined_domain_is_indeterminate() {
        let (r, d) = setup();
        adv(&r, &d, T10);
        assert_eq!(r.advance(&d, &ts(T5)), Err(ClockRegression));

        assert_eq!(r.watermark(&d), Err(EpochRegistryError::Indeterminate));
    }

    #[test]
    fn epoch_watermark_is_partitioned_by_issuer() {
        let (r, issuer_a) = setup();
        let issuer_b = dom_with_issuer("tenant-a", "subject-grants", "issuer-b");
        adv(&r, &issuer_a, T0);
        adv(&r, &issuer_a, T1);
        adv(&r, &issuer_b, T0);

        let (epoch_a, seq_a) = r.watermark(&issuer_a).expect("watermark a");
        let (epoch_b, seq_b) = r.watermark(&issuer_b).expect("watermark b");

        assert_eq!((epoch_a.value(), seq_a.value()), (2, 2));
        assert_eq!((epoch_b.value(), seq_b.value()), (1, 1));
        assert!(!seq_b.belongs_to(&issuer_a));
    }
}
