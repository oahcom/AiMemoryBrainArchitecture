use std::error::Error;
use std::fmt;

use memory_domain::{
    CanonicalCommitCursor, CanonicalFenceTargetKind, ForgetFenceCursor, PermissionEpoch,
};

/// Errors returned by the D authority read boundary.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum DAuthorityError {
    /// No authoritative projection exists for the requested scope.
    NotFound { scope: String },

    /// The stored projection was not issued by D.
    NonAuthoritativeIssuer { actual: String },

    /// A stored authority value is invalid.
    InvalidAuthorityValue { field: &'static str },

    /// A stored authority value regresses relative to a required value.
    AuthorityRegression { field: &'static str },

    /// The stored projection conflicts with an existing authority value.
    AuthorityConflict { field: &'static str },

    /// The stored projection violates its structural contract.
    InvalidProjection { reason: &'static str },

    /// The authority storage cannot be accessed.
    StorageUnavailable { reason: String },

    /// The stored data failed integrity validation.
    IntegrityFailure { reason: String },
}

impl fmt::Display for DAuthorityError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotFound { scope } => {
                write!(formatter, "D authority projection not found: {scope}")
            }
            Self::NonAuthoritativeIssuer { actual } => {
                write!(formatter, "non-authoritative issuer: {actual}")
            }
            Self::InvalidAuthorityValue { field } => {
                write!(formatter, "invalid authority value: {field}")
            }
            Self::AuthorityRegression { field } => {
                write!(formatter, "authority regression: {field}")
            }
            Self::AuthorityConflict { field } => {
                write!(formatter, "authority conflict: {field}")
            }
            Self::InvalidProjection { reason } => {
                write!(formatter, "invalid authority projection: {reason}")
            }
            Self::StorageUnavailable { reason } => {
                write!(formatter, "D authority storage unavailable: {reason}")
            }
            Self::IntegrityFailure { reason } => {
                write!(formatter, "D authority integrity failure: {reason}")
            }
        }
    }
}

impl Error for DAuthorityError {}

/// A namespace-scoped D authority state.
///
/// All scalar fields are strongly typed. No field accepts a bare integer.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DAuthorityState {
    pub fence_generation: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor,
    pub permission_epoch: PermissionEpoch,
}

/// A namespace-level D authority projection.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DAuthorityProjection {
    pub namespace_key: String,
    pub state: DAuthorityState,
    pub reason_digest: String,
}

/// A target-level D authority projection.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DAuthorityTargetProjection {
    pub target_kind: CanonicalFenceTargetKind,
    pub target_id: String,
    pub namespace_key: String,
    pub state: DAuthorityState,
    pub reason_digest: String,
}

/// Backend-neutral, read-only access to D authority projections.
///
/// Implementations must fail closed when a projection is missing or
/// its issuer is not D.
pub trait DAuthorityPort: Send + Sync {
    /// Reads an existing namespace-level authority projection.
    fn namespace_projection(
        &self,
        namespace_key: &str,
    ) -> Result<DAuthorityProjection, DAuthorityError>;

    /// Reads an existing target-level authority projection.
    fn target_projection(
        &self,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<DAuthorityTargetProjection, DAuthorityError>;
}
