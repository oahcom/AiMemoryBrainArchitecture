---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-833/prompt-v1.md"
        - "14-ai-development/work-items/AID-2026-833/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-833 — Session Evidence

## Session role / use case

Implementation authoring for one CI script fix: a subagent session (opencode 2.4,
Windows PowerShell) spawn by a coordinator session, executing a task brief that
carries an Owner ruling on the `base_tree_entries()` fallback. The session reads
and writes this repository only; the claim for the id is performed with the
fixed tool itself.

## Actual AI input

The task brief, recorded verbatim as `prompt-v1.md` (SHA-256
`b56e898a9b52449f5d6ecf11fb03e5499e8f86ea4e0c6928c7e6ba963675bce9`, 4423 bytes).
Its operative paragraphs:

```
## Owner 裁决
**Q1 = B**：给 `scripts/ci/claim_work_item_id.py` 的 `base_tree_entries()` 加**本地 Git 兜底**——REST 读取失败时改用
`git ls-tree -r --name-only <base_sha>`；必须校验目标 commit/tree 对象存在，取不到本地对象时**明确失败**，
不得返回不完整结果或静默跳过文件。`_blob_text()` 仍可用 REST，但读取失败必须明确报错，不能把截断内容当完整 blob。
```

and the reproduced failure:

```
http.client.IncompleteRead: IncompleteRead(981463 bytes read, 28940 more expected)
```

A later supplemental ruling asked for the gzip/`Content-Length` lead to be
recorded in the pull request as an unverified hypothesis. The original ruling
file named in the brief (`reply-6b0ce1c9-131131.md`) was not provided to this
session, so its text cannot be quoted directly: NOT_AVAILABLE.

## AI-visible output

Commands run in this session and their observed verdicts:

```
python -X utf8 -m unittest test_claim_work_item_id.TreeFallbackTests -v
Ran 4 tests ... OK

python -X utf8 -m unittest discover -s scripts/ci -p "test_claim_work_item_id.py"
Ran 74 tests ... FAILED (failures=1, errors=1)   # both pre-existing on origin/main

python -X utf8 scripts/ci/check_test_reachability.py
Test reachability: 127 test files, 127 reachable, 0 unreachable

python scripts/ci/claim_work_item.py --id AID-2026-833 --pull-request 2189
CLAIMED AID-2026-833; A authority; B projection updated      # exit 0
```

The claim line is the bootstrap proof: the preflight read the base tree through
the new fallback and the create-only ref decided ownership.

来源：实际下发给子代理的任务书；ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE。

`prompt-v1.md` 是那份任务书的逐字副本，未润色。任务书引用的
`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-131131.md`
没有随包提供，因此原始裁决文本无法在本仓库内独立核验。

## Decision

`base_tree_entries()` keeps the REST read as the primary path and adds a local
fallback: when the REST read of the base commit or of the recursive tree fails
for any reason (HTTP status, `truncated: true`, or a body that stops mid-read
and surfaces as `ApiError`), the function reads the same tree from the local
object database with `git ls-tree -r <base_sha>`.

The fallback is complete or it fails:

- `git cat-file -e <base_sha>^{commit}` must succeed; otherwise `ApiError`
  says the commit is not present locally and the claim stops. No empty dict,
  no partial listing, no silently skipped file.
- `git ls-tree -r` runs in the repository root (`os.getcwd()` by default,
  injectable for tests) and its non-zero exit is an `ApiError`.

`_blob_text()` still reads through REST, but a body that is not
base64-encoded, or that does not decode as base64, is now an `ApiError`
instead of being decoded as a shorter blob. The transport layer converts
`http.client.IncompleteRead` and an incomplete JSON body into `ApiError`, so
the truncation that caused the outage can never be mistaken for a short,
valid answer.

Claim semantics are untouched: validation, the create-only ref, the record
text from `render_record()`, ref naming, exit codes and the candidate cleanup
all keep their behavior.

## Failure Being Fixed

```
File "scripts/ci/claim_work_item_id.py", line 344, in base_tree_entries
  status, data = api.call("GET", api.repo_path(f"/git/trees/{tree_sha}?recursive=1"))
http.client.IncompleteRead: IncompleteRead(981463 bytes read, 28940 more expected)
```

6/6 attempts, with quota to spare (core 938 / graphql 4964). `api.call()`
caught `URLError`, `TimeoutError` and `OSError` but not
`http.client.HTTPException`, so the read failure escaped the tool's own error
path entirely.

## Diff

| File | Change |
|---|---:|
| `scripts/ci/claim_work_item_id.py` | +92 / -9 |
| `scripts/ci/test_claim_work_item_id.py` | +118 / -0 |
| work-item documents | new |

Function level:

- `GitHub.call` — read inside the guarded block, `http.client.HTTPException`
  added to the transport error set, incomplete JSON body raised as `ApiError`.
- `_remote_tree_entries` — the previous `base_tree_entries` body, unchanged in
  behavior.
- `_local_tree_entries` — new: `cat-file -e` precondition, `ls-tree -r -z`,
  blob entries only.
- `base_tree_entries` — new `repo_root` parameter, REST first, local fallback,
  both failures reported together.
- `_blob_text` — encoding must be base64, content whitespace-stripped and
  decoded with `validate=True`, failure raised.

Nothing else in `scripts/ci/` was changed.

## Tests

New class `TreeFallbackTests` in `scripts/ci/test_claim_work_item_id.py`,
using the existing `FakeApi` and `GitFixture` fixtures and no new dependency:

| Test | Asserts |
|---|---|
| `test_unreadable_rest_tree_falls_back_to_a_complete_local_tree` | truncated body and 502 commit read both yield the full local listing, with blob SHAs equal to `git rev-parse <base>:<path>` |
| `test_missing_local_object_fails_instead_of_returning_an_empty_tree` | absent commit raises `ApiError` naming the local repository |
| `test_a_body_that_stops_mid_read_is_an_error_not_a_tree` | `IncompleteRead` becomes `ApiError` |
| `test_blob_content_is_never_accepted_as_a_partial_body` | `encoding: none` and invalid base64 both raise `ApiError` |

### Commands and results

```
python -X utf8 -m unittest discover -s scripts/ci -p "test_claim_work_item_id.py"
Ran 74 tests in 151.509s
FAILED (failures=1, errors=1)
```

The two failures are pre-existing on `origin/main` at `4ea14b19` and were
reproduced there with this change stashed:

- `WorkflowTests.test_required_wiring` — asserts against
  `.github/workflows/architecture-consistency.yml`, a file that no longer
  exists after the workflow split.
- `TreeOccupancyTests.test_updating_existing_claimed_manifest_does_not_trigger_tree_mismatch`
  — checker/ledger fixture drift, unrelated to the tree read.

```
python -X utf8 scripts/ci/check_test_reachability.py
Test reachability: 127 test files, 127 reachable, 0 unreachable
Gate wiring: 41 gate scripts, 2 unwired, 2 baselined
```

No workflow edit was needed: `.github/workflows/work-item-id-claim.yml`
names `scripts/ci/test_claim_work_item_id.py` by path, so tests added to that
file are already reachable.

The task's stated command `python -X utf8 -m pytest scripts/ci/tests -k claim -q`
collects nothing: this repository's claim tests live at
`scripts/ci/test_claim_work_item_id.py` (unittest style), and
`scripts/ci/tests/` holds only two unrelated pytest files. The real suite was
run with unittest discover, as above.

## Bootstrap Claim

The claim for this work item is performed with the fixed tool itself
(`claim_work_item.py --id AID-2026-833 --pull-request <PR>`). Success there is
the self-bootstrapping proof: the preflight reads the base tree, the REST body
truncates, the local fallback answers with the complete listing, and the
create-only ref decides ownership.

## Root-cause Hypothesis (unverified)

有一条旁证：`AID-2026-824` 的 claim 是用临时副本跑通的，唯一改动是给请求头加
`Accept-Encoding: gzip`（零逻辑改动）。这说明截断很可能是**未声明压缩、按
`Content-Length` 读原始字节**的协议层问题，而非链路容量限制——与"多次稳定截断、
改号重试偶尔成功"两个观察都吻合。

**状态：待验证。** 本轮没有抓包、没有比对响应头与体长度，也没有因此改动执行层。
该假设无法解释全部观察（`Accept-Encoding` 未声明时服务端本不应压缩；若为压缩层
问题，失败通常出现在解码阶段而不是 `read()`）。本 work item 的修复**不依赖**该假设：
REST 读取失败的任一来源都会落到本地对象库，本地对象缺失即明确失败。补齐 gzip /
`Content-Length` 这一层属于另一个改动。

## Residual Risks

- A shallow or partial local clone has no base commit, so the fallback fails
  loudly. The claim runs from a full checkout; a CI runner with
  `fetch-depth: 0` is the expected environment.
- The fallback trusts the local object database as the tree source when REST
  fails. It answers for the same `base_sha`, and a commit SHA is content
  addressed, so a substituted local object would be a different SHA.
- `pytest scripts/ci/tests -k claim` remains a no-op selector in this
  repository; that is a property of the test layout, not of this change.

## Final Disposition

**IMPLEMENTED, TESTED, NOT MERGED**
