---
document_metadata:
  steward: "G — Memory Context"
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "No root-level authoritative source exists for this bilingual pair. Root 06-memory-context/** is outside this lane's writable scope, and neither language mirror is authoritative over the other."
    en: "docs/en/06-memory-context/phase-3.8.27-g-claim-fact-visibility-addendum.md"
    zh-CN: null
---

# G Claim/Fact Context 可见性补充

> 规范关系：
> 本双语补充文件中的规范要求已经合并进入
> 根级规范文件
> `06-memory-context/context-versioning.md` §13.3。
>
> 本文件是中文同步配对文件，不构成独立竞争协议。
>
> 如果出现文本漂移，以根级 §13.3 为准，
> 并必须重新同步本文件。
> 跨契约一致性：
> 本补充文件 MUST 与
> `context-versioning.md` §13.3（CV-03..CV-43）
> 以及 `context-version-immutability-decision.md`
> （CVI-01..CVI-08）共同解释和执行。
>
> 受保护可见性要求决定 ContextVersion 是否可以变为可见。
> 不可变性决议决定该已提交版本的不可变身份、
> 内容及合法变更路径。
>
> 受保护发布成功 MUST NOT 被解释为允许原地修改
> 已提交的 ContextVersion。
> 任何更正、替换、移除或 Forget 失效操作
> MUST 遵循不可变性决议规定的后继版本要求。
>
> 两项契约均不得取代另一项契约的权威边界。
>
> 谱系：Phase 3.8.27 G Claim/Fact Context
> Visibility Addendum；
> AID-2026-014 R5 FLIP_TO_B。

## 1. 精确 Revision 引用

引用 ClaimRevision、FactRevision 或派生资产的 ContextVersion MUST 绑定精确不可变 Revision 引用和适用 ForgetFenceCursor。

G MUST NOT 使用当前 Claim Head 替代固定的 ClaimRevisionRef。

## 2. 受保护提交

G MUST：

1. 重新验证当前 I 授权。
2. 重新验证适用 D Forget Fence。
3. 验证所有被引用的 Claim/Fact Revision。
4. 验证完整 Dependency Registration Receipt。
5. 适用时验证精确 Storage Visibility Outcome。
6. 通过受保护可见性协议提交不可变 ContextVersion。
7. 只有权威提交结果得到确认后才允许发布。

G MUST 验证每一个成功准入的操作在权威
Fence/Admission 边界下都有持久可见的 Participant 记录。

当对应 Participant Admission 结果仍为 UNKNOWN，
或其 Participant 记录尚未持久可见时，
G MUST NOT 提交或暴露 ContextVersion。

G MUST NOT 仅凭本地预检查，
随后独立执行不受保护的 Head 更新来暴露新 ContextVersion。

## 3. 历史可见性

后续 Forget 不会因为 ContextVersion 曾经提交就赋予永久访问权。

历史 Context 读取和 Replay MUST 重新执行当前授权和 Forget 抑制检查。

MUST NOT 通过既有 FactRevision 或历史 ContextVersion 披露已遗忘 ClaimRevision。

## 4. UNKNOWN 与恢复

UNKNOWN 提交或 Lost ACK MUST 保持非最终状态。

恢复 MUST 解析同一个操作及准确 ContextVersion 身份。

任何 Retry 都不得创建重复可见的 ContextVersion 状态。

恢复 MUST 在 Admission、Fence、规范提交、E Publication、
Storage Visibility 和 G Context Commit 之间
使用原始 Operation identity。

后续 Forget Fence MUST 计入每个已持久准入的 Participant，并且 MUST 记录可审计的完成或抑制处置结果。

B 版顺序以及 T17/T18 不变量，
对所有源自受保护规范 Claim/Fact 内容的
G ContextVersion 均具有强制效力。

G MUST NOT 绕过已准入参与者的 Forget Barrier。

根级 §13.3 的物理实现门禁继续有效。

## 5. Storage 边界

既有 Storage L1 决策保持不变。

Storage L4 继续保持 OPEN / NOT APPROVED。
