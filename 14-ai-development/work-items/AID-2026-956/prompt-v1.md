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

- The required check `Work Item manifest schema (read-only baseline)` fails on `main` with
  `new_manifest_noncompliance: 8 across 2 manifests` for `AID-2026-823` and `AID-2026-946`, each
  missing `documentation`, `scope`, `evidence` and `implementation`.
- Repair those two manifests only. Do not change checker semantics, workflow behaviour, the
  baseline file, prompt snapshots, or any `prompt_*` field.
- Do not invent evidence, review or acceptance that the repository does not already contain.
- Output the complete final YAML for both manifests, plus the exact verification command and the
  line that proves the finding is gone.
