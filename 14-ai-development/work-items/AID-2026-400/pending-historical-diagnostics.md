---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: research
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-400/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records historical manifest blob-pin diagnostics excluded from the active ratchet and the reasons they no longer appear in current checker output. The listed findings remain pending review; no remediation, completed verification, merge, or independent review is claimed."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Report of pending historical manifest blob-pin diagnostics excluded from the active ratchet for AID-2026-400"
    canonical_scope_id: "ai-development/aid-2026-400-pending-diagnostics"
    canonical_scope_keywords:
      - "historical-diagnostics"
      - "blob-pin"
      - "ratchet-exclusion"
      - "pending-review"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Pending historical diagnostics — excluded from active blob-pin ratchet

Measured against `daa935f7a7ecc808f1775be8cf153cf715961b08` (2026-11-28).
These findings do not appear in the current main checker output. That is **not** a fix:
the checker no longer performs the corresponding check, or the field moved out of its read path.

| baseline ID | kind | manifest | field / path | original finding | why it no longer triggers | status |
|---|---|---|---|---|---|---|
| #16 | INCOMPLETE | `14-ai-development/work-items/AID-2026-093/manifest.yaml` | `prior_invariant_source_blob` | `INCOMPLETE UNRESOLVED(prior_invariant_source_blob blob locator): manifest=14-ai-development/work-items/AID-202` | checker no longer reads this key; field still present with value 50566d16… | PENDING REVIEW |
| #17 | INCOMPLETE | `14-ai-development/work-items/AID-2026-023/manifest.yaml` | `prompt_original_payload_sha256` | `INCOMPLETE UNRESOLVED(prompt_original_payload_sha256): manifest=14-ai-development/work-items/AID-2026-023/mani` | checker no longer reads this key; field still present | PENDING REVIEW |
| #18 | INCOMPLETE | `14-ai-development/work-items/AID-2026-026/manifest.yaml` | `prompt_original_payload_sha256` | `INCOMPLETE UNRESOLVED(prompt_original_payload_sha256): manifest=14-ai-development/work-items/AID-2026-026/mani` | checker no longer reads this key; field still present | PENDING REVIEW |
| #19 | INCOMPLETE | `14-ai-development/work-items/AID-2026-241/manifest.yaml` | `renumbering.previous_prompt_sha256` | `INCOMPLETE UNRESOLVED(renumbering.previous_prompt_sha256): manifest=14-ai-development/work-items/AID-2026-241/` | checker no longer reads this key; field still present | PENDING REVIEW |
| #25 | INCOMPLETE | `14-ai-development/work-items/AID-2026-150/manifest.yaml` | `manifest.scope.fence_conflict.source_blob` | `INCOMPLETE UNRESOLVED(missing field locator): manifest=14-ai-development/work-items/AID-2026-150/manifest.yaml` | checker no longer reads fence_conflict; field present at scope.fence_conflict.source_blob | PENDING REVIEW |
| #26 | INCOMPLETE | `14-ai-development/work-items/AID-2026-003/manifest.yaml` | `discovered.manifest.policy_unification_ruling.instruction_sha256` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-003/manifest.yaml discovered.manifest.policy_unifica` | checker no longer reads this key; value is still NOT_VERIFIED | PENDING REVIEW |
| #27 | INCOMPLETE | `14-ai-development/work-items/AID-2026-003/manifest.yaml` | `prompt_sha256` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-003/manifest.yaml prompt_sha256(top-level): invalid ` | tip checker only reads prompt.prompt_sha256 (nested); value is still NOT_VERIFIED | PENDING REVIEW |
| #28 | INCOMPLETE | `14-ai-development/work-items/AID-2026-004/manifest.yaml` | `prompt_sha256` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-004/manifest.yaml prompt_sha256(top-level): invalid ` | tip checker only reads prompt.prompt_sha256 (nested); value is still NOT_VERIFIED | PENDING REVIEW |
| #29 | INCOMPLETE | `14-ai-development/work-items/AID-2026-004/manifest.yaml` | `source_translation_pairs[0].translation_path` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-004/manifest.yaml source_translation_pairs[0].transl` | checker no longer validates translation_path locators; field still present | PENDING REVIEW |
| #30 | INCOMPLETE | `14-ai-development/work-items/AID-2026-004/manifest.yaml` | `source_translation_pairs[1].translation_path` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-004/manifest.yaml source_translation_pairs[1].transl` | checker no longer validates translation_path locators; field still present | PENDING REVIEW |
| #31 | INCOMPLETE | `14-ai-development/work-items/AID-2026-004/manifest.yaml` | `source_translation_pairs[2].translation_path` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-004/manifest.yaml source_translation_pairs[2].transl` | checker no longer validates translation_path locators; field still present | PENDING REVIEW |
| #32 | INCOMPLETE | `14-ai-development/work-items/AID-2026-064/manifest.yaml` | `prompt_sha256` | `INCOMPLETE manifest=14-ai-development/work-items/AID-2026-064/manifest.yaml prompt_sha256(top-level): invalid ` | tip checker only reads prompt.prompt_sha256 (nested); value is still NOT_VERIFIED | PENDING REVIEW |
| #34 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `owner_ruling.current_blob` | `PATH_MISSING owner_ruling.current_blob path=09-security-governance/phase-3.8.10-i-p0-allowlists-unified-1.2.14` | checker no longer reads this key; field still present in AID-2026-170 | PENDING REVIEW |
| #35 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `owner_ruling.superseded_blob` | `PATH_MISSING owner_ruling.superseded_blob path=09-security-governance/phase-3.8.9-i-p0-allowlists-unified-1.2.` | checker no longer reads this key; field still present in AID-2026-170 | PENDING REVIEW |
| #36 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `reconciliation.pointers_changed[0].after_blob.target` | `PATH_MISSING reconciliation.pointers_changed[0].after_blob.target path=09-security-governance/phase-3.8.10-i-p` | checker no longer reads this key; before_blob/after_blob are flat keys (no .target sub-object) | PENDING REVIEW |
| #37 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `reconciliation.pointers_changed[0].before_blob.target` | `PATH_MISSING reconciliation.pointers_changed[0].before_blob.target path=09-security-governance/phase-3.8.9-i-p` | checker no longer reads this key; before_blob/after_blob are flat keys (no .target sub-object) | PENDING REVIEW |
| #38 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `reconciliation.pointers_changed[1].after_blob.target` | `PATH_MISSING reconciliation.pointers_changed[1].after_blob.target path=09-security-governance/phase-3.8.10-i-p` | checker no longer reads this key; before_blob/after_blob are flat keys (no .target sub-object) | PENDING REVIEW |
| #39 | PATH_MISSING | `14-ai-development/work-items/AID-2026-170/manifest.yaml` | `reconciliation.pointers_changed[1].before_blob.target` | `PATH_MISSING reconciliation.pointers_changed[1].before_blob.target path=09-security-governance/phase-3.8.9-i-p` | checker no longer reads this key; before_blob/after_blob are flat keys (no .target sub-object) | PENDING REVIEW |
