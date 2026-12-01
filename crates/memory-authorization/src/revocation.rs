//! Executable contract for `RevocationState` (line 285) and delegation/
//! revocation (lines 291-295) of the principal-actor-and-authorization
//! contract. Core proposition: **an old cached ALLOW is never valid merely
//! because its TTL has not elapsed**; revocation is a `PermissionEpoch`-
//! changing event, so TTL is at most an additional gate. `epoch_registry` is
//! not on `origin/main`, so this reuses the crate's `PermissionEpoch`
//! projection rather than a second epoch namespace (the alignment point).
//! Line 299: a `PermissionEpoch` is never a `ForgetFenceGeneration`.
use crate::{PermissionEpoch, Timestamp};

use std::collections::BTreeMap;

/// The six revocable subjects named by contract line 285.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub enum RevocationKind {
    Credential,
    Delegation,
    Principal,
    Producer,
    Adapter,
    Grant,
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct RevocationHandle {
    kind: RevocationKind,
    id: String,
}

impl RevocationHandle {
    pub fn new(kind: RevocationKind, id: impl Into<String>) -> Result<Self, RevocationError> {
        let id = id.into();
        if id.trim().is_empty() {
            return Err(RevocationError::InvalidHandle);
        }
        Ok(Self { kind, id })
    }

    pub fn kind(&self) -> RevocationKind {
        self.kind
    }

    pub fn id(&self) -> &str {
        &self.id
    }
}

/// Contract line 285: `Unknown is not active.`
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RevocationState {
    Active,
    Revoked,
    Expired,
    Unknown,
}

impl RevocationState {
    /// The only state that permits progress; `Unknown` is explicitly not it.
    pub const fn is_active(self) -> bool {
        matches!(self, Self::Active)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RevocationVerdict {
    Allow,
    DenyRevoked,
    DenyExpired,
    DenyUnknownState,
    DenyStaleEpoch,
    DenyUnreconciledEpoch,
    DenyTtlElapsed,
    /// Epoch gap or unreadable snapshot: stop protected operations and
    /// revalidate synchronously before resuming (contract line 295).
    RequireResync,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum RevocationError {
    /// The chain must name at least the handle under evaluation.
    EmptyDependencyChain,
    InvalidHandle,
}

/// Authoritative view for one declared policy domain: `contiguous_epoch` is
/// what the consumer reconciled, `highest_seen_epoch` what it merely observed.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RevocationSnapshot {
    contiguous_epoch: PermissionEpoch,
    highest_seen_epoch: Option<PermissionEpoch>,
    offline: bool,
    states: BTreeMap<RevocationHandle, RevocationState>,
}

impl RevocationSnapshot {
    pub fn new(contiguous_epoch: PermissionEpoch) -> Self {
        Self {
            contiguous_epoch,
            highest_seen_epoch: None,
            offline: false,
            states: BTreeMap::new(),
        }
    }

    /// A snapshot that could not be read is not an empty snapshot.
    pub fn unavailable(contiguous_epoch: PermissionEpoch) -> Self {
        Self {
            offline: true,
            ..Self::new(contiguous_epoch)
        }
    }

    pub fn record(mut self, handle: RevocationHandle, state: RevocationState) -> Self {
        self.states.insert(handle, state);
        self
    }

    pub fn observe_epoch(mut self, epoch: PermissionEpoch) -> Self {
        self.highest_seen_epoch = Some(epoch);
        self
    }

    /// Revocation publishes a new contiguous epoch and marks the handle
    /// revoked there; it is not a TTL change and not a Forget fence.
    pub fn with_revocation(mut self, handle: &RevocationHandle) -> Self {
        self.contiguous_epoch = self.epoch_after_revocation();
        self.states.insert(handle.clone(), RevocationState::Revoked);
        self
    }

    pub fn contiguous_epoch(&self) -> PermissionEpoch {
        self.contiguous_epoch
    }

    pub fn epoch_after_revocation(&self) -> PermissionEpoch {
        PermissionEpoch::new(self.contiguous_epoch.value() + 1)
    }

    /// Absent evidence is `Unknown`, never `Active`.
    pub fn state_of(&self, handle: &RevocationHandle) -> RevocationState {
        self.states
            .get(handle)
            .copied()
            .unwrap_or(RevocationState::Unknown)
    }

    pub fn has_unreconciled_gap(&self) -> bool {
        self.offline
            || self
                .highest_seen_epoch
                .is_some_and(|seen| seen.value() > self.contiguous_epoch.value() + 1)
    }

    /// Epoch and revocation surface are checked before the TTL, so an
    /// unexpired TTL can never by itself make a stale decision valid.
    pub fn is_still_valid(
        &self,
        decision_epoch: PermissionEpoch,
        expires_at: &Timestamp,
        now: &Timestamp,
    ) -> RevocationVerdict {
        if self.has_unreconciled_gap() {
            return RevocationVerdict::RequireResync;
        }
        if decision_epoch > self.contiguous_epoch {
            return RevocationVerdict::DenyUnreconciledEpoch;
        }
        if decision_epoch < self.contiguous_epoch {
            return RevocationVerdict::DenyStaleEpoch;
        }
        if expires_at.is_expired_at(now) {
            return RevocationVerdict::DenyTtlElapsed;
        }
        RevocationVerdict::Allow
    }
}

/// Evaluates a cached ALLOW over an explicit dependency chain (grantor first):
/// any revoked, expired or unknown link denies, upstream links included.
pub fn evaluate_revocation(
    decision_epoch: PermissionEpoch,
    expires_at: &Timestamp,
    now: &Timestamp,
    snapshot: &RevocationSnapshot,
    chain: &[RevocationHandle],
) -> Result<RevocationVerdict, RevocationError> {
    if chain.is_empty() {
        return Err(RevocationError::EmptyDependencyChain);
    }
    if snapshot.has_unreconciled_gap() {
        return Ok(RevocationVerdict::RequireResync);
    }
    for handle in chain {
        match snapshot.state_of(handle) {
            RevocationState::Active => {}
            RevocationState::Revoked => return Ok(RevocationVerdict::DenyRevoked),
            RevocationState::Expired => return Ok(RevocationVerdict::DenyExpired),
            RevocationState::Unknown => return Ok(RevocationVerdict::DenyUnknownState),
        }
    }
    Ok(snapshot.is_still_valid(decision_epoch, expires_at, now))
}

#[cfg(test)]
mod revocation_tests {
    use super::RevocationState::{Active, Expired, Revoked, Unknown};
    use super::RevocationVerdict::*;
    use super::*;

    const NOW: &str = "2026-12-01T12:00:00Z";
    const LATER: &str = "2026-12-01T13:00:00Z";

    /// Test-only stand-in for D's `ForgetFenceGeneration` (contract line 299):
    /// a distinct newtype with no conversion or shared ordering with
    /// `PermissionEpoch`, so `epoch == fence` and `epoch < fence` cannot
    /// compile and `evaluate_revocation` has no slot to accept a fence.
    #[derive(Clone, Copy, Debug, Eq, PartialEq)]
    struct ForgetFenceGeneration(u64);

    impl ForgetFenceGeneration {
        fn bump(self) -> Self {
            Self(self.0 + 1)
        }
    }

    fn h(kind: RevocationKind, id: &str) -> RevocationHandle {
        RevocationHandle::new(kind, id).unwrap()
    }

    fn dlg() -> RevocationHandle {
        h(RevocationKind::Delegation, "delegation-1")
    }

    fn cred() -> RevocationHandle {
        h(RevocationKind::Credential, "credential-1")
    }

    fn ep(value: u64) -> PermissionEpoch {
        PermissionEpoch::new(value)
    }

    fn ts(stamp: &str) -> Timestamp {
        Timestamp::new(stamp).unwrap()
    }

    fn live(epoch: u64) -> RevocationSnapshot {
        RevocationSnapshot::new(ep(epoch))
            .record(dlg(), Active)
            .record(cred(), Active)
    }

    fn eval(
        snapshot: &RevocationSnapshot,
        epoch: u64,
        chain: &[RevocationHandle],
    ) -> RevocationVerdict {
        evaluate_revocation(ep(epoch), &ts(LATER), &ts(NOW), snapshot, chain).unwrap()
    }

    fn valid(snapshot: &RevocationSnapshot, epoch: u64, expires: &str) -> RevocationVerdict {
        snapshot.is_still_valid(ep(epoch), &ts(expires), &ts(NOW))
    }

    // 1. Contract line 285: Unknown is not active and not an ALLOW.
    #[test]
    fn revocation_unknown_is_not_active_or_allowed() {
        assert!(!Unknown.is_active());
        assert!(Active.is_active());
        assert_eq!(dlg().kind(), RevocationKind::Delegation);

        let s = RevocationSnapshot::new(ep(7));
        assert_eq!(s.state_of(&dlg()), Unknown);
        assert_eq!(eval(&s, 7, &[dlg()]), DenyUnknownState);

        assert_eq!(
            evaluate_revocation(ep(1), &ts(LATER), &ts(NOW), &live(1), &[]),
            Err(RevocationError::EmptyDependencyChain)
        );
        assert_eq!(
            RevocationHandle::new(RevocationKind::Grant, "  "),
            Err(RevocationError::InvalidHandle)
        );
        // An unknown link denies wherever it sits in the chain.
        let head = live(1).record(dlg(), Unknown);
        assert_eq!(eval(&head, 1, &[dlg(), cred()]), DenyUnknownState);
        let tail = live(1).record(cred(), Unknown);
        assert_eq!(eval(&tail, 1, &[dlg(), cred()]), DenyUnknownState);
    }

    // 2. Revocation is a PermissionEpoch-changing event (contract line 295).
    #[test]
    fn revocation_advances_epoch_and_invalidates_prior_decisions() {
        let before = live(4);
        assert_eq!(eval(&before, 4, &[dlg(), cred()]), Allow);

        let next = before.epoch_after_revocation();
        let after = before.with_revocation(&dlg());
        assert_eq!(after.contiguous_epoch(), next);

        assert_eq!(eval(&after, 4, &[cred()]), DenyStaleEpoch);
        assert_eq!(eval(&after, next.value(), &[dlg(), cred()]), DenyRevoked);
    }

    // 3. Gap, offline state or uncertain ordering stops protected operations.
    #[test]
    fn revocation_gap_and_offline_require_resync() {
        let gap = live(4).observe_epoch(ep(9));
        assert!(gap.has_unreconciled_gap());
        assert_eq!(eval(&gap, 4, &[dlg()]), RequireResync);
        let contiguous = live(4).observe_epoch(ep(5));
        assert!(!contiguous.has_unreconciled_gap());
        assert_eq!(eval(&contiguous, 5, &[dlg()]), DenyUnreconciledEpoch);
        let offline = RevocationSnapshot::unavailable(ep(4)).record(dlg(), Active);
        assert_eq!(eval(&offline, 4, &[dlg()]), RequireResync);
    }

    // 4. TTL is an additional gate, never a sufficient one.
    #[test]
    fn revocation_ttl_not_elapsed_is_not_sufficient() {
        let s = live(6);
        assert_eq!(valid(&s, 6, LATER), Allow);

        let revoked = s.clone().with_revocation(&cred());
        let next = revoked.contiguous_epoch();
        assert_eq!(valid(&revoked, 6, LATER), DenyStaleEpoch);
        assert_eq!(eval(&revoked, next.value(), &[dlg(), cred()]), DenyRevoked);
        // Everything current, TTL elapsed.
        assert_eq!(valid(&revoked, next.value(), NOW), DenyTtlElapsed);
    }

    // 5. Losing any upstream handle invalidates every dependent handle.
    #[test]
    fn revocation_cascades_from_upstream_handle() {
        let root = h(RevocationKind::Grant, "grant-root");
        let mid = h(RevocationKind::Delegation, "delegation-mid");
        let leaf = h(RevocationKind::Delegation, "delegation-leaf");
        let chain = [root.clone(), mid.clone(), leaf.clone()];

        let s = RevocationSnapshot::new(ep(2))
            .record(root.clone(), Active)
            .record(mid, Active)
            .record(leaf.clone(), Active);
        assert_eq!(eval(&s, 2, &chain), Allow);

        // Only the grantor is revoked; the dependents stay Active, so the
        // explicit chain is what carries the cascade.
        let cascaded = s.record(root, Revoked);
        assert_eq!(cascaded.state_of(&leaf), Active);
        assert_eq!(eval(&cascaded, 2, &chain), DenyRevoked);
    }

    // 6. All six revocable subject kinds are covered (contract line 285).
    #[test]
    fn revocation_covers_all_six_handle_kinds() {
        for kind in [
            RevocationKind::Credential,
            RevocationKind::Delegation,
            RevocationKind::Principal,
            RevocationKind::Producer,
            RevocationKind::Adapter,
            RevocationKind::Grant,
        ] {
            let target = h(kind, "subject-1");
            let s = RevocationSnapshot::new(ep(1)).record(target.clone(), Revoked);
            assert_eq!(eval(&s, 1, &[target]), DenyRevoked);
        }

        // Handles are namespaced by kind, not by id alone.
        let by_credential = h(RevocationKind::Credential, "s");
        let by_adapter = h(RevocationKind::Adapter, "s");
        assert_ne!(by_credential, by_adapter);
        let producer = h(RevocationKind::Producer, "producer-1");
        let s = RevocationSnapshot::new(ep(1)).record(producer.clone(), Expired);
        assert_eq!(eval(&s, 1, &[producer]), DenyExpired);
    }

    // 7. Separate typed namespaces; the epoch gate still denies.
    #[test]
    fn revocation_epoch_is_not_forget_fence_generation() {
        let mut fence = ForgetFenceGeneration(7);
        let before_fence = fence.0;
        let after = live(3).with_revocation(&cred());

        assert_eq!(after.contiguous_epoch().value(), 4);
        assert_eq!(fence.0, before_fence);

        // The fence advances only under D's own authority; it never moves the
        // permission epoch, and the epoch gate still denies the stale decision.
        fence = fence.bump();
        assert_eq!(fence.0, before_fence + 1);
        assert_eq!(eval(&after, 3, &[dlg()]), DenyStaleEpoch);
    }
}
