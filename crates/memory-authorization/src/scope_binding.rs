//! Typed `ScopeBinding` contract: section 2 of
//! `09-security-governance/principal-actor-and-authorization-contract.md`. A
//! missing required dimension is a denial, never a wildcard.

use memory_domain::OpaqueId;

use std::collections::BTreeMap;
use std::fmt;

/// Longest accepted dimension value; a dimension is an identifier, not prose.
pub const MAX_SCOPE_DIMENSION_VALUE_LEN: usize = 256;

/// The eight dimensions of a resolved scope tuple, in fingerprint order.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
#[repr(u8)]
pub enum ScopeDimension {
    Tenant = 0,
    User = 1,
    Project = 2,
    Agent = 3,
    AgentInstance = 4,
    Task = 5,
    Session = 6,
    Environment = 7,
}

impl ScopeDimension {
    pub const ALL: [Self; 8] = [
        Self::Tenant,
        Self::User,
        Self::Project,
        Self::Agent,
        Self::AgentInstance,
        Self::Task,
        Self::Session,
        Self::Environment,
    ];

    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Tenant => "tenant",
            Self::User => "user",
            Self::Project => "project",
            Self::Agent => "agent",
            Self::AgentInstance => "agent_instance",
            Self::Task => "task",
            Self::Session => "session",
            Self::Environment => "environment",
        }
    }
}

impl fmt::Display for ScopeDimension {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(self.as_str())
    }
}

/// Bit set of the dimensions an action or resource class requires.
#[derive(Clone, Copy, Debug, Default, Eq, Hash, PartialEq)]
pub struct RequiredDimensions(u8);

impl RequiredDimensions {
    pub const NONE: Self = Self(0);

    pub const fn all() -> Self {
        Self(u8::MAX)
    }

    pub const fn with(self, dimension: ScopeDimension) -> Self {
        Self(self.0 | (1 << (dimension as u8)))
    }

    pub const fn requires(self, dimension: ScopeDimension) -> bool {
        self.0 & (1 << (dimension as u8)) != 0
    }
}

/// Dimensions an environment-dependent operation must bind; a free-text label
/// is not sufficient.
pub const ENVIRONMENT_DEPENDENT: RequiredDimensions = RequiredDimensions::NONE
    .with(ScopeDimension::Tenant)
    .with(ScopeDimension::Environment);

/// Fail-closed rejection of a binding, a declaration, or a check.
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum BindingError {
    /// The operation declared this dimension and the binding does not carry it.
    RequiredDimensionMissing(ScopeDimension),
    /// The value is a wildcard (`*` anywhere), which no dimension accepts.
    WildcardNotAllowed(ScopeDimension),
    /// Empty, blank, padded, over-long, or whitespace-bearing value.
    InvalidDimension(ScopeDimension),
    /// The same dimension was bound twice with different values.
    ConflictingDimension(ScopeDimension),
}

impl fmt::Display for BindingError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        let (reason, dimension) = match self {
            Self::RequiredDimensionMissing(dimension) => ("required dimension missing", dimension),
            Self::WildcardNotAllowed(dimension) => ("wildcard not allowed", dimension),
            Self::InvalidDimension(dimension) => ("invalid dimension value", dimension),
            Self::ConflictingDimension(dimension) => ("conflicting dimension", dimension),
        };
        write!(formatter, "{reason}: {dimension}")
    }
}

impl std::error::Error for BindingError {}

fn fnv1a64(bytes: &[u8]) -> u64 {
    let mut hash = 0xcbf2_9ce4_8422_2325u64;
    for byte in bytes {
        hash ^= u64::from(*byte);
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    hash
}

/// Stable 64-bit cache key: FNV-1a over a length-prefixed encoding sorted by
/// dimension ordinal. Not `DefaultHasher`; a cache key, never a security digest.
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ScopeBindingFingerprint(u64);

impl fmt::Display for ScopeBindingFingerprint {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{:016x}", self.0)
    }
}

fn check_dimension_value(dimension: ScopeDimension, value: &str) -> Result<(), BindingError> {
    if value.contains('*') {
        return Err(BindingError::WildcardNotAllowed(dimension));
    }
    // Padding hides a non-canonical value; embedded spaces make free text look
    // like a binding.
    if value.trim().is_empty() || value.chars().any(char::is_whitespace) {
        return Err(BindingError::InvalidDimension(dimension));
    }
    if value.len() > MAX_SCOPE_DIMENSION_VALUE_LEN {
        return Err(BindingError::InvalidDimension(dimension));
    }
    Ok(())
}

/// Collects typed bindings; the same dimension twice is a conflict.
#[derive(Clone, Debug, Default)]
pub struct ScopeBindingBuilder {
    bindings: BTreeMap<ScopeDimension, OpaqueId>,
}

impl ScopeBindingBuilder {
    pub fn new() -> Self {
        Self::default()
    }

    /// Binds one dimension; the same value twice is idempotent, a different
    /// value is a conflict.
    pub fn with(
        mut self,
        dimension: ScopeDimension,
        value: impl Into<String>,
    ) -> Result<Self, BindingError> {
        let value = value.into();
        check_dimension_value(dimension, &value)?;
        let id = OpaqueId::new(value).map_err(|_| BindingError::InvalidDimension(dimension))?;
        match self.bindings.get(&dimension) {
            Some(existing) if existing != &id => Err(BindingError::ConflictingDimension(dimension)),
            _ => {
                self.bindings.insert(dimension, id);
                Ok(self)
            }
        }
    }

    pub fn build(self) -> ScopeBinding {
        ScopeBinding {
            bindings: self.bindings,
        }
    }
}

/// A resolved scope tuple: typed bindings with no free-text slots.
#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct ScopeBinding {
    bindings: BTreeMap<ScopeDimension, OpaqueId>,
}

impl ScopeBinding {
    pub fn builder() -> ScopeBindingBuilder {
        ScopeBindingBuilder::new()
    }

    pub fn get(&self, dimension: ScopeDimension) -> Option<&OpaqueId> {
        self.bindings.get(&dimension)
    }

    /// Fails with the first missing declared dimension, in dimension order.
    /// A missing dimension never degrades into a wildcard match.
    pub fn ensure_required(&self, required: RequiredDimensions) -> Result<(), BindingError> {
        for dimension in ScopeDimension::ALL {
            if required.requires(dimension) && !self.bindings.contains_key(&dimension) {
                return Err(BindingError::RequiredDimensionMissing(dimension));
            }
        }
        Ok(())
    }

    pub fn fingerprint(&self) -> ScopeBindingFingerprint {
        let mut canonical = Vec::with_capacity(16 + self.bindings.len() * 40);
        canonical.extend_from_slice(b"scope-binding-v1");
        for (dimension, value) in &self.bindings {
            canonical.push(*dimension as u8);
            canonical.extend_from_slice(&(value.as_str().len() as u32).to_le_bytes());
            canonical.extend_from_slice(value.as_str().as_bytes());
        }
        ScopeBindingFingerprint(fnv1a64(&canonical))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const ALL_EIGHT: [(ScopeDimension, &str); 8] = [
        (ScopeDimension::Tenant, "acme"),
        (ScopeDimension::User, "user-17"),
        (ScopeDimension::Project, "project-alpha"),
        (ScopeDimension::Agent, "agent-planner"),
        (ScopeDimension::AgentInstance, "instance-3"),
        (ScopeDimension::Task, "task-42"),
        (ScopeDimension::Session, "session-9"),
        (ScopeDimension::Environment, "world-prod"),
    ];

    fn resolved(pairs: &[(ScopeDimension, &str)]) -> ScopeBinding {
        pairs
            .iter()
            .try_fold(ScopeBinding::builder(), |builder, (dimension, value)| {
                builder.with(*dimension, *value)
            })
            .unwrap()
            .build()
    }

    fn reject(dimension: ScopeDimension, value: &str) -> Option<BindingError> {
        ScopeBinding::builder().with(dimension, value).err()
    }

    #[test]
    fn scope_binding_accepts_all_eight_typed_dimensions() {
        let binding = resolved(&ALL_EIGHT);

        for (dimension, value) in ALL_EIGHT {
            assert_eq!(binding.get(dimension).map(OpaqueId::as_str), Some(value));
        }
        assert_eq!(binding.ensure_required(RequiredDimensions::all()), Ok(()));

        // A missing dimension is reported, never silently a wildcard.
        let partial = resolved(&[(ScopeDimension::Tenant, "acme")]);
        assert_eq!(
            partial.ensure_required(RequiredDimensions::all()),
            Err(BindingError::RequiredDimensionMissing(ScopeDimension::User))
        );
        assert_eq!(partial.get(ScopeDimension::User), None);

        let required = RequiredDimensions::NONE
            .with(ScopeDimension::Tenant)
            .with(ScopeDimension::Session);
        assert!(required.requires(ScopeDimension::Tenant));
        assert!(required.requires(ScopeDimension::Session));
        assert!(!required.requires(ScopeDimension::User));
        assert!(RequiredDimensions::all().requires(ScopeDimension::Environment));
    }

    #[test]
    fn scope_binding_rejects_missing_declared_dimension() {
        let binding = resolved(&[(ScopeDimension::Tenant, "acme")]);
        let required = RequiredDimensions::NONE
            .with(ScopeDimension::Tenant)
            .with(ScopeDimension::Task);
        assert_eq!(
            binding.ensure_required(required),
            Err(BindingError::RequiredDimensionMissing(ScopeDimension::Task))
        );
    }

    #[test]
    fn scope_binding_rejects_environment_dependent_operation_without_environment() {
        let binding = resolved(&[(ScopeDimension::Tenant, "acme")]);

        assert_eq!(
            binding.ensure_required(ENVIRONMENT_DEPENDENT),
            Err(BindingError::RequiredDimensionMissing(
                ScopeDimension::Environment
            ))
        );
        // A free-text environment label is not a binding.
        assert_eq!(
            reject(ScopeDimension::Environment, "world: prod east"),
            Some(BindingError::InvalidDimension(ScopeDimension::Environment))
        );

        let bound = resolved(&[
            (ScopeDimension::Tenant, "acme"),
            (ScopeDimension::Environment, "world-prod"),
        ]);
        assert_eq!(bound.ensure_required(ENVIRONMENT_DEPENDENT), Ok(()));
    }

    #[test]
    fn scope_binding_rejects_wildcard_blank_padded_and_overlong_values() {
        for value in ["*", "acme-*", "**", "tenant/*"] {
            assert_eq!(
                reject(ScopeDimension::User, value),
                Some(BindingError::WildcardNotAllowed(ScopeDimension::User))
            );
        }

        for value in ["", "   ", "\t", " acme", "acme "] {
            assert_eq!(
                reject(ScopeDimension::Tenant, value),
                Some(BindingError::InvalidDimension(ScopeDimension::Tenant))
            );
        }

        let overlong = "a".repeat(MAX_SCOPE_DIMENSION_VALUE_LEN + 1);
        assert_eq!(
            reject(ScopeDimension::Tenant, &overlong),
            Some(BindingError::InvalidDimension(ScopeDimension::Tenant))
        );
        let at_limit = "a".repeat(MAX_SCOPE_DIMENSION_VALUE_LEN);
        assert!(ScopeBinding::builder()
            .with(ScopeDimension::Tenant, at_limit)
            .is_ok());
    }

    #[test]
    fn scope_binding_fingerprint_is_deterministic_and_order_independent() {
        let forward = resolved(&ALL_EIGHT);
        let mut reversed_pairs = ALL_EIGHT;
        reversed_pairs.reverse();
        let reversed = resolved(&reversed_pairs);

        assert_eq!(forward, reversed);
        assert_eq!(forward.fingerprint(), reversed.fingerprint());
        assert_eq!(forward.fingerprint(), forward.fingerprint());
        assert_eq!(forward.fingerprint().to_string(), "93ac7d96833f2429");

        // Same value in different dimensions, and different value in one
        // dimension, are different bindings.
        let as_user = resolved(&[
            (ScopeDimension::Tenant, "acme"),
            (ScopeDimension::User, "acme"),
        ]);
        let as_project = resolved(&[
            (ScopeDimension::Tenant, "acme"),
            (ScopeDimension::Project, "acme"),
        ]);
        let task_one = resolved(&[(ScopeDimension::Task, "task-1")]);
        let task_two = resolved(&[(ScopeDimension::Task, "task-2")]);
        let empty = ScopeBinding::builder().build();

        assert_ne!(as_user.fingerprint(), as_project.fingerprint());
        assert_ne!(task_one.fingerprint(), task_two.fingerprint());
        assert_ne!(task_one.fingerprint(), empty.fingerprint());
    }

    #[test]
    fn scope_binding_rejects_conflicting_dimension() {
        let builder = ScopeBinding::builder()
            .with(ScopeDimension::Tenant, "acme")
            .unwrap();

        assert_eq!(
            builder
                .clone()
                .with(ScopeDimension::Tenant, "other-tenant")
                .err(),
            Some(BindingError::ConflictingDimension(ScopeDimension::Tenant))
        );
        // Rebinding the same value is not a conflict.
        assert!(builder.with(ScopeDimension::Tenant, "acme").is_ok());
    }
}
