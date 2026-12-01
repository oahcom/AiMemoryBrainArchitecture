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

Spec-authoring session for AID-2026-903: converge the BMCP Unified artifact revisions 1.2.0 through 1.2.16 into the 1.2.17 candidate baseline, as a documentation-only specification-convergence package. Pillar A of the BMCP baseline lane.

implementing_ai_session: 6b0ec58c-4280-83ea-bb99-6b842154999c

## Actual AI input

Two prompts were dispatched to the same ChatGPT conversation (account `acct7`, proxy `127.0.0.1:7000`):

1. `prompt-v1.md` — the convergence-ledger authoring prompt. It carried the repository facts measured in this lane: the target file paths and their line anchors, the bilingual pairing rules, the protocol-index checker's six-column `## Message types` constraint, per-artifact measured pointer/constraint deltas for 1.2.0 through 1.2.17, the `schema-nonempty-audit.md` section-row counts, and the phase-3.8 provenance anchors.
2. A follow-up prompt requesting only the GOV-DOC-002 `document_metadata` front matter for the two audit files, after `check_document_management.py --require-changed origin/main` reported `DM-01 missing document_metadata block` for both.

The AI session produced all specification prose, tables, dispositions, and conflict resolutions. The operator session only copied replies verbatim into the repository, computed digests, and ran the repository checks.

## AI-visible output

- ChatGPT reply 1 (`reply-6b0ec58c-210744.md`, 49,398 characters) contained four blocks: the English ledger section, the Chinese ledger section, and the English/Chinese audit changes.
- ChatGPT reply 2 (`reply-6b0ec58c-212049.md`, 1,210 characters) contained the two `document_metadata` front matter blocks and a one-line role rationale.
- Both replies were landed verbatim. Line-number citations were renumbered mechanically after the audit front matter was inserted, because the insertion shifted every audit line; no prose was rewritten.
- Operator checks: `check_protocol_index.py` PASS (32 schema files, 22 message types, 0 missing/extra/duplicate/invalid rows); `unittest ... test_protocol_index_consistency.py` OK (12 tests); `check_document_management.py --require-changed origin/main` PASS (incremental); `check_bilingual_docs.py` reports the pairing error until the pull request body declares `BILINGUAL-MANIFEST: COMPLETE`.
- No DECIDED, APPROVED, terminal SUPERSEDED, or ARCHIVED claim is made. `canonical current version: NOT DECLARED` is preserved.
