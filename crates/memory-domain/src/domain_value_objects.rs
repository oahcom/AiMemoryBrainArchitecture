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
//!
//! ```compile_fail
//! use memory_domain::{ForgetFenceCursor, PermissionEpoch};
//!
//! let epoch = PermissionEpoch::new(1);
//! let cursor = ForgetFenceCursor::new(1);
//!
//! let _ = epoch == cursor;
//! ```
//!
//! ```compile_fail
//! use memory_domain::{CanonicalCommitCursor, ForgetFenceCursor};
//!
//! let commit = CanonicalCommitCursor::new(1);
//! let fence = ForgetFenceCursor::new(1);
//!
//! let _ = commit == fence;
//! ```
//!
//! ```compile_fail
//! use memory_domain::{AggregateRevision, LifecycleEventCursor};
//!
//! let revision = AggregateRevision::new(1);
//! let event = LifecycleEventCursor::new(1);
//!
//! let _ = revision == event;
//! ```
//!
//! ```compile_fail
//! use memory_domain::{ForgetFenceCursor, ForgetFenceGeneration};
//!
//! let generation = ForgetFenceGeneration::new("1").unwrap();
//! let cursor = ForgetFenceCursor::new(1);
//!
//! let _ = generation == cursor;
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

/// Monotonic revision of an aggregate.
///
/// This value is intentionally distinct from the other domain cursors.
/// Values from different nominal domains cannot be compared directly.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct AggregateRevision(u64);

impl AggregateRevision {
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u64 {
        self.0
    }
}

/// Canonical unsigned decimal generation issued for a ForgetFence.
///
/// The representation remains a private String so that generations retain
/// their canonical decimal representation without imposing a numeric limit.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ForgetFenceGeneration(String);

/// Error returned when a ForgetFence generation is not canonical.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct GenerationFormatError;

impl ForgetFenceGeneration {
    pub fn new(value: impl Into<String>) -> Result<Self, GenerationFormatError> {
        let value = value.into();

        if value.is_empty()
            || (value.len() > 1 && value.starts_with('0'))
            || !value.bytes().all(|byte| byte.is_ascii_digit())
        {
            return Err(GenerationFormatError);
        }

        Ok(Self(value))
    }

    /// Returns the canonical unsigned decimal representation.
    pub fn as_str(&self) -> &str {
        &self.0
    }

    /// Explicit checked conversion to a positive SQLite `INTEGER` (`1..=i64::MAX`).
    ///
    /// Rejects `"0"` and any value above `i64::MAX` without silent truncation.
    pub fn to_positive_sqlite_i64(&self) -> Result<i64, GenerationFormatError> {
        let parsed = self.0.parse::<i64>().map_err(|_| GenerationFormatError)?;
        if parsed <= 0 {
            return Err(GenerationFormatError);
        }
        Ok(parsed)
    }
}

impl std::fmt::Display for GenerationFormatError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("generation must be a canonical unsigned decimal string")
    }
}

impl std::error::Error for GenerationFormatError {}

/// Authoritative watermark uniting ForgetFence generation, canonical commit
/// cursor, and permission epoch into one canonical domain value object.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ForgetFenceWatermark {
    generation: ForgetFenceGeneration,
    commit_cursor: CanonicalCommitCursor,
    permission_epoch: PermissionEpoch,
}

impl ForgetFenceWatermark {
    pub fn new(
        generation: ForgetFenceGeneration,
        commit_cursor: CanonicalCommitCursor,
        permission_epoch: PermissionEpoch,
    ) -> Self {
        Self {
            generation,
            commit_cursor,
            permission_epoch,
        }
    }

    pub fn generation(&self) -> &ForgetFenceGeneration {
        &self.generation
    }

    pub const fn commit_cursor(&self) -> CanonicalCommitCursor {
        self.commit_cursor
    }

    pub const fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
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

    #[test]
    fn all_seven_domain_value_objects_are_constructible() {
        let epoch = PermissionEpoch::new(1);
        let fence_cursor = ForgetFenceCursor::new(2);
        let commit_cursor = CanonicalCommitCursor::new(3);
        let event_cursor = LifecycleEventCursor::new(4);
        let revision = AggregateRevision::new(5);

        let memory_target = CanonicalFenceTargetKind::Memory;
        let version_target = CanonicalFenceTargetKind::Version;

        let generation =
            ForgetFenceGeneration::new("123").expect("canonical generation must be accepted");

        assert_eq!(epoch.value(), 1);
        assert_eq!(fence_cursor.value(), 2);
        assert_eq!(commit_cursor.value(), 3);
        assert_eq!(event_cursor.value(), 4);
        assert_eq!(revision.value(), 5);

        assert_eq!(memory_target.as_str(), "Memory");
        assert_eq!(version_target.as_str(), "Version");

        assert_eq!(generation, ForgetFenceGeneration::new("123").unwrap());
    }

    #[test]
    fn numeric_domain_value_objects_preserve_same_domain_ordering() {
        let epochs = (PermissionEpoch::new(1), PermissionEpoch::new(2));
        let fence_cursors = (ForgetFenceCursor::new(1), ForgetFenceCursor::new(2));
        let commit_cursors = (CanonicalCommitCursor::new(1), CanonicalCommitCursor::new(2));
        let event_cursors = (LifecycleEventCursor::new(1), LifecycleEventCursor::new(2));
        let revisions = (AggregateRevision::new(1), AggregateRevision::new(2));

        assert!(epochs.0 < epochs.1);
        assert!(fence_cursors.0 < fence_cursors.1);
        assert!(commit_cursors.0 < commit_cursors.1);
        assert!(event_cursors.0 < event_cursors.1);
        assert!(revisions.0 < revisions.1);
    }

    #[test]
    fn forget_fence_generation_accepts_only_canonical_unsigned_decimal() {
        assert!(ForgetFenceGeneration::new("0").is_ok());
        assert!(ForgetFenceGeneration::new("1").is_ok());
        assert!(ForgetFenceGeneration::new("123456789").is_ok());

        assert!(ForgetFenceGeneration::new("").is_err());
        assert!(ForgetFenceGeneration::new("00").is_err());
        assert!(ForgetFenceGeneration::new("01").is_err());
        assert!(ForgetFenceGeneration::new("-1").is_err());
        assert!(ForgetFenceGeneration::new("+1").is_err());
        assert!(ForgetFenceGeneration::new("1.0").is_err());
        assert!(ForgetFenceGeneration::new("abc").is_err());
        assert!(ForgetFenceGeneration::new("１２３").is_err());
    }

    #[test]
    fn forget_fence_generation_as_str_and_positive_sqlite_i64_checked() {
        let zero = ForgetFenceGeneration::new("0").unwrap();
        assert_eq!(zero.as_str(), "0");
        assert_eq!(zero.to_positive_sqlite_i64(), Err(GenerationFormatError));

        let one = ForgetFenceGeneration::new("1").unwrap();
        assert_eq!(one.as_str(), "1");
        assert_eq!(one.to_positive_sqlite_i64(), Ok(1));

        let max = ForgetFenceGeneration::new(i64::MAX.to_string()).unwrap();
        assert_eq!(max.to_positive_sqlite_i64(), Ok(i64::MAX));

        let overflow = ForgetFenceGeneration::new("9223372036854775808").unwrap();
        assert_eq!(overflow.as_str(), "9223372036854775808");
        assert_eq!(
            overflow.to_positive_sqlite_i64(),
            Err(GenerationFormatError)
        );

        let huge = ForgetFenceGeneration::new("999999999999999999999999999999").unwrap();
        assert_eq!(huge.to_positive_sqlite_i64(), Err(GenerationFormatError));
    }

    #[test]
    fn forget_fence_watermark_round_trips_canonical_fields() {
        let generation = ForgetFenceGeneration::new("42").unwrap();
        let commit_cursor = CanonicalCommitCursor::new(100);
        let permission_epoch = PermissionEpoch::new(7);

        let watermark =
            ForgetFenceWatermark::new(generation.clone(), commit_cursor, permission_epoch);

        assert_eq!(watermark.generation(), &generation);
        assert_eq!(watermark.generation().as_str(), "42");
        assert_eq!(watermark.commit_cursor(), commit_cursor);
        assert_eq!(watermark.permission_epoch(), permission_epoch);
    }
}
