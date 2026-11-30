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
      last_verification_note: "Measurements were taken locally by the implementing session; the commit hashes and counts are reproducible from the branch. No CI verdict is asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session evidence — AID-2026-413

implementing_ai_session: 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

- Work Item: AID-2026-413
- Role: IMPLEMENTER
- Related Issue: #1521
- Base commit: `928be58a74d059fdaab177d4c931bbe5339531d1`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-413/prompt-v1.md`
  (3329 bytes, SHA-256 `f921b79a937a2d19c02712527f67ce62f95ab39bf49d91a1c12201aae3bbbbc6`,
  blob `22bc7466ad5df98c24aac63fcf5ee9b31d38f198`)
- Prompt provenance: NOT_VERIFIED

## Session role / use case

IMPLEMENTER for the data half of the `/date` migration that the Owner approved
on prompt 112. The session regenerated the Stage-1 proposals from the merged
tool, ran the Stage-2 dry run, applied the 71 splices, rebuilt the legacy
disposition ledger at the data commit, and verified that no other finding moved.
Review and acceptance stay `NOT_ASSIGNED`.

## Actual AI input

> 批准 71 条 `/date` 迁移，AID-2026-047 和 AID-2026-092 保持 OPEN。
>
> PR 必须拆分：第一 PR 为工具能力及测试；第二 PR 为 71 个 manifest 的 date
> 插入和对应 ledger disposition，使用 `merge_method: merge`。
>
> 取值定义：该 Work Item manifest 首次进入本仓库 Git 历史的日期，取该 commit 的
> committer timestamp 转换为 UTC 日历日期，写入双引号包围的 `YYYY-MM-DD`。
>
> 约束：单一 `rule_id`、最多 100 条、只修改 `date`、Stage-2 保留其他字节、
> 两条无法推导的记录不得猜测、ledger 只对实际成功迁移的 finding 更新 disposition。

## AI-visible output

> STAGE1: findings=73 manifests=73 proposed=72 blocked=1 files_written=0
>
> STAGE2: mode=DRY_RUN manifests=71 proposed_findings=71 blocked=0
> files_to_change=71 files_written=0
>
> STAGE2: mode=APPLIED manifests=71 proposed_findings=71 blocked=0
> files_to_change=71 files_written=71
>
> LEDGER-WRITTEN: entries=1092, MIGRATED=315, OPEN=777, ACCEPTED_RISK=0

## What the session did

1. Regenerated the Stage-1 proposals from `main` at `928be58a7` with the merged
   resolver: 73 findings, 72 derivable, 1 without a unique first-add commit.
2. Cut the batch to the 71 records the ruling approved. `AID-2026-047` and
   `AID-2026-092` are excluded; both stay OPEN.
3. Ran the Stage-2 dry run, then applied it: 71 files written, `git diff --stat`
   reporting 71 files changed, 71 insertions, 0 deletions.
4. Committed the manifests as `1d8f5bed8`, rebuilt the ledger at that commit,
   and confirmed every migrated entry cites it: zero migrated entries carry a
   null resolution commit.
5. Registered this Work Item as AID-2026-413 and appended its INDEX row.

## Local results at registration time

```text
$ python scripts/ci/check_work_item_manifest_schema.py --tree HEAD \
    --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json
AC4 violations: 36 manifest(s)
Other schema violations: 119 manifest(s)
Legacy ratchet new regressions: 0
exit 0

$ python scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --baseline origin/main
enforced=0 grandfathered=199 violations=0
exit 0

$ python scripts/ci/check_manifest_base_pointers.py --commit <head> \
    --baseline scripts/ci/baselines/manifest-base-pointers.txt
valid=186 invalid=7 policy=0 incomplete=1 external=1
exit 0

$ python scripts/check_traceability.py --index-only
PASS TRACEABILITY: 0 requirements / 198 work items / 0 errors
```

`AC4 violations: 36` and `Other schema violations: 119` count manifests, not
findings: the 71 migrated manifests still carry their other findings, which is
why the manifest counts do not move while the ledger's OPEN count drops by 71.

## What is not asserted

- No CI result is claimed. `implementation.ci_status` is `NOT_RUN`.
- No merge, independent review, or Owner acceptance is asserted.
- `AID-2026-047` and `AID-2026-092` remain OPEN and their manifests are
  unmodified.
