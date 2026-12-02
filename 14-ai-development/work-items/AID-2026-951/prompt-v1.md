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

# Executed prompt snapshot

One request authorized this work item. Its binding constraints:

- Fix stale `DelegationEpochCheck` reuse that allows a superseded delegation chain to validate.
- Make `fetch` obtain the current epoch through `current_epoch()` so gapped partitions fail closed; preserve the existing sequence/watermark semantics.
- Add a final `recheck_linearization` after chain, depth, expiry and target validation; classify stale epochs by rereading the current epoch.
- Preserve the specified fail-closed mappings for registry errors and stale linearization.
- Limit changes to `crates/memory-authorization/**`, at most 400 changed lines, with no new dependencies and no unrelated public-contract semantic changes.
- Add regression tests demonstrating red-before/green-after behavior, including reused epoch-check rejection and gapped-partition rejection.
- Replace `include_str!` source-text self-inspection with behavioral tests; strengthen v1 and v2 success paths using concrete value assertions.
- Preserve v1 semantics and the existing `RevocationSnapshot` production path.
