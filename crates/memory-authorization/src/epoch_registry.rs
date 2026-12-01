use std::collections::HashMap;
use std::sync::Mutex;

use memory_domain::OpaqueId;

use crate::{PermissionEpoch, Timestamp};

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct PolicyDomain(pub OpaqueId);

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct InvalidationEvent {
    pub domain: PolicyDomain,
    pub epoch: PermissionEpoch,
    pub sequence: u64,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum EpochError {
    Regression,
    SequenceGap,
    PartitionGap,
    UnknownDomain,
    ClockRegression,
    LinearizationStale,
    /// The authorization decision names an epoch the registry has not reached.
    EpochAhead,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CurrencyAssessment {
    Current,
    Stale { current_epoch: PermissionEpoch },
    Indeterminate(EpochError),
}

#[derive(Debug, Clone)]
struct DomainState {
    epoch: PermissionEpoch,
    sequence: u64,
}

#[derive(Debug, Default)]
struct RegistryState {
    domains: HashMap<String, DomainState>,
    high_water_mark: u64,
    last_timestamp: Option<Timestamp>,
}

#[derive(Debug, Default)]
pub struct PermissionEpochRegistry {
    state: Mutex<RegistryState>,
}

impl PermissionEpochRegistry {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn register_domain(
        &self,
        domain: PolicyDomain,
        initial_epoch: PermissionEpoch,
    ) -> Result<(), EpochError> {
        let mut state = self
            .state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let key = domain.0.as_str().to_owned();

        if state.domains.contains_key(&key) {
            return Err(EpochError::Regression);
        }

        state.domains.insert(
            key,
            DomainState {
                epoch: initial_epoch,
                sequence: 0,
            },
        );
        Ok(())
    }

    pub fn advance_epoch(&self, event: InvalidationEvent) -> Result<(), EpochError> {
        let mut state = self
            .state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let key = event.domain.0.as_str().to_owned();
        let current = state.domains.get(&key).ok_or(EpochError::UnknownDomain)?;

        if event.epoch.value() <= current.epoch.value() {
            return Err(EpochError::Regression);
        }
        if event.sequence <= current.sequence {
            return Err(EpochError::Regression);
        }
        if event.sequence != current.sequence.saturating_add(1) {
            return Err(EpochError::SequenceGap);
        }

        let current = state
            .domains
            .get_mut(&key)
            .ok_or(EpochError::UnknownDomain)?;
        current.epoch = event.epoch;
        current.sequence = event.sequence;
        state.high_water_mark = state.high_water_mark.max(event.sequence);
        Ok(())
    }

    pub fn current_epoch(&self, domain: &PolicyDomain) -> Result<PermissionEpoch, EpochError> {
        let state = self
            .state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        state
            .domains
            .get(domain.0.as_str())
            .map(|entry| entry.epoch)
            .ok_or(EpochError::UnknownDomain)
    }

    /// Judges a decision against the domain's currently valid epoch.
    ///
    /// A regressing decision is refused, the current epoch is idempotent (the
    /// read never advances state), and an epoch the registry has not reached is
    /// refused rather than assumed valid.
    pub fn authorize_at_current_epoch(
        &self,
        domain: &PolicyDomain,
        decision_epoch: PermissionEpoch,
    ) -> Result<PermissionEpoch, EpochError> {
        let state = self
            .state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());

        let current = state
            .domains
            .get(domain.0.as_str())
            .map(|entry| entry.epoch)
            .ok_or(EpochError::UnknownDomain)?;

        if decision_epoch < current {
            return Err(EpochError::Regression);
        }

        if decision_epoch > current {
            return Err(EpochError::EpochAhead);
        }

        Ok(current)
    }

    pub fn high_water_mark(&self) -> u64 {
        self.state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner())
            .high_water_mark
    }

    pub fn assess_currency(
        &self,
        domain: &PolicyDomain,
        observed_epoch: PermissionEpoch,
    ) -> CurrencyAssessment {
        match self.current_epoch(domain) {
            Ok(current) if current == observed_epoch => CurrencyAssessment::Current,
            Ok(current) => CurrencyAssessment::Stale {
                current_epoch: current,
            },
            Err(error) => CurrencyAssessment::Indeterminate(error),
        }
    }

    pub fn recheck_linearization(
        &self,
        domain: &PolicyDomain,
        observed_epoch: PermissionEpoch,
        timestamp: Timestamp,
    ) -> Result<(), EpochError> {
        let mut state = self
            .state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());

        if state
            .last_timestamp
            .as_ref()
            .is_some_and(|previous| timestamp < *previous)
        {
            return Err(EpochError::ClockRegression);
        }

        let current = state
            .domains
            .get(domain.0.as_str())
            .ok_or(EpochError::UnknownDomain)?
            .epoch;

        if current != observed_epoch {
            return Err(EpochError::LinearizationStale);
        }

        state.last_timestamp = Some(timestamp);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn domain(value: &str) -> PolicyDomain {
        PolicyDomain(OpaqueId::new(value).unwrap())
    }

    fn registry_with_domain(value: &str) -> (PermissionEpochRegistry, PolicyDomain) {
        let registry = PermissionEpochRegistry::new();
        let domain = domain(value);
        registry
            .register_domain(domain.clone(), PermissionEpoch::new(1))
            .unwrap();
        (registry, domain)
    }

    #[test]
    fn epoch_advance_is_monotonic_and_rejects_regression() {
        let (registry, domain) = registry_with_domain("policy-a");
        registry
            .advance_epoch(InvalidationEvent {
                domain: domain.clone(),
                epoch: PermissionEpoch::new(2),
                sequence: 1,
            })
            .unwrap();
        assert_eq!(
            registry.advance_epoch(InvalidationEvent {
                domain,
                epoch: PermissionEpoch::new(1),
                sequence: 2,
            }),
            Err(EpochError::Regression)
        );
    }

    #[test]
    fn epoch_domains_are_isolated() {
        let (registry, first) = registry_with_domain("policy-a");
        let second = domain("policy-b");
        registry
            .register_domain(second.clone(), PermissionEpoch::new(7))
            .unwrap();
        registry
            .advance_epoch(InvalidationEvent {
                domain: first,
                epoch: PermissionEpoch::new(2),
                sequence: 1,
            })
            .unwrap();
        assert_eq!(registry.current_epoch(&second).unwrap().value(), 7);
    }

    #[test]
    fn epoch_high_water_mark_tracks_largest_sequence() {
        let (registry, domain) = registry_with_domain("policy-a");
        registry
            .advance_epoch(InvalidationEvent {
                domain,
                epoch: PermissionEpoch::new(2),
                sequence: 1,
            })
            .unwrap();
        assert_eq!(registry.high_water_mark(), 1);
    }

    #[test]
    fn epoch_sequence_must_be_contiguous() {
        let (registry, domain) = registry_with_domain("policy-a");
        assert_eq!(
            registry.advance_epoch(InvalidationEvent {
                domain,
                epoch: PermissionEpoch::new(2),
                sequence: 2,
            }),
            Err(EpochError::SequenceGap)
        );
    }

    #[test]
    fn epoch_partition_gap_is_indeterminate_for_unknown_domain() {
        let registry = PermissionEpochRegistry::new();
        assert_eq!(
            registry.assess_currency(&domain("missing"), PermissionEpoch::new(1)),
            CurrencyAssessment::Indeterminate(EpochError::UnknownDomain)
        );
    }

    #[test]
    fn epoch_linearization_rechecks_current_epoch() {
        let (registry, domain) = registry_with_domain("policy-a");
        assert_eq!(
            registry.recheck_linearization(
                &domain,
                PermissionEpoch::new(1),
                Timestamp::new("2026-01-01T00:00:00Z").unwrap(),
            ),
            Ok(())
        );
        assert_eq!(
            registry.recheck_linearization(
                &domain,
                PermissionEpoch::new(2),
                Timestamp::new("2026-01-01T00:00:01Z").unwrap(),
            ),
            Err(EpochError::LinearizationStale)
        );
    }

    #[test]
    fn epoch_clock_regression_is_rejected() {
        let (registry, domain) = registry_with_domain("policy-a");
        registry
            .recheck_linearization(
                &domain,
                PermissionEpoch::new(1),
                Timestamp::new("2026-01-01T00:00:02Z").unwrap(),
            )
            .unwrap();
        assert_eq!(
            registry.recheck_linearization(
                &domain,
                PermissionEpoch::new(1),
                Timestamp::new("2026-01-01T00:00:01Z").unwrap(),
            ),
            Err(EpochError::ClockRegression)
        );
    }

    #[test]
    fn epoch_concurrent_domains_are_thread_safe() {
        use std::sync::Arc;
        use std::thread;

        let registry = Arc::new(PermissionEpochRegistry::new());
        let mut workers = Vec::new();

        for index in 0..4 {
            let domain = domain(&format!("policy-{index}"));
            registry
                .register_domain(domain.clone(), PermissionEpoch::new(1))
                .unwrap();
            let registry = Arc::clone(&registry);
            workers.push(thread::spawn(move || {
                registry
                    .advance_epoch(InvalidationEvent {
                        domain,
                        epoch: PermissionEpoch::new(2),
                        sequence: 1,
                    })
                    .unwrap();
            }));
        }

        for worker in workers {
            worker.join().unwrap();
        }
        assert_eq!(registry.high_water_mark(), 1);
    }
}
