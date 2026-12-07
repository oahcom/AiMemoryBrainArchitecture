
# Memory IR 与 Memory Compiler 架构突破研究

- 研究编号：MB-IR-001
- 修订轮次：M21 Round 1
- 状态：CANDIDATE / TO_VALIDATE
- 审计基线：`40afc35eb83761aa0f64dac893198bb064542a49`
- 规范依据：V3 架构冻结契约

## 1. 执行摘要

本研究评估：在现有 Compiler 内引入轻量、类型化、版本化的 Memory Intermediate Representation（Memory IR），是否能够减少重复转换。

建议仍然是有条件的：

**先评估 Shadow IR，再考虑增加任何生产表示。**

Memory IR 不得：

- 成为第二套 Canonical Schema。
- 拥有 Canonical Identity 或 Lifecycle。
- 建立 Forget 或 Permission 权威。
- 替代现有 Compiler Pipeline。
- 引入独立持久化或事务所有权。
- 绕过批准的 Canonical Commit 和 Publication 边界。

## 2. 冻结基线与领域决策

### 2.1 Compiler 权威边界

V3 契约确立以下相关边界：

- `memory-domain` 拥有规范领域值对象。
- `memory-compiler` 属于应用层组件。
- Compiler 通过批准的领域和 Storage Ports 协作。
- SQLite 专属持久化位于 Compiler 之外。
- `memory-event-store-sqlite` 是 Event Store Ports 唯一物理适配器。
- Canonical Commit 和 D Fence 权威不得在 IR 内重复建立。

Compiler 必须遵守批准的依赖和事务架构。

### 2.2 Fact 与 Claim

历史报告曾将 Fact/Claim 关系描述为 ADR-BLOCKED。

OWNER-DECISION-FACT-CLAIM-001 仅取代了“尚未选择任何语义选项”这一早期表述：该决议已选择 Option A（Fact attestation 与 Claim proposition 分离），并确定 FactRevision -> ClaimRevision 1:N 为语义关系；在该决议自身 §8 条件满足之前，B-ADR-FACT-CLAIM-001 对规范 Schema 冻结及下游实现映射仍保持 ADR-BLOCKED，任何消费者均不得将该语义选择视为 Schema 冻结授权。

当前冻结关系为：

`FactRevision -> ClaimRevision 1:N`

Memory IR 在表示 Revision 级候选和 Commit Projection 时必须保留这一关系。

不得将 Fact 和 Claim 解释为可互换对象，也不得自行创造另一种关系。

### 2.3 阶段边界

Memory IR 是研究提案，不构成在 Phase 1 引入 Phase 2 能力的授权。

任何实现都必须遵守适用的 V3 阶段边界和验收约束。

## 3. 建议的 IR 边界

窄范围 IR 可以包含四个概念层。

| 层级 | 职责 | 权威性 |
|---|---|---|
| L0 Source Envelope | 不可变来源引用和输入元数据 | 非权威 |
| L1 Extraction IR | 提取出的 Mention 和 Assertion Candidate | 非权威 |
| L2 Semantic IR | 经过验证的候选关系、时间及 Scope 限定 | 非权威 |
| L3 Commit Projection | 映射到批准的规范提交合同 | D 保持权威 |

### 3.1 L0 — Source Envelope

可能包含：

- 来源身份。
- 来源版本。
- 来源摘要。
- 来源定位器。
- 接收元数据。
- 适用 Scope 引用。

来源被接收，不代表其内容自动成为规范事实。

### 3.2 L1 — Extraction IR

可能包含：

- Entity Mention。
- Assertion Candidate。
- Event Candidate。
- Evidence Span。
- Extraction Diagnostic。

模型生成结果始终是提案。

### 3.3 L2 — Semantic IR

可能包含：

- 类型化候选关系。
- 时间限定。
- Scope 限定。
- Evidence Link。
- Provenance Edge。
- Conflict Set。
- Validation Finding。

语义验证不能独立授权发布。

### 3.4 L3 — Commit Projection

L3 将经过验证的候选数据映射到当前规范提交合同。

它不得：

- 独立铸造 Canonical ID。
- 建立 Lifecycle Transition。
- 建立 Authorization。
- 推进 D Fence。
- 直接提交 SQLite。
- 在必要权威门禁之前发布。

## 4. Compiler Pass 与 Provenance

一个可能的窄范围 Pipeline：

1. 解析和规范化来源输入。
2. 提取候选信息。
3. 验证结构和类型。
4. 验证 Scope 与适用时间约束。
5. 附加 Evidence 和 Provenance。
6. 保留冲突并提出处理建议。
7. 生成符合 D 合同的 Commit Projection。
8. 通过现有 Canonical Commit 边界提交。
9. 只有在适用依赖和权威门禁满足后才发布。

### 4.1 Provenance 要求

候选 IR 应保留：

- 精确来源版本和摘要。
- 来源定位器或 Span。
- 父级候选引用。
- 转换身份和版本。
- 输入与输出摘要。
- 适用时的模型和 Prompt 元数据。
- 相关 Schema 和 Policy 版本。
- 明确的来源不可用或脱敏原因。

需要结构化 Lineage 时，单一自由文本 Provenance 字段并不足够。

### 4.2 可重复处理等级

| 等级 | 含义 |
|---|---|
| R0 | 纯确定性转换 |
| R1 | 固定外部依赖 Snapshot 后可重复 |
| R2 | 重用已记录模型输出，确定性执行下游处理 |
| R3 | 重新调用模型，因此属于一次新尝试 |

Replay 绝不能意味着旧 Authorization 或 Forget Receipt 仍然有效。

## 5. 验证、迁移与风险

### 5.1 必需对照

引入 IR 之前，必须使用相同来源输入与现有 Compiler 比较。

测量：

- Candidate 输出等价性。
- Provenance 完整度。
- 重复转换数量。
- Schema 和 Adapter 数量。
- 确定性 Replay。
- 增量失效精度。
- 内存和 CPU 开销。
- 故障与恢复行为。

### 5.2 迁移顺序

1. 保留现有生产路径。
2. 选择一种有代表性的来源类型。
3. 生成 Shadow IR，不改变 Canonical Write。
4. 对比输出和诊断。
5. 与受影响 Owner 审查设计。
6. 只有实测证明收益并取得批准后，才考虑窄范围迁移。
7. 保留回滚路径。

### 5.3 风险

- 重复表示和转换。
- 版本兼容成本。
- Provenance 不完整。
- 增量失效错误。
- 过期治理证据。
- 意外扩大 Compiler 权威。
- 历史 Schema 迁移复杂度。

## 6. 未决问题

**OQ-01 — 现有能力**

当前详细 Compiler 契约是否已经提供拟议的类型化表示和 Provenance 能力？

**OQ-02 — 增量正确性**

如何在不复用过期 Permission 或 Forget 证据的情况下，精确失效受影响的 Derivation Graph？

**OQ-03 — 采用门槛**

需要实测证明转换复杂度降低多少，才足以合理引入和维护独立 IR 版本化合同？

## 7. 最终裁决

| 决策 | 状态 |
|---|---|
| V3 领域和事务权威 | DECIDED |
| FactRevision 到 ClaimRevision 关系 | DECIDED |
| Memory IR 作为内部候选 | CANDIDATE |
| Shadow 评估 | RECOMMENDED |
| 生产采用 | NOT APPROVED |
| 替代规范领域对象 | REJECTED |
| 独立 IR 持久化权威 | REJECTED |

**结论：Memory IR 可能适合作为 Compiler 内部的窄范围合同，但在生产采用之前，必须先与现有能力进行对照并证明实际价值。**
