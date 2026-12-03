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

# AID-2027-006 prompt v1

Lane: `lane-gov/docmeta4`. Repository `oahcom/AiMemoryBrainArchitecture`, branch
`lane-gov/docmeta4` cut from `origin/main` 35ad6257554d2e1903fec8ce64613b2f1547eb3d.

Objective: turn the `GOV-DOC-002 metadata checks` job green. The single failing
step is `Emit steward adoption census (baseline evidence)`, which runs
`python3 scripts/check_document_management.py --list-missing --json --pin "$PIN"`.
Its fifteen findings all come from other people's changes and fall into two
classes:

1. DM-10: a governed document's body changed after the commit named by
   `approved_version`, so `lifecycle.modification_status` must be
   `Pending-Reapproval` and `approval.applicability` must be
   `Not-Applicable-To-Current-Version`. Only the status fields may change: the
   body and `approved_version` stay byte-identical.
2. DM-14: `categorized_scopes.historical-archive` pins a membership list that no
   longer matches the measured set because AID-2026-970 added three governed
   documents without re-pinning.

Method:

- Reproduce the full finding list locally before editing anything; do not work
  from the truncated excerpt in the CI log.
- For every DM-10 file, confirm the recorded content hash differs from the hash
  of the current body, then change only the two status fields.
- For DM-14, re-pin the scope membership with the registry's own `--pin`
  entry point and confirm the diff touches only the `baseline:` block of the
  measured scope.
- Never add an allowlist or exemption entry, never delete a registry member, and
  never substitute a different `modification_status` enumeration value.

Acceptance: `scripts/check_document_management.py --require-changed origin/main`
exits 0, the checker self-test passes, `render_work_item_index --check`,
`supersession_index --check` and `cargo fmt --all -- --check` all exit 0, and the
merged `GOV-DOC-002 metadata checks` run on main is green.
