//! RT-07: persisted watermarks are converted only through verified authority.

use memory_runtime::{
    AuthorityPortResult, AuthorizationAuthority, AuthorizationSnapshot,
    CanonicalCommitAuthority, CanonicalCommitCursor, convert_persisted_watermarks,
    ForgetFenceAuthority, ForgetFenceCursor, IdentityResolver, IndexPartitionKind,
    IndexWatermark, PermissionEpoch, ResolvedPrincipal, TrustedPartitionRegistry,
    VerifiedIndexAuthority, VerifiedIndexGeneration, VerifiedReadAuthority,
    VerifiedReadAuthorityFactory, VerifiedReadRequest, WatermarkConvertError,
};
use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

const CONVERSION: &str = "pub(crate) fn convert_index_watermark_single_audited(";

struct AuthorityPorts;

impl IdentityResolver for AuthorityPorts {
    fn resolve(&self, presented: &ResolvedPrincipal) -> AuthorityPortResult<ResolvedPrincipal> {
        Ok(presented.clone())
    }
}

impl AuthorizationAuthority for AuthorityPorts {
    fn authorization_for(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<AuthorizationSnapshot> {
        Ok(AuthorizationSnapshot {
            scopes: BTreeSet::from(["memory:read".to_owned()]),
            permission_epoch: PermissionEpoch::new(7),
        })
    }
}

impl ForgetFenceAuthority for AuthorityPorts {
    fn current_fence(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<ForgetFenceCursor> {
        Ok(ForgetFenceCursor::new(40))
    }
}

impl CanonicalCommitAuthority for AuthorityPorts {
    fn current_commit(
        &self,
        _principal: &ResolvedPrincipal,
    ) -> AuthorityPortResult<CanonicalCommitCursor> {
        Ok(CanonicalCommitCursor::new(120))
    }
}

impl VerifiedIndexAuthority for AuthorityPorts {
    fn verified_generation(
        &self,
        _principal: &ResolvedPrincipal,
        _permission_epoch: PermissionEpoch,
        _fence_cursor: ForgetFenceCursor,
        _commit_cursor: CanonicalCommitCursor,
    ) -> AuthorityPortResult<VerifiedIndexGeneration> {
        Ok(VerifiedIndexGeneration(9))
    }
}

struct Registry;

impl TrustedPartitionRegistry for Registry {
    fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind> {
        match partition_id {
            "fts5-primary" => Some(IndexPartitionKind::Fts5),
            "vector-primary" => Some(IndexPartitionKind::Vector),
            _ => None,
        }
    }
}

fn request() -> VerifiedReadRequest {
    VerifiedReadRequest::new(
        ResolvedPrincipal::new("alice", "tenant-a").expect("valid principal"),
        BTreeSet::from(["memory:read".to_owned()]),
        PermissionEpoch::new(7),
        ForgetFenceCursor::new(40),
        CanonicalCommitCursor::new(120),
        VerifiedIndexGeneration(9),
    )
}

fn authority() -> VerifiedReadAuthority {
    VerifiedReadAuthorityFactory::new(
        &AuthorityPorts,
        &AuthorityPorts,
        &AuthorityPorts,
        &AuthorityPorts,
        &AuthorityPorts,
    )
    .build(&request())
    .expect("all authority ports provide a complete snapshot")
}

fn raw(applied: u64, fence: Option<u64>, gap: bool, generation: u64) -> IndexWatermark {
    IndexWatermark {
        partition_id: "fts5-primary".to_owned(),
        partition_kind: IndexPartitionKind::Fts5,
        applied_through: CanonicalCommitCursor::new(applied),
        applied_fence_cursor: fence.map(ForgetFenceCursor::new),
        permission_epoch: Some(PermissionEpoch::new(7)),
        applied_lifecycle_cursor: None,
        index_generation: generation,
        schema_version: None,
        has_gap: gap,
    }
}

fn convert(
    source: &[IndexWatermark],
) -> Result<Vec<memory_runtime::DerivedIndexWatermark>, WatermarkConvertError> {
    convert_persisted_watermarks(
        source,
        &authority(),
        &Registry,
    )
}

#[test]
fn conversion_is_deterministic_and_uses_authoritative_metadata() {
    let source = [raw(120, Some(40), false, 0)];
    let first = convert(&source).unwrap();
    let second = convert(&source).unwrap();

    assert_eq!(first, second);
    assert_eq!(first[0].partition_id(), "fts5-primary");
    assert_eq!(first[0].applied_through(), CanonicalCommitCursor::new(120));
    assert_eq!(
        first[0].applied_fence_cursor(),
        Some(ForgetFenceCursor::new(40))
    );
    assert_eq!(first[0].permission_epoch(), Some(PermissionEpoch::new(7)));
    assert_eq!(
        first[0].verified_generation(),
        Some(VerifiedIndexGeneration(9))
    );
    assert_eq!(first[0].gap_state(), memory_runtime::GapState::KnownNoGap);
}

#[test]
fn a_reported_gap_is_preserved_and_has_no_verified_generation() {
    let converted = convert(&[raw(120, Some(40), true, 9)]).unwrap();

    assert_eq!(converted[0].gap_state(), memory_runtime::GapState::KnownGap);
    assert_eq!(converted[0].verified_generation(), None);
}

#[test]
fn an_unreported_fence_leaves_gap_and_generation_unknown() {
    let converted = convert(&[raw(120, None, false, 9)]).unwrap();

    assert_eq!(converted[0].applied_fence_cursor(), None);
    assert_eq!(converted[0].gap_state(), memory_runtime::GapState::Unknown);
    assert_eq!(converted[0].verified_generation(), None);
}

#[test]
fn an_imbalanced_partition_is_not_silently_max_merged() {
    let converted = convert(&[raw(10, Some(40), false, 9)]).unwrap();

    assert_eq!(converted[0].applied_through(), CanonicalCommitCursor::new(10));
    assert_eq!(
        converted[0].gap_state(),
        memory_runtime::GapState::Unknown
    );
    assert_eq!(converted[0].verified_generation(), None);
}

#[test]
fn persisted_commit_ahead_of_verified_commit_is_rejected() {
    assert_eq!(
        convert(&[raw(121, Some(40), false, 9)]),
        Err(WatermarkConvertError::WatermarkAheadOfVerifiedCommit)
    );
}

#[test]
fn unregistered_partition_is_rejected() {
    let mut source = raw(120, Some(40), false, 9);
    source.partition_id = "unregistered".to_owned();

    assert_eq!(
        convert(&[source]),
        Err(WatermarkConvertError::UnregisteredPartition)
    );
}

#[test]
fn duplicate_partition_ids_are_rejected_as_a_batch() {
    let source = [raw(120, Some(40), false, 9), raw(120, Some(40), false, 9)];

    assert_eq!(
        convert(&source),
        Err(WatermarkConvertError::DuplicatePartition)
    );
}

#[test]
fn exactly_one_audited_conversion_exists_in_the_workspace() {
    let crates = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../crates");
    let mut hits: Vec<PathBuf> = Vec::new();
    let mut stack = vec![crates];

    while let Some(dir) = stack.pop() {
        for entry in std::fs::read_dir(&dir).expect("read crate directory") {
            let path = entry.expect("directory entry").path();
            if path.is_dir() {
                stack.push(path);
            } else if path.extension().is_some_and(|ext| ext == "rs") {
                let text = std::fs::read_to_string(&path).expect("read source file");
                hits.extend(
                    text.lines()
                        .filter(|line| line.trim_start().starts_with(CONVERSION))
                        .map(|_| path.clone()),
                );
            }
        }
    }

    hits.sort();
    hits.dedup();

    let expected =
        std::fs::canonicalize(Path::new(env!("CARGO_MANIFEST_DIR")).join("src/verified_read.rs"))
            .expect("canonical conversion path");
    let observed: Vec<PathBuf> = hits
        .iter()
        .map(|path| std::fs::canonicalize(path).expect("canonical hit path"))
        .collect();

    assert_eq!(observed, vec![expected]);
}
