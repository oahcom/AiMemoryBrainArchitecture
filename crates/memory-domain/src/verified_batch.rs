//! Sealed verified candidate batch with O(1) freshness revalidation.
//!
//! External callers cannot forge [`VerifiedCandidateBatch`] or
//! [`BatchVerificationStamp`] via struct literals because every field is private:
//!
//! ```compile_fail
//! use memory_domain::{
//!     BatchVerificationStamp, CanonicalCommitCursor, ForgetFenceCursor,
//!     PermissionEpoch, VerifiedCandidateBatch,
//! };
//! let stamp = BatchVerificationStamp {
//!     tenant_id: "tenant-a".to_owned(),
//!     permission_epoch: PermissionEpoch::new(1),
//!     forget_fence_cursor: ForgetFenceCursor::new(1),
//!     commit_cursor: CanonicalCommitCursor::new(1),
//! };
//! let _batch: VerifiedCandidateBatch<()> = VerifiedCandidateBatch { stamp, items: Vec::new() };
//! ```
#![cfg_attr(
    not(feature = "verified-batch-mint"),
    doc = r#"
Under default features (without `verified-batch-mint`), external crates
cannot invoke `BatchVerificationStamp::new` or
`VerifiedCandidateBatch::seal`:

```compile_fail
use memory_domain::{
    BatchVerificationStamp, CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch,
};
let _stamp = BatchVerificationStamp::new(
    "tenant-a",
    PermissionEpoch::new(1),
    ForgetFenceCursor::new(1),
    CanonicalCommitCursor::new(1),
);
```

```compile_fail
use memory_domain::{BatchVerificationStamp, VerifiedCandidateBatch};
fn forge(stamp: BatchVerificationStamp) -> VerifiedCandidateBatch<()> {
    VerifiedCandidateBatch::seal(stamp, Vec::new())
}
```
"#
)]

#[cfg(any(test, feature = "verified-batch-mint"))]
use crate::DomainError;
use crate::{CanonicalCommitCursor, ForgetFenceCursor, PermissionEpoch};

/// Error returned when a verified batch is stale against the current epoch or fence.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum BatchFreshnessError {
    PermissionEpochStale { verified: PermissionEpoch, current: PermissionEpoch },
    ForgetFenceStale { verified: ForgetFenceCursor, current: ForgetFenceCursor },
}

impl std::fmt::Display for BatchFreshnessError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::PermissionEpochStale { verified, current } => write!(
                f,
                "verified batch permission epoch {} is stale against current {}",
                verified.value(),
                current.value()
            ),
            Self::ForgetFenceStale { verified, current } => write!(
                f,
                "verified batch forget-fence cursor {} is stale against current {}",
                verified.value(),
                current.value()
            ),
        }
    }
}

impl std::error::Error for BatchFreshnessError {}

/// Immutable verification stamp bound to one admitted candidate batch.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BatchVerificationStamp {
    tenant_id: String,
    permission_epoch: PermissionEpoch,
    forget_fence_cursor: ForgetFenceCursor,
    commit_cursor: CanonicalCommitCursor,
}

impl BatchVerificationStamp {
    #[cfg(any(test, feature = "verified-batch-mint"))]
    pub fn new(
        tenant_id: impl Into<String>,
        permission_epoch: PermissionEpoch,
        forget_fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
    ) -> Result<Self, DomainError> {
        let tenant_id = tenant_id.into();
        if tenant_id.trim().is_empty() {
            return Err(DomainError::EmptyRequiredField("tenant_id"));
        }
        Ok(Self { tenant_id, permission_epoch, forget_fence_cursor, commit_cursor })
    }

    pub fn tenant_id(&self) -> &str { &self.tenant_id }
    pub const fn permission_epoch(&self) -> PermissionEpoch { self.permission_epoch }
    pub const fn forget_fence_cursor(&self) -> ForgetFenceCursor { self.forget_fence_cursor }
    pub const fn commit_cursor(&self) -> CanonicalCommitCursor { self.commit_cursor }
}

/// Sealed batch of candidates that passed single-pass admission under a
/// [`BatchVerificationStamp`].
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct VerifiedCandidateBatch<T> {
    stamp: BatchVerificationStamp,
    items: Vec<T>,
}

impl<T> VerifiedCandidateBatch<T> {
    #[cfg(any(test, feature = "verified-batch-mint"))]
    pub fn seal(stamp: BatchVerificationStamp, items: Vec<T>) -> Self {
        Self { stamp, items }
    }

    pub fn stamp(&self) -> &BatchVerificationStamp { &self.stamp }
    pub fn items(&self) -> &[T] { &self.items }
    pub fn len(&self) -> usize { self.items.len() }
    pub fn is_empty(&self) -> bool { self.items.is_empty() }
    pub fn into_items(self) -> Vec<T> { self.items }

    /// O(1) revocation and forget-fence freshness gate.
    pub fn revalidate_freshness(
        &self,
        current_epoch: PermissionEpoch,
        current_fence: ForgetFenceCursor,
    ) -> Result<(), BatchFreshnessError> {
        if current_epoch != self.stamp.permission_epoch {
            return Err(BatchFreshnessError::PermissionEpochStale {
                verified: self.stamp.permission_epoch,
                current: current_epoch,
            });
        }
        if current_fence != self.stamp.forget_fence_cursor {
            return Err(BatchFreshnessError::ForgetFenceStale {
                verified: self.stamp.forget_fence_cursor,
                current: current_fence,
            });
        }
        Ok(())
    }

    /// Pure projection over verified items that preserves the verification stamp.
    pub fn map_items<U, F>(self, f: F) -> VerifiedCandidateBatch<U>
    where
        F: FnMut(T) -> U,
    {
        VerifiedCandidateBatch {
            stamp: self.stamp,
            items: self.items.into_iter().map(f).collect(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn stamp() -> BatchVerificationStamp {
        BatchVerificationStamp::new(
            "tenant-a",
            PermissionEpoch::new(3),
            ForgetFenceCursor::new(10),
            CanonicalCommitCursor::new(25),
        )
        .unwrap()
    }

    #[test]
    fn stamp_rejects_blank_tenant() {
        assert_eq!(
            BatchVerificationStamp::new(
                "   ",
                PermissionEpoch::new(1),
                ForgetFenceCursor::new(1),
                CanonicalCommitCursor::new(1),
            ),
            Err(DomainError::EmptyRequiredField("tenant_id"))
        );
    }

    #[test]
    fn revalidate_freshness_rejects_epoch_or_fence_drift() {
        let batch = VerifiedCandidateBatch::seal(stamp(), vec!["m1", "m2"]);
        assert_eq!(batch.revalidate_freshness(PermissionEpoch::new(3), ForgetFenceCursor::new(10)), Ok(()));
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(4), ForgetFenceCursor::new(10)),
            Err(BatchFreshnessError::PermissionEpochStale {
                verified: PermissionEpoch::new(3),
                current: PermissionEpoch::new(4),
            })
        );
        assert_eq!(
            batch.revalidate_freshness(PermissionEpoch::new(3), ForgetFenceCursor::new(11)),
            Err(BatchFreshnessError::ForgetFenceStale {
                verified: ForgetFenceCursor::new(10),
                current: ForgetFenceCursor::new(11),
            })
        );
    }

    #[test]
    fn map_items_preserves_verification_stamp() {
        let batch = VerifiedCandidateBatch::seal(stamp(), vec![1_u32, 2_u32]);
        let mapped = batch.map_items(|value| value * 10);
        assert_eq!(mapped.stamp(), &stamp());
        assert_eq!(mapped.items(), &[10, 20]);
        assert_eq!(mapped.len(), 2);
        assert!(!mapped.is_empty());
    }
}
