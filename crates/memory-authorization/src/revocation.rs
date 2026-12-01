use std::collections::HashMap;

use memory_domain::OpaqueId;

use crate::{PermissionEpoch, Timestamp};

/// Current state of a revocable authorization subject.
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum RevocationState {
    Active,
    Revoked,
    Expired,
    Unknown,
}

/// Classification of the revocable authorization subject.
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum RevocationKind {
    Credential,
    Delegation,
    Principal,
    Producer,
    Adapter,
    Grant,
}

/// Unique revocation lookup key.
#[derive(Clone, Debug, Eq, Hash, PartialEq)]
pub struct RevocationHandle {
    pub kind: RevocationKind,
    pub id: OpaqueId,
}

impl RevocationHandle {
    pub fn new(kind: RevocationKind, id: OpaqueId) -> Self {
        Self { kind, id }
    }
}

/// Revocation information observed at a particular permission epoch.
#[derive(Clone, Debug)]
pub struct RevocationSnapshot {
    pub observed_epoch: PermissionEpoch,
    pub expected_min_epoch: PermissionEpoch,
    pub has_epoch_gap: bool,
    pub is_offline: bool,
    states: HashMap<RevocationHandle, RevocationState>,
}

impl RevocationSnapshot {
    pub fn new(observed_epoch: PermissionEpoch, expected_min_epoch: PermissionEpoch) -> Self {
        Self {
            observed_epoch,
            expected_min_epoch,
            has_epoch_gap: false,
            is_offline: false,
            states: HashMap::new(),
        }
    }

    pub fn set_epoch_gap(&mut self, has_gap: bool) {
        self.has_epoch_gap = has_gap;
    }

    pub fn set_offline(&mut self, offline: bool) {
        self.is_offline = offline;
    }

    pub fn insert(&mut self, handle: RevocationHandle, state: RevocationState) {
        self.states.insert(handle, state);
    }

    pub fn state(&self, handle: &RevocationHandle) -> Option<RevocationState> {
        self.states.get(handle).copied()
    }
}

/// Successful revocation evaluation.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RevocationVerdict {
    Active,
}

/// Fail-closed revocation errors.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum RevocationError {
    Revoked,
    Expired,
    UnknownState,
    EpochGap,
    EpochStale,
    SnapshotOffline,
    DecisionExpired,
    MissingHandle,
    InvalidEpochRange,
}

impl RevocationError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::Revoked => "AUTHORIZATION_REVOKED",
            Self::Expired => "AUTHORIZATION_EXPIRED",
            Self::UnknownState => "AUTHORIZATION_INDETERMINATE",
            Self::EpochGap => "AUTHORIZATION_EPOCH_GAP",
            Self::EpochStale => "AUTHORIZATION_EPOCH_STALE",
            Self::SnapshotOffline => "AUTHORIZATION_SNAPSHOT_OFFLINE",
            Self::DecisionExpired => "AUTHORIZATION_DECISION_EXPIRED",
            Self::MissingHandle => "AUTHORIZATION_REVOCATION_HANDLE_MISSING",
            Self::InvalidEpochRange => "AUTHORIZATION_INDETERMINATE",
        }
    }
}

/// Evaluates whether a previously issued authorization decision remains
/// valid against the current revocation snapshot.
///
/// A cached ALLOW is never sufficient evidence of validity. The caller
/// must supply a current, contiguous, online snapshot, the original
/// decision epoch, the decision expiry, and every required revocation
/// handle.
///
/// This function deliberately evaluates snapshot integrity and epoch
/// consistency before checking individual handle states.
pub fn evaluate_revocation(
    snapshot: &RevocationSnapshot,
    decision_epoch: PermissionEpoch,
    decision_expires_at: &Timestamp,
    now: &Timestamp,
    required_handles: &[RevocationHandle],
) -> Result<RevocationVerdict, RevocationError> {
    if snapshot.is_offline {
        return Err(RevocationError::SnapshotOffline);
    }

    if snapshot.has_epoch_gap {
        return Err(RevocationError::EpochGap);
    }

    if snapshot.expected_min_epoch > snapshot.observed_epoch {
        return Err(RevocationError::InvalidEpochRange);
    }

    if decision_epoch < snapshot.expected_min_epoch || decision_epoch < snapshot.observed_epoch {
        return Err(RevocationError::EpochStale);
    }

    if decision_epoch > snapshot.observed_epoch {
        return Err(RevocationError::EpochStale);
    }

    if decision_expires_at.is_expired_at(now) {
        return Err(RevocationError::DecisionExpired);
    }

    for handle in required_handles {
        match snapshot.state(handle) {
            Some(RevocationState::Active) => {}
            Some(RevocationState::Revoked) => {
                return Err(RevocationError::Revoked);
            }
            Some(RevocationState::Expired) => {
                return Err(RevocationError::Expired);
            }
            Some(RevocationState::Unknown) => {
                return Err(RevocationError::UnknownState);
            }
            None => {
                return Err(RevocationError::MissingHandle);
            }
        }
    }

    Ok(RevocationVerdict::Active)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn handle(kind: RevocationKind, id: &str) -> RevocationHandle {
        RevocationHandle::new(kind, OpaqueId::new(id).unwrap())
    }

    fn epoch(value: u64) -> PermissionEpoch {
        PermissionEpoch::new(value)
    }

    fn timestamp(value: &str) -> Timestamp {
        Timestamp::new(value).unwrap()
    }

    fn valid_snapshot() -> RevocationSnapshot {
        RevocationSnapshot::new(epoch(10), epoch(10))
    }

    fn valid_times() -> (Timestamp, Timestamp) {
        (
            timestamp("2026-11-27T12:00:00Z"),
            timestamp("2026-11-27T12:00:01Z"),
        )
    }

    #[test]
    fn revocation_active_valid_decision_succeeds() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Ok(RevocationVerdict::Active)
        );
    }

    #[test]
    fn revocation_revoked_denies_even_when_ttl_is_valid() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Revoked);

        let (now, expires_at) = valid_times();

        assert!(now < expires_at);
        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::Revoked)
        );
    }

    #[test]
    fn revocation_expired_state_denies() {
        let subject = handle(RevocationKind::Grant, "grant-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Expired);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::Expired)
        );
    }

    #[test]
    fn revocation_unknown_state_fails_closed() {
        let subject = handle(RevocationKind::Principal, "principal-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Unknown);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::UnknownState)
        );
    }

    #[test]
    fn revocation_epoch_gap_fails_closed_with_valid_ttl() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);
        snapshot.set_epoch_gap(true);

        let (now, expires_at) = valid_times();

        assert!(now < expires_at);
        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::EpochGap)
        );
    }

    #[test]
    fn revocation_stale_decision_epoch_fails_with_valid_ttl() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);

        let (now, expires_at) = valid_times();

        assert!(now < expires_at);
        assert_eq!(
            evaluate_revocation(&snapshot, epoch(9), &expires_at, &now, &[subject]),
            Err(RevocationError::EpochStale)
        );
    }

    #[test]
    fn revocation_offline_snapshot_fails_closed() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);
        snapshot.set_offline(true);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::SnapshotOffline)
        );
    }

    #[test]
    fn revocation_decision_expiry_is_enforced() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);

        let now = timestamp("2026-11-27T12:00:01Z");
        let expires_at = timestamp("2026-11-27T12:00:01Z");

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::DecisionExpired)
        );
    }

    #[test]
    fn revocation_missing_handle_fails_closed() {
        let snapshot = valid_snapshot();
        let subject = handle(RevocationKind::Credential, "missing");

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[subject]),
            Err(RevocationError::MissingHandle)
        );
    }

    #[test]
    fn revocation_all_kinds_support_active_state() {
        let kinds = [
            RevocationKind::Credential,
            RevocationKind::Delegation,
            RevocationKind::Principal,
            RevocationKind::Producer,
            RevocationKind::Adapter,
            RevocationKind::Grant,
        ];

        let mut snapshot = valid_snapshot();

        let handles: Vec<RevocationHandle> = kinds
            .iter()
            .enumerate()
            .map(|(index, kind)| {
                let subject = handle(*kind, &format!("subject-{index}"));
                snapshot.insert(subject.clone(), RevocationState::Active);
                subject
            })
            .collect();

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &handles),
            Ok(RevocationVerdict::Active)
        );
    }

    #[test]
    fn revocation_decision_epoch_ahead_of_snapshot_fails_closed() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = valid_snapshot();
        snapshot.insert(subject.clone(), RevocationState::Active);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(11), &expires_at, &now, &[subject]),
            Err(RevocationError::EpochStale)
        );
    }

    #[test]
    fn revocation_invalid_epoch_range_fails_closed() {
        let subject = handle(RevocationKind::Credential, "credential-1");
        let mut snapshot = RevocationSnapshot::new(epoch(9), epoch(10));
        snapshot.insert(subject.clone(), RevocationState::Active);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(9), &expires_at, &now, &[subject]),
            Err(RevocationError::InvalidEpochRange)
        );
    }

    #[test]
    fn revocation_multiple_handles_require_all_active() {
        let first = handle(RevocationKind::Credential, "credential-1");
        let second = handle(RevocationKind::Delegation, "delegation-1");

        let mut snapshot = valid_snapshot();
        snapshot.insert(first.clone(), RevocationState::Active);
        snapshot.insert(second.clone(), RevocationState::Revoked);

        let (now, expires_at) = valid_times();

        assert_eq!(
            evaluate_revocation(&snapshot, epoch(10), &expires_at, &now, &[first, second]),
            Err(RevocationError::Revoked)
        );
    }
}
