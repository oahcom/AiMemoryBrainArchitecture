---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "This record captures the measured squash-reference discrepancy and the authorized repository-tool repair. It does not claim that the ledger has been regenerated on the PR branch."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session evidence — AID-2026-433

implementing_ai_session: 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

- Work Item: AID-2026-433
- Role: IMPLEMENTER
- Related Issue: #1521
- Base branch: `main`
- Base commit: `786e2af1d1c6e55f0250ccbf835e429aa578243f`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-433/prompt-v1.md`
- Prompt SHA-256: `d787b22ad4a1f832b970bb90ca3165eb14e5367187d18430fb2c61e01b7c17c3`
- Prompt bytes: `1231`
- Prompt blob SHA: `af5770299f2457ddbb0ec16357486c01ddd3ca37`
- Prompt provenance: NOT_VERIFIED

## Session role / use case

IMPLEMENTER preparing the ledger reference repair authorized by Owner ruling
117. The task is to make the ledger's resolution references identify the
commit that actually landed on main after PR #1703 was squash-merged.

The repository-owned ledger builder is the sole authorized mechanism. Its
measured regeneration updates the 71 `/date` MIGRATED records' `resolution_commit`
and corresponding derived `resolution_evidence`, while preserving finding
dispositions and aggregate counts.

This session record documents the repair contract and the evidence supplied
for it. It does not claim that the ledger has been regenerated or committed
on the Work Item branch. Review and acceptance remain PENDING and
NOT_ASSIGNED respectively.

## Actual AI input

> PR #1703 已 squash 合并，实际进入 main 的提交为
> `2d06cfb1fd1a5ed6e3e6babb0ac75e2dae88d6e7`。
>
> 71 条 `/date` MIGRATED ledger 记录仍引用 squash 前的数据分支提交
> `36c41d3b05a7c948ba3faf5c95a4a19aa1868e42`，该提交不是 main 的祖先。
>
> 已实测使用仓库自己的工具：
>
> `python scripts/ci/build_legacy_ledger.py --root . --tree origin/main --output 14-ai-development/reports/work-item-legacy-disposition.json --force`
>
> 重建后只有这 71 条 `/date` 记录变化，`resolution_commit` 和派生的
> `resolution_evidence` 同步更新；计数保持 `MIGRATED=315 / OPEN=777`，
> `/date` 保持 `71 MIGRATED / 2 OPEN`。
>
> 按 Owner ruling 117，使用仓库工具重建，不手工编辑 JSON；不 revert
> #1703，不重新合并，不新增 ledger schema 字段。PR body 说明旧 SHA
> 是 squash 前分支提交，仅作为历史来源记录。

## AI-visible output

> AID-2026-433 scope: repository-tool ledger regeneration only.
>
> Expected updated resolution commit:
> `2d06cfb1fd1a5ed6e3e6babb0ac75e2dae88d6e7`
>
> Historical pre-squash branch commit:
> `36c41d3b05a7c948ba3faf5c95a4a19aa1868e42`
>
> Expected changed records: exactly 71 `/date` MIGRATED records.
>
> Expected changed fields:
> - `resolution_commit`
> - derived `resolution_evidence`
>
> Expected counts:
> - `MIGRATED=315`
> - `OPEN=777`
> - `/date MIGRATED=71`
> - `/date OPEN=2`
>
> No manual JSON editing, ledger schema change, disposition change, or
> historical rewrite is authorized.

## What the session did

1. Recorded the squash-merge identity for PR #1703:
   `2d06cfb1fd1a5ed6e3e6babb0ac75e2dae88d6e7`.
2. Recorded the pre-squash data branch commit:
   `36c41d3b05a7c948ba3faf5c95a4a19aa1868e42`.
3. Compared the two identities against the supplied ancestry evidence and
   recorded that the pre-squash branch commit is not reachable from main.
4. Reviewed the measured ledger-builder regeneration result: exactly 71
   `/date` records change, with `resolution_commit` and derived
   `resolution_evidence` synchronized.
5. Recorded the invariant counts: `MIGRATED=315`, `OPEN=777`,
   `/date MIGRATED=71`, `/date OPEN=2`.
6. Defined the implementation boundary: run the repository-owned builder,
   do not hand-edit JSON, do not add schema fields, and do not rewrite history.

The ledger file has not been modified by this authoring session. No commit,
PR, CI result, independent review, or Owner acceptance is asserted.

## Local results

