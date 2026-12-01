# AID-2026-XXX - Session Evidence

## Session role / use case

Implementation of provenance-graph invariant tests in crates/memory-domain; plan and code produced by ChatGPT, executed verbatim by the operator.

## Actual AI input

Delivered prompt: 307 lines / 18301 bytes / sha256 b777b2da7af966bf9cd964d0d469df11ca33df362bc9230189e3821f23ddc95f. Transport bytes and platform session id not recorded.

## AI-visible output

Tests added (6): cycle_detector_distinguishes_cycles_from_acyclic_graphs, three_node_cycle_is_rejected_because_of_the_closing_edge, self_loop_is_rejected_by_add, graph_is_byte_deterministic_across_registration_orders, dangling_reference_is_retained_and_resolved_with_consistent_ancestry, rejected_cycle_does_not_leave_new_dangling_references.
Invariants: acyclicity = already enforced (add() rejects on is_acyclic); determinism = structural guarantee via BTreeMap/BTreeSet plus the sort in ancestors(); referential integrity = deferred resolution with dangling retention, not rejection.
Gates: cargo test 124 passed / 0 failed; cargo clippy -D warnings exit 0; cargo fmt --check exit 0.
Mutation: two IMPLEMENTATION_MUTATION runs (add() cycle rejection removed; nodes BTreeMap -> HashMap) both exit 101; credibility REAL, forced recompile with cargo clean -p memory-domain.
Finding: the pre-existing cycle_is_rejected test stays green when cycle detection is removed, because its add() targets an already-registered id and the duplicate guard rejects first.

implementing_ai_session: NOT_RECORDED
