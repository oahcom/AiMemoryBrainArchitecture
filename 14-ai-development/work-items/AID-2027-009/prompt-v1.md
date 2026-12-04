# AID-2027-009 Executed Prompt — Refresh stale Source revision pointers and pin the GOV-DOC-002 self-test count

Task as executed by the AI session, source-faithful summary of the coordinator's
instruction. The repository is based on `origin/main` at
`e71f89de11239c79d0e002896a125bc581fbad48`.

## Objective

Repair two data-registration reds on `main` in one PR, without touching any
checker's decision logic and without adding an exemption or widening a baseline.

1. `Repository hygiene (hard gate)` step `Verify source revision pointers`
   reports `POINTERS=52 STALE=28 DEREFERENCED=22 NON_BLOB_REFERENCE=2 BAD=30`
   (`scripts/check_source_revision_pointers.py`). Re-pin the stale records and
   repair the two records whose value is not a blob SHA.
2. `GOV-DOC-002 metadata checks` step 3 fails its own aggregate self-check:
   `FAIL: expected 421 executed and skipped cases, got 423`
   pin at `scripts/test_check_document_management.py:84`. `2f8b785e76` (#2712)
   added two `DM-15b` cases, so the pin is two behind the suite.

## Constraints stated by the coordinator

- Only the repository's own entry points may re-pin a pointer. If the checker
  has no `--write`/`--pin`/`--refresh` mode, update the recorded value in the
  script's own format.
- `NON_BLOB_REFERENCE` records must end up as real blob references. If the
  meaning cannot be preserved under the script's contract, stop and report.
- R2 is a one-line expectation change: `421 -> 423`. No edit to
  `scripts/check_document_management.py`.
- Verify with the same command each workflow runs; require `BAD=0` and exit 0.
- Work item `AID-2027-009`, its `INDEX.md` projection, and the two commits ship
  in one PR; no force push, no merge, no branch of another author touched.

## Observations recorded while executing

- `scripts/check_source_revision_pointers.py` has no write mode: it only scans
  with `git rev-parse HEAD:<linked path>` and compares. Re-pinning therefore
  used the script's own contract, `git rev-parse HEAD:<path>`, applied by a
  one-off script kept outside the repository.
- The two `NON_BLOB_REFERENCE` records are the bilingual
  `03-memory-brain/memory-brain-overview.md` pair, where a prose sentence about
  a retained historical blob sat in the `Source revision` slot and the paired
  `Source:` line used backticks instead of a Markdown link, so it could not
  resolve either. The historical blob is preserved on a new, non-pointer
  record; the live record now carries the current blob and a resolvable link.
