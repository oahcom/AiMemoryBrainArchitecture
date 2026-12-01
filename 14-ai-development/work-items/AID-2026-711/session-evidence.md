---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Spec-convergence session for AID-2026-711, working only inside `08-bmcp-protocol/` on the Unified COC/JF-10 artifact 1.2.17 and its conformance fixtures.

implementing_ai_session: 6b0ed234-bc28-83ec-9056-62680c56f03c

## Actual AI input

Converge the Unified 1.2.17 artifact and its conformance fixtures: prove which `oneOf` branches a conforming wire document can actually inhabit, add fixtures for every `message_type`, and correct the artifact where a branch is uninhabited. Deliver a mergeable spec-convergence pull request, not an audit.

## AI-visible output

- 1.2.17 defect reproduced: `$defs/ownerSnapshot/allOf[0]` required the pre-1.2.11 `inventory_epoch_ref` while the closed `$defs/ownerSpecificHighWatersI` requires `producer_domain_inventory_epoch_ref`, so no I owner snapshot validated and `COC_RECOVERY_CUTOFF_BATCH` had zero satisfying instances. `bmcp.coc-jf10-unified-1.2.16.schema.json` already carried the correct binding; 1.2.17 reverted that single line.
- Correction applied as the 1.2.16 binding, with the artifact revision, wire version and `$defs` left unchanged.
- Wire fixture suite added at `08-bmcp-protocol/tests/conformance/unified_1_2_17/`: 11 valid envelopes (one per `message_type`, each asserted to satisfy the whole artifact and match exactly one `oneOf` branch) and 19 single-mutation negatives with the error each must produce.
- `python -X utf8 -m pytest 08-bmcp-protocol/tests -q`: 585 passed, 27 skipped.
- `python -X utf8 -m unittest discover -s 08-bmcp-protocol/tests/conformance`: Ran 600 tests, OK (skipped=27).
- `python -X utf8 08-bmcp-protocol/scripts/check_protocol_index.py`: PASS.
- `python -X utf8 08-bmcp-protocol/schemas/test_nonempty_audit.py`: OK, 32 schemas, no unregistered or stale entries.
