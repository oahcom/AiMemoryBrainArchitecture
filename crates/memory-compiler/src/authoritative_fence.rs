//! Authoritative D/I fence adapter for compiler publication.

use crate::{CompilerError, PublicationAuthority, PublicationProof, StagedDerivative, WorkerLease};
use memory_domain::ScopeRef;
use memory_event_store_sqlite::authoritative_fence::{
    AuthoritativeFenceError, AuthoritativeForgetFence, AuthorityWatermarks,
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
    Allowed {
        authoritative_watermarks: AuthorityWatermarks,
    },
    Suppressed {
        fenced_namespace_key: String,
        authoritative_watermarks: AuthorityWatermarks,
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

        let authoritative_watermarks = self.fence.authority_watermarks()?;

        for scope in scope_refs {
            if self.fence.is_namespace_fenced(&scope.namespace_key)? {
                return Ok(AuthoritativeCompilerFenceDecision::Suppressed {
                    fenced_namespace_key: scope.namespace_key.clone(),
                    authoritative_watermarks,
                });
            }
        }

        if observed_d_fence_generation < authoritative_watermarks.max_d_fence_generation
            || observed_i_permission_epoch < authoritative_watermarks.max_i_permission_epoch
        {
            return Err(AuthoritativeCompilerFenceError::StaleObservedWatermark {
                observed_d_fence_generation,
                authoritative_d_fence_generation: authoritative_watermarks.max_d_fence_generation,
                observed_i_permission_epoch,
                authoritative_i_permission_epoch: authoritative_watermarks.max_i_permission_epoch,
            });
        }

        Ok(AuthoritativeCompilerFenceDecision::Allowed {
            authoritative_watermarks,
        })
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
            Ok(AuthoritativeCompilerFenceDecision::Allowed { .. }) => {
                self.inner.obtain_proof(staged, lease)
            }
            Ok(AuthoritativeCompilerFenceDecision::Suppressed { .. }) => {
                Err(CompilerError::PublicationSuppressed)
            }
            Err(_) => Err(CompilerError::AdmissionStoreFailure),
        }
    }
}
