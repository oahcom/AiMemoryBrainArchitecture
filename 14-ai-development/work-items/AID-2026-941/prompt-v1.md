# AID-2026-941 Prompt Snapshot (v1)

Remediate the P0/P1 findings from the post-convergence closed-issue audit on `oahcom/AiMemoryBrainArchitecture`:

1. `#1992` (`crates/memory-authorization/src/audit.rs`):
   - Map `AuthorizationError::DecisionRevoked` and `AuthorizationError::ReplayDetected` to `ReasonCode::PermissionDenied` (preserving §12 Epoch/Revocation vs Forget Fence separation).
   - Add regression test `audit_revocation_never_maps_to_forget_fence_active`.
2. `#2003` (`crates/memory-authorization/src/epoch_registry.rs`):
   - Track `partition_gapped: bool` on `DomainState` (default `false` in `register_domain`), expose `set_partition_gap(&self, domain: &PolicyDomain, gapped: bool) -> Result<(), EpochError>`, and fail closed with `Err(EpochError::PartitionGap)` across `current_epoch`, `authorize_at_current_epoch`, and `recheck_linearization`.
   - Add regression test `epoch_partition_gap_fails_closed_with_partition_gap`.
3. `#1968` (`crates/memory-authorization/src/lib.rs`):
   - Add regression test `authorization_decision_accepts_same_second_fractional_expiry` calling `AuthorizationDecision::new(...)` directly.
4. `#2093` (`crates/memory-runtime`):
   - Re-export `memory_authorization::PermissionEpoch` instead of defining a duplicate tuple struct `PermissionEpoch(pub u64)`, updating runtime constructors/tests to `PermissionEpoch::new(...)` and `.value()`.
5. `#1783` (`scripts/ci/test_claim_work_item_id.py`):
   - Add regression test `test_modifying_existing_manifest_without_index_edit_checks_open_claim` verifying that modifying an existing base-owned manifest without editing `INDEX.md` fails with `CLAIM_TREE_MISMATCH` while another open PR holds the claim and passes as `HISTORICAL_CLAIM 1` once merged.

All code and independent code review verdicts must be authored by separate ChatGPT sessions.
