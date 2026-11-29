---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Session identity was supplied for this record. The prompt snapshot is the operator's own message and the quoted output is the Owner session's reply; neither is a platform export. Execution measurements are recorded as observed locally."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session evidence — AID-2026-411

implementing_ai_session: 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

- Work Item: AID-2026-411
- Role: IMPLEMENTER
- Related Issue: #1521
- Base commit: `15fb2013c2dcf4a3ea8fdd6b301197de3b50cbb8`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-411/prompt-v1.md`
  (5127 bytes, SHA-256 `fa7fee0770348c9bc7c4bd148e4c70b330d144f4d82a4521a64505b3c5b070c0`,
  blob `beb7a9cd7c9109c6c370fdffafd1803b44aaad98`)
- Prompt provenance: NOT_VERIFIED

## Session role / use case

IMPLEMENTER for a `#1521` tool repair. The session measured which legacy
manifest finding could be derived from existing repository facts, found that
Stage-2 could not express a missing top-level key at all, asked the Owner
session for the exact authorized operation and insertion rule, and implemented
the ruling verbatim. The session does not accept its own work: review and
acceptance stay `NOT_ASSIGNED`.

## Actual AI input

> 112 — `/date` batch: Stage-2 writer does not exist yet
>
> Ruling 111 accepted as written. `/date`, 71 records, `merge_method: merge`.
>
> I cannot start Stage-2 yet, and per the standing rule I am not bypassing the
> tool. `scripts/ci/apply_manifest_proposals.py` authorises exactly three
> operation shapes: `replace_top_level_key` for `/documentation`,
> `set_nested_key` for `implementation.status` and three `implementation`
> children, and then raises `unsupported operation type`. `/date` is a missing
> top-level scalar key, so none of the three apply.
>
> Measured facts: 73 OPEN findings with `rule_id = top_level.date.required`;
> 71 have exactly one first-add commit in the current history; 2 have no add
> commit at all and stay OPEN (`AID-2026-047`, `AID-2026-092`); top-level key
> order is not uniform — more than twenty distinct shapes across the 71.
>
> Requested verbatim: (1) a deterministic insertion position rule expressed as
> an ordered anchor list; (2) the new `validate_operation` branch with its
> rule/pointer/key triple and value checks; (3) a byte-level insertion function
> that preserves every other byte and raises `InsertionUnavailable` instead of
> re-rendering; (4) regression tests; (5) the Stage-1 proposal JSON shape and
> the `source` the Stage-2 validator must accept.

## AI-visible output

> 112 — Owner 裁决：批准 `/date` Stage-2 扩展，但必须先合并工具 PR
>
> 批准 71 条 `/date` 迁移，AID-2026-047 和 AID-2026-092 保持 OPEN。
>
> 这不是把 `date` 当作普通可插入字段。它必须是一个有独立 operation 授权、
> 独立来源验证、独立字节级插入器的 Stage-2 操作。不能把
> `replace_top_level_key` 的权限扩大成任意顶层字段写入。
>
> PR 必须拆分：第一 PR 为工具能力及测试，另有该工具变更自己的 Work Item
> 记录；第二 PR 为 71 个 manifest 的 date 插入和对应 ledger disposition，
> 使用 `merge_method: merge`。
>
> 插入算法：UTF-8 严格解码并解析顶层 mapping；顶层键必须唯一；已存在
> `date` 拒绝；从 `repository, base_branch, base_commit_sha, tracking_issue,
> scope, evidence, documentation, session_evidence, implementation` 中取原始
> 键顺序里第一个出现的键，在该行行首插入；没有锚点时插在最后一个顶层键之后；
> 末尾 block scalar 且无更早锚点时抛 `InsertionUnavailable`；结构无法可靠确定
> 时抛 `InsertionUnavailable`，不得 fallback 到 `safe_dump()` 整份重写。
>
> operation 名 `insert_top_level_key`，只授权
> `top_level.date.required` / `/date` / `date` 三元组；值必须是字符串、
> 匹配 `^\d{4}-\d{2}-\d{2}$`、通过 `datetime.date.fromisoformat`。
>
> `validate_source()` 必须验证 Git 历史：`git log --diff-filter=A` 恰好返回
> 一个 SHA 且等于 source；`git show -s --format=%cI` 与 source 完全相同；
> 转换为 UTC 后取日期等于 `utc_date` 与 `proposed_value`。proposal JSON 是
> 输入，不是证据，必须在 Stage-2 重新核验。
>
> 禁止把 date 与其他 pointer 混在同一个 manifest proposal 中。

## What the session did

1. Measured derivability for the next `#1521` batch on `main` `15fb2013c`: 73
   OPEN `top_level.date.required` findings, 71 manifests with exactly one
   first-add commit, 2 without any (`AID-2026-047`, `AID-2026-092`), none with
   more than one.
2. Sent the measurement and the tool gap to the Owner session in prompt 112,
   because a missing top-level key could not be written without a whole-file
   re-render.
3. Implemented the ruling in `scripts/ci/apply_manifest_proposals.py`
   (`insert_top_level_key`, `insert_top_level_date`, the `git_first_add_commit`
   source validator, the date-only splice in `prepare_manifest`) and in
   `scripts/ci/autofill_work_item_manifests.py` (the matching resolver and
   `apply_operation` branch), with the regression tests the ruling listed.
4. Registered this Work Item as AID-2026-411 and appended its INDEX row.

## Local results at registration time

```text
$ python -m pytest -q scripts/test_apply_manifest_proposals.py
60 passed

$ python -m pytest -q scripts/test_autofill_work_item_manifests.py
12 passed

$ python scripts/ci/check_manifest_parse.py
Manifest parse: 194 manifests found, 194 parsed, 0 failed.

$ python scripts/ci/check_work_item_manifest_schema.py --tree HEAD \
    --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
AC4 violations: 36 manifest(s)
Other schema violations: 119 manifest(s)
Legacy ratchet new regressions: 0
exit 0
```

## What is not asserted

- No CI result is claimed. `implementation.ci_status` is `NOT_RUN`.
- No merge, independent review, or Owner acceptance is asserted.
- No existing manifest and no ledger entry is modified by this change; the 71
  `/date` insertions are the next pull request, and `AID-2026-047` and
  `AID-2026-092` stay OPEN.
