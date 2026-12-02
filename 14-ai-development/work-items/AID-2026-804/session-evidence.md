---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

Registration record for the claim-blob local read. A single subagent session was
dispatched with the task book held verbatim in `prompt-v1.md`; the platform
recorded no AI session identity, so the session identity is `NOT_RECORDED` and
`session_reference_status` is `NOT_RECORDED`.

## Actual AI input

来源：实际下发给子代理的任务书（本目录 `prompt-v1.md`，逐字，含
"Windows PowerShell，禁止 WSL" 约束、已实测问题、指定修复、硬约束、五条测试、
验证命令、交付与回报格式）。其 SHA-256（`48daaa6c…d47dbe`，6035 字节）钉在
`manifest.yaml` 的 `prompt_sha256` / `prompt_bytes`，blob 为
`009b9189…5b02`。该任务书的父会话侧原始请求 NOT_AVAILABLE，本工作项不为此
声称任何 digest。

## AI-visible output

Two files differ from `origin/main` at `c7779b2a82`:

- `scripts/ci/claim_work_item_id.py` — new `_local_blob_text()`;
  `_blob_text()` now reads the local object database first and only falls back to
  `GET /git/blobs/{sha}`; `check_id_absent_from_tree()` takes an optional
  `repo_root` and threads it through the tree read and both blob reads
  (manifests and `INDEX.md`). The REST branch keeps its `encoding == "base64"`
  check, its `base64.b64decode(..., validate=True)` decode and all original error
  text.
- `scripts/ci/test_claim_work_item_id.py` — a `LocalBlobTests` class with the
  five required cases plus a counting `FakeApi` subclass.

Nothing under `crates/` is touched; no CLI argument, claim record field, ref name
or occupancy signal changes.

## Why the local read is the same answer

Git blobs are content-addressed: the object stored under `blob_sha` is the exact
byte sequence whose SHA-1 is that name, and `GET /git/blobs/{sha}` serves the
same bytes base64-encoded. The occupancy verdict consumes those bytes, so it does
not matter which side supplies them. A missing local object is an `ApiError` and
falls back to the remote read, which covers a checkout that never fetched the
base commit; if the remote read fails too, the error propagates and the claim
stops. A local failure is never turned into "the blob does not exist".

## Verification

`python -X utf8 -m pytest scripts/ci/test_claim_work_item_id.py -q -k
"LocalBlobTests or TreeFallbackTests or blob"`:

```
.........                                                                [100%]
9 passed, 74 deselected in 9.82s
```

`python -X utf8 -m pytest scripts/ci/ -k "claim" -q`:

```
202 passed, 2 failed, 1053 deselected in 450.87s (0:07:30)
```

Two failures are pre-existing on `origin/main` and reproduce on a pristine
detached worktree of `c7779b2a82`:
`TreeOccupancyTests::test_updating_existing_claimed_manifest_does_not_trigger_tree_mismatch`
(AID-2026-382 carrier fixture) and `WorkflowTests::test_required_wiring`
(`NameError: name 'Path' is not defined` in the test file itself).

`python -X utf8 scripts/ci/claim_work_item.py --help`: exits 0 and prints the
unchanged CLI (no argument was added or removed).

Real claim against this pull request (#2366):

```
$env:GITHUB_TOKEN=(Get-Content D:\code\_aimb\.ghtok -Raw).Trim()
python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-804 --pull-request 2366 --source-branch fix/2026-12-02-claim-local-blob-fallback --repository oahcom/AiMemoryBrainArchitecture
CLAIMED AID-2026-804; A authority; B projection updated
```

No `IncompleteRead`, no `RemoteDisconnected`, no 403. `api.call` counted on the same
base (`e8ab01deac9ae0ffeb7abd8ddfc6799aa0872042`): 353 manifests + `INDEX.md` = 354
blob reads before this change, **0** blob GETs after it; 5 HTTP calls for the whole
preflight (`resolve_base_commit` plus the two tree reads).

## Known uncovered items

- The REST blob path is still the only cover for a checkout that never fetched
  the base commit; it is exercised by the fallback test but not by a live
  `git cat-file` miss against GitHub.
- `api.call` traffic drops for blob reads only. The tree listing still tries REST
  first and falls back on failure, so a claim on a cold checkout still issues the
  tree requests.
- The two pre-existing test failures above are left untouched: they are not part
  of this change's surface and fixing them is a separate unit.
