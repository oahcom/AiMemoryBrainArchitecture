---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-408/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Registration prompt for AID-2026-408; the executed text is the dispatched coverage-ratchet prompt, and its execution is not verified by this record.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-408"
      - "prompt"
      - "prompt digest coverage"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-408 — Prompt digest declaration coverage ratchet

Implement a fail-closed coverage assertion for every supported prompt digest declaration in the target Git tree.

The test must enumerate every manifest under 14-ai-development/work-items at the candidate commit, independently inventory supported top-level and nested prompt digest/byte declarations, and compare that inventory with the pins returned by check_manifest_blob_pins.extract_manifest_pins. Cover top-level current prompt_sha256/prompt_bytes, nested prompt.prompt_sha256/prompt_bytes, top-level and nested prompt_sha256_v1/prompt_bytes_v1, prompt_original_payload_sha256/prompt_original_payload_bytes, and session_evidence[].executed_prompt_sha256/executed_prompt_bytes. Count each verified digest and byte declaration separately and assert exact coverage, including field identity and algorithm.

A one-sided pair, mixed NOT_VERIFIED/verified pair, empty or malformed pair, or any prompt-related SHA-256/byte declaration outside the supported shapes must fail closed. Preserve the explicit absent-prompt sentinel semantics: executed_prompt_sha256 of 64 zeroes with executed_prompt_bytes integer zero and a non-empty snapshot path is not a prompt digest pin.

Add negative regression tests proving each malformed or unrecognized shape fails closed. Do not weaken existing blob/path identity, historical-reference, ledger, or absent-snapshot-sentinel behavior. Do not modify existing manifests merely to make the coverage assertion pass.

Register this work item with a new, atomically claimed AID before implementation. Keep documentation and evidence paths in the PR limited to files actually present in that PR tree. Do not claim independent review or Owner acceptance.
