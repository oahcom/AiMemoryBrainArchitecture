---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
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

# M17 — 工程决策登记表

## 1. 目的与使用规则

本登记表为 `13-engineering-decisions/` 中的工程决策记录提供导航和状态摘要。它用于帮助读者定位记录、理解其当前状态及识别尚未解决的限定条件。

本登记表是非规范性索引，不取代任何源记录，不独立批准决策，也不改变源记录的权威性。若登记表与源记录不一致，应以源记录为准，并通过独立变更修正登记表。

## 2. 状态词汇

| 状态值 | 含义 |
|---|---|
| `DECIDED` | 在该条记录明确限定的范围内，决定已经形成；不得将其扩大解释为未注明范围的实现批准。 |
| `RECOMMENDED` | 已提出建议，但建议本身不等同于正式批准或规范性采纳。 |
| `CANDIDATE` | 仍在评估或等待验证的候选方案，尚不能视为已采纳设计。 |
| `BLOCKED` | 因缺少必要证据、评审、接受或其他前置条件，相关事项尚不能完成。 |
| `OPEN` | 该问题仍未解决，尚无足够依据作出最终决定。 |
| `SUPERSEDED` | 已由明确的后续记录取代；历史记录仍可为审计和追踪目的保留。 |
| `WITHDRAWN` | 已撤回，不应再作为当前建议或有效决定使用。 |
| `OUT_OF_SCOPE` | 不属于该记录或本分区当前明确界定的范围。 |

一条记录可以同时包含多个状态限定。例如，某项语义原则可能已经 `DECIDED`，但其实现算法仍为 `CANDIDATE`，或某项跨分区契约仍然 `BLOCKED`。这些限定必须完整保留，不得简化成单一的已完成状态。

## 3. B 类决策记录

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | 语义原则已经决定；具体实现 ID 算法仍为候选。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-002 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚未形成可视为已采纳的最终结论。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-003 | `DECIDED` | B | 该记录所明确限定的决策范围内已形成决定。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-004 | `BLOCKED` | B | 相关事项仍受前置条件限制，不能视为已完成决定或实施批准。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | Source、Evidence 与 Provenance 的语义区分已经决定；每条 Source/Provenance 边的独立身份粒度仍未解决。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-006 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚待进一步验证或评审。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-007 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-008 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | 语义区分已经决定；精确的 Applied/JF-10 契约仍受阻塞。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | Forget、Forgotten、Deleted 与 Purged 的语义区分已经决定；全局完成状态及物理清除证据仍未解决。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | B 委派的 L1/L2 语义边界已经决定；联合 Storage 接受、重新进行 A 评审及 L4 证据仍是阻塞条件。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | 语义边界仍处于候选/建议状态；生产级密码学、信任与入口条件仍受阻塞。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |

## 4. B 类 Fact/Claim 身份记录

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim 身份记录。Option A 仍是候选方案，尚未成为已决定、已接受或已冻结的模式。C2/Option B 不再作为当前 B 优先候选；该记录不构成对其正式取代关系的新增裁决。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |

## 5. C 类决策记录

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED` | C | Agent Runtime 位于 Brain 权限边界之外。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| C-DEC-002 | `DECIDED (boundary principle); OPEN (exact pipeline)` | C | 边界原则已经决定；精确处理流水线仍未解决。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| C-DEC-003 | `CANDIDATE` | C | 模型输出应被视为不可信输入；该记录仍处于候选状态。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| C-DEC-004 | `CANDIDATE` | C | 五状态交接模型仍处于候选阶段。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| C-DEC-005 | `CANDIDATE` | C | 分层能力注册表仍处于候选阶段。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| C-DEC-006 | `CANDIDATE` | C | 相关决策主题仍处于候选阶段，尚未完成最终评审或批准。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |

## 6. 跨分区 ADR 索引

以下条目属于 `14-ai-development/adr/` 分区。本表仅提供跨分区导航，不修改其正文、状态或治理效力。

| 标识 | 状态 | 所属分区 | 主题 | 处置 |
|---|---|---|---|---|
| ADR-RUN-001 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| ADR-RUN-002 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| ADR-RUN-003 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |
| ADR-RUN-004 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` — UNCHANGED (reason: 本次 Owner 裁决未涉及该条) |

## 7. 阅读与解释限制

1. 本登记表中的状态是源记录状态的摘要，不是独立的批准或裁决。
2. `DECIDED` 只适用于其所在行明确写出的决定范围。
3. 同一行中的 `CANDIDATE`、`RECOMMENDED`、`OPEN` 或 `BLOCKED` 限定不得因存在局部 `DECIDED` 而被省略。
4. `INDEX_ONLY` 表示本登记表仅提供导航，不表示源文件已被修改、批准或重新分类。
5. 对于跨分区 ADR，应以 `14-ai-development/adr/` 中的源记录及其治理流程为准。
6. 如源记录发生变化，应通过独立变更同步更新本登记表，并保持中英文版本的行序、标识和状态限定一致。

## 8. 当前登记结论

本登记表记录了 B 类、Fact/Claim、C 类及跨分区 ADR 的导航信息。各项决定仍受其行内限定约束。

本登记表不提升候选方案或建议的权威性，不将阻塞事项视为已完成，也不对任何源记录建立新的取代关系。

## 9. A 类架构决策（Owner 裁决 2026-12-01）

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| A-RULING-001 | `DECIDED` | A | 保留全部 13 个物理 crate，并将其组织到四个逻辑架构支柱（brain-ingress、brain-storage、brain-context、brain-adapter-sdk）之下；`brain-cli` 为垂直切片总装入口，承担 `E2E-VS-01`。物理 crate 合并不是架构要求。 | `DECIDED` |
| A-RULING-002 | `DECIDED` | A | BMCP 1.2.17 是 Phase 1 唯一已决议的协议基线。BMCP 1.3.0 及其版本专属功能属于 Phase 2 演进候选项，不构成 Phase 1 冻结的前置条件。 | `DECIDED` |

以上两条为 Owner 裁决 2026-12-01 的记录；其余条目保持原状态，并已在各自条目处置栏内标注 `UNCHANGED (reason: ...)`。

本登记表仍是非规范性索引，不取代任何源记录。
