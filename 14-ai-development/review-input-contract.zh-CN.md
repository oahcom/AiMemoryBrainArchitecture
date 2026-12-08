---
document_metadata:
  domain: ai-development
  role: guide
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本文件及其中英文对应版本已提交仓库审查。结构门禁、双语一致性门禁及正式批准状态尚未得到验证。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 独立审查输入证据契约

## 目的

本文档定义 AI 开发工作项独立审查时允许使用的证据边界。本文件属于说明性仓库审查协议。它不创建或重命名 CI 检查，不增加必需状态上下文，不更改分支保护，也不授权管理性绕过。

## 允许使用的审查输入

独立审查者只能依据以下证据作出审查结论：

1. **冻结的工作项提示词：** 为该工作项指定的确切提示词版本，包括可用时记录的摘要值。
2. **精确实现差异：** 声明的 base 提交与正在审查的确切 head 提交之间的实现变更。
3. **确定性检查运行证据：** 能够证明关联到该确切审查 head 提交的检查名称、结论及可用运行证据。

审查者必须标明本次审查使用的确切 base 和 head 提交 SHA。不得将来自其他 head 的检查结果或实现差异作为当前审查 head 的证据。

在评估实现差异或给出审查结论之前，审查者必须检视相关 base 提交的上下文源码，先理解原代码的设计意图、边界契约与不变量，确认本次变更未静默破坏既有契约或不变量。

## 排除的证据

实现者自述不属于独立审查证据。排除范围包括但不限于：

- 由实现者编写的 session-evidence 文件；
- 由实现者撰写的拉取请求描述和评论；
- 实现者关于变更内容、测试结果或批准状态的断言、摘要或声明。

此类材料可以用于导航或提供背景，但不得据此建立审查发现、替代允许使用的证据，或推断检查通过。

## 精确 head 绑定

每项审查结论都必须同时绑定：

- 用于评估实现差异的确切 base 提交 SHA；以及
- 被评估其实现内容和确定性检查运行证据的确切 head 提交 SHA。

审查结论不会自动延续到后续或其他不同的 head。如果 head 发生变化，审查者必须针对新 head 重新评估变更后的差异以及适用的确定性检查证据，之后才能为该确切 head 签发或保留审查结论。

只有在能够确认检查运行证据与被审查 head 相关联时，该证据才可使用。不得将拉取请求 head 的证据表述为后续合并提交的证据，反之亦然。

## 证据不足

当允许使用的证据缺失、无法访问、含义不明确、未绑定到确切审查提交，或以其他方式不足以支持结论时，审查者必须记录 **INCOMPLETE**。

审查者不得根据被排除的实现者自述，或根据关联到其他提交的证据，推断审查已批准、检查已通过或验收标准已满足。缺失的证据必须明确保持为缺失状态。

## 文档大小上限

完整的审查输入证据契约文档不得超过 **8 KiB**。此上限仅适用于本文档内容，不适用于审查所引用的证据材料。

## 范围与非影响事项

本契约仅定义证据边界和审查记录规则。它：

- 不增加 CI workflow 或必需状态上下文；
- 不更改现有检查名称、检查实现、基线或分支保护设置；
- 不修改工作项 claim 记录或 claim ledger 状态；
- 不授予 Owner 验收权或合并权限；并且
- 不允许管理性绕过。

若仓库或工作项策略另行定义了必需检查、批准或验收权限，则仍以该等策略为准。
