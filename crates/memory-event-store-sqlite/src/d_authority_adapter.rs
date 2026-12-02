use std::num::NonZeroU64;
use std::path::Path;

use memory_domain::{
    CanonicalCommitCursor, CanonicalFenceTargetKind, ForgetFenceCursor, PermissionEpoch,
};

use memory_event_store::{
    DAuthorityError, DAuthorityPort, DAuthorityProjection, DAuthorityState,
    DAuthorityTargetProjection,
};

use crate::authoritative_fence::{
    AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
    D_AUTHORITY_ISSUER,
};

/// Read-only adapter for D authority projections stored in SQLite.
pub struct SqliteDAuthorityAdapter {
    fence: AuthoritativeForgetFence,
}

impl SqliteDAuthorityAdapter {
    /// Opens an existing D authority database without modifying its schema.
    ///
    /// This constructor never creates the database, tables, indexes, or
    /// migrations. The required authority tables must already exist.
    pub fn open(path: impl AsRef<Path>) -> Result<Self, DAuthorityError> {
        let fence = AuthoritativeForgetFence::open_read_only(path).map_err(map_authority_error)?;

        Ok(Self { fence })
    }
}

/// Maps the existing SQLite authority error type into the backend-neutral
/// D authority error type.
///
/// No new AuthoritativeFenceError variants are required.
fn map_authority_error(error: AuthoritativeFenceError) -> DAuthorityError {
    match error {
        AuthoritativeFenceError::Sqlite(error) => DAuthorityError::StorageUnavailable {
            reason: error.to_string(),
        },
        AuthoritativeFenceError::Io(error) => DAuthorityError::StorageUnavailable {
            reason: error.to_string(),
        },
        AuthoritativeFenceError::InvalidProjection(reason) => {
            DAuthorityError::InvalidProjection { reason }
        }
        AuthoritativeFenceError::AuthorityConflict(field) => {
            DAuthorityError::AuthorityConflict { field }
        }
        AuthoritativeFenceError::AuthorityRegression(field) => {
            DAuthorityError::AuthorityRegression { field }
        }
        AuthoritativeFenceError::NonAuthoritativeIssuer(actual) => {
            DAuthorityError::NonAuthoritativeIssuer {
                actual: actual.to_owned(),
            }
        }
        AuthoritativeFenceError::StaleProjection(reason) => {
            DAuthorityError::AuthorityRegression { field: reason }
        }
        AuthoritativeFenceError::InvalidScope(scope_id) => DAuthorityError::IntegrityFailure {
            reason: format!("invalid stored scope id: {scope_id}"),
        },
        AuthoritativeFenceError::MissingSchema(schema) => DAuthorityError::StorageUnavailable {
            reason: format!("missing authority schema: {schema}"),
        },
        AuthoritativeFenceError::Integrity(reason) => DAuthorityError::IntegrityFailure { reason },
    }
}

/// Converts a stored projection into strongly typed authority values.
///
/// This function independently verifies the issuer. It does not rely on
/// the caller having checked the issuer beforehand.
fn convert_state(
    projection: &AuthoritativeFenceProjection,
) -> Result<DAuthorityState, DAuthorityError> {
    if projection.issuer != D_AUTHORITY_ISSUER {
        return Err(DAuthorityError::NonAuthoritativeIssuer {
            actual: projection.issuer.clone(),
        });
    }

    let generation = projection.d_fence_generation;
    let cursor = projection.d_commit_cursor;
    let epoch = projection.i_permission_epoch;

    for (field, value) in [
        ("d_fence_generation", generation),
        ("d_commit_cursor", cursor),
        ("i_permission_epoch", epoch),
    ] {
        if value == 0 || value > i64::MAX as u64 {
            return Err(DAuthorityError::InvalidAuthorityValue { field });
        }
    }

    let generation = NonZeroU64::new(generation).ok_or(DAuthorityError::InvalidAuthorityValue {
        field: "d_fence_generation",
    })?;

    let cursor = NonZeroU64::new(cursor).ok_or(DAuthorityError::InvalidAuthorityValue {
        field: "d_commit_cursor",
    })?;

    let epoch = NonZeroU64::new(epoch).ok_or(DAuthorityError::InvalidAuthorityValue {
        field: "i_permission_epoch",
    })?;

    // SAFETY: the projection was read from the existing SQLite authority
    // tables, and its issuer and numeric constraints were independently
    // validated immediately above.
    let fence_generation = unsafe { ForgetFenceCursor::from_authority(generation) };

    // SAFETY: the commit cursor was read from the same verified D-issued
    // authoritative projection.
    let commit_cursor = unsafe { CanonicalCommitCursor::from_authority(cursor) };

    // SAFETY: the permission epoch was read from the same verified
    // authoritative projection.
    let permission_epoch = unsafe { PermissionEpoch::from_authority(epoch) };

    Ok(DAuthorityState {
        fence_generation,
        commit_cursor,
        permission_epoch,
    })
}

impl DAuthorityPort for SqliteDAuthorityAdapter {
    fn namespace_projection(
        &self,
        namespace_key: &str,
    ) -> Result<DAuthorityProjection, DAuthorityError> {
        let projection = self
            .fence
            .projection_for(namespace_key)
            .map_err(map_authority_error)?
            .ok_or_else(|| DAuthorityError::NotFound {
                scope: namespace_key.to_owned(),
            })?;

        let state = convert_state(&projection)?;

        Ok(DAuthorityProjection {
            namespace_key: projection.namespace_key,
            state,
            reason_digest: projection.reason_digest,
        })
    }

    fn target_projection(
        &self,
        target_kind: CanonicalFenceTargetKind,
        target_id: &str,
    ) -> Result<DAuthorityTargetProjection, DAuthorityError> {
        let projection = self
            .fence
            .target_projection_for(target_kind, target_id)
            .map_err(map_authority_error)?
            .ok_or_else(|| DAuthorityError::NotFound {
                scope: format!("{target_kind:?}:{target_id}"),
            })?;

        let namespace_projection = AuthoritativeFenceProjection {
            namespace_key: projection.namespace_key.clone(),
            issuer: projection.issuer.clone(),
            d_fence_generation: projection.d_fence_generation,
            d_commit_cursor: projection.d_commit_cursor,
            i_permission_epoch: projection.i_permission_epoch,
            reason_digest: projection.reason_digest.clone(),
        };

        let state = convert_state(&namespace_projection)?;

        Ok(DAuthorityTargetProjection {
            target_kind: projection.target_kind,
            target_id: projection.target_id,
            namespace_key: projection.namespace_key,
            state,
            reason_digest: projection.reason_digest,
        })
    }
}
