---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md"
    en: "docs/en/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md"
---
# 确定性抽取、时空锚定与增量合并契约
- 文档 ID：E-EXTRACTION-CONSOLIDATION-001
- 状态：`DRAFT / CANDIDATE`（Issue `#3342`，波次 `CM13-02`；待独立 Owner 评审）; Owner：E — Memory Compiler（协同 B、D、A）
- 源规范：[04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md](../../../04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md)
- 源版本：028e80c9f4e1f3af3d28b599a7aecbc1c0350d85
- 对应英文：[Deterministic Extraction, Temporal Anchoring, and Incremental Consolidation Contract](../../en/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md)
## 1. 范围、不变量与上游折回登记
本配套规范收口 Issue `#3342`（`CM13-02`，`04-memory-compiler/`）的纯架构契约缺口，覆盖在线抽取路由纠偏、两阶段约束解码（`C-DEC-002`）、强类型实体/共指与相对时间锚定、在线增量合并代数，以及治理与双语一致性。本规范严格对齐既有规范不变量 `I-03`、`I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`，不新增任何不变量，且零物理运行态 crate 绑定。离线情景→语义批量巩固归 `[CM13-04]`；多模态 source-span 编码归 `[CM13-05]`。
为确保与并行开放 PR（含 `#3060`、`#3511`、`#3513`）零文件碰撞，以下上游热点文件的机械折回项显式登记于此，待前述 PR 合入后统一对齐：
- `04-memory-compiler/extraction-and-normalization.md`（及 `docs/{en,zh-CN}/`）：§7 L149–L150 路由反转修复、§6.3 强类型模型、`verification_status: Unverified` 校准，以及 ZH-CN `T18` 补译 `UNKNOWN 必须保持非最终状态。`。
- `docs/{en,zh-CN}/04-memory-compiler/consolidation-and-conflict-resolution.md`（无根源 EN/ZH 双语对；规范根文件 `04-memory-compiler/consolidation-and-conflict-resolution.md` 尚未物化）：规范根文件物化与 Phase 1 `relation = reinstate` 废除。; `04-memory-compiler/compiler-overview.md` 与 `04-memory-compiler/README.md`（及 `docs/{en,zh-CN}/`）：将 `MC-AT-19/20` 错引修正为 `MC-AT-09/10` 并消除幽灵根引用。
## 2. 规则优先路由修复与两阶段约束解码（`C-DEC-002`）
### 2.1 规范性抽取路由纠偏
为守住「规则优先」红线，规范性取代 `extraction-and-normalization.md` §7（L149–L150）中的反转分支如下：
```mermaid
flowchart TD
  A[Normalized Source Event] --> B{Deterministic Rule Extractor}
  B -->|sufficient| C[Schema / Span / Scope Validation]
  B -->|uncertain| D[Optional Model-Assisted Extraction]
  D --> C
  C -->|valid| E[Validated ExtractionIR]
  C -->|repairable retry <= 2| D
  C -->|budget exhausted / fatal| F[PARTIAL or QUARANTINED]
```
### 2.2 两阶段解耦抽取与五项确定性后置校验器
鉴于强格式约束会显著削弱复杂推理质量（Tam et al., arXiv:2408.02442），而语法约束解码仅保语法不保源字节真实性（XGrammar, arXiv:2411.15100；Outlines, arXiv:2307.09702），模型辅助抽取 MUST 采用两阶段解耦流水线：
1. **Pass 1（规则优先 + 可选自由草稿）**：先执行确定性规则抽取；仅对 `uncertain` 片段在预算内触发无格式束缚的推理草稿。
2. **Pass 2（CFG / JSON-Schema 约束投影）**：将 Pass 1 候选投影至封闭 `ExtractionIR` 语法，禁止自由逃逸字段。
每份 `ExtractionIR` 离开编译阶段前 MUST 全部通过以下 5 项确定性后置校验器：
| 校验器 | 规范性要求 | 违例处置 |
| --- | --- | --- |
| `SCHEMA_CONFORMANCE` | 严格满足 JSON-Schema 与封闭枚举，零未知必填字段 | 拒绝并有界修复 |
| `SPAN_BYTE_GROUNDING` | 每个 `source_span` MUST 对齐合法 UTF-8 字节边界且与原文逐字节一致（`I-05`） | 拦截伪造 span 并有界修复 |
| `MODALITY_NON_PROMOTION` | MUST NOT 将 `plan`、`intent`、`prediction` 或 `pending_action` 升格为 `outcome` 或已核验事实（`I-06`） | 拒绝升格；钳制或隔离 |
| `SCOPE_IMMUTABILITY` | MUST 忽略模型输出的 `scope`、`principal` 或 `environment` 字段；仅绑定已认证入口上下文（`I-12`、`I-13`） | 剥离/拦截跨 Scope 注入 |
| `BOUNDED_REPAIR_POLICY` | 有界修复重试 MUST NOT 超过 `2` 次（`retry_count <= 2`）；超限降级 `PARTIAL` 或 `QUARANTINED`；`UNKNOWN` MUST 保持非最终状态 | Fail-closed 降级 |
## 3. 强类型 `EntityMention`、`CoreferenceLink` 与 `TimeMention` 锚定契约
### 3.1 实体提及与局部共指契约
```text
EntityMention {
  mention_id: OpaqueId
  surface_text: String
  source_span: Utf8ByteSpan
  coref_cluster_local_id: OpaqueId
  coref_resolution_status: resolved_local | ambiguous | unresolved_coref | cross_turn_deferred
  entity_ref: TypedObjectRef?   # 预留回填槽位；规范实体身份由 D 独占
}
CoreferenceLink {
  anaphor_mention_id: OpaqueId
  antecedent_mention_id: OpaqueId?
  resolution_status: resolved_local | ambiguous | unresolved_coref | cross_turn_deferred
  evidence_span: Utf8ByteSpan
}
```
歧义代词或跨轮指代 MUST 输出 `ambiguous`、`unresolved_coref` 或 `cross_turn_deferred`；编译器 MUST NOT 自行猜测或合并规范实体（归 D Entity Manager 权威）。
### 3.2 相对时间锚定优先级（`I-15`）
遵循规则优先 TIMEX3 归一化范式（SUTime, ACL L12-1122），每个 `TimeMention` 严格按以下锚点优先级将相对时间解析为左闭右开绝对区间 `[valid_interval_start, valid_interval_end)`：
1. `in_text_explicit_date`（最高优先级）
2. `utterance_event_time`
3. `document_recorded_time`（最低优先级）
```text
TimeMention {
  mention_id: OpaqueId
  raw_expression: String
  source_span: Utf8ByteSpan
  anchor_source: in_text_explicit_date | utterance_event_time | document_recorded_time | none
  resolution_status: resolved_interval | unresolved_time
  valid_interval_start: Instant?
  valid_interval_end: Instant?
}
```
缺少合法锚点或时区时，`resolution_status` MUST 为 `unresolved_time`。模型 MUST NOT 猜测当前墙钟日期，亦 MUST NOT 覆盖 `event_time` 或 `recorded_time`（`I-15`）。
## 4. 在线增量合并动作代数与 `reinstate` 废除
增量抽取动作（Mem0/LightRAG 范式中的 `NOOP`、`ADD`、`UPDATE`、`DELETE`）MUST 全部映射为非破坏性 append-only 规范提案，守住 `I-14`：
| 增量动作 | 规范性 Append-Only 提案 | 语义与不变量约束 |
| --- | --- | --- |
| `NOOP` | `NOOP_ATTACH_EVIDENCE` | 幂等挂载证据，零 Claim 变更 |
| `ADD` | `PROPOSE_CREATE_OR_APPEND_CLAIM` | 携带完整溯源创建或追加候选 Claim（`I-05`） |
| `UPDATE`（无交集时序演化） | `PROPOSE_SUPERSEDE` | 闭合旧 `valid_interval_end` 并追加后继 Claim，零原地覆写 |
| `UPDATE`（重叠时段语义冲突） | `PROPOSE_CONFLICT_SET` | 开启/扩展可审计 `ConflictSetProposal`（`I-14`），严禁静默覆盖 |
| `DELETE` | `PROPOSE_RETRACT` | Append-only 撤回并保留血缘，严禁物理删除 |
**Phase 1 `reinstate` 废除（`C-DEC-010`）**：在 Phase 1 废除并静态拒绝 `ClaimRevisionProposal` 中的 `relation = reinstate` 枚举值，以强制执行 `C-DEC-010`（禁止静默恢复已撤回或已遗忘 Claim）。
## 5. 治理一致性与可证伪 CI 门禁
- **治理与双语一致性**：规范编译器阻塞项编号为 `MC-AT-09` 与 `MC-AT-10`（取代 `compiler-overview.md` 中的 `MC-AT-19/20` 错引）；`T18` MUST 保持双语对齐 `UNKNOWN MUST remain non-final.` / `UNKNOWN 必须保持非最终状态。`；未核验文档 MUST 标注 `verification_status: Unverified`。
- **`Gate-CM13-02-A`（Schema 与 Span 防幻觉门禁）**：20 类畸形输出 100% 拒绝且 `retry_count <= 2`；伪造 UTF-8 span、`plan/intent` 模态升格与跨 Scope 注入拦截率 100%。; **`Gate-CM13-02-B`（时空锚定与共指门禁）**：中英文相对时间夹具精确率 `>= 95%`，无锚点/模糊输入幻觉补全率 `= 0%`；歧义代词 100% 输出 `ambiguous` 或 `unresolved_coref`。
- **`Gate-CM13-02-C`（动作代数与双语门禁）**：属性测试证明 `UPDATE`/`DELETE` 0 原地覆写、无交集有效时间窗 0 误报冲突、静态拒绝 Phase 1 `reinstate`，并校验规范根存在性与 `MC-AT-*` 引用有效性。
