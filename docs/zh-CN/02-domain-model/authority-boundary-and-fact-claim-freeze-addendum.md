---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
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
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md"
    en: "docs/en/02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md"
    zh-CN: null
---
# 领域模型口岸边界与 Fact/Claim 冻结增补规范（CF-006）

- 文档 ID：DOMAIN-MODEL-ADDENDUM-3103
- 版本：1.0
- 状态：Draft（待 Owner B / Owner I / Owner E / Owner A 联合签批）
- Owner：Memory Domain Model（Owner B）
- 源规范：[02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md](../../../02-domain-model/authority-boundary-and-fact-claim-freeze-addendum.md)
- 源版本：b5eebbb5b20dbbf9f413028639d552c5fe5e1eda
- 关联追踪：#3103、伞单 #1866、前向回滚 #3085（回滚 #3041）、冲突 CF-006
- 范围：纯逻辑领域语义与跨 Owner 口岸边界；不定义任何物理存储 DDL、Wire 编码，也不对下游实现状态作越权宣称。

## 1. 重收敛背景（#3041 -> #3085 -> #3103）

PR #3041 因未取得 Owner B 与 Owner A 联合接受而被 #3085 前向回滚，导致领域模型伞单 #1866 重新打开，且 CF-006（Fact 认证 vs. Claim 命题及 I1 稳定身份）仍停留在 `Pending-Reapproval`。本独立增补规范用于重收敛口岸权威边界与下游冻结前置条件，并与正在修改 `core-entities.md`、`lifecycle-model.md`、`relationships-and-provenance.md` 及 `scope-and-permission-model.md` 的并行 PR 保持零文件碰撞。

## 2. 口岸权威边界与作用域层级语义

1. **Owner B（领域模型）权威边界**：拥有逻辑实体身份、领域模型不变量定义（`I-02`、`I-03`、`I-04`、`I-06`、`I-14`、`I-15`、`I-21`）、`Claim`/`Fact` 分离语义及 `ScopeRef` 结构分类；不越权批准物理存储 Schema 或运行时策略执行规则。
2. **Owner I（访问与作用域治理）权威边界**：拥有权限判定、跨作用域授权、主体-执行者绑定与撤回审批门禁；任何跨作用域读取、升格或撤回，若未获 Owner I 策略契约显式放行，MUST fail-closed 拒绝。
3. **Owner E（记忆编译器 / 摄入）权威边界**：拥有事件摄入、抽取编排及无缺口水位线移交；Owner E MUST NOT 直接篡改 `Fact` 认证状态，或绕过 `ClaimRevisionRef` 谱系合成未认证的 `Fact` 对象。
4. **作用域层级不变量**：`ScopeRef` 的合法性完全由 `scope-and-permission-model.md` 第 17 节规定的八种封闭 `ScopeKind` 枚举与完整 8×8 父子 DAG 约束决定；`Tenant` 不是 `ScopeKind`，只能通过 `Environment` 作用域绑定。合法父子边仅表示结构命名空间包含，严禁传递或放宽授权：祖先 `Allow` 授权永不下溢至子作用域；任何跨作用域读取、升格或撤回仍须由 Owner I 以 Owner I 的 `AuthorizationDecisionRef` 作显式策略判定并留痕。领域 `Provenance` 仅记录对象派生谱系，永不承载授权决策。

## 3. 可逐条核验的 B / I / E / A 联合验收矩阵

| 门禁 ID | 领域 / 边界 | 规范要求 | 联合签批方 | 核验证据 |
| --- | --- | --- | --- | --- |
| `BIE-01` | 口岸权威切分 | 任何 Owner 不得重定义其他 Owner 的权威实体或策略口岸 | Owner B + Owner A | 跨规范边界审查 |
| `BIE-02` | 作用域包含 | `ScopeRef` 无环包含；缺失作用域时默认 fail-closed | Owner B + Owner I | 作用域层级不变量校验 |
| `BIE-03` | 撤回授权 | 仅经 Owner I 授权的主体可触发 `Fact`/`Claim` 撤回 | Owner I + Owner B | 撤回门禁契约核验 |
| `BIE-04` | 摄入移交 | Owner E 仅产出 `Event` 与私有、前置规范的 `CandidateProposition`（按 `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md` 为编译器 IR，绝不是规范实体）。在 Owner B 与 Owner E 联合消费者契约规范批准映射之前，它保持非权威并位于规范准入之外；仅在批准后，方可经受 `core-entities.md` 的 `CandidateEnvelope` Claim candidate 准入契约。编译器不得直接伪造规范 `ClaimRevision`，不得绕过 `Fact` 认证，也绝不得将 `CandidateProposition` 视为已准入的 `Claim` 或 `ClaimRevision`；映射后的候选字段/类型 Schema 留待该联合规范定义 | Owner E + Owner B | 编译器移交契约核验 |
| `BIE-05` | CF-006 身份分离 | `Claim`（命题）与 `Fact`（认证）保持独立 `I1` 稳定身份 | Owner B + Owner A | CF-006 身份分离审计 |
| `BIE-06` | 禁止越权宣称 | 逻辑冻结不对下游 DDL/API/Wire 已实现作任何宣称 | Owner B + Owner E + Owner I | 纯架构与正文审计 |

## 4. CF-006 规范继承边界与下游冻结前置条件

### 4.1 Phase 1 逻辑继承边界
- **Claim（命题身份）**：表示带版本历史的认知命题（`Claim` + 不可变 `ClaimRevision`）。置信度变化或新增证据均产生新 `ClaimRevision`；`Verified` Claim 永不自动升格为 `Fact`。
- **Fact（受治理认证）**：表示独立治理的认证对象（`Fact` + 不可变 `FactRevision`），在 `I1` 稳定身份下引用一个或多个精确 `ClaimRevisionRef`。
- **禁止证据直连旁路**：`FactRevision` 分别绑定精确 `ClaimRevisionRef` 与精确 `EvidenceLinkRef`；`EvidenceRef` 只能经 `EvidenceLink` 抵达，故禁止 `FactRevision -> EvidenceRef` 直连旁路，且绝不缩减既有 `EvidenceLink` 语义。

### 4.2 下游 Schema / DDL / API / Wire 冻结前置条件（尚未宣称实现）
本增补仅冻结**逻辑领域语义**，明确**不宣称**下游物理 DDL、物理存储适配器、API 载荷或 Wire 编解码已实现。下游各层仅在满足以下前置条件后方可冻结：
1. Owner B、Owner I、Owner E 与 Owner A 各自仅就第 3 节指派给自身的门禁完成 `BIE-01` 至 `BIE-06` 联合签批。
2. Owner D 在存储契约中将逻辑 `ClaimRevisionRef` 与 `FactRevision` 不可变性绑定至物理持久化约束。
3. API/Wire 责任方定义显式版本化序列化 Schema，完整保留 `Claim` 与 `Fact` 独立类型，禁止有损合并折叠；Wire 序列化格式规范由 Owner H 承接。
