//! RT-07: `IndexWatermark -> DerivedIndexWatermark` is one pure, auditable
//! conversion that preserves gaps and never fabricates a verified generation.

use memory_runtime::{
    CanonicalCommitCursor, DerivedIndexWatermark, ForgetFenceCursor, GapState, IndexPartitionKind,
    IndexWatermark, PermissionEpoch, VerifiedIndexGeneration,
};
use std::path::{Path, PathBuf};

const CONVERSION: &str = "impl From<IndexWatermark> for DerivedIndexWatermark";

fn raw(applied: u64, fence: u64, gap: bool, generation: u64) -> IndexWatermark {
    IndexWatermark {
        partition_id: "fts5-primary".to_owned(),
        partition_kind: IndexPartitionKind::Fts5,
        applied_through: CanonicalCommitCursor::new(applied),
        applied_fence_cursor: Some(ForgetFenceCursor::new(fence)),
        permission_epoch: Some(PermissionEpoch::new(7)),
        applied_lifecycle_cursor: None,
        index_generation: generation,
        schema_version: None,
        has_gap: gap,
    }
}

#[test]
fn conversion_is_pure_and_deterministic() {
    let source = raw(120, 40, false, 9);
    let first = DerivedIndexWatermark::from(source.clone());
    let second = DerivedIndexWatermark::from(source);

    assert_eq!(first, second);
    assert_eq!(first.partition_id(), "fts5-primary");
    assert_eq!(first.applied_through(), CanonicalCommitCursor::new(120));
    assert_eq!(
        first.applied_fence_cursor(),
        Some(ForgetFenceCursor::new(40))
    );
    assert_eq!(first.permission_epoch(), Some(PermissionEpoch::new(7)));
    assert_eq!(
        first.verified_generation(),
        Some(VerifiedIndexGeneration(9))
    );
    assert_eq!(first.gap_state(), GapState::KnownNoGap);
}

#[test]
fn a_reported_gap_is_carried_over_untouched() {
    let converted = DerivedIndexWatermark::from(raw(120, 40, true, 9));

    assert_eq!(converted.gap_state(), GapState::KnownGap);
    assert_eq!(
        converted.verified_generation(),
        None,
        "a gapped partition has no verified generation"
    );
    assert_ne!(
        converted.verified_generation(),
        Some(VerifiedIndexGeneration(0)),
        "unknown must never be materialised as generation zero"
    );
}

#[test]
fn an_unreported_fence_leaves_the_generation_unknown() {
    let mut source = raw(120, 40, false, 9);
    source.applied_fence_cursor = None;
    source.permission_epoch = None;

    let converted = DerivedIndexWatermark::from(source);

    assert_eq!(converted.applied_fence_cursor(), None);
    assert_eq!(converted.permission_epoch(), None);
    assert_eq!(converted.verified_generation(), None);
}

#[test]
fn a_zero_generation_stays_unknown_instead_of_becoming_generation_zero() {
    let converted = DerivedIndexWatermark::from(raw(120, 40, false, 0));

    assert_eq!(converted.verified_generation(), None);
    assert_ne!(
        converted.verified_generation(),
        Some(VerifiedIndexGeneration(0))
    );
}

#[test]
fn an_imbalanced_partition_is_not_silently_max_merged() {
    // applied_through (10) is behind the applied fence cursor (40).
    let converted = DerivedIndexWatermark::from(raw(10, 40, false, 9));

    assert_eq!(converted.applied_through(), CanonicalCommitCursor::new(10));
    assert_eq!(
        converted.applied_fence_cursor(),
        Some(ForgetFenceCursor::new(40))
    );
    assert_eq!(
        converted.gap_state(),
        GapState::Unknown,
        "an imbalanced partition cannot establish a trustworthy gap declaration"
    );
    assert_eq!(
        converted.verified_generation(),
        None,
        "imbalance must surface as unknown, never as a max() of the two cursors"
    );
}

#[test]
fn exactly_one_conversion_exists_in_the_workspace() {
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

    assert_eq!(
        observed,
        vec![expected],
        "the conversion must have exactly one definition"
    );
}
