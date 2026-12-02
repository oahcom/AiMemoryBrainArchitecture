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

- `#2326` (`feat(bmcp): derive the Phase 1 tool surface from one catalog`) is squash-merged as
  `c43013cf76` and carries a protocol-surface regression: the three Phase 1 tools
  `validate_applied_delivery_evidence`, `digest_applied_delivery_evidence` and
  `validate_unified_1_2_17_envelope` are demoted to Phase 2, `tools/call` dispatch drops
  `arguments`, and `APPROVED_TOOLS_CATALOG_SHA256` is re-pinned from `b38579c8` to `0e1ab8fc`.
- Independently re-verify all four claims first and cite file:line evidence. If a claim does not
  hold, say so; do not fix what is not broken.
- Choose `REVERT` when `git revert --no-commit c43013cf76` applies cleanly and the BMCP conformance
  and rust-workspace tests pass afterwards; otherwise perform a point fix.
- Verification that must pass: `cargo fmt --all -- --check`,
  `cargo test -p bmcp-protocol -p bmcp-server --no-fail-fast`,
  `python -X utf8 scripts\ci\check_crate_layering.py`, plus a real `tools/list` capture proving the
  three tools are Phase 1 again.
- Push only `lane-revert/bmcp-wire`. Do not touch other pull requests. Do not open a pull request if
  the regression does not reproduce.
