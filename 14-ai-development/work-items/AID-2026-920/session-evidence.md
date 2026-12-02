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

Repair session for the content-address regression that PR #2085 left behind:
after `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
was normalised from CRLF to LF (blob `d83cde77e98db2e74cf6827d874b0babb4157304` ->
`331567bca23756a19e4266102855ff796083b3a2`, 49831 bytes, 0 CR), the
`.gitattributes` `-text` pin and nine content-address citations still pointed at
the retired blob. The repair removes the stale pin and its 08-specific
explanation block, re-pins the three overview table rows, and re-pins the three
h-idempotency namespace bullets.

implementing_ai_session: 6b0f0606-7130-83ec-8c8e-d7a9c5fc4f49

The primary authoring session above produced the `.gitattributes` rewrite. The
supporting conversations that produced the remaining blocks are listed in the
table below (accounts acct1, acct2, acct4, acct5, acct7; one instruction each).

## Actual AI input

The executed prompt set is `14-ai-development/work-items/AID-2026-920/prompt-v1.md`.
Every prompt carried the **full current text** of the file it targeted, the
exact old line to replace, and a strict output contract (`<<<FILE>>>` /
`<<<ROW ...>>>` / `<<<FM ...>>>` markers). Two conversations received a
follow-up: acct3 corrected the `-text` entry count from `12 -> 1` to `13 -> 1`;
the operator refused to edit that sentence itself.

| Conversation | Account | Prompt(s) | Deliverable |
| --- | --- | --- | --- |
| `6b0f0606-7130-83ec-8c8e-d7a9c5fc4f49` | acct3 | `rd-A-gitattributes.md`, `rd-A2-gitattributes-fix.md` | Full rewritten `.gitattributes` |
| `6b0f08f1-4988-83ee-90d2-0cdb53d74d5c` | acct1 | `rd-B1-overview.md` | Root overview table row |
| `6b0f08f1-9f28-83ec-a0c3-312589c24436` | acct2 | `rd-B2-overview.md` | `docs/en` overview table row |
| `6b0f08f0-df08-83ee-8c9a-2f24584f2757` | acct4 | `rd-B3-overview.md` | `docs/zh-CN` overview table row |
| `6b0f0603-2614-83ec-b7e1-bdc565bd4f75` | acct5 | `rd-C-idempotency.md` | Three h-idempotency bullets |
| `6b0f0c04-0b70-83ea-838c-f52fb8ac0c2d` | acct7 | `rd-D-frontmatter.md` | Six DM-10 front-matter blocks |

## AI-visible output and application

- `.gitattributes`: whole-file replacement. The 08 explanation block and the
  `-text` rule line are gone; the frozen prompt pin section stays, with the
  surviving-exemption wording and the `13 -> 1` count corrected by the session.
- Three `07-agent-integration/agent-integration-overview.md` rows: blob
  re-pinned to `331567bc...`; status column rewritten per Owner Ruling
  `2026-12-01` decision 2 (`BMCP 1.2.17 Phase 1 DECIDED baseline; 1.3.0
  CANDIDATE (Phase-2)`), Chinese mirror using the equivalent Chinese wording.
  No line claims 1.2.17 is the canonical current version.
- Three `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`
  bullets: blob only. The namespace-disambiguation sentence is byte-identical.
- Six front-matter blocks: `modification_status: Pending-Reapproval` and
  `approval_applicability: Not-Applicable-To-Current-Version`, as DM-10 requires
  once the body moved past `approved_version`.

Every replacement was applied by exact whole-line match; the operator asserted
the old line differed from the new one only in the fields under change.

## Not changed

`00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md`
(root, `docs/en`, `docs/zh-CN`) keeps `d83cde77...`. It is a dated 2026-11-26
timepoint record: rewriting it would falsify the evidence of what the blob was
on that date.

## Evidence

- `python -X utf8 scripts/ci/check_line_endings.py` — 0 violations.
- `python -X utf8 scripts/check_bilingual_docs.py` with `BASE_SHA`/`HEAD_SHA` — pairing complete.
- `python -X utf8 scripts/check_document_management.py --require-changed origin/main` — only the base-inherent `AID-2026-707` / steward-baseline residue remains.
- `python -X utf8 scripts/ci/check_markdown_link_integrity.py` — PASS.
- `python -X utf8 scripts/render_work_item_index.py --write` — regenerated.
- `python -X utf8 scripts/ci/check_repository_hygiene.py --base ... --head ...` — passed.
