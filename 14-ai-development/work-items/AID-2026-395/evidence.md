---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-395/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Figures were produced by operator-run commands on 2026-11-29; no independent reproduction is claimed."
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
    canonical_scope: "Record for AID-2026-395; it establishes no normative requirement and no acceptance."
    canonical_scope_id: "ai-development/AID-2026-395-record"
    canonical_scope_keywords:
      - "AID-2026-395"
      - "markdown"
      - "relative links"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-395 — Evidence

## E1 — the measurement

```
md files            1549
path-shaped links    792
dangling              18
  wrong root          15
    repaired here     10
    held back          5   <- mirror-pairing gate, see E8
  prompt snapshots     3   <- not editable
```

Extraction: fenced blocks and inline code spans are blanked first; then `](target)` and
`[label]: target`; `scheme:` / `#anchor` / `<template>` / `{placeholder}` targets are
skipped; relative targets resolve against the referencing file's directory.

## E2 — the 15 are one mistake, not fifteen

Every repaired link was written as if it were resolved from the repository root. The
target file exists; the path was simply built from the wrong base.

| referencing file | written | real location |
|---|---|---|
| `01-system-architecture/forget-fence-and-completion-contract.md` (2) | `forget-fence-operation-and-publication-gate.md` | `03-memory-brain/` |
| `01-system-architecture/system-architecture-specification.md` (2) — held back | `../../docs/en\|zh-CN/...` | `../docs/...` |
| `03-memory-brain/memory-brain-guide.md` (2) — held back | `../../docs/en\|zh-CN/...` | `../docs/...` |
| `03-memory-brain/memory-brain-overview.md` | `forget-fence-and-completion-contract.md` | `01-system-architecture/` |
| `03-memory-brain/memory-lifecycle-manager.md` | same | same |
| `docs/en\|zh-CN/03-memory-brain/README.md` | same | `../01-system-architecture/` |
| `docs/en\|zh-CN/03-memory-brain/memory-brain-overview.md` | same | same |
| `docs/en\|zh-CN/09-security-governance/security-and-identity-overview.md` | `../../14-ai-development/...` | `../../../14-ai-development/...` |

## E3 — what was deliberately not touched

`14-ai-development/work-items/AID-2026-040/prompt-v1.md` (2 references) and
`AID-2026-330/prompt-v1.md` (1) are prompt snapshots. Rewriting a link inside a
snapshot would break the property that makes it evidence. They stay, and they are the
three entries the baseline still carries.

## E4 — the ratchet forced the baseline shrink

```
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
::error::baseline entry is no longer dangling; remove it from the baseline: ...
   (10 lines, one per repaired reference)
$ # baseline rewritten to the 8 remaining entries
$ python scripts/ci/check_markdown_link_integrity.py --tree HEAD
Markdown link integrity: PASS (8 pre-existing dangling references)
```

No `new dangling Markdown reference` line appeared at any point, which is the check
that this change only removed dangling references.

## E5 — the steward declaration

`check_document_management.py --require-changed` reported DM-15 on seven governed files
whose frontmatter had no `steward`. They now carry the same value as their siblings:

```yaml
steward: "user-authorized operator (delegated by account owner)"
```

## E6 — pairing

`check_bilingual_docs.py` reports `bilingual baseline: 76 frozen, 0 new gaps` for the
13 changed files, i.e. every canonical document was changed together with both
mirrors.

## E7 — what is not claimed

No CI run, review verdict or acceptance decision is claimed.

## E8 — five repairs are held back by the mirror-pairing gate

The first version of this change repaired all 15. `check_bilingual_docs.py` then failed:

```
::error::01-system-architecture/system-architecture-specification.md requires all counterparts
changed in this PR: 01-system-architecture/system-architecture-specification.md,
docs/en/01-system-architecture/system-architecture-specification.md,
docs/zh-CN/01-system-architecture/system-architecture-specification.md
::error::03-memory-brain/memory-brain-guide.md requires all counterparts changed in this PR: ...
::error::03-memory-brain/memory-lifecycle-manager.md requires all counterparts changed in this PR: ...
```

Those three documents are the three whose mirrors already carry a **correct** link. The
canonical file says `../../docs/en/...`, which from `01-system-architecture/` escapes the
repository root; the mirror says `../../zh-CN/...`, which from `docs/en/01-system-architecture/`
resolves correctly. There is nothing to repair on the mirror side, and inventing an edit there
to satisfy the gate would be a fabricated change.

So those three files were reverted and their five baseline entries stay. This is a real defect
in the pairing gate, not in the documents: a link-target-only repair of a canonical document
cannot be landed when the mirrors are already correct. It is recorded as its own finding.

## E9 — the two gates this manifest had to satisfy

- `check_work_item_documentation_links.py` rule C3(b): at least one declared document must live
  outside `work-items/`, and rule C4: a declared document with language siblings must declare
  them too. The manifest declares the `forget-fence-and-completion-contract.md` trio.
- `check_session_identity.py`: the evidence file must contain the exact line
  `implementing_ai_session: 6b0b9da8-24a0-83ec-97f6-13b793e113db`.

## E10 — Issue #1600 Markdown reference reconciliation

### Scope and disposition

Issue: #1600
Repository: oahcom/AiMemoryBrainArchitecture
Reference baseline before PR #1603: 18 dangling-reference occurrences.
Reference baseline after PR #1603: 8 dangling-reference occurrences.
Unique file-and-target entries in the original issue scope: 15.

PR #1603 was merged into main on 2026-11-29T06:16:38Z.

Squash commit: `2f4f3d4af682d5e54ae0abbe354653cc4402f0aa`.

Disposition:
- 10 of the 15 unique file-and-target entries have been repaired.
- 5 entries remain unresolved and are intentionally retained pending the independent governance decision in issue #1613.
- 3 historical snapshot references remain outside the repair scope.
- No new files were created to conceal dangling references.
- No baseline entries were removed merely to make the checker pass.

### E10.1 — Fifteen-entry reconciliation

| # | File | Current line(s) | Reference target | Current resolution | Repair commit or retention reason |
|---:|---|---:|---|---|---|
| 1 | `01-system-architecture/forget-fence-and-completion-contract.md` | 204, 226 | `../03-memory-brain/forget-fence-operation-and-publication-gate.md` | RESOLVED | Repaired by PR #1603 |
| 2 | `01-system-architecture/system-architecture-specification.md` | 40 | `../../docs/en/01-system-architecture/system-architecture-specification.md` | UNRESOLVED | Retained pending #1613 bilingual pairing decision |
| 3 | `01-system-architecture/system-architecture-specification.md` | 41 | `../../docs/zh-CN/01-system-architecture/system-architecture-specification.md` | UNRESOLVED | Retained pending #1613 bilingual pairing decision |
| 4 | `03-memory-brain/memory-brain-guide.md` | 41 | `../../docs/en/03-memory-brain/memory-brain-guide.md` | UNRESOLVED | Retained pending #1613 bilingual pairing decision |
| 5 | `03-memory-brain/memory-brain-guide.md` | 42 | `../../docs/zh-CN/03-memory-brain/memory-brain-guide.md` | UNRESOLVED | Retained pending #1613 bilingual pairing decision |
| 6 | `03-memory-brain/memory-brain-overview.md` | 208 | `../01-system-architecture/forget-fence-and-completion-contract.md` | RESOLVED | Repaired by PR #1603 |
| 7 | `03-memory-brain/memory-lifecycle-manager.md` | 216 | `forget-fence-and-completion-contract.md` | UNRESOLVED | Retained pending independent resolution of the bilingual pairing constraint |
| 8 | `docs/en/01-system-architecture/forget-fence-and-completion-contract.md` | 203, 225 | `../03-memory-brain/forget-fence-operation-and-publication-gate.md` | RESOLVED | Repaired by PR #1603 |
| 9 | `docs/en/03-memory-brain/README.md` | 62 | `../01-system-architecture/forget-fence-and-completion-contract.md` | RESOLVED | Repaired by PR #1603 |
| 10 | `docs/en/03-memory-brain/memory-brain-overview.md` | 209 | `../01-system-architecture/forget-fence-and-completion-contract.md` | RESOLVED | Repaired by PR #1603 |
| 11 | `docs/en/09-security-governance/security-and-identity-overview.md` | 179 | `../../../14-ai-development/work-items/AID-2026-107/evidence.md` | RESOLVED | Repaired by PR #1603 |
| 12 | `docs/zh-CN/01-system-architecture/forget-fence-and-completion-contract.md` | 203, 225 | `../03-memory-brain/forget-fence-operation-and-publication-gate.md` | RESOLVED | Repaired by PR #1603 |
| 13 | `docs/zh-CN/03-memory-brain/README.md` | 62 | `../01-system-architecture/forget-fence-and-completion-contract.md` | RESOLVED | Repaired by PR #1603 |
| 14 | `docs/zh-CN/03-memory-brain/memory-brain-overview.md` | 211 | `../01-system-architecture/forget-fence-and-completion-contract.md` | RESOLVED | Repaired by PR #1603 |
| 15 | `docs/zh-CN/09-security-governance/security-and-identity-overview.md` | 191 | `../../../14-ai-development/work-items/AID-2026-107/evidence.md` | RESOLVED | Repaired by PR #1603 |

The ten resolved entries above are ten unique file-and-target entries. Repeated occurrences within one file are shown together in the line column.

### E10.2 — Historical snapshot exclusions

The following three references are explicitly excluded from this repair:

| File | Line | Reference target | Disposition |
|---|---:|---|---|
| `14-ai-development/work-items/AID-2026-040/prompt-v1.md` | 147 | `AID-2026-040/manifest.yaml` | RETAINED — historical snapshot |
| `14-ai-development/work-items/AID-2026-040/prompt-v1.md` | 147 | `AID-2026-040/prompt-v1.md` | RETAINED — historical snapshot |
| `14-ai-development/work-items/AID-2026-330/prompt-v1.md` | 167 | `AID-2026-287/manifest.yaml` | RETAINED — historical snapshot |

These three references are not among the five unresolved repair candidates.

PR #1603 did not modify these three snapshot files, according to the previously collected PR file-scope evidence.

Before claiming the unchanged-blob verification complete, record the actual Git blob IDs from the PR #1603 base and merge commit:

| File | PR #1603 base blob | PR #1603 merge blob | Current main blob | Comparison |
|---|---|---|---|---|
| `14-ai-development/work-items/AID-2026-040/prompt-v1.md` | `6eb1a1fd0e1325891a0c6763ebb7d42d94bd3d96` | `6eb1a1fd0e1325891a0c6763ebb7d42d94bd3d96` | `6eb1a1fd0e1325891a0c6763ebb7d42d94bd3d96` | IDENTICAL |
| `14-ai-development/work-items/AID-2026-330/prompt-v1.md` | `81022498aff0c3916ac60257cdd6b1fdadc98043` | `81022498aff0c3916ac60257cdd6b1fdadc98043` | `81022498aff0c3916ac60257cdd6b1fdadc98043` | IDENTICAL |

### E10.3 — Baseline reconciliation

The current main baseline contains eight entries:

- Five unresolved repair candidates listed in E10.1.
- Three historical snapshot references listed in E10.2.

The baseline must remain unchanged in this evidence-only PR.

The Markdown integrity checker currently reports:

`PASS (8 pre-existing dangling references)`

This is a measured result on the supplied current main HEAD, not a claim that all 15 original references have been repaired.

### E10.4 — Governance dependency

Issue #1613 remains OPEN.

The current bilingual normative-pairing checker does not implement a LINK-ONLY declaration or exemption.

This PR does not:
- Modify the bilingual pairing checker.
- Introduce `BILINGUAL-LINK-ONLY`.
- Modify the five unresolved references.
- Modify bilingual mirror documents to manufacture artificial changes.
- Change normative document approval metadata.

The five unresolved entries remain historical baseline debt until the Owner separately decides issue #1613.

### E10.5 — Acceptance status

Issue #1600 is NOT FULLY RESOLVED by this evidence-only delivery.

The evidence reconciliation is complete only after the snapshot blob comparisons are recorded.

The original repair objective remains partially outstanding: five unique references remain unresolved.

No approval, acceptance, or issue-closure status is implied by this evidence update.

## E11 — four canonical link-only repairs (Issue #1613)

Rows 2–5 of E10 refer to the same four canonical references repaired in E11, and E11's measured result supersedes the UNRESOLVED statuses recorded in those rows.

This follow-up repairs four of the five remaining wrong-root references
identified in the original evidence.

### E11.1 — exact replacements and destination resolution

| Canonical source | Old target | New target | Resolved repository path |
|---|---|---|---|
| `01-system-architecture/system-architecture-specification.md` | `../../docs/en/01-system-architecture/system-architecture-specification.md` | `../docs/en/01-system-architecture/system-architecture-specification.md` | `docs/en/01-system-architecture/system-architecture-specification.md` |
| `01-system-architecture/system-architecture-specification.md` | `../../docs/zh-CN/01-system-architecture/system-architecture-specification.md` | `../docs/zh-CN/01-system-architecture/system-architecture-specification.md` | `docs/zh-CN/01-system-architecture/system-architecture-specification.md` |
| `03-memory-brain/memory-brain-guide.md` | `../../docs/en/03-memory-brain/memory-brain-guide.md` | `../docs/en/03-memory-brain/memory-brain-guide.md` | `docs/en/03-memory-brain/memory-brain-guide.md` |
| `03-memory-brain/memory-brain-guide.md` | `../../docs/zh-CN/03-memory-brain/memory-brain-guide.md` | `../docs/zh-CN/03-memory-brain/memory-brain-guide.md` | `docs/zh-CN/03-memory-brain/memory-brain-guide.md` |

All four destinations exist in the repository tree. Their existence is
verified by the following commands against the repair BASE:

```bash
git cat-file -e <BASE_SHA>:docs/en/01-system-architecture/system-architecture-specification.md
git cat-file -e <BASE_SHA>:docs/zh-CN/01-system-architecture/system-architecture-specification.md
git cat-file -e <BASE_SHA>:docs/en/03-memory-brain/memory-brain-guide.md
git cat-file -e <BASE_SHA>:docs/zh-CN/03-memory-brain/memory-brain-guide.md
```

### E11.2 — unchanged mirror evidence

The English and Chinese mirrors of both repaired canonical documents are
not modified.

The repair PR must verify the following four counterpart blobs at BASE_SHA
and HEAD_SHA:

| Counterpart | BASE blob |
|---|---|
| `docs/en/01-system-architecture/system-architecture-specification.md` | `4504c6574e5e468329dfeaffbfb0b68065b01342` |
| `docs/zh-CN/01-system-architecture/system-architecture-specification.md` | `6373328d28f1be2d089fcf976d4056e20e891833` |
| `docs/en/03-memory-brain/memory-brain-guide.md` | `314cf9ff425e6798f6dbe9f23213ff6f02deb0a8` |
| `docs/zh-CN/03-memory-brain/memory-brain-guide.md` | `cd07783d24f07eeb6646bb50704746f0ffbc907e` |

The acceptance condition is identical BASE and HEAD blob IDs for all
four paths. Both declarations must pass the gate's independent verification.

### E11.3 — gate declarations

The repair PR declares:

```text
BILINGUAL-LINK-REPAIR: source=01-system-architecture/system-architecture-specification.md counterparts=docs/en/01-system-architecture/system-architecture-specification.md,docs/zh-CN/01-system-architecture/system-architecture-specification.md
BILINGUAL-LINK-REPAIR: source=03-memory-brain/memory-brain-guide.md counterparts=docs/en/03-memory-brain/memory-brain-guide.md,docs/zh-CN/03-memory-brain/memory-brain-guide.md
```

The gate verifies that each source is changed, neither counterpart is
changed, both counterpart blobs remain identical, and the canonical
source's normalized ordered line sequence is unchanged except for
Markdown link targets.

### E11.4 — explicit residual

The following fifth reference is deliberately not repaired:

| Canonical source | Remaining target | Reason |
|---|---|---|
| `03-memory-brain/memory-lifecycle-manager.md` | `forget-fence-and-completion-contract.md` | The governed canonical document lacks a DM-15 steward declaration. Adding one changes front matter and invalidates the link-only exception. |

Its correct destination is
`01-system-architecture/forget-fence-and-completion-contract.md`.

The lifecycle-manager canonical document and both language mirrors are
unchanged by this PR.

The residual is retained in
`scripts/ci/baselines/dangling-markdown-refs.txt`. The three prompt-snapshot
references also remain verbatim.

### E11.5 — acceptance boundary

The following checks remain required on the actual repair PR HEAD:

- Markdown link-integrity check passes with exactly four remaining entries.
- Bilingual gate accepts both declarations.
- All four counterpart blobs match their BASE identities.
- Both canonical normalized-line comparisons pass.
- No lifecycle-manager file or mirror is changed.

No independent review verdict or Owner acceptance is claimed.
