//! Domain-owned strongly typed value objects.
//!
//! The four cursor/epoch domains are intentionally distinct.
//! Cross-domain comparison and conversion are forbidden.
//! These types intentionally implement neither Default nor From<u64>.
//!
//! # Compile-time domain separation
//!
//! Different domains cannot be compared.
//!
//! ```compile_fail
//! use memory_domain::{PermissionEpoch, ForgetFenceCursor};
//! let _ = PermissionEpoch::new(1) == ForgetFenceCursor::new(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::{PermissionEpoch, CanonicalCommitCursor};
//! let _ = PermissionEpoch::new(1) == CanonicalCommitCursor::new(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::{PermissionEpoch, LifecycleEventCursor};
//! let _ = PermissionEpoch::new(1) == LifecycleEventCursor::new(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::{ForgetFenceCursor, CanonicalCommitCursor};
//! let _ = ForgetFenceCursor::new(1) == CanonicalCommitCursor::new(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::{ForgetFenceCursor, LifecycleEventCursor};
//! let _ = ForgetFenceCursor::new(1) == LifecycleEventCursor::new(1);
//! ```
//!
//! ```compile_fail
//! use memory_domain::{CanonicalCommitCursor, LifecycleEventCursor};
//! let _ = CanonicalCommitCursor::new(1) == LifecycleEventCursor::new(1);
//! ```
//!
//! # No implicit default values
//!
//! ```compile_fail
//! use memory_domain::PermissionEpoch;
//! let _ = PermissionEpoch::default();
//! ```
//!
//! ```compile_fail
//! use memory_domain::ForgetFenceCursor;
//! let _ = ForgetFenceCursor::default();
//! ```
//!
//! ```compile_fail
//! use memory_domain::CanonicalCommitCursor;
//! let _ = CanonicalCommitCursor::default();
//! ```
//!
//! ```compile_fail
//! use memory_domain::LifecycleEventCursor;
//! let _ = LifecycleEventCursor::default();
//! ```

/// Authorization epoch.
///
/// Permission epochs belong exclusively to the authorization domain.
/// They cannot be compared with any cursor from another domain.
///
/// No Default and no From<u64> are implemented.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct PermissionEpoch(u64);

impl PermissionEpoch {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Forget-fence position.
///
/// Forget-fence cursors belong exclusively to the forget-fence domain.
/// They cannot be compared with permission epochs or other cursor domains.
///
/// No Default and no From<u64> are implemented.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct ForgetFenceCursor(u64);

impl ForgetFenceCursor {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Canonical commit position.
///
/// Canonical commit cursors belong exclusively to the canonical-commit
/// domain. Index generation is not a substitute for this type.
///
/// They cannot be compared with permission epochs or other cursor domains.
///
/// No Default and no From<u64> are implemented.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct CanonicalCommitCursor(u64);

impl CanonicalCommitCursor {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Lifecycle event position.
///
/// Lifecycle event cursors belong exclusively to the lifecycle-event
/// domain. They cannot be compared with permission epochs or other cursors.
///
/// No Default and no From<u64> are implemented.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct LifecycleEventCursor(u64);

impl LifecycleEventCursor {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Target kind for canonical fences.
///
/// This type has one canonical definition in memory-domain.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CanonicalFenceTargetKind {
    Memory,
    Version,
}

impl CanonicalFenceTargetKind {
    /// Returns the stable persisted representation of this target kind.
    ///
    /// Public because SQLite crates consume the domain-owned type.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Memory => "Memory",
            Self::Version => "Version",
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn permission_epoch_constructor_and_accessor_round_trip() {
        assert_eq!(PermissionEpoch::new(7).value(), 7);
    }

    #[test]
    fn forget_fence_cursor_constructor_and_accessor_round_trip() {
        assert_eq!(ForgetFenceCursor::new(7).value(), 7);
    }

    #[test]
    fn canonical_commit_cursor_constructor_and_accessor_round_trip() {
        assert_eq!(CanonicalCommitCursor::new(7).value(), 7);
    }

    #[test]
    fn lifecycle_event_cursor_constructor_and_accessor_round_trip() {
        assert_eq!(LifecycleEventCursor::new(7).value(), 7);
    }

    #[test]
    fn same_domain_values_remain_orderable() {
        assert!(PermissionEpoch::new(1) < PermissionEpoch::new(2));
        assert!(ForgetFenceCursor::new(1) < ForgetFenceCursor::new(2));
        assert!(CanonicalCommitCursor::new(1) < CanonicalCommitCursor::new(2));
        assert!(LifecycleEventCursor::new(1) < LifecycleEventCursor::new(2));
    }

    #[test]
    fn canonical_fence_target_kind_has_stable_string_values() {
        assert_eq!(CanonicalFenceTargetKind::Memory.as_str(), "Memory");
        assert_eq!(CanonicalFenceTargetKind::Version.as_str(), "Version");
    }
}
