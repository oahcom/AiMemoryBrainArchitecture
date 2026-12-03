//! RT-08: multi-turn User/Assistant history ordering stays intact across
//! Region Stage changes, and a stage change upgrades only the affected region.
//!
//! V3 contract (`architecture-freeze-v3-contract.md`): `new_entity_or_symbol_jump`
//! upgrades only the affected Region toward `Stage0Full`; it MUST NOT globally
//! reset unrelated Regions. Conversation order is the order of the turn
//! sequence, so the tests compare per-position user/assistant content rather
//! than only the set of contents.

use memory_context::orthogonal::memory_projection::{
    classify_region, global_stage, ProjectionInputs, ProjectionStage, ProjectionThresholds,
    RegionProjection,
};
use memory_domain::conversation::{
    AssistantMessage, AssistantSegment, ConversationTurn, UserMessage,
};

/// One turn plus the projection region that owns it. The region identifier is
/// the turn index, so a region stage change can be checked against the history
/// position it must not disturb.
#[derive(Clone, Debug)]
struct HistorySlot {
    turn: ConversationTurn,
    region: RegionProjection<usize>,
}

/// Current crate thresholds (`promote_after_steps: 3`, `demote_at_disagreements: 2`).
/// The tests use these present values; they never change them.
fn thresholds() -> ProjectionThresholds {
    ProjectionThresholds {
        promote_after_steps: 3,
        demote_at_disagreements: 2,
    }
}

fn inputs(stage: ProjectionStage, steps: u32, disagreements: u32, jump: bool) -> ProjectionInputs {
    ProjectionInputs {
        current_stage: stage,
        consecutive_same_direction_steps: steps,
        unresolved_disagreements: disagreements,
        new_entity_or_symbol_jump: jump,
    }
}

fn assistant_text(turn: &ConversationTurn) -> String {
    turn.assistant()
        .segments()
        .iter()
        .map(|segment| match segment {
            AssistantSegment::Text(text) => text.clone(),
            AssistantSegment::ToolExchange(_) => "<tool-exchange>".to_owned(),
        })
        .collect::<Vec<_>>()
        .join("|")
}

fn turn(index: usize) -> ConversationTurn {
    ConversationTurn::new(
        UserMessage::new(format!("user turn {index}")),
        AssistantMessage::new(vec![AssistantSegment::Text(format!(
            "assistant turn {index}"
        ))]),
    )
}

/// Five alternating User/Assistant turns with deliberately mixed stages.
fn history() -> Vec<HistorySlot> {
    let stages = [
        ProjectionStage::Stage2Pointer,
        ProjectionStage::Stage0Full,
        ProjectionStage::Stage3Offloaded,
        ProjectionStage::Stage1Compressed,
        ProjectionStage::Stage2Pointer,
    ];
    stages
        .into_iter()
        .enumerate()
        .map(|(index, stage)| HistorySlot {
            turn: turn(index),
            region: RegionProjection {
                region: index,
                stage,
            },
        })
        .collect()
}

/// Per-position signature: (turn index, user content, assistant content).
/// This is order-sensitive; a reordering changes the vector.
fn signature(slots: &[HistorySlot]) -> Vec<(usize, String, String)> {
    slots
        .iter()
        .map(|slot| {
            (
                slot.region.region,
                slot.turn.user().content().to_owned(),
                assistant_text(&slot.turn),
            )
        })
        .collect()
}

fn stages(slots: &[HistorySlot]) -> Vec<(usize, ProjectionStage)> {
    slots
        .iter()
        .map(|slot| (slot.region.region, slot.region.stage))
        .collect()
}

/// Applies one classification to the slot at `index`, mirroring the caller
/// contract: only that region is replaced in the collection.
fn apply_stage_change(slots: &mut [HistorySlot], index: usize, inputs: ProjectionInputs) {
    let updated = classify_region(slots[index].region.clone(), inputs, thresholds());
    slots[index].region = updated;
}

#[test]
fn region_stage_change_preserves_multi_turn_order() {
    let before = history();
    let mut after = before.clone();

    apply_stage_change(
        &mut after,
        2,
        inputs(ProjectionStage::Stage3Offloaded, 0, 0, true),
    );

    assert_eq!(after[2].region.stage, ProjectionStage::Stage0Full);
    assert_eq!(
        signature(&after),
        signature(&before),
        "stage change must not reorder or rewrite any turn"
    );

    // The signature is order-sensitive, not just content-sensitive: the same
    // contents in a different order must be rejected, while a content-only
    // comparison would still match.
    let mut reordered = before.clone();
    reordered.swap(1, 3);
    assert_ne!(signature(&reordered), signature(&before));

    let mut before_contents = signature(&before);
    let mut reordered_contents = signature(&reordered);
    before_contents.sort();
    reordered_contents.sort();
    assert_eq!(
        before_contents, reordered_contents,
        "the reordered history carries identical contents, so only per-position comparison catches it"
    );
}

#[test]
fn only_the_affected_region_is_upgraded() {
    let before = history();
    let mut after = before.clone();

    apply_stage_change(
        &mut after,
        0,
        inputs(ProjectionStage::Stage2Pointer, 0, 0, true),
    );

    let changed: Vec<usize> = before
        .iter()
        .zip(after.iter())
        .filter(|(old, new)| old.region.stage != new.region.stage)
        .map(|(old, _)| old.region.region)
        .collect();

    assert_eq!(changed, vec![0], "exactly one region may change");
    assert_eq!(after[0].region.stage, ProjectionStage::Stage0Full);
    assert_eq!(stages(&after), {
        let mut expected = stages(&before);
        expected[0].1 = ProjectionStage::Stage0Full;
        expected
    });
}

#[test]
fn unaffected_offloaded_region_is_not_globally_reset() {
    let before = history();
    let mut after = before.clone();

    // Index 2 is Stage3Offloaded and is not the jump target. A global reset
    // toward Stage0Full would silently upgrade it.
    apply_stage_change(
        &mut after,
        3,
        inputs(ProjectionStage::Stage1Compressed, 0, 0, true),
    );

    assert_eq!(after[2].region.stage, ProjectionStage::Stage3Offloaded);
    assert_eq!(before[2].region.stage, after[2].region.stage);

    let before_regions: Vec<_> = before.iter().map(|slot| slot.region.clone()).collect();
    let after_regions: Vec<_> = after.iter().map(|slot| slot.region.clone()).collect();
    assert_eq!(
        global_stage(&after_regions),
        Some(ProjectionStage::Stage3Offloaded),
        "the untouched offloaded region still dominates the global summary"
    );
    assert_eq!(global_stage(&before_regions), global_stage(&after_regions));
}

#[test]
fn promotion_path_also_changes_one_region_only() {
    let before = history();
    let mut after = before.clone();

    apply_stage_change(
        &mut after,
        3,
        inputs(ProjectionStage::Stage1Compressed, 3, 0, false),
    );

    assert_eq!(after[3].region.stage, ProjectionStage::Stage0Full);
    for (index, (old, new)) in before.iter().zip(after.iter()).enumerate() {
        if index != 3 {
            assert_eq!(old.region.stage, new.region.stage, "region {index}");
        }
    }
    assert_eq!(signature(&after), signature(&before));
}

#[test]
fn demotion_path_also_changes_one_region_only() {
    let before = history();
    let mut after = before.clone();

    apply_stage_change(
        &mut after,
        0,
        inputs(ProjectionStage::Stage2Pointer, 0, 2, false),
    );

    assert_eq!(after[0].region.stage, ProjectionStage::Stage3Offloaded);
    for (index, (old, new)) in before.iter().zip(after.iter()).enumerate() {
        if index != 0 {
            assert_eq!(old.region.stage, new.region.stage, "region {index}");
        }
    }
    assert_eq!(signature(&after), signature(&before));
}

#[test]
fn region_identity_keeps_the_history_mapping_stable() {
    let before = history();
    let mut after = before.clone();

    apply_stage_change(
        &mut after,
        4,
        inputs(ProjectionStage::Stage2Pointer, 0, 0, true),
    );

    let expected_ids: Vec<usize> = (0..before.len()).collect();
    assert_eq!(
        after
            .iter()
            .map(|slot| slot.region.region)
            .collect::<Vec<_>>(),
        expected_ids,
        "region identifiers are the turn positions and must not drift"
    );
    for (index, slot) in after.iter().enumerate() {
        assert_eq!(slot.region.region, index);
        assert_eq!(slot.turn.user().content(), format!("user turn {index}"));
        assert_eq!(
            slot.turn.assistant().segments(),
            &[AssistantSegment::Text(format!("assistant turn {index}"))]
        );
    }
}
