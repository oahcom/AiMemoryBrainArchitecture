# Session evidence — AID-2026-411

- Work Item: AID-2026-411
- Role: IMPLEMENTER
- Implementing session: `6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8`
- Related Issue: #1521
- Base commit: `15fb2013c2dcf4a3ea8fdd6b301197de3b50cbb8`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-411/prompt-v1.md`
  (4464 bytes, SHA-256 `abb8407c8dee1d6fae7a2a9e0198253771745e319060376497ab632385dfe6f9`)
- Prompt provenance: NOT_VERIFIED

## What the session did

1. Measured derivability for the next `#1521` batch on `main` `15fb2013c`: 73 OPEN
   `top_level.date.required` findings, 71 manifests with exactly one first-add
   commit, 2 without any (`AID-2026-047`, `AID-2026-092`), none with more than
   one.
2. Sent the measurement and the tool gap to the Owner session
   (`6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8`, prompt 112) because
   `scripts/ci/apply_manifest_proposals.py` authorized only
   `replace_top_level_key` for `documentation` and `set_nested_key` for three
   `implementation` children, so a missing top-level key could not be written
   without a whole-file re-render.
3. Received the Owner ruling reproduced in `prompt-v1.md`'s answer: approve the
   71-record `/date` batch, require the tool change and the data migration to be
   separate pull requests, require this Work Item record, and require
   `merge_method: merge` for later `#1521` batches.
4. Implemented the ruling verbatim in `scripts/ci/apply_manifest_proposals.py`
   and `scripts/ci/autofill_work_item_manifests.py`, with the regression tests
   the ruling listed.

## Local results at registration time

```text
$ python -m pytest -q scripts/test_apply_manifest_proposals.py
60 passed

$ python -m pytest -q scripts/test_autofill_work_item_manifests.py
12 passed
```

## What is not asserted

- No CI result is claimed. `implementation.ci_status` is `NOT_RUN`.
- No merge, independent review, or Owner acceptance is asserted.
- No existing manifest and no ledger entry is modified by this change; the 71
  `/date` insertions are the next pull request, and `AID-2026-047` and
  `AID-2026-092` stay OPEN.
