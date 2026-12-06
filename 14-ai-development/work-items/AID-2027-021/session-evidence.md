# Session evidence — AID-2027-021

# Session role / use case

Implementation authoring for AID-2027-021: converge `docs/en|zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md`
and `docs/en|zh-CN/13-engineering-decisions/{technology-architecture-overview,req02-fts5-vs-like-decision,req02-fts5-vs-like-benchmark}.md`
onto one V3 fact set, then classify all eight files under GOV-DOC-002. The implementing AI session is
`6b15107a-2878-83e8-84bd-9dc8f73dd7c4` (ChatGPT, account acct3), driven by a local Windows OpenCode
orchestrator that only applied returned bytes, committed, ran the repository gates and pushed.

implementing_ai_session: 6b15107a-2878-83e8-84bd-9dc8f73dd7c4

## Actual AI input

Three prompts were executed in one session; their byte-exact snapshots are committed next to this
record as `prompt-v1.md`, `prompt-v2.md` and `prompt-v3.md`.

- `prompt-v1.md` gave the eight baseline files inline at `40afc35eb83761aa0f64dac893198bb064542a49`,
  the four allowed directories, the V3 facts that must appear (single `SqliteUnitOfWork`,
  `BEGIN IMMEDIATE`, `&mut ActiveWriteTx`, sole committer, D as sole issuer, derived index/cache,
  evidence per `verification_kind`), and the requirement that unexecuted claims stay
  `TO_VALIDATE` / `BLOCKED` / `CANDIDATE`.
- `prompt-v2.md` carried the six `docs/13` files and the three concrete conflicts found in round 1:
  the technology overview still said "FTS5 / Tantivy — Comparison required" while the ADR was already
  a bounded accepted decision; the write path was described without a single owner; the Forget diagram
  drew Dependency Registration outside the shared linearization boundary.
- `prompt-v3.md` reported the real gate failure `DM-01 missing document_metadata block` for all eight
  files and required schema-conformant `document_metadata` blocks with honest `decision_status`.

Executed prompt snapshot: `14-ai-development/work-items/AID-2027-021/prompt-v1.md`.

## AI-visible output

- Round 1 returned full replacement bodies for the two `docs/12` mirrors; heading/list/table/code-span
  counts came out 11/49/14/7 on both sides.
- Round 2 returned full replacement bodies for the six `docs/13` files; counts were 10/30/24/13,
  9/29/13/22 and 6/21/7/21 on both sides of each pair.
- Round 3 returned eight `document_metadata` blocks. The block shape was corrected twice against the
  live gate: `usage_status` / `modification_status` belong under `lifecycle`, and a mirror pair with no
  non-mirror authoritative counterpart must declare `source: NO_AUTHORITATIVE_SOURCE` plus a
  `source_absence_reason` and list each other. All eight blocks stayed `Draft` / `Unverified` /
  `Non-Canonical`; no `Approved` claim was fabricated, and the FTS5 ADR keeps its bounded
  `ACCEPTED — BOUNDED INITIAL-RELEASE DECISION` prose while its metadata says `Draft`, with the
  difference flagged for an Owner ruling.
- The session produced no code, no governance script, no CI configuration and no gate exemption.

## Verification boundary

Local gates on the exact head `e60d2058ad536955d00175bff16225a40f375c8c`:

- `python -X utf8 scripts/check_bilingual_docs.py` → `Bilingual documentation and prompt-library gate: PASS (13 changed paths inspected).`
  `(exemptions: 22; this is a structural gate only, semantic parity requires independent review)`
  Exit 0.
- `python -X utf8 scripts/check_document_management.py --require-changed origin/main` →
  `PASS (incremental): no GOV-DOC-002 violations; 1533 classified, 122 unclassified`
  Exit 0.
- `python -X utf8 scripts/ci/check_markdown_link_integrity.py --tree HEAD` →
  `Markdown link integrity: PASS (4 pre-existing dangling references)`
  Exit 0.

The bilingual gate inspected 13 changed paths because the AID-2027-021 prompt-library files are included in its changed-path inspection. The eight documentation files remain unchanged in the delta to this head. The structural gate does not establish semantic translation parity; independent review remains necessary.

Static document consistency is not runtime conformance. RT-01 through RT-20 have not been executed or passed by this documentation work. Runtime conformance has not been verified. This record does not claim that any unmeasured implementation gate passed or that Owner acceptance was granted.
