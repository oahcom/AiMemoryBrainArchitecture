---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: guide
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
      last_verified_date: "2026-12-06"
      last_verification_note: null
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
---

# Architecture Documentation Style Guide / 架构文档编写规范

- Document ID: DOC-STYLE-001
- Version: 1.2
- Status: Documentation governance baseline / 文档治理基线

## 1. Purpose / 目的

Architecture documents MUST be technically precise, traceable, and understandable to readers outside design sessions. Readability is an engineering quality attribute. / 架构文档 MUST 保持技术准确、可追溯，并确保未参与设计讨论的读者能够理解；可读性是工程质量属性。

## 2. Audience and structure / 读者与结构

Write for orientation readers, subsystem engineers, and implementers. Explain purpose and boundaries before detailed contracts, schemas, and transaction semantics. / 面向入门读者、模块工程师及实现与验证人员；先解释目的和边界，再展开详细契约、Schema 与事务语义。

Major architecture documents SHOULD organize applicable content as follows / 主要架构文档 SHOULD 按适用情况组织内容：
1. Purpose and summary / 目的与摘要
2. Scope and responsibilities / 范围与职责
3. Context and data model / 上下文与数据模型
4. Workflows, states, and invariants / 流程、状态与不变量
5. Interfaces and dependencies / 接口与依赖
6. Security and trust boundaries / 安全与信任边界
7. Failure, recovery, and resource budgets / 故障、恢复与资源预算
8. Acceptance criteria and decisions / 验收标准与决策

Empty headings MUST NOT be added merely to satisfy a template. / MUST NOT 仅为满足模板而添加空标题。

## 3. Readability / 易读性

- Put conclusions before justification; keep one main idea per paragraph. / 先给结论再解释理由；每段集中表达一个主要观点。
- Explain acronyms at first use; prefer concrete verbs and name action owners. / 首次出现缩写时解释其含义；优先使用具体动词并明确行动责任方。
- Distinguish input, output, state change, side effect, and acknowledgement. / 区分输入、输出、状态变化、副作用和确认。
- Explain why constraints exist and state what mechanisms do not guarantee. / 解释约束的原因，并说明机制不保证什么。
- Use diagrams for relationships and sequences, not as substitutes for prose; split them by concern. / 使用图表表达关系和时序，不以图表代替必要文字；按关注点拆分图表。
- Keep tables concise. / 表格保持简洁。
- Give concrete examples for subtle distinctions such as Accepted vs. Applied and Context Remove vs. Forget. / 对 Accepted 与 Applied、Context Remove 与 Forget 等细微区别提供具体示例。
- Link to detailed contracts instead of duplicating specifications. / 链接详细契约，不重复复制其规范内容。

## 4. Normative language / 规范性措辞

Use normative keywords consistently / 规范性关键词 MUST 保持一致：

| Keyword | Meaning / 含义 |
|---|---|
| **MUST** | Mandatory requirement / 强制要求 |
| **MUST NOT** | Prohibited behavior / 禁止行为 |
| **SHOULD** | Strong recommendation; deviations require documented rationale / 强烈建议；偏离时须记录理由 |
| **MAY** | Permitted option / 明确允许的可选行为 |

Decision labels MUST retain canonical English spelling: **DECIDED**, **CANDIDATE**, **OPEN**, and **TO_VALIDATE**. Their meanings and Chinese equivalents are defined exclusively by [DOC-GLOSSARY-001](./glossary/architecture-glossary.md); this guide MUST NOT redefine them or introduce alternative status names. / 决策状态 MUST 保留规范英文拼写；其含义及中文解释仅由术语表定义，本指南 MUST NOT 重新定义或引入替代状态名称。

Terms such as “secure”, “atomic”, “durable”, “real-time”, and “complete” SHOULD state scope, guarantees, and supporting evidence. / 使用上述术语时 SHOULD 明确适用范围、保证内容及支持证据。

## 5. Terminology consistency / 术语一致性

The shared architecture glossary is the terminology reference; its canonical English terms and Chinese equivalents MUST be used consistently. / 共享架构术语表是术语依据，MUST 一致使用其中的规范英文术语及中文对应译名。

| Requirement | 要求 |
|---|---|
| **MUST** preserve stable identifiers: protocol and type names, fields, enum values, paths, and ADR IDs. | **MUST** 保留协议与类型名称、字段、枚举值、路径及 ADR ID 等稳定标识。 |
| **MUST NOT** create competing definitions for glossary terms in other documents. | **MUST NOT** 在其他文档中为术语表术语创建竞争性定义。 |
| **MUST NOT** use Claim and Fact as synonyms. | **MUST NOT** 将 Claim 和 Fact 当作同义词。 |
| **SHOULD** distinguish domain concepts, Lifecycle State, Epistemic Status, and decision status. | **SHOULD** 区分领域概念、Lifecycle State、Epistemic Status 和决策状态。 |
| **SHOULD** link to the glossary when a term needs detailed explanation. | **SHOULD** 对需要详细解释的术语链接到术语表。 |
| **MAY** use a provisional explanatory term when necessary, explicitly identifying it as unresolved and not an approved architecture concept. | **MAY** 必要时使用临时说明性术语，但 MUST 明确其未决性质，不得将其描述为已批准的架构概念。 |

## 6. Bilingual parity / 双语对等

| Requirement | 要求 |
|---|---|
| **MUST** preserve equivalent technical meaning, requirements, constraints, caveats, and normative force in both languages. | **MUST** 保持中英文技术含义、要求、约束、注意事项和规范效力等价。 |
| **MUST** keep document IDs and stable identifiers unchanged. | **MUST** 保持文档 ID 和稳定标识不变。 |
| **MUST** update separate language counterparts in the same change set wherever paired documents are required. | **MUST** 对要求独立语言镜像的文档，在同一变更集中同步更新。 |
| **MUST** keep English and Chinese explanations together for same-file bilingual deliverables. | **MUST** 对要求同文件双语交付的文档，在同一文件中保留中英文解释。 |
| **MUST NOT** omit failure cases, limitations, or unresolved decisions from either language. | **MUST NOT** 在任一语言中省略故障场景、限制条件或未决事项。 |
| **SHOULD** keep corresponding sections, tables, examples, and diagrams semantically aligned. | **SHOULD** 保持对应章节、表格、示例和图表的语义一致。 |

## 7. Diagrams and tables / 图表规范

- Every diagram MUST have a title or explanatory sentence. / 每幅图 MUST 有标题或说明性文字。
- Authority and direction MUST be labeled where ambiguity is possible. / 存在歧义时 MUST 标明权威归属和方向。
- Logical component boxes MUST NOT imply an actual process boundary. / 逻辑组件框 MUST NOT 暗示实际进程边界。
- Names MUST remain consistent between diagrams and prose. / 图表与正文 MUST 使用一致名称。
- Tables MUST have meaningful headings; excessively wide tables SHOULD be split by concern. / 表格 MUST 有明确表头；过宽表格 SHOULD 按关注点拆分。

## 8. Change control and review / 变更管理与审查

For each architecture documentation change / 每次架构文档变更均须检查：
1. Identify the source document and exact revision. / 确认源文档及准确修订版本。
2. Check terminology against DOC-GLOSSARY-001. / 对照 DOC-GLOSSARY-001 检查术语。
3. Check decision labels against the glossary and applicable Owner decision. / 对照术语表及适用的 Owner 决策检查状态标签。
4. Review changes to requirements and normative meaning. / 检查要求及规范含义是否变化。
5. Validate relative links and Mermaid syntax. / 验证相对链接和 Mermaid 语法。
6. Check bilingual semantic parity. / 检查双语语义对等。
7. Record affected document IDs and versions. / 记录受影响的文档 ID 和版本。

Translations MUST NOT create architecture decisions; semantic changes MUST follow the applicable Owner/ADR process. / 翻译 MUST NOT 创建架构决策；语义变更 MUST 遵循适用的 Owner/ADR 流程。

Review checklist / 审查清单：
- Are purpose, responsibilities, authority, and failure boundaries clear? / 目的、职责、权威及故障边界是否清楚？
- Are terminology and decision labels glossary-consistent? / 术语和决策状态是否符合术语表？
- Are non-guarantees and unresolved matters visible? / 是否明确说明非保证事项和未决问题？
- Do both languages preserve equivalent meaning and normative force? / 中英文是否保持等价含义和规范效力？
- Are links and diagrams valid? / 链接和图表是否有效？

## 9. Governance reference / 治理规范引用

Every A–I Owner MUST deliver architecture work in Chinese and English, including proposals, reviews, specifications, interfaces, schemas, state machines, ADRs, technology decisions, and acceptance requirements. Bilingual parity is an acceptance gate, not optional polish. See [GOV-DOC-001](../00-governance/bilingual-documentation-policy.md). / A–I 所有 Owner MUST 以中英文双语交付架构工作，包括提案、评审、规范、接口、Schema、状态机、ADR、技术决策及验收要求。双语对等是验收门禁，不是可选润色。详见 [GOV-DOC-001](../00-governance/bilingual-documentation-policy.md)。
