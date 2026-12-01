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
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | 语义原则已经决定；具体实现 ID 算法仍为候选。 | `INDEX_ONLY` |
| B-DEC-002 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚未形成可视为已采纳的最终结论。 | `INDEX_ONLY` |
| B-DEC-003 | `DECIDED` | B | 该记录所明确限定的决策范围内已形成决定。 | `INDEX_ONLY` |
| B-DEC-004 | `BLOCKED` | B | 相关事项仍受前置条件限制，不能视为已完成决定或实施批准。 | `INDEX_ONLY` |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | Source、Evidence 与 Provenance 的语义区分已经决定；每条 Source/Provenance 边的独立身份粒度仍未解决。 | `INDEX_ONLY` |
| B-DEC-006 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚待进一步验证或评审。 | `INDEX_ONLY` |
| B-DEC-007 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-008 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | 语义区分已经决定；精确的 Applied/JF-10 契约仍受阻塞。 | `INDEX_ONLY` |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | Forget、Forgotten、Deleted 与 Purged 的语义区分已经决定；全局完成状态及物理清除证据仍未解决。 | `INDEX_ONLY` |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | B 委派的 L1/L2 语义边界已经决定；联合 Storage 接受、重新进行 A 评审及 L4 证据仍是阻塞条件。 | `INDEX_ONLY` |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | 语义边界仍处于候选/建议状态；生产级密码学、信任与入口条件仍受阻塞。 | `INDEX_ONLY` |

## 4. B 类 Fact/Claim 身份记录

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim 身份记录。Option A 仍是候选方案，尚未成为已决定、已接受或已冻结的模式。C2/Option B 不再作为当前 B 优先候选；该记录不构成对其正式取代关系的新增裁决。 | `INDEX_ONLY` |

## 5. C 类决策记录

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED` | C | Agent Runtime 位于 Brain 权限边界之外。 | `INDEX_ONLY` |
| C-DEC-002 | `DECIDED (boundary principle); OPEN (exact pipeline)` | C | 边界原则已经决定；精确处理流水线仍未解决。 | `INDEX_ONLY` |
| C-DEC-003 | `CANDIDATE` | C | 模型输出应被视为不可信输入；该记录仍处于候选状态。 | `INDEX_ONLY` |
| C-DEC-004 | `CANDIDATE` | C | 五状态交接模型仍处于候选阶段。 | `INDEX_ONLY` |
| C-DEC-005 | `CANDIDATE` | C | 分层能力注册表仍处于候选阶段。 | `INDEX_ONLY` |
| C-DEC-006 | `CANDIDATE` | C | 相关决策主题仍处于候选阶段，尚未完成最终评审或批准。 | `INDEX_ONLY` |

### 5.1 业主 Phase 1 裁决记录（2026-12-01）

以下五条记录登记业主已作出的范围限定决定。登记表只索引这些决定，不扩张其适用范围，也不证明实现或验证已经完成。

| 标识 | 状态 | 分区 | 决定、范围限定与证据锚点 | Phase | 复核条件 | 处置 |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | 保留现有 13 个物理 Cargo crate，不作破坏性合并；按四个逻辑支柱映射至 12 个职责 crate，并将 `crates/brain-cli` 单列为 `E2E-VS-01` 垂直切片总装入口。逻辑支柱仅是文档/架构口径单位，物理 crate 仍是编译与依赖单位。证据锚点：`ARCHITECTURE_ROADMAP.md`；`#1988`、`#2001`、`#2043`。 | Phase 1 | 复核 Cargo workspace 仍包含原有 13 个物理 crate，且路线图映射与 workspace 清单一致；任何拓扑变更须另行裁决。 | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线。范围仅覆盖 Phase 1 协议冻结与一致性判断，不表示超出该版本的协议能力已被采纳。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 1 | 复核协议门禁、基线引用及相关文档均指向 BMCP `1.2.17`；协议基线变更须形成新的明确业主决定。 | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` 中超出 `1.2.17` 的特性统一归为 Phase 2 演进项，不得作为 Phase 1 冻结或合入的阻塞条件。此决定仅调整阶段归属，不预先批准任何 `1.3.0` 特性的最终设计。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 2 | 复核 Phase 1 文档、门禁及验收条件未将 `1.3.0` 特性列为前置要求；Phase 2 特性须另行评审和决定。 | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Phase 1 禁止静默 reinstatement。任何恢复必须以带新 provenance 的新 Revision/Claim 追加，保持 append-only；`ActorRef`、`ScopeRef` 与单调 `Epoch` 以 `crates/memory-domain` 和 `crates/memory-authorization` 已合入的强类型为权威基准。范围不包括外部联邦或密钥轮换的详细方案。证据锚点：`#2022`；`crates/memory-domain`；`crates/memory-authorization`。 | Phase 1 | 复核撤销后恢复路径不会重活化或改写原 Revision/Claim，且身份、Scope、Epoch 使用上述强类型；联邦与密钥轮换另按 Phase 2 复核。 | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | C / Storage | D 是唯一逻辑 Fence/Cursor 签发者；本地 SQLite 自增序列不得形成分叉签发权。FTS5 保持 `TO_VALIDATE`，仅允许作为外部内容索引进入并发测；只有 `SC-04..18`、`TAB-G1..G5` 与 Forget 擦除一致性全部通过后，才自动升格为 `DECIDED`。证据锚点：`#2022`；`crates/memory-event-store-sqlite`。 | Phase 1 | 复核所有 Fence/Cursor 均来自 D 的权威签发路径，且不存在本地 SQLite 分叉序列；FTS5 升格条件须有 `SC-04..18`、`TAB-G1..G5` 和 Forget 擦除一致性的完整全绿证据。 | `INDEX_ONLY` |

### 5.1 业主 Phase 1 裁决记录（2026-12-01）

以下五条记录登记业主已作出的范围限定决定。登记表只索引这些决定，不扩张其适用范围，也不证明实现或验证已经完成。

| 标识 | 状态 | 分区 | 决定、范围限定与证据锚点 | Phase | 复核条件 | 处置 |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | 保留现有 13 个物理 Cargo crate，不作破坏性合并；按四个逻辑支柱映射至 12 个职责 crate，并将 `crates/brain-cli` 单列为 `E2E-VS-01` 垂直切片总装入口。逻辑支柱仅是文档/架构口径单位，物理 crate 仍是编译与依赖单位。证据锚点：`ARCHITECTURE_ROADMAP.md`；`#1988`、`#2001`、`#2043`。 | Phase 1 | 复核 Cargo workspace 仍包含原有 13 个物理 crate，且路线图映射与 workspace 清单一致；任何拓扑变更须另行裁决。 | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线。范围仅覆盖 Phase 1 协议冻结与一致性判断，不表示超出该版本的协议能力已被采纳。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 1 | 复核协议门禁、基线引用及相关文档均指向 BMCP `1.2.17`；协议基线变更须形成新的明确业主决定。 | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` 中超出 `1.2.17` 的特性统一归为 Phase 2 演进项，不得作为 Phase 1 冻结或合入的阻塞条件。此决定仅调整阶段归属，不预先批准任何 `1.3.0` 特性的最终设计。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 2 | 复核 Phase 1 文档、门禁及验收条件未将 `1.3.0` 特性列为前置要求；Phase 2 特性须另行评审和决定。 | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Phase 1 禁止静默 reinstatement。任何恢复必须以带新 provenance 的新 Revision/Claim 追加，保持 append-only；`ActorRef`、`ScopeRef` 与单调 `Epoch` 以 `crates/memory-domain` 和 `crates/memory-authorization` 已合入的强类型为权威基准。范围不包括外部联邦或密钥轮换的详细方案。证据锚点：`#2022`；`crates/memory-domain`；`crates/memory-authorization`。 | Phase 1 | 复核撤销后恢复路径不会重活化或改写原 Revision/Claim，且身份、Scope、Epoch 使用上述强类型；联邦与密钥轮换另按 Phase 2 复核。 | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | C / Storage | D 是唯一逻辑 Fence/Cursor 签发者；本地 SQLite 自增序列不得形成分叉签发权。FTS5 保持 `TO_VALIDATE`，仅允许作为外部内容索引进入并发测；只有 `SC-04..18`、`TAB-G1..G5` 与 Forget 擦除一致性全部通过后，才自动升格为 `DECIDED`。证据锚点：`#2022`；`crates/memory-event-store-sqlite`。 | Phase 1 | 复核所有 Fence/Cursor 均来自 D 的权威签发路径，且不存在本地 SQLite 分叉序列；FTS5 升格条件须有 `SC-04..18`、`TAB-G1..G5` 和 Forget 擦除一致性的完整全绿证据。 | `INDEX_ONLY` |
| C-DEC-012 | `SUPERSEDED` | C / Protocol | 撤回 C-DEC-008 关于 BMCP 1.2.17 是 Phase 1 唯一 `DECIDED` 协议基线的主张。依据是 `08-bmcp-protocol/protocol-index.md` 自身元数据与正文之间的三项独立矛盾：`:8` 的 `decision_status: Approved` 与正文 `:205` 声称的 `decision_status: Draft` 不一致；`:23` 的 `normative_status: Normative` 与正文 `:205` 声称的 `normative_status: Informative` 不一致；`:16` 的 `approval_applicability: Not-Applicable-To-Current-Version` 与 `:20` 的 `modification_status: Pending-Reapproval` 表明该批准不适用于当前版本且文件处于待重新批准状态。上述每一项均独立构成对 `:203` 所述“sole authoritative Phase 1 protocol baseline”主张的反证。BMCP 1.2.17 至多作为 Phase 1 比较基线；`canonical current version: NOT DECLARED` 继续有效。本记录作为追加记录写入，不改写任何既有行。证据锚点：`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#front-matter · 08-bmcp-protocol/protocol-index.md:8`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#section:bmcp-schema-consolidation-canonical-baseline · 08-bmcp-protocol/protocol-index.md:205`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#front-matter · 08-bmcp-protocol/protocol-index.md:23`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#section:bmcp-schema-consolidation-canonical-baseline · 08-bmcp-protocol/protocol-index.md:205`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#front-matter · 08-bmcp-protocol/protocol-index.md:16`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#front-matter · 08-bmcp-protocol/protocol-index.md:20`、`commit:1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c#section:bmcp-schema-consolidation-canonical-baseline · 08-bmcp-protocol/protocol-index.md:203`。补充分析（非裁决依据）：`commit:3fe7191c0f8e23e9ec445baac4283ecf4cc4c9e1#front-matter · 14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md:8`、`:48`；`commit:3fe7191c0f8e23e9ec445baac4283ecf4cc4c9e1#front-matter · 14-ai-development/adr/OWNER-RULING-bmcp-conformance-claims-2026-12-01.md:8`、`:45`；`commit:3fe7191c0f8e23e9ec445baac4283ecf4cc4c9e1#front-matter · 14-ai-development/adr/OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01.md:8`、`:42`；`commit:3fe7191c0f8e23e9ec445baac4283ecf4cc4c9e1#front-matter · 14-ai-development/adr/OWNER-RULING-gate-deadlocks-2026-12-01.md:8`、`:43`。这些 ADR 仅作 supporting analysis only; the cited record is Under-Review and is not an approval。 | Phase 1 | 本记录仅在 Owner acceptance 已被记录后生效。上述 ADR 锚点仅能通过 `3fe7191c0f8e23e9ec445baac4283ecf4cc4c9e1` 定位；该提交不是基线 `1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c` 的祖先，且四个 ADR 文件均不存在于该基线。 | `INDEX_ONLY` |

## 6. 跨分区 ADR 索引

以下条目属于 `14-ai-development/adr/` 分区。本表仅提供跨分区导航，不修改其正文、状态或治理效力。

| 标识 | 状态 | 所属分区 | 主题 | 处置 |
|---|---|---|---|---|
| ADR-RUN-001 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-002 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-003 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-004 | `INDEX_ONLY` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |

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
