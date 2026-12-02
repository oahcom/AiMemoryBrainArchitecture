//! Authoritative D/I fence adapter for compiler publication.

use crate::{CompilerError, PublicationAuthority, PublicationProof, StagedDerivative, WorkerLease};
use memory_domain::ScopeRef;
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceError, AuthoritativeFenceProjection, AuthoritativeForgetFence,
};
use std::error::Error;
use std::fmt;
use std::path::Path;

#[derive(Debug)]
pub enum AuthoritativeCompilerFenceError {
    FenceStore(AuthoritativeFenceError),
    EmptyScopeList,
    StaleObservedWatermark {
        observed_d_fence_generation: u64,
        authoritative_d_fence_generation: u64,
        observed_i_permission_epoch: u64,
        authoritative_i_permission_epoch: u64,
    },
}

impl fmt::Display for AuthoritativeCompilerFenceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::FenceStore(error) => write!(f, "authoritative fence store: {error}"),
            Self::EmptyScopeList => write!(f, "publication scope list is empty"),
            Self::StaleObservedWatermark {
                observed_d_fence_generation,
                authoritative_d_fence_generation,
                observed_i_permission_epoch,
                authoritative_i_permission_epoch,
            } => write!(
                f,
                "stale observed authority watermark: D observed={observed_d_fence_generation}, authoritative={authoritative_d_fence_generation}; I observed={observed_i_permission_epoch}, authoritative={authoritative_i_permission_epoch}"
            ),
        }
    }
}

impl Error for AuthoritativeCompilerFenceError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::FenceStore(error) => Some(error),
            Self::EmptyScopeList | Self::StaleObservedWatermark { .. } => None,
        }
    }
}

impl From<AuthoritativeFenceError> for AuthoritativeCompilerFenceError {
    fn from(error: AuthoritativeFenceError) -> Self {
        Self::FenceStore(error)
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AuthoritativeCompilerFenceDecision {
    Allowed,
    Suppressed {
        fenced_namespace_key: String,
        authoritative_projection: AuthoritativeFenceProjection,
    },
}

#[derive(Clone, Debug)]
pub struct AuthoritativeCompilerFenceGate {
    fence: AuthoritativeForgetFence,
}

impl AuthoritativeCompilerFenceGate {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, AuthoritativeCompilerFenceError> {
        Ok(Self::from_fence(AuthoritativeForgetFence::open(path)?))
    }

    pub fn from_fence(fence: AuthoritativeForgetFence) -> Self {
        Self { fence }
    }

    pub fn evaluate_scopes(
        &self,
        scope_refs: &[ScopeRef],
        observed_d_fence_generation: u64,
        observed_i_permission_epoch: u64,
    ) -> Result<AuthoritativeCompilerFenceDecision, AuthoritativeCompilerFenceError> {
        if scope_refs.is_empty() {
            return Err(AuthoritativeCompilerFenceError::EmptyScopeList);
        }

        let Some(fenced) = self.find_stale_or_fenced(
            scope_refs,
            observed_d_fence_generation,
            observed_i_permission_epoch,
        )?
        else {
            return Ok(AuthoritativeCompilerFenceDecision::Allowed);
        };

        Ok(AuthoritativeCompilerFenceDecision::Suppressed {
            fenced_namespace_key: fenced.namespace_key.clone(),
            authoritative_projection: fenced,
        })
    }

    /// Namespace-local stance: a projection only speaks for its own namespace.
    ///
    /// There is no cross-namespace maximum, so a scope whose namespace carries
    /// no D projection is unaffected by projections recorded elsewhere.
    fn find_stale_or_fenced(
        &self,
        scope_refs: &[ScopeRef],
        observed_d_fence_generation: u64,
        observed_i_permission_epoch: u64,
    ) -> Result<Option<AuthoritativeFenceProjection>, AuthoritativeCompilerFenceError> {
        for scope in scope_refs {
            let Some(projection) = self.fence.projection_for(&scope.namespace_key)? else {
                continue;
            };

            if observed_d_fence_generation < projection.d_fence_generation
                || observed_i_permission_epoch < projection.i_permission_epoch
            {
                return Err(AuthoritativeCompilerFenceError::StaleObservedWatermark {
                    observed_d_fence_generation,
                    authoritative_d_fence_generation: projection.d_fence_generation,
                    observed_i_permission_epoch,
                    authoritative_i_permission_epoch: projection.i_permission_epoch,
                });
            }

            return Ok(Some(projection));
        }

        Ok(None)
    }
}

pub struct AuthoritativeFencePublicationAuthority<A: PublicationAuthority> {
    inner: A,
    gate: AuthoritativeCompilerFenceGate,
    scope_refs: Vec<ScopeRef>,
    observed_d_fence_generation: u64,
    observed_i_permission_epoch: u64,
}

impl<A: PublicationAuthority> AuthoritativeFencePublicationAuthority<A> {
    pub fn new(
        inner: A,
        gate: AuthoritativeCompilerFenceGate,
        scope_refs: Vec<ScopeRef>,
        observed_d_fence_generation: u64,
        observed_i_permission_epoch: u64,
    ) -> Self {
        Self {
            inner,
            gate,
            scope_refs,
            observed_d_fence_generation,
            observed_i_permission_epoch,
        }
    }
}

impl<A: PublicationAuthority> PublicationAuthority for AuthoritativeFencePublicationAuthority<A> {
    fn obtain_proof(
        &mut self,
        staged: &StagedDerivative,
        lease: &WorkerLease,
    ) -> Result<PublicationProof, CompilerError> {
        match self.gate.evaluate_scopes(
            &self.scope_refs,
            self.observed_d_fence_generation,
            self.observed_i_permission_epoch,
        ) {
            Ok(AuthoritativeCompilerFenceDecision::Allowed) => {
                self.inner.obtain_proof(staged, lease)
            }
            Ok(AuthoritativeCompilerFenceDecision::Suppressed { .. }) => {
                Err(CompilerError::PublicationSuppressed)
            }
            Err(_) => Err(CompilerError::AdmissionStoreFailure),
        }
    }

    /// Monotonic recheck against the *current* D-issued projections.
    ///
    /// The observed watermark in this authority was captured when the caller
    /// opened it, so it describes the fence as of staging. `evaluate_scopes`
    /// re-reads the projection rows, which is what makes this a commit-point
    /// check rather than a replay of the staging answer:
    ///
    /// * `Allowed` — no projection covers these scopes, or the staged watermark
    ///   already covers it. Nothing advanced; the commit may proceed.
    /// * `Suppressed` — a projection now covers a staged scope.
    /// * `StaleObservedWatermark` — the projection generation moved past the
    ///   staged one. This is the "staged before fence, committing after fence"
    ///   race, and it is a fence refusal, not a store fault, so it must not be
    ///   folded into `AdmissionStoreFailure`.
    ///
    /// Boundary: the projections live in the fence database file, so this read
    /// cannot join the admission ledger's receipt transaction. The window it
    /// leaves is one receipt write wide rather than the whole gate body; a fence
    /// committed inside that window is refused on the next attempt, once the
    /// projection is durable.
    fn revalidate_commit(&mut self, _staged: &StagedDerivative) -> Result<(), CompilerError> {
        match self.gate.evaluate_scopes(
            &self.scope_refs,
            self.observed_d_fence_generation,
            self.observed_i_permission_epoch,
        ) {
            Ok(AuthoritativeCompilerFenceDecision::Allowed) => Ok(()),
            Ok(AuthoritativeCompilerFenceDecision::Suppressed { .. }) => {
                Err(CompilerError::PublicationSuppressed)
            }
            Err(AuthoritativeCompilerFenceError::StaleObservedWatermark { .. }) => {
                Err(CompilerError::PublicationSuppressed)
            }
            Err(_) => Err(CompilerError::AdmissionStoreFailure),
        }
    }
}
