//! Authoritative D/I fence adapter for compiler publication.

use crate::{CompilerError, PublicationAuthority, PublicationProof, StagedDerivative, WorkerLease};
use memory_domain::ScopeRef;
use memory_event_store::ports::{FenceProjection, FenceProjectionSource};
use std::error::Error;
use std::fmt;
use std::sync::Arc;

#[derive(Debug)]
pub enum AuthoritativeCompilerFenceError {
    /// The injected projection source could not answer.
    FenceStore(String),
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
            Self::FenceStore(_) => None,
            Self::EmptyScopeList | Self::StaleObservedWatermark { .. } => None,
        }
    }
}

impl From<String> for AuthoritativeCompilerFenceError {
    fn from(error: String) -> Self {
        Self::FenceStore(error)
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AuthoritativeCompilerFenceDecision {
    Allowed,
    Suppressed {
        fenced_namespace_key: String,
        authoritative_projection: FenceProjection,
    },
}

/// Publication gate over the authoritative D/I Forget Fence watermarks.
///
/// The projection source is injected; this type owns no connection and names no
/// driver, so the compiler depends only on the `FenceProjectionSource` port.
#[derive(Clone)]
pub struct AuthoritativeCompilerFenceGate {
    source: Arc<dyn FenceProjectionSource>,
}

impl AuthoritativeCompilerFenceGate {
    pub fn new(source: Arc<dyn FenceProjectionSource>) -> Self {
        Self { source }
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
    ) -> Result<Option<FenceProjection>, AuthoritativeCompilerFenceError> {
        for scope in scope_refs {
            let Some(projection) = self.source.projection_for(&scope.namespace_key)? else {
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
}
