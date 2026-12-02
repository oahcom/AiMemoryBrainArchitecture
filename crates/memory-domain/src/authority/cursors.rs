use std::num::NonZeroU64;

/// A D-issued forget-fence generation cursor.
///
/// This value can only be constructed through the explicitly unsafe
/// authority constructor.
///
/// The compile-fail examples below prove that ordinary safe Rust cannot
/// construct this type through integer conversion or its private tuple field.
///
/// They do not prove that every possible construction path is impossible:
/// explicitly calling the public unsafe constructor remains possible.
/// Its safety contract is the trust boundary for infrastructure adapters.
///
/// ```compile_fail
/// use memory_domain::ForgetFenceCursor;
///
/// let _cursor = ForgetFenceCursor::from(7u64);
/// ```
///
/// ```compile_fail
/// use memory_domain::PermissionEpoch;
///
/// let _epoch = PermissionEpoch(7);
/// ```
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub struct ForgetFenceCursor(NonZeroU64);

impl ForgetFenceCursor {
    /// Returns the numeric representation of this authority value.
    pub const fn get(self) -> u64 {
        self.0.get()
    }

    /// Constructs a cursor obtained from an authoritative source.
    ///
    /// # Safety
    ///
    /// The caller must establish that the supplied value was read from,
    /// or issued by, the designated D authority source. The value must
    /// belong to the expected authority scope and must not have been
    /// synthesized locally.
    #[doc(hidden)]
    pub unsafe fn from_authority(value: NonZeroU64) -> Self {
        Self(value)
    }
}

/// A D-issued canonical commit cursor.
///
/// ```compile_fail
/// use memory_domain::CanonicalCommitCursor;
///
/// let _cursor = CanonicalCommitCursor::from(7u64);
/// ```
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub struct CanonicalCommitCursor(NonZeroU64);

impl CanonicalCommitCursor {
    /// Returns the numeric representation of this authority value.
    pub const fn get(self) -> u64 {
        self.0.get()
    }

    /// Constructs a cursor obtained from an authoritative source.
    ///
    /// # Safety
    ///
    /// The caller must establish that the supplied value was read from,
    /// or issued by, the designated D authority source. The value must
    /// belong to the expected authority scope and must not have been
    /// synthesized locally.
    #[doc(hidden)]
    pub unsafe fn from_authority(value: NonZeroU64) -> Self {
        Self(value)
    }
}

/// An I-issued permission epoch recorded in a D authority projection.
///
/// ```compile_fail
/// use memory_domain::PermissionEpoch;
///
/// let _epoch = PermissionEpoch::from(7u64);
/// ```
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub struct PermissionEpoch(NonZeroU64);

impl PermissionEpoch {
    /// Returns the numeric representation of this authority value.
    pub const fn get(self) -> u64 {
        self.0.get()
    }

    /// Constructs an epoch obtained from an authoritative source.
    ///
    /// # Safety
    ///
    /// The caller must establish that the supplied value was read from,
    /// or issued by, the designated authority source for permission epochs.
    /// The value must belong to the expected authority scope and must not
    /// have been synthesized locally.
    #[doc(hidden)]
    pub unsafe fn from_authority(value: NonZeroU64) -> Self {
        Self(value)
    }
}

/// A D-issued lifecycle event cursor.
///
/// ```compile_fail
/// use memory_domain::LifecycleEventCursor;
///
/// let _cursor = LifecycleEventCursor::from(7u64);
/// ```
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub struct LifecycleEventCursor(NonZeroU64);

impl LifecycleEventCursor {
    /// Returns the numeric representation of this authority value.
    pub const fn get(self) -> u64 {
        self.0.get()
    }

    /// Constructs a cursor obtained from an authoritative source.
    ///
    /// # Safety
    ///
    /// The caller must establish that the supplied value was read from,
    /// or issued by, the designated authority source for lifecycle events.
    /// The value must belong to the expected authority scope and must not
    /// have been synthesized locally.
    #[doc(hidden)]
    pub unsafe fn from_authority(value: NonZeroU64) -> Self {
        Self(value)
    }
}
