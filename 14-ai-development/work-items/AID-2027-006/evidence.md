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

# AID-2027-006 evidence

Every line below was produced by a command run in `D:\code\_aimb_gd` on the
branch head of `lane-gov/docmeta4`.

## Baseline, before any edit

```
python -X utf8 scripts/check_document_management.py
FAIL: 21 error(s)
```

- 20 x DM-10 `content changed after approved_version`, two findings per file,
  over ten documents.
- 1 x DM-14 `categorized_scopes 'historical-archive' baseline is stale: 3
  document(s) now match (14-ai-development/work-items/AID-2026-970/evidence.md,
  .../prompt-v1.md, .../session-evidence.md); 0 pinned path(s) no longer match`.
- exit 1.

## After the DM-10 status-field edits and the DM-14 re-pin

```
python -X utf8 scripts/check_document_management.py
INCOMPLETE: no rule violations in 1471 classified documents, but 128 governed
documents are still unclassified
```

exit 2 (INCOMPLETE: adoption backlog only, no rule violation). The census step
tolerates exit 2 and fails on any rule finding, so this is the step's pass state.

```
python -X utf8 scripts/check_document_management.py --pin
DM-14 re-pinned 3 scope(s) from 323 categorized document(s)
```

```
git diff -- 00-governance/document-scope-registry.yaml
+      - "14-ai-development/work-items/AID-2026-970/evidence.md"
+      - "14-ai-development/work-items/AID-2026-970/prompt-v1.md"
+      - "14-ai-development/work-items/AID-2026-970/session-evidence.md"
+3 -0
```

## Adjacent gates

```
python -X utf8 scripts/render_work_item_index.py --check
INDEX.md is up to date with 386 work-item directories          exit 0

python -X utf8 scripts/supersession_index.py --check
PASS: .governance/supersession-index.json matches the complete current governed
supersession relationship set (4 links)                        exit 0

cargo fmt --all -- --check                                     exit 0
```

## Self-test

```
python -X utf8 scripts/test_check_document_management.py
412/413;1 skipped
1 skipped, 1 registered of 13 allowed: T68c a real 0o000 directory is reported by path (integration)
FAIL: expected 415 executed and skipped cases, got 414 (413 executed, 1 skipped)
```

The same command on the pristine `origin/main` tree (working-tree changes
stashed) produces the identical `412/413;1 skipped` and the identical aggregate
failure, so the 415-vs-414 gap is a Windows platform count, not a regression from
this change. The Ubuntu CI job runs the same file and is the authority for the
step.
