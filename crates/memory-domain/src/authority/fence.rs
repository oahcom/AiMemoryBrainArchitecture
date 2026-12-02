/// Canonical target kind for an authoritative forget fence.
///
/// This identifies the target category, not an authority cursor or
/// an authority generation.
#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum CanonicalFenceTargetKind {
    Memory,
    Version,
}

impl CanonicalFenceTargetKind {
    /// Returns the canonical SQLite representation.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Memory => "Memory",
            Self::Version => "Version",
        }
    }
}
