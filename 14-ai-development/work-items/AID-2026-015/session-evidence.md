# Session evidence — AID-2026-015

## What this session did

Reproduced the DM-14 / index-membership deadlock introduced by #2681, then
implemented the Owner ruling (Q1=A, Q2=A1) as a single-path exception in
`scripts/check_document_management.py`.

## Reproduction (before the fix)

Same tree, two mutually exclusive outcomes:

```
# a new work-item directory without its INDEX row
python -X utf8 scripts/ci/check_repository_hygiene.py --base e71f89de... --head <repro>
EXIT=1
::error::index membership violation: directory present, no index entry:
14-ai-development/work-items/AID-2026-996
Work-item index membership version=2026-12-03.2 directories=415 linked=414

# the rendered row added, nothing else changed
python -X utf8 scripts/check_document_management.py --require-changed origin/main
EXIT=1
DM-14 historical-archive content is frozen:
14-ai-development/work-items/INDEX.md has Git status M
```

## The exception

`GENERATED_WORK_ITEM_INDEX` in `scripts/check_document_management.py` names
`14-ai-development/work-items/INDEX.md`; `historical_archive_change_errors`
skips only a `M` status on that exact path. Deletions, type changes, renames
and every other path under `work-items/**` still produce the freeze error.

The rendered index's consistency is held by the required step
`.github/workflows/document-management.yml:246-247`
("Verify the generated work-item index is current",
`python3 scripts/render_work_item_index.py --check`), and its membership by
`check_index_membership` in `scripts/ci/check_repository_hygiene.py`.

## Regression cases

`scripts/test_check_document_management.py`:

- DM14-P6: renderer-generated INDEX.md change → no DM-14 error, gate exit 0.
- DM14-P7: hand-edited row → `render_work_item_index.py --check` exit 1.
- DM14-P8: sibling human `work-items/*.md` edit → DM-14 still fires.
- DM14-P9: `directories == linked`, dropping a row is a membership violation.

## Verification (after the fix)

```
python -X utf8 scripts/check_document_management.py --require-changed origin/main   # 0
python -X utf8 scripts/ci/check_repository_hygiene.py --base e71f89de... --head HEAD # 0
python -X utf8 scripts/render_work_item_index.py --check                            # 0
python -X utf8 scripts/test_check_document_management.py                            # 0
```

## Boundaries

The renderer was not modified. Repository hygiene was not modified. The
`14-ai-development/work-items/**` scope was not exempted as a whole.
