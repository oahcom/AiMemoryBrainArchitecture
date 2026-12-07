//! Orthogonal context objects.
//!
//! Memory projection, thinking history, forget and authorization currentness,
//! and cache policy are four independent objects. They are not merged into
//! ContextTier and do not change existing context budget or selection semantics.
//!
//! `cache_policy` and `thinking_view` are deferred behind the
//! `orthogonal-experimental` feature flag and excluded from default builds.

#[cfg(feature = "orthogonal-experimental")]
pub mod cache_policy;
pub mod forget_currentness;
pub mod memory_projection;
#[cfg(feature = "orthogonal-experimental")]
pub mod thinking_view;
