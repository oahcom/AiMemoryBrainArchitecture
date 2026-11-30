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
      last_verification_note: "This record captures the Owner ruling and the workflow assertion design. It does not claim that the workflow has been edited, run, or merged."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Session evidence — AID-2026-432

implementing_ai_session: 6b0b9a72-ce68-83ec-bf2c-f7484a5bc0b8

- Work Item: AID-2026-432
- Role: IMPLEMENTER
- Related Issue: #1521
- Base branch: `main`
- Base commit: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-432/prompt-v1.md`
- Prompt SHA-256: `7c2c10256dbc5dbbbca18c8c2d62eece909e9fe488edd9075885c441c730f7c7`
- Prompt bytes: `3681`
- Prompt blob SHA: `6ec591470f95fa76b2abeec9ef672e5584a1cf0b`
- Prompt provenance: NOT_VERIFIED

## Session role / use case

IMPLEMENTER preparing the workflow correction authorized by Owner ruling 117.
The task is to make the historical prompt-to-commit ratchet reproduction
deterministic: accept the fixed historical sample only when it produces its
known exact findings and expected exit code, while separately proving that a
baseline self-comparison still follows the normal successful path.

This session record documents the decision and the proposed change boundary.
It does not claim that the workflow change has been applied or that CI has
passed. Review and acceptance remain PENDING and NOT_ASSIGNED respectively.

## Actual AI input

> 主分支的 historical ratchet 步骤使用固定的 REGRESSION_HEAD=bdb4b0d4
> 和 REGRESSION_BASE=460f437e。该固定比较已实测退出码为 1，且只产生
> AID-2026-101 与 AID-2026-102 的 digest_head_mismatch 和
> digest_pinned_mismatch findings。
>
> 按 Owner ruling 117，修复 workflow 中的 historical ratchet 断言：
>
> 1. 固定历史样本必须退出 1。
> 2. 输出必须包含且仅包含以下两条完整 NEW_FINDINGS 行：
>    - RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
>    - RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
> 3. 任何其他 NEW_FINDINGS 行、缺少任一预期行或退出码不是 1，都必须失败。
> 4. 保留 AID-2026-265 和 AID-2026-291 的 NEW_NON_TRACEABLE absence assertions。
> 5. 增加一个成功对照：以 460f437e 同时作为 commit 和 base 的 baseline self-comparison，要求退出 0 且没有 NEW_FINDINGS。
> 6. 历史回归样本与成功对照拆成两个独立 workflow steps。
> 7. 不修改通用 checker、不修改历史 baseline、不改写历史提交、不改变 required context。

## AI-visible output

> AID-2026-432 scope: workflow-only historical ratchet assertion correction.
>
> Historical regression sample:
> REGRESSION_HEAD=bdb4b0d4
> REGRESSION_BASE=460f437e
> Expected exit code: 1
> Expected NEW_FINDINGS set:
> - AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
> - AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
>
> Control sample:
> commit=460f437e
> base=460f437e
> Expected exit code: 0
> Expected NEW_FINDINGS set: empty
>
> The workflow assertion is to preserve the AID-2026-265 and AID-2026-291
> NEW_NON_TRACEABLE absence guards. No implementation or CI success is claimed.

## What the session did

1. Reviewed the supplied historical-ratchet evidence and Owner ruling 117.
2. Defined the workflow-only change boundary in `.github/workflows/gates.yml`.
3. Specified the fixed historical regression assertion: exact exit code 1 and
   exactly two measured `RATCHET NEW_FINDINGS:` lines.
4. Retained the existing AID-2026-265 and AID-2026-291 absence assertions.
5. Specified a separate baseline self-comparison control using
   `460f437e` as both commit and base; the control must exit 0 and emit no
   `RATCHET NEW_FINDINGS:` lines.
6. Recorded that the generic checker, historical baseline, branch protection,
   and commit history are outside the authorized change boundary.

No workflow file has been changed by this session. No CI run, merge, review,
or Owner acceptance is asserted.

## Local results

