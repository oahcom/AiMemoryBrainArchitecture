//! Forget fence and retention enforcement at the authorization boundary.
//!
//! Implements `principal-actor-and-authorization-contract.md` 4.1 step 7
//! (lifecycle, retention, legal hold, Forget fence), 6 (retry/replay revalidates
//! the fence) and 7 (`FORGET_FENCE_ACTIVE`, `RETENTION_BLOCKED`). State is
//! injected via [`ForgetFenceSource`]; any error, `Unknown` or missing bound denies.

use crate::{AuthorizationResourceRef, Timestamp};

pub type ForgetFenceResult<T> = Result<T, ForgetFenceError>;
pub type ForgetFenceSnapshot = (ForgetFenceState, ForgetFenceRef);

#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum ForgetFenceState {
    Inactive,
    Active,
    Completed,
    Unknown,
}

impl ForgetFenceState {
    /// Fail-closed: only `Inactive` allows access, so `Unknown` acts as `Active`.
    pub fn blocks_access(self) -> bool {
        !matches!(self, Self::Inactive)
    }

    /// A missing or unreadable window bound is `Unknown`, which blocks.
    pub fn from_window(
        start: Option<&Timestamp>,
        end: Option<&Timestamp>,
        at: Option<&Timestamp>,
    ) -> Self {
        match (start, end, at) {
            (Some(start), Some(_), Some(at)) if at < start => Self::Inactive,
            (Some(_), Some(end), Some(at)) if at < end => Self::Active,
            (Some(_), Some(_), Some(_)) => Self::Completed,
            _ => Self::Unknown,
        }
    }
}

#[derive(Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ForgetFenceRef(String);

impl ForgetFenceRef {
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum ResourceLifecycle {
    Live,
    Suppressed,
    Erased,
    /// Cannot be established: deny.
    Unknown,
}

#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum ProtectedAccess {
    Read,
    Write,
    Export,
    Delivery,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ForgetFenceError {
    FenceActive(ForgetFenceState),
    /// Admission passed, then the fence became blocking before commit.
    FenceActivatedMidFlight {
        admission: ForgetFenceState,
        commit: ForgetFenceState,
    },
    RetentionBlocked(String),
    Indeterminate,
    SourceUnavailable,
}

impl ForgetFenceError {
    /// Logical error code from contract section 7.
    pub fn code(&self) -> &'static str {
        match self {
            Self::FenceActive(_) | Self::FenceActivatedMidFlight { .. } => "FORGET_FENCE_ACTIVE",
            Self::RetentionBlocked(_) => "RETENTION_BLOCKED",
            Self::Indeterminate | Self::SourceUnavailable => "AUTHORIZATION_INDETERMINATE",
        }
    }
}

pub trait ForgetFenceSource {
    fn snapshot(
        &self,
        resource: &AuthorizationResourceRef,
    ) -> ForgetFenceResult<ForgetFenceSnapshot>;

    /// `None` means no legal hold is registered for the resource.
    fn hold(&self, r: &AuthorizationResourceRef) -> ForgetFenceResult<Option<String>>;
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetFenceAdmission {
    resource: AuthorizationResourceRef,
    state: ForgetFenceState,
    availability_exempt: bool,
}

pub struct ForgetFenceGuard<'a, S: ForgetFenceSource> {
    source: &'a S,
}

impl<'a, S: ForgetFenceSource> ForgetFenceGuard<'a, S> {
    pub fn new(source: &'a S) -> Self {
        Self { source }
    }

    /// Admission check for protected read/write/export/delivery. A blocking
    /// fence denies unless management metadata declares an availability policy
    /// permitting the class; protected resources pass `None` and never widen.
    pub fn check_admission(
        &self,
        resource: &AuthorizationResourceRef,
        access: ProtectedAccess,
        metadata_availability: Option<&[ProtectedAccess]>,
    ) -> ForgetFenceResult<ForgetFenceAdmission> {
        let (state, _) = self.source.snapshot(resource)?;
        let exempt = metadata_availability.is_some_and(|allowed| allowed.contains(&access));

        if state.blocks_access() && !exempt {
            return Err(ForgetFenceError::FenceActive(state));
        }

        Ok(ForgetFenceAdmission {
            resource: resource.clone(),
            state,
            availability_exempt: exempt,
        })
    }

    /// Commit/disclosure recheck: the fence may be armed while in flight.
    pub fn check_commit(&self, admission: &ForgetFenceAdmission) -> ForgetFenceResult<()> {
        let (state, _) = self.source.snapshot(&admission.resource)?;

        if admission.availability_exempt {
            return Ok(());
        }

        if state.blocks_access() {
            return Err(ForgetFenceError::FenceActivatedMidFlight {
                admission: admission.state,
                commit: state,
            });
        }

        Ok(())
    }

    /// Deletion: fence, then legal hold, then lifecycle. Holds never block reads.
    pub fn check_deletion(
        &self,
        resource: &AuthorizationResourceRef,
        lifecycle: ResourceLifecycle,
    ) -> ForgetFenceResult<()> {
        let (state, _) = self.source.snapshot(resource)?;

        if state.blocks_access() {
            return Err(ForgetFenceError::FenceActive(state));
        }

        if let Some(hold) = self.source.hold(resource)? {
            return Err(ForgetFenceError::RetentionBlocked(hold));
        }

        if lifecycle == ResourceLifecycle::Unknown {
            return Err(ForgetFenceError::Indeterminate);
        }

        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    use ForgetFenceError::{FenceActivatedMidFlight, FenceActive, RetentionBlocked};
    use ForgetFenceState::{Active, Completed, Inactive, Unknown};
    use ProtectedAccess::{Delivery, Export, Read, Write};
    use ResourceLifecycle::{Live, Suppressed, Unknown as LifecycleUnknown};

    use std::cell::RefCell;
    use std::collections::BTreeMap;

    #[derive(Default)]
    struct MapSource {
        states: RefCell<BTreeMap<String, ForgetFenceState>>,
        holds: RefCell<BTreeMap<String, String>>,
        fail: RefCell<bool>,
    }

    impl MapSource {
        fn set(&self, id: &str, state: ForgetFenceState) {
            self.states.borrow_mut().insert(id.into(), state);
        }
    }

    type Guard<'a> = ForgetFenceGuard<'a, MapSource>;

    impl ForgetFenceSource for MapSource {
        fn snapshot(&self, r: &AuthorizationResourceRef) -> ForgetFenceResult<ForgetFenceSnapshot> {
            if *self.fail.borrow() {
                return Err(ForgetFenceError::SourceUnavailable);
            }

            let states = self.states.borrow();
            let state = states.get(r.as_str()).copied().unwrap_or(Inactive);
            Ok((state, ForgetFenceRef::new(format!("fence:{}", r.as_str()))))
        }

        fn hold(&self, r: &AuthorizationResourceRef) -> ForgetFenceResult<Option<String>> {
            if *self.fail.borrow() {
                return Err(ForgetFenceError::SourceUnavailable);
            }

            Ok(self.holds.borrow().get(r.as_str()).cloned())
        }
    }

    fn res(id: &str) -> AuthorizationResourceRef {
        AuthorizationResourceRef::new(id).expect("resource")
    }

    fn admit(
        g: &Guard<'_>,
        id: &str,
        a: ProtectedAccess,
    ) -> ForgetFenceResult<ForgetFenceAdmission> {
        g.check_admission(&res(id), a, None)
    }

    fn code(g: &Guard<'_>, id: &str, a: ProtectedAccess) -> &'static str {
        admit(g, id, a).map_or_else(|e| e.code(), |_| "allowed")
    }

    #[test]
    fn forget_fence_unknown_state_blocks_like_active() {
        assert!(!Inactive.blocks_access());
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        for state in [Active, Unknown, Completed] {
            assert!(state.blocks_access(), "{state:?} must block");
            source.set("mem:a", state);
            assert_eq!(admit(&guard, "mem:a", Read), Err(FenceActive(state)));
        }
    }

    #[test]
    fn forget_fence_admission_denies_every_protected_access() {
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        source.set("mem:b", Active);
        let declared = [Read, Delivery];
        let cases = [
            (Read, None, "FORGET_FENCE_ACTIVE"),
            (Write, None, "FORGET_FENCE_ACTIVE"),
            (Export, None, "FORGET_FENCE_ACTIVE"),
            (Delivery, None, "FORGET_FENCE_ACTIVE"),
            // Only management metadata may use a declared availability policy.
            (Read, Some(declared.as_slice()), "allowed"),
            (Write, Some(declared.as_slice()), "FORGET_FENCE_ACTIVE"),
        ];
        for (access, availability, expected) in cases {
            let outcome = guard
                .check_admission(&res("mem:b"), access, availability)
                .map_or_else(|e| e.code(), |_| "allowed");
            assert_eq!(outcome, expected, "{access:?}");
        }
    }

    #[test]
    fn forget_fence_commit_recheck_catches_mid_flight_activation() {
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        source.set("mem:c", Inactive);
        let admission = admit(&guard, "mem:c", Write).expect("admitted while inactive");
        assert!(guard.check_commit(&admission).is_ok());
        source.set("mem:c", Active);
        let expected: ForgetFenceResult<()> = Err(FenceActivatedMidFlight {
            admission: Inactive,
            commit: Active,
        });
        assert_eq!(guard.check_commit(&admission), expected);
        // Admission-only validation is the vulnerability this test proves.
        assert_eq!(code(&guard, "mem:c", Read), "FORGET_FENCE_ACTIVE");
    }

    #[test]
    fn forget_fence_retention_hold_blocks_deletion_not_reads() {
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        source
            .holds
            .borrow_mut()
            .insert("mem:d".into(), "legal-hold:case-42".into());
        assert_eq!(
            guard.check_deletion(&res("mem:d"), Live),
            Err(RetentionBlocked("legal-hold:case-42".into()))
        );
        assert_eq!(code(&guard, "mem:d", Read), "allowed");

        // Without a hold deletion proceeds; an unknown lifecycle denies.
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        assert_eq!(guard.check_deletion(&res("mem:d"), Suppressed), Ok(()));
        assert_eq!(
            guard
                .check_deletion(&res("mem:d"), LifecycleUnknown)
                .unwrap_err()
                .code(),
            "AUTHORIZATION_INDETERMINATE"
        );
    }

    #[test]
    fn forget_fence_replay_revalidates_after_state_change() {
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        source.set("mem:e", Inactive);
        let first = admit(&guard, "mem:e", Delivery).expect("first attempt admitted");
        assert!(guard.check_commit(&first).is_ok());

        // Idempotent replay of the same operation after the fence armed.
        source.set("mem:e", Active);
        assert_eq!(code(&guard, "mem:e", Delivery), "FORGET_FENCE_ACTIVE");
        assert!(guard.check_commit(&first).is_err());
    }

    #[test]
    fn forget_fence_is_bound_to_resource_and_propagates_to_declared_children() {
        // mem:child is a declared child, so the source maps it onto the parent
        // fence; mem:other is unrelated.
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        source.set("mem:parent", Active);
        source.set("mem:child", Active);
        assert_eq!(code(&guard, "mem:parent", Read), "FORGET_FENCE_ACTIVE");
        assert_eq!(code(&guard, "mem:child", Read), "FORGET_FENCE_ACTIVE");
        assert_eq!(code(&guard, "mem:other", Read), "allowed");

        // One-way: fencing the child does not fence the parent.
        source.set("mem:parent", Inactive);
        assert_eq!(code(&guard, "mem:parent", Read), "allowed");
        assert_eq!(code(&guard, "mem:child", Read), "FORGET_FENCE_ACTIVE");
    }

    #[test]
    fn forget_fence_indeterminate_inputs_fail_closed() {
        let start = Timestamp::new("2026-12-01T10:00:00Z").expect("timestamp");
        let end = Timestamp::new("2026-12-01T12:00:00Z").expect("timestamp");
        let at = Timestamp::new("2026-12-01T11:00:00Z").expect("timestamp");
        let cases = [
            (Some(&start), Some(&end), Some(&at), Active),
            (Some(&end), Some(&end), Some(&at), Inactive),
            (None, Some(&end), Some(&at), Unknown),
            (Some(&start), None, Some(&at), Unknown),
            (Some(&start), Some(&end), None, Unknown),
        ];
        for (start, end, at, expected) in cases {
            let state = ForgetFenceState::from_window(start, end, at);
            assert_eq!(state, expected);
            assert_eq!(state.blocks_access(), expected != Inactive);
        }

        // A source error is a denial, never a cached ALLOW.
        let source = MapSource::default();
        let guard = ForgetFenceGuard::new(&source);
        *source.fail.borrow_mut() = true;
        assert_eq!(code(&guard, "mem:f", Read), "AUTHORIZATION_INDETERMINATE");
        assert_eq!(
            guard
                .check_deletion(&res("mem:f"), Live)
                .unwrap_err()
                .code(),
            "AUTHORIZATION_INDETERMINATE"
        );
    }
}
