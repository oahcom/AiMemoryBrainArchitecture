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

One request produced this work item. Its binding constraints, verbatim:

- The required check `Work Item manifest schema (read-only baseline)` fails with
  `new_manifest_noncompliance: 2 across 2 manifests`, both findings being documentation paths that no
  longer exist in the tree:
  `crates/memory-context/tests/e2e_negative_paths.rs` (AID-2026-388) and
  `crates/memory-context/tests/authoritative_fence_context_suppression.rs` (AID-2026-802).
- Decide per entry whether to drop it or repoint it, and justify the choice from what the tree
  actually contains; do not invent replacement files.
- Change only the two manifests. Do not touch prompt_* fields, checkers, workflows or baselines.
- Output the complete final YAML for both manifests plus the exact verification command.
