// 最终返回抑制游标测试

use memory_domain::MemoryRef;
use memory_runtime::{
    apply_suppression_checkpoint, candidate_generation, emit_results, final_return_checkpoint,
    FinalAuthorityState,
};

fn memory_ref(value: &str) -> MemoryRef {
    MemoryRef::new(value).expect("memory reference should be valid")
}

fn current(blocked: &[MemoryRef]) -> FinalAuthorityState {
    FinalAuthorityState::Current {
        blocked_memory_refs: blocked.to_vec(),
    }
}

#[test]
fn current_authority_preserves_unblocked_candidates() {
    let candidates = vec![memory_ref("a"), memory_ref("b")];
    let result = final_return_checkpoint(&candidates, &current(&[memory_ref("b")]));
    assert_eq!(result, vec![memory_ref("a")]);
}

#[test]
fn empty_candidate_set_produces_empty_results() {
    assert!(final_return_checkpoint(&[], &current(&[])).is_empty());
}

#[test]
fn empty_blocked_set_preserves_every_candidate() {
    let candidates = vec![memory_ref("a"), memory_ref("b")];
    assert_eq!(
        final_return_checkpoint(&candidates, &current(&[])),
        candidates
    );
}

#[test]
fn current_authority_suppresses_blocked_candidate() {
    let candidates = vec![memory_ref("a"), memory_ref("b")];
    assert_eq!(
        final_return_checkpoint(&candidates, &current(&[memory_ref("a")])),
        vec![memory_ref("b")]
    );
}

#[test]
fn unavailable_authority_fails_closed_for_all_candidates() {
    let candidates = vec![memory_ref("a"), memory_ref("b")];
    assert!(final_return_checkpoint(&candidates, &FinalAuthorityState::Unavailable).is_empty());
}

#[test]
fn final_return_checkpoint_suppresses_candidate_after_earlier_validation() {
    let candidates = vec![memory_ref("validated"), memory_ref("blocked")];
    assert_eq!(
        final_return_checkpoint(&candidates, &current(&[memory_ref("blocked")])),
        vec![memory_ref("validated")]
    );
}

#[test]
fn duplicate_blocked_references_do_not_change_suppression() {
    let candidates = vec![memory_ref("a"), memory_ref("b")];
    let once = current(&[memory_ref("a")]);
    let repeated = current(&[memory_ref("a"), memory_ref("a")]);
    assert_eq!(
        final_return_checkpoint(&candidates, &once),
        final_return_checkpoint(&candidates, &repeated)
    );
}

#[test]
fn blocked_reference_order_does_not_change_results() {
    let candidates = vec![memory_ref("a"), memory_ref("b"), memory_ref("c")];
    let left = current(&[memory_ref("a"), memory_ref("c")]);
    let right = current(&[memory_ref("c"), memory_ref("a")]);
    assert_eq!(
        final_return_checkpoint(&candidates, &left),
        final_return_checkpoint(&candidates, &right)
    );
}

#[test]
fn unknown_blocked_reference_does_not_suppress_unrelated_candidate() {
    let candidates = vec![memory_ref("a")];
    assert_eq!(
        final_return_checkpoint(&candidates, &current(&[memory_ref("unknown")])),
        candidates
    );
}

#[test]
fn generated_candidates_cross_checkpoint_before_result_emission() {
    let candidates = vec![memory_ref("keep"), memory_ref("suppress")];
    let generated = candidate_generation(&candidates);
    let checked = apply_suppression_checkpoint(generated, &current(&[memory_ref("suppress")]));
    assert_eq!(emit_results(checked), vec![memory_ref("keep")]);
}

#[test]
fn reapplying_the_same_checkpoint_is_idempotent() {
    let generated = candidate_generation(&[memory_ref("keep"), memory_ref("blocked")]);
    let once = apply_suppression_checkpoint(generated, &current(&[memory_ref("blocked")]));
    let twice = once.reapply_checkpoint(&current(&[memory_ref("blocked")]));
    assert_eq!(twice.suppressed_memory_refs(), &[memory_ref("blocked")]);
    assert_eq!(emit_results(twice), vec![memory_ref("keep")]);
}

#[test]
fn later_authority_cannot_restore_a_suppressed_reference() {
    let generated = candidate_generation(&[memory_ref("blocked"), memory_ref("keep")]);
    let checked = apply_suppression_checkpoint(generated, &current(&[memory_ref("blocked")]));
    let rechecked = checked.reapply_checkpoint(&current(&[]));
    assert_eq!(rechecked.suppressed_memory_refs(), &[memory_ref("blocked")]);
    assert_eq!(emit_results(rechecked), vec![memory_ref("keep")]);
}

#[test]
fn unavailable_ordering_suppresses_cursor_before_emission() {
    let generated = candidate_generation(&[memory_ref("a"), memory_ref("b")]);
    let checked = apply_suppression_checkpoint(generated, &FinalAuthorityState::Unavailable);
    assert_eq!(
        checked.suppressed_memory_refs(),
        &[memory_ref("a"), memory_ref("b")]
    );
    assert!(emit_results(checked).is_empty());
}
