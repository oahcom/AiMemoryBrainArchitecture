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

# Session evidence — AID-2026-969

## 1. What was observed before anything changed

`main` was fetched and inspected at `fee7bfbdb9` (2026-12-03). The two source
commits named by the request were read in full:

```text
7ca2e5c9a9  fix(governance): bind the V3 ruling approval to the commit that carries its text (AID-2026-985)
           14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md | 1 line
           approved_version.value: ec3472a654... -> a8cb09165f...

dfbc28553c  fix(governance): clear the three remaining GOV-DOC-002 failures on main (AID-2026-986)
           00-governance/document-scope-registry.yaml                    | 1 line
           documents: 259 -> 263
           14-ai-development/work-items/AID-2026-832/session-evidence.md | 1 line
           modification_status: Added -> Modified
```

Measured against `main` before editing, not assumed:

- `DM-10`: `ec3472a6540c1569ca692b5652378966c5aac965` is **not an ancestor of
  `main`** (`git merge-base --is-ancestor` exit 1). It was the pre-squash head
  of PR #2381, whose branch `pr/2381` no longer exists on `origin`
  (`git ls-remote origin refs/heads/pr/2381` returned nothing). The commit that
  actually carries the ruling text on `main` is
  `a8cb09165f79b89d29450dc9f158f390e8f171c0` (`docs(governance): land the Owner
  V3 ruling ADR ... (#2381)`), which **is** an ancestor. So the pin on `main`
  names a commit a fresh checkout cannot resolve: the live DM-10 defect.
- `DM-14`: `main` no longer stores a bare equality count. PR #2496 made the
  scope counts directional, and the current tree satisfies them
  (historical-archive 274 declared 265 as `minimum`; prompt-snapshot 16 = 16
  `minimum`; declared-backlog 22 = 22 `maximum`). The `259 -> 263` line from
  `dfbc28553c` targets a registry entry that `main` has since restructured
  away; re-applying it would be a regression, so it was dropped.
- `DM-02`: `main` already carries `modification_status: Modified` in
  `AID-2026-832/session-evidence.md` (fixed by #2472, which replaced every
  out-of-enum value), and `git grep Pending-Approval origin/main` returns
  nothing. Re-applying the line would be a no-op, so it was dropped.

## 2. What was changed

- `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`:
  `approved_version.value` `ec3472a6540c1569ca692b5652378966c5aac965` ->
  `a8cb09165f79b89d29450dc9f158f390e8f171c0`.
- `14-ai-development/work-items/AID-2026-969/` (this record) and its row in
  `14-ai-development/work-items/INDEX.md`.

Nothing else: no other registry line, no other AID manifest, no claim content
in the diff. `crates/**` untouched.

## 3. What was verified

```text
python -X utf8 scripts/check_document_management.py --require-changed <base>   exit 0
python -X utf8 scripts/test_check_document_management.py                       exit 0
cargo fmt --all -- --check                                                     exit 0
```

The DM-10 comparison the checker performs is body-only: between `a8cb09165f`
and `main` the ruling file differs in one metadata line (`approver`) and in
nothing else, so approval applicability stays honest.
