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

Spec-authoring session for AID-2026-905: remove two documentation-level ambiguities without changing any status token — the FTS5 system-scope gap between `TEC-006` / `ARCHITECTURE_ROADMAP.md:22` and `ADR-REQ02-LEXICAL-001`, and the undeclared mapping between the four Pillar B logical names and the thirteen physical crates. Lane D of the Pillar A freeze window.

implementing_ai_session: 6b0eda22-bc34-83ec-b3f6-6783e9e12638

## Actual AI input

One prompt was dispatched to a new ChatGPT conversation (account `acct4`, proxy `127.0.0.1:7000`, `conv_id` = `6b0eda22-bc34-83ec-b3f6-6783e9e12638`): `prompt-v1.md`. It carried the measured repository facts for this lane:

- the six Pillar A carriers with their measured state and per-PR changed-file inventory (`#2062` OPEN, `#2022` `#1988` `#2001` `#2043` MERGED, `#1999` OPEN);
- what `#2062` freezes verbatim (`canonical current version: NOT DECLARED`, `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`, the artifact-revision 1.2.17 versus wire-version 1.3.0 axis split, conflict register `C-a`/`C-b`/`C-c`/`C-f`);
- the five enumerated ambiguities with their exact file:line anchors, including the `SC-04..18` addendum semantic remapping in `10-storage-consistency/storage-physical-consistency-contract.md` and the zero-reference status of `TAB-G1..G5`;
- the thirteen measured `crates/` directories and the fact that `brain-ingress` occurs only in prose;
- the Lane A append material: the 47-field `required` list of `bmcp.applied-delivery-evidence-1.0.0.schema.json`, the `DeliveryPayload` struct at `crates/agent-integration/src/lib.rs:410-413`, and the measured zero hits for `applied` inside the Unified 1.2.17 schema.

The AI session produced the entire disposition table, the four follow-up answers, and the three replacement blocks. The operator session only copied replies verbatim into the repository, computed digests, and ran the repository checks.

## AI-visible output

- ChatGPT reply (`scripts/accounts/acct4/replies/reply-6b0eda22-223359.md`, 20,650 bytes) contained four sections: the five-ambiguity disposition table, the four follow-up answers, the now-finalise list with unique `old`/`new` anchors, and the do-not-touch list with unlock conditions.
- Landed verbatim: two hunks in `ARCHITECTURE_ROADMAP.md` (the Pillar B lead sentence plus a physical-mapping NOT DECLARED paragraph, and the FTS5 sentence) and one row in `13-engineering-decisions/technology-architecture-blueprint.md` (`TEC-006`).
- One operator mechanical adjustment: the reply's `TEC-006` replacement cell dropped the pre-existing required-closure-evidence text (`Recall quality, indexing throughput, update/delete and rebuild benchmarks`). The operator retained that obligation text verbatim and appended the reply's scope sentence instead of deleting it, so no existing requirement was removed.
- One further operator mechanical step: the GOV-DOC-002 `document_metadata` front matter was prepended to `prompt-v1.md` after `check_document_management.py --require-changed origin/main` reported `DM-01 missing document_metadata block`; the prompt body below the front matter is byte-identical to the dispatched text, and the recorded SHA-256/byte/blob pins are of the front-matter-inclusive file.
- One landed change was withdrawn after exact-head CI: the `TEC-006` row edit in `13-engineering-decisions/technology-architecture-blueprint.md` made `GOV-DOC-001 structural checks` fail with `13-engineering-decisions/technology-architecture-blueprint.md requires all counterparts changed in this PR: 13-engineering-decisions/technology-architecture-blueprint.md, docs/en/13-engineering-decisions/technology-architecture-blueprint.md, docs/zh-CN/13-engineering-decisions/technology-architecture-blueprint.md`. Only the source file exists; both mirrors are listed in `scripts/bilingual-baseline.txt:42` and `scripts/ci/baselines/bilingual-docs.txt:41` as known gaps. No gate input was touched to work around it: the file was reverted and the row stays `CANDIDATE` and unedited. This is base debt, recorded here and in the manifest.
- The reply's third proposed change (a version-axis separation clause in `06-memory-context/context-versioning.md`) was **not** landed: it introduces a new cross-partition clause that traces to no enumerated ambiguity in this work item, and the reply itself requires the 07-side adapter text before that clause can be complete. It is retained as a draft with a trigger condition, not as a PR change.
- Operator checks: `check_document_management.py --root . --require-changed origin/main` PASS (incremental, no GOV-DOC-002 violations); `supersession_index.py --check` PASS (2 governed links).
- No DECIDED, APPROVED, canonical-current, or terminal SUPERSEDED claim is made. `TEC-006` and FTS5 both remain `CANDIDATE`.
