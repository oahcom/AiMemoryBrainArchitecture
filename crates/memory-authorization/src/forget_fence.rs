use std::collections::{HashMap, HashSet};

use crate::{AuthorizationResourceRef, Timestamp};

/// Lifecycle state of a resource's Forget fence.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ForgetFenceState {
    Inactive,
    Active,
    Completed,
    Unknown,
}

impl ForgetFenceState {
    pub fn is_blocking(self) -> bool {
        !matches!(self, Self::Inactive)
    }
}

/// Operations subject to Forget fence admission.
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum FenceOperation {
    Read,
    Write,
    Export,
    Delivery,
    Delete,
    ManagementMetadata,
}

/// Errors returned by Forget fence evaluation.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ForgetFenceError {
    ForgetFenceActive,
    RetentionBlocked,
    AuthorizationIndeterminate,
    FenceActivatedMidFlight,
    SourceUnavailable,
    InvalidTimeBounds,
    MissingTimestamp,
    ResourceMismatch,
    ManagementMetadataNotPermitted,
}

impl ForgetFenceError {
    pub fn reason_code(&self) -> &'static str {
        match self {
            Self::ForgetFenceActive | Self::FenceActivatedMidFlight => "FORGET_FENCE_ACTIVE",

            Self::RetentionBlocked => "RETENTION_BLOCKED",

            Self::AuthorizationIndeterminate
            | Self::SourceUnavailable
            | Self::InvalidTimeBounds
            | Self::MissingTimestamp
            | Self::ResourceMismatch
            | Self::ManagementMetadataNotPermitted => "AUTHORIZATION_INDETERMINATE",
        }
    }
}

/// Explicit time bounds used for fail-closed evaluation.
#[derive(Clone, Debug)]
pub struct FenceTimeBounds {
    pub not_before: Option<Timestamp>,
    pub expires_at: Option<Timestamp>,
}

impl FenceTimeBounds {
    pub fn validate(&self, now: Option<&Timestamp>) -> Result<(), ForgetFenceError> {
        let now = now.ok_or(ForgetFenceError::MissingTimestamp)?;

        let not_before = self
            .not_before
            .as_ref()
            .ok_or(ForgetFenceError::InvalidTimeBounds)?;

        let expires_at = self
            .expires_at
            .as_ref()
            .ok_or(ForgetFenceError::InvalidTimeBounds)?;

        if not_before > expires_at {
            return Err(ForgetFenceError::InvalidTimeBounds);
        }

        if now < not_before || now >= expires_at {
            return Err(ForgetFenceError::AuthorizationIndeterminate);
        }

        Ok(())
    }
}

/// A previously admitted operation.
///
/// This receipt is informational only. It does not authorize a later
/// commit without checking the current fence state again.
#[derive(Clone, Debug)]
pub struct FenceAdmissionReceipt {
    resource: AuthorizationResourceRef,
    operation: FenceOperation,
}

impl FenceAdmissionReceipt {
    pub fn resource(&self) -> &AuthorizationResourceRef {
        &self.resource
    }

    pub fn operation(&self) -> FenceOperation {
        self.operation
    }
}

/// Resource-specific Forget fence state and retention policy.
#[derive(Clone, Debug, Default)]
pub struct ForgetFence {
    states: HashMap<AuthorizationResourceRef, ForgetFenceState>,
    parents: HashMap<AuthorizationResourceRef, AuthorizationResourceRef>,
    legal_holds: HashSet<AuthorizationResourceRef>,
    source_unavailable: bool,
}

impl ForgetFence {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn set_state(&mut self, resource: AuthorizationResourceRef, state: ForgetFenceState) {
        self.states.insert(resource, state);
    }

    pub fn state(&self, resource: &AuthorizationResourceRef) -> ForgetFenceState {
        self.states
            .get(resource)
            .copied()
            .unwrap_or(ForgetFenceState::Inactive)
    }

    /// Establishes a one-way parent-to-child relationship.
    ///
    /// A blocking parent blocks its descendants. A child never changes
    /// or blocks the state of its parent.
    pub fn set_parent(
        &mut self,
        child: AuthorizationResourceRef,
        parent: AuthorizationResourceRef,
    ) {
        self.parents.insert(child, parent);
    }

    pub fn set_legal_hold(&mut self, resource: AuthorizationResourceRef, held: bool) {
        if held {
            self.legal_holds.insert(resource);
        } else {
            self.legal_holds.remove(&resource);
        }
    }

    pub fn has_legal_hold(&self, resource: &AuthorizationResourceRef) -> bool {
        self.legal_holds.contains(resource)
    }

    pub fn set_source_unavailable(&mut self, unavailable: bool) {
        self.source_unavailable = unavailable;
    }

    /// Returns the effective fence state, considering ancestor states.
    ///
    /// Unknown states and ancestry cycles fail closed.
    pub fn effective_state(
        &self,
        resource: &AuthorizationResourceRef,
    ) -> Result<ForgetFenceState, ForgetFenceError> {
        if self.source_unavailable {
            return Err(ForgetFenceError::SourceUnavailable);
        }

        let mut current = resource;
        let mut visited = HashSet::new();
        let mut effective = self.state(resource);

        loop {
            if !visited.insert(current.clone()) {
                return Err(ForgetFenceError::AuthorizationIndeterminate);
            }

            if effective.is_blocking() {
                return Ok(effective);
            }

            match self.parents.get(current) {
                Some(parent) => {
                    current = parent;

                    let parent_state = self.state(current);

                    if parent_state.is_blocking() {
                        return Ok(parent_state);
                    }

                    effective = parent_state;
                }
                None => return Ok(ForgetFenceState::Inactive),
            }
        }
    }

    /// Checks whether an operation can enter its protected execution.
    pub fn admit(
        &self,
        resource: &AuthorizationResourceRef,
        operation: FenceOperation,
        management_metadata_permitted: bool,
    ) -> Result<FenceAdmissionReceipt, ForgetFenceError> {
        if self.source_unavailable {
            return Err(ForgetFenceError::SourceUnavailable);
        }

        if operation == FenceOperation::ManagementMetadata {
            if !management_metadata_permitted {
                return Err(ForgetFenceError::ManagementMetadataNotPermitted);
            }

            return Ok(FenceAdmissionReceipt {
                resource: resource.clone(),
                operation,
            });
        }

        if operation == FenceOperation::Delete && self.has_legal_hold(resource) {
            return Err(ForgetFenceError::RetentionBlocked);
        }

        if self.effective_state(resource)?.is_blocking() {
            return Err(ForgetFenceError::ForgetFenceActive);
        }

        Ok(FenceAdmissionReceipt {
            resource: resource.clone(),
            operation,
        })
    }

    /// Rechecks the current fence at the protected commit point.
    pub fn recheck_commit(&self, receipt: &FenceAdmissionReceipt) -> Result<(), ForgetFenceError> {
        if self.source_unavailable {
            return Err(ForgetFenceError::SourceUnavailable);
        }

        if receipt.operation == FenceOperation::ManagementMetadata {
            return Ok(());
        }

        if receipt.operation == FenceOperation::Delete && self.has_legal_hold(&receipt.resource) {
            return Err(ForgetFenceError::RetentionBlocked);
        }

        if self.effective_state(&receipt.resource)?.is_blocking() {
            return Err(ForgetFenceError::FenceActivatedMidFlight);
        }

        Ok(())
    }

    /// Replay always performs fresh admission against current state.
    pub fn revalidate_replay(
        &self,
        resource: &AuthorizationResourceRef,
        operation: FenceOperation,
        management_metadata_permitted: bool,
    ) -> Result<FenceAdmissionReceipt, ForgetFenceError> {
        self.admit(resource, operation, management_metadata_permitted)
    }

    /// Validates time bounds before admitting an operation.
    pub fn admit_with_time(
        &self,
        resource: &AuthorizationResourceRef,
        operation: FenceOperation,
        management_metadata_permitted: bool,
        bounds: &FenceTimeBounds,
        now: Option<&Timestamp>,
    ) -> Result<FenceAdmissionReceipt, ForgetFenceError> {
        bounds.validate(now)?;

        self.admit(resource, operation, management_metadata_permitted)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn resource(value: &str) -> AuthorizationResourceRef {
        AuthorizationResourceRef::new(value).unwrap()
    }

    fn active_receipt(
        fence: &ForgetFence,
        resource: &AuthorizationResourceRef,
        operation: FenceOperation,
    ) -> FenceAdmissionReceipt {
        fence.admit(resource, operation, false).unwrap()
    }

    #[test]
    fn inactive_fence_allows_protected_operations() {
        let fence = ForgetFence::new();
        let resource = resource("resource-1");

        for operation in [
            FenceOperation::Read,
            FenceOperation::Write,
            FenceOperation::Export,
            FenceOperation::Delivery,
            FenceOperation::Delete,
        ] {
            assert!(fence.admit(&resource, operation, false).is_ok());
        }
    }

    #[test]
    fn active_fence_blocks_all_protected_operations() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_state(resource.clone(), ForgetFenceState::Active);

        for operation in [
            FenceOperation::Read,
            FenceOperation::Write,
            FenceOperation::Export,
            FenceOperation::Delivery,
            FenceOperation::Delete,
        ] {
            assert_eq!(
                fence.admit(&resource, operation, false).unwrap_err(),
                ForgetFenceError::ForgetFenceActive
            );
        }
    }

    #[test]
    fn completed_fence_fails_closed() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_state(resource.clone(), ForgetFenceState::Completed);

        assert_eq!(
            fence
                .admit(&resource, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::ForgetFenceActive
        );
    }

    #[test]
    fn unknown_fence_fails_closed() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_state(resource.clone(), ForgetFenceState::Unknown);

        assert_eq!(
            fence
                .admit(&resource, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::ForgetFenceActive
        );
    }

    #[test]
    fn management_metadata_requires_explicit_permission() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_state(resource.clone(), ForgetFenceState::Active);

        assert_eq!(
            fence
                .admit(&resource, FenceOperation::ManagementMetadata, false)
                .unwrap_err(),
            ForgetFenceError::ManagementMetadataNotPermitted
        );

        assert!(fence
            .admit(&resource, FenceOperation::ManagementMetadata, true)
            .is_ok());
    }

    #[test]
    fn legal_hold_blocks_delete_but_not_read() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_legal_hold(resource.clone(), true);

        assert_eq!(
            fence
                .admit(&resource, FenceOperation::Delete, false)
                .unwrap_err(),
            ForgetFenceError::RetentionBlocked
        );

        assert!(fence.admit(&resource, FenceOperation::Read, false).is_ok());
    }

    #[test]
    fn commit_recheck_detects_midflight_fence_activation() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        let receipt = active_receipt(&fence, &resource, FenceOperation::Write);

        fence.set_state(resource, ForgetFenceState::Active);

        assert_eq!(
            fence.recheck_commit(&receipt).unwrap_err(),
            ForgetFenceError::FenceActivatedMidFlight
        );
    }

    #[test]
    fn replay_revalidates_current_fence() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        let receipt = active_receipt(&fence, &resource, FenceOperation::Read);

        fence.set_state(resource.clone(), ForgetFenceState::Active);

        assert_eq!(
            fence
                .revalidate_replay(&resource, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::ForgetFenceActive
        );

        assert_eq!(
            fence.recheck_commit(&receipt).unwrap_err(),
            ForgetFenceError::FenceActivatedMidFlight
        );
    }

    #[test]
    fn parent_fence_blocks_child() {
        let mut fence = ForgetFence::new();
        let parent = resource("parent");
        let child = resource("child");

        fence.set_parent(child.clone(), parent.clone());
        fence.set_state(parent, ForgetFenceState::Active);

        assert_eq!(
            fence
                .admit(&child, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::ForgetFenceActive
        );
    }

    #[test]
    fn child_fence_does_not_block_parent() {
        let mut fence = ForgetFence::new();
        let parent = resource("parent");
        let child = resource("child");

        fence.set_parent(child.clone(), parent.clone());
        fence.set_state(child, ForgetFenceState::Active);

        assert!(fence.admit(&parent, FenceOperation::Read, false).is_ok());
    }

    #[test]
    fn source_unavailable_fails_closed() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        fence.set_source_unavailable(true);

        assert_eq!(
            fence
                .admit(&resource, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::SourceUnavailable
        );
    }

    #[test]
    fn source_unavailable_also_blocks_commit_recheck() {
        let mut fence = ForgetFence::new();
        let resource = resource("resource-1");

        let receipt = active_receipt(&fence, &resource, FenceOperation::Write);

        fence.set_source_unavailable(true);

        assert_eq!(
            fence.recheck_commit(&receipt).unwrap_err(),
            ForgetFenceError::SourceUnavailable
        );
    }

    #[test]
    fn missing_time_fails_closed() {
        let fence = ForgetFence::new();
        let resource = resource("resource-1");

        let bounds = FenceTimeBounds {
            not_before: Some(Timestamp::new("2026-11-27T00:00:00Z").unwrap()),
            expires_at: Some(Timestamp::new("2026-11-28T00:00:00Z").unwrap()),
        };

        assert_eq!(
            fence
                .admit_with_time(&resource, FenceOperation::Read, false, &bounds, None)
                .unwrap_err(),
            ForgetFenceError::MissingTimestamp
        );
    }

    #[test]
    fn invalid_time_bounds_fail_closed() {
        let fence = ForgetFence::new();
        let resource = resource("resource-1");

        let bounds = FenceTimeBounds {
            not_before: Some(Timestamp::new("2026-11-28T00:00:00Z").unwrap()),
            expires_at: Some(Timestamp::new("2026-11-27T00:00:00Z").unwrap()),
        };

        let now = Timestamp::new("2026-11-27T12:00:00Z").unwrap();

        assert_eq!(
            fence
                .admit_with_time(&resource, FenceOperation::Read, false, &bounds, Some(&now))
                .unwrap_err(),
            ForgetFenceError::InvalidTimeBounds
        );
    }

    #[test]
    fn expired_time_bounds_fail_closed() {
        let fence = ForgetFence::new();
        let resource = resource("resource-1");

        let bounds = FenceTimeBounds {
            not_before: Some(Timestamp::new("2026-11-27T00:00:00Z").unwrap()),
            expires_at: Some(Timestamp::new("2026-11-28T00:00:00Z").unwrap()),
        };

        let now = Timestamp::new("2026-11-28T00:00:00Z").unwrap();

        assert_eq!(
            fence
                .admit_with_time(&resource, FenceOperation::Read, false, &bounds, Some(&now))
                .unwrap_err(),
            ForgetFenceError::AuthorizationIndeterminate
        );
    }

    #[test]
    fn reason_codes_match_contract() {
        assert_eq!(
            ForgetFenceError::ForgetFenceActive.reason_code(),
            "FORGET_FENCE_ACTIVE"
        );

        assert_eq!(
            ForgetFenceError::RetentionBlocked.reason_code(),
            "RETENTION_BLOCKED"
        );

        assert_eq!(
            ForgetFenceError::AuthorizationIndeterminate.reason_code(),
            "AUTHORIZATION_INDETERMINATE"
        );

        assert_eq!(
            ForgetFenceError::FenceActivatedMidFlight.reason_code(),
            "FORGET_FENCE_ACTIVE"
        );
    }

    #[test]
    fn parent_cycles_fail_closed() {
        let mut fence = ForgetFence::new();
        let first = resource("first");
        let second = resource("second");

        fence.set_parent(first.clone(), second.clone());
        fence.set_parent(second, first.clone());

        assert_eq!(
            fence
                .admit(&first, FenceOperation::Read, false)
                .unwrap_err(),
            ForgetFenceError::AuthorizationIndeterminate
        );
    }
}
