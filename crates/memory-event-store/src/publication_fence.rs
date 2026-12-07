//! Backend-neutral publication fence projection contract.
//!
//! The compiler's publication gate needs to know the authoritative D/I
//! watermark for a namespace. The SQLite fence store owns the durable rows; the
//! compiler only needs this narrow read, so the contract lives here and the
//! concrete adapter implements it without the compiler linking SQLite.

use memory_domain::{ForgetFenceGeneration, PermissionEpoch};

/// Authoritative watermark for one namespace.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct FenceProjection {
    pub d_fence_generation: u64,
    pub i_permission_epoch: u64,
}

impl FenceProjection {
    /// Returns the canonical domain `ForgetFenceGeneration` for this projection.
    pub fn forget_fence_generation(&self) -> ForgetFenceGeneration {
        ForgetFenceGeneration::new(self.d_fence_generation.to_string())
            .expect("u64 decimal formatting is always a canonical ForgetFenceGeneration")
    }

    /// Returns the canonical domain `PermissionEpoch` for this projection.
    pub const fn permission_epoch(&self) -> PermissionEpoch {
        PermissionEpoch::new(self.i_permission_epoch)
    }
}

/// A fence lookup that could not be answered. Never a success.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FenceLookupError {
    /// The fence store could not be opened or read.
    Unavailable,
    /// A stored row or file could not be interpreted.
    Corrupt,
}

/// Namespace-local fence lookup. A projection only speaks for its namespace.
pub trait PublicationFencePort {
    fn fence_projection(
        &self,
        namespace_key: &str,
    ) -> Result<Option<FenceProjection>, FenceLookupError>;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fence_projection_exposes_canonical_domain_types() {
        let projection = FenceProjection {
            d_fence_generation: 42,
            i_permission_epoch: 9,
        };

        assert_eq!(
            projection.forget_fence_generation(),
            ForgetFenceGeneration::new("42").unwrap()
        );
        assert_eq!(projection.forget_fence_generation().as_str(), "42");
        assert_eq!(projection.permission_epoch(), PermissionEpoch::new(9));
    }
}
