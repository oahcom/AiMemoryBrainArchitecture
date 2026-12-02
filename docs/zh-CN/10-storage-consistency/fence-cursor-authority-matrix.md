---
document_metadata:
  domain: consistency-recovery
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Static source scan at 1a271c6e1ba8e23e55c02186e3825ae315fde7aa only; no runtime provenance, signature or D service evidence is claimed."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Audit of who issues, holds, reads and compares logical Fence/Cursor values across the 13 crates"
    canonical_scope_id: "consistency-recovery/fence-cursor-authority-matrix"
    canonical_scope_keywords:
      - forget-fence
      - commit-cursor
      - d-sole-issuer
      - storage-projection
      - audit
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/fence-cursor-authority-matrix.md"
    en: "docs/en/10-storage-consistency/fence-cursor-authority-matrix.md"
    zh-CN: null
---

# Fence/Cursor 签发者—持有者—读取者权威矩阵审计（CANDIDATE）

## 1. 审计范围与判定口径

本审计基于 `AiMemoryBrainArchitecture` 仓库 commit：

`1a271c6e1ba8e23e55c02186e3825ae315fde7aa`

扫描范围为 `crates/**/*.rs` 下的 13 个 Rust crate，使用正则：

`fence|Fence|FENCE|cursor|Cursor|CURSOR|next_seq|sequence|epoch|Epoch`

共命中 2,647 行：memory-storage-sqlite（636）、memory-event-store-sqlite（463）、memory-authorization（416）、memory-compiler（315）、brain-cli（262）、memory-context（189）、bmcp-protocol（168）、memory-storage（69）、memory-store（58）、memory-runtime（56）、bmcp-server（7）、agent-integration（7）、memory-domain（1）。

唯一权威裁决依据为 `AID-2026-707/prompt-v1.md:84-91`：D 是逻辑 Fence/Cursor 值的唯一签发者和权威主体。Storage 可以持久化并执行精确的 D 签发值，但不得独立创建、签发或推进逻辑 generation/cursor 值。配套规范要求见 `10-storage-consistency/storage-physical-consistency-contract.md:294-315,367`。

D 不是仓库中的独立 crate。字符串常量 `"D"` 本身不构成经过身份认证的 D 签发证明。

## 2. 权威矩阵

| 签发者 | 点位（文件:行） | 持有者 | 读取者 | 比较者 | 持久化位置 | 事务边界 | 是否违反「D 唯一签发」 |
|---|---|---|---|---|---|---|---|
| SQLite Storage（`Self::next_fence_sequence`） | `crates/memory-storage-sqlite/src/lib.rs:1098-1112` | `canonical_forget_fences.fence_sequence` | `is_fenced`：`lib.rs:170`；幂等读取：`lib.rs:1085` | `ensure_not_forgotten`：`lib.rs:187` | SQLite `canonical_forget_fences` | 位于 `forget_memory` 事务内：`lib.rs:1055,1098-1112` | **是 — VIOLATION。** Storage 计算 `MAX(fence_sequence)+1` 并在 `lib.rs:1124` 对外返回。 |
| SQLite Storage（`Self::next_fence_sequence`） | `crates/memory-storage-sqlite/src/lib.rs:1194-1196` | `canonical_forget_fences.fence_sequence` | 幂等读取：`lib.rs:1177` | `ensure_not_forgotten`：`lib.rs:187` | SQLite `canonical_forget_fences` | 位于 `forget_version` 事务内：`lib.rs:1128,1194-1196` | **是 — VIOLATION。** Storage 独立递增并分配返回的逻辑序号；已有记录在 `lib.rs:1175-1188` 原值返回。 |
| 调用方提供权威值，Storage 负责持久化 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:87,94-110,158-194` | `authoritative_canonical_fences` 和 `canonical_authority_watermarks` | `read_watermarks`：`authoritative_fence.rs:64`；`canonical_authority_watermarks`：`:81`；`is_fenced`：`lib.rs:170` | 四元组幂等比较和水位回退检查：`authoritative_fence.rs:158-177` | SQLite `authoritative_canonical_fences`；`canonical_authority_watermarks` | 现有证据未确定确切事务边界 | **UNVERIFIABLE。** 值由调用方提供并被持久化，但 `authoritative_fence.rs:21-29,94-110` 没有签名、签发者凭据或 D 服务验证。 |
| 调用方提供索引水位 | `crates/memory-storage-sqlite/src/fts5.rs:120,148-174` | `fts5_index_watermarks` | `fts5_watermark`（生产 API 见 `lib.rs` 导出清单） | 单调不回退校验：`fts5.rs:148-155` | SQLite `fts5_index_watermarks` | 现有证据未确定确切事务边界 | **否 — NON-AUTHORITATIVE (physical bookkeeping)。** 这些字段是索引水位，不是 D 逻辑 Fence/Cursor 签发值；`fts5.rs:62` 建表时没有 issuer 列。 |
| 调用方提供投影值 | `crates/memory-storage-sqlite/src/projection_gate.rs:46,78-96` | `storage_projections` | `projection_gate`：`projection_gate.rs:127` | generation 严格递增、cursor/fence 不回退：`projection_gate.rs:78-86` | SQLite `storage_projections` | 现有证据未确定确切事务边界 | **否 — NON-AUTHORITATIVE (physical bookkeeping)。** 值全部由调用方提供，`projection_gate.rs:89-96` 的表结构没有 issuer 列。 |
| SQLite Storage（`MAX(generation)+1`） | `crates/memory-storage-sqlite/src/projection_gate.rs:204,234-246,266` | `storage_projections.generation` | `projection_gate`：`projection_gate.rs:127` | 在 `projection_gate.rs:234-238,187-191` 比较必需 D cursor/fence 与存储值 | SQLite `storage_projections` | 现有证据未确定确切事务边界 | **否 — NON-AUTHORITATIVE (physical bookkeeping)。** 这是本地分配的投影 generation，与调用方提供的 `d_fence_generation`、`d_commit_cursor` 不同，并在 `projection_gate.rs:266` 返回。 |
| Event-store SQLite（`fence_meta.next_seq`） | `crates/memory-event-store-sqlite/src/forget_fence.rs:102,125-150` | `forget_fence.fence_seq` 和 `fence_meta.next_seq` | `forget_fence.rs:116,228` | 通过 `next_seq` 本地顺序分配 | 独立 SQLite fence 数据库；`forget_fence` 和 `fence_meta`：`forget_fence.rs:64-74` | 位于 `record_forget` 事务内：`forget_fence.rs:125-145` | **是 — VIOLATION。** Event store 独立分配初值为 1 的逻辑 fence 序号；该数据库明确位于 event-store 备份/恢复范围之外：`forget_fence.rs:1-5`。 |
| 调用方提供、issuer 字符串为 `"D"` 的投影 | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:411,427,492-550` | `authoritative_target_fences` | `is_namespace_fenced`：`authoritative_fence.rs:227`；`is_target_fenced`：`:385`；已存行校验：`:475` | 回退和同 generation 冲突检查：`:492-505` | SQLite `authoritative_target_fences` | 现有证据未确定确切事务边界 | **UNVERIFIABLE。** 代码检查调用方提供的 issuer 字符串，但没有密码学或凭据验证证明这些值由 D 签发：`:58,427,475`。 |
| 调用方提供、issuer 字符串为 `"D"` 的投影 | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:242,252` | namespace 级 `authoritative_target_fences` 投影及水位 | `is_namespace_fenced`：`authoritative_fence.rs:227` | `:252` 的 issuer 相等性检查及投影实现中的相关权威性检查 | SQLite authoritative target-fence projection | 现有证据未确定确切事务边界 | **UNVERIFIABLE。** issuer 检查只能证明字符串相等，不能证明经过身份认证的 D 来源：`authoritative_fence.rs:58,252`。 |
| 本地 admission 实现 | `crates/memory-compiler/src/admission.rs:916-939` | `admission_meta.fence_generation` 和 `admission_meta.protocol_sequence` | `observe_fence`：`admission.rs:900-913` | `final_publication_gate`：`admission.rs:952-982` | SQLite `admission_meta`，初值见 `admission.rs:427-432` | 位于 `install_fence` 事务内：`admission.rs:916-939` | **是 — VIOLATION。** 实现独立递增并返回 `fence_generation`；其文档明确说明这不是 D 服务 API：`admission.rs:944-946`。 |
| MemoryStore 对 SQLite Storage 的委托 | `crates/memory-store/src/lib.rs:180,193` | 没有独立持有者；返回底层 Storage 的 `i64` 序号 | `brain-cli/src/main.rs:987-1005` | 继承底层 SQLite 实现 | 继承 `canonical_forget_fences` 持久化 | 继承 W1/W2 | **是 — 继承性违反。** 该包装层调用 `self.storage.forget_memory` 和 `forget_version`，不独立签发值：`memory-store/src/lib.rs:180,193`。 |
| 测试替身（`FakeStorage`） | `crates/memory-store/src/lib.rs:219,271-274,685,740` | 内存中的 `next_fence_sequence` | 测试调用点：`:685,740` | 测试内部递增 | 测试内存状态 | 仅测试环境；无生产事务 | **否 — 不构成运行时签发。** `memory-store/src/lib.rs:219` 起于 `#[cfg(test)]`，不纳入生产权威性结论。 |
| 测试替身（`trait_guarantees`） | `crates/memory-storage/tests/trait_guarantees.rs:605,649` | 测试本地 `next_sequence` | 测试断言：`:605,649` | `saturating_sub(1)` 转换 | 测试本地状态 | 仅测试环境 | **否 — 不构成运行时签发。** 序号在测试实现中生成，不属于生产签发者：`trait_guarantees.rs:605,649`。 |
| Storage fence-state 读取器 | `crates/memory-storage-sqlite/src/lib.rs:170-187` | 已有 canonical 和 authoritative fence 记录 | `is_fenced` 和 `ensure_not_forgotten` | target 存在性及 parent Version 拒绝检查 | 读取 `canonical_forget_fences` 和 `authoritative_canonical_fences` | 读取事务边界未由现有证据确定 | **不构成签发。** 此处读取并执行已有 fence 状态：`lib.rs:170-187`。 |
| Storage 幂等读取器 | `crates/memory-storage-sqlite/src/lib.rs:1085,1177` | 已有 `fence_sequence` | `forget_memory` 和 `forget_version` 幂等分支 | 已有 target 记录匹配 | SQLite `canonical_forget_fences` | 位于各自操作路径中；独立读取事务边界未确定 | **不构成新签发。** 已有存储序号原值返回：`lib.rs:1085,1175-1188,1177`。 |
| Storage 水位读取器 | `crates/memory-storage-sqlite/src/authoritative_fence.rs:64,81` | `canonical_authority_watermarks` | `read_watermarks` 和 `canonical_authority_watermarks` | 用于 authoritative fence 应用及投影检查 | SQLite `canonical_authority_watermarks` | 读取事务边界未由现有证据确定 | **不构成签发。** 此处读取已持久化的权威水位：`authoritative_fence.rs:64,81`。 |
| Storage 投影门读取器/比较器 | `crates/memory-storage-sqlite/src/projection_gate.rs:127,180-191` | `storage_projections` | `projection_gate` | 必需 D cursor/fence 比较；generation 损坏检查 | SQLite `storage_projections` | 读取事务边界未由现有证据确定 | **不构成 D 签发。** 此处根据调用方要求和已持久化投影值评估可服务性：`projection_gate.rs:127,180-191`。 |
| Event-store 本地 fence 读取器 | `crates/memory-event-store-sqlite/src/forget_fence.rs:116,228` | `forget_fence.fence_seq` 和 `fence_meta.next_seq` | fence 查询和 `is_fenced` 系列 | 基于本地序号评估 fence 状态 | 独立 SQLite fence 数据库 | 读取事务边界未由现有证据确定 | **不构成额外签发。** 这些点读取本地分配的序号系统：`forget_fence.rs:116,228`。 |
| Event-store authoritative fence 读取器 | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:227,385` | `authoritative_target_fences` | `is_namespace_fenced`、`is_target_fenced` | 已有 authoritative target-fence 状态 | SQLite `authoritative_target_fences` | 读取事务边界未由现有证据确定 | **不构成签发。** 这些函数读取已有 authoritative 投影记录：`authoritative_fence.rs:227,385`。 |
| Compiler authoritative fence 读取器/比较器 | `crates/memory-compiler/src/authoritative_fence.rs:67,80,138` | Compiler fence-gate 状态 | `AuthoritativeCompilerFenceGate::evaluate_scopes` 和 publication authority | scope 可见性与发布 fence 评估 | 持久化位置未由现有证据确定 | 事务边界未由现有证据确定 | **未证实存在签发。** 这些是评估/发布权威接口；完整来源和持久化行为需要进一步证据：`authoritative_fence.rs:67,80,138`。 |
| Authorization 内存 fence 状态 | `crates/memory-authorization/src/forget_fence.rs:117-133` | `HashMap<AuthorizationResourceRef, ForgetFenceState>` | `ForgetFence::state`：`:133` | `set_state`：`:129` 和状态查询 | 仅进程内存；无持久化序列 | 无数据库事务 | **否 — NON-AUTHORITATIVE (physical bookkeeping)。** 这是纯内存状态，不包含持久化逻辑序号：`forget_fence.rs:117-133`。 |
| CLI authoritative restore 参数组装 | `crates/brain-cli/src/main.rs:1167-1185` | 构造的 `AuthoritativeFenceProjection` | `run_restore_authoritative` | `AuthorityRestoreGate` 和后续恢复校验 | 通过 event-store 投影应用路径持久化；确切事务边界未确定 | 确切事务边界未由现有证据确定 | **UNVERIFIABLE。** CLI 自行提供 `D_AUTHORITY_ISSUER` 和运维输入的 generation/epoch 参数；cursor 和 digest 来自已有存储值：`main.rs:1170-1172,1179`。 |

## 3. 越权签发点

### VIOLATION — `crates/memory-storage-sqlite/src/lib.rs:1098-1112`

`forget_memory` 从 SQLite 计算 `MAX(fence_sequence)+1`，并将结果作为逻辑 fence 序号持久化，在 `lib.rs:1124` 对外返回。该行为直接违反 D 唯一签发要求。

### VIOLATION — `crates/memory-storage-sqlite/src/lib.rs:1194-1196`

`forget_version` 独立分配下一个逻辑 fence 序号并持久化。`lib.rs:1175-1188` 的已有记录幂等分支，不改变新记录路径存在的越权分配事实。

### VIOLATION — `crates/memory-event-store-sqlite/src/forget_fence.rs:125-150`

`record_forget` 读取并推进独立的 `fence_meta.next_seq` 计数器，在 `:150` 返回本地分配的序号。这构成第二套本地逻辑 fence 序号签发机制。该数据库明确独立于 event-store 备份/恢复范围：`forget_fence.rs:1-5`。

### VIOLATION — `crates/memory-compiler/src/admission.rs:930-939`

`install_fence` 独立递增 `fence_generation` 和 `protocol_sequence`，持久化并返回收据。该本地 fence generation 随后由 `admission.rs:952-982` 的 `final_publication_gate` 消费和比较。其自身文档明确说明它不是 D 服务 API：`admission.rs:944-946`。

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/projection_gate.rs:243-266`

`rebuild_projection_from_authority` 使用 `MAX(generation)+1` 分配本地投影 `generation`。该值是 Storage 投影标识，与 `projection_gate.rs:234-238` 校验的 D 签发输入 `d_fence_generation`、`d_commit_cursor` 不同。现有证据没有将其认定为 D 逻辑 Fence/Cursor 值。

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/fts5.rs:148-174`

`advance_fts5_watermark` 在单调性校验后持久化调用方提供的索引水位字段。`fts5.rs:62` 的表结构没有 issuer 列；这些字段描述索引进度，不是独立签发的 D 逻辑 Fence/Cursor。

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-storage-sqlite/src/projection_gate.rs:78-96`

`record_projection` 持久化调用方提供的投影 generation、D cursor 和 D fence 字段。该函数执行单调性校验，但不独立创建 D 权威值。

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-authorization/src/forget_fence.rs:117-133`

Authorization fence 是进程本地 `HashMap` 状态机制，没有持久化序列分配，不构成独立的逻辑 Fence/Cursor 签发者。

### NON-AUTHORITATIVE (physical bookkeeping) — `crates/memory-store/src/lib.rs:180,193`

`MemoryStore` 是薄委托层。它暴露底层 Storage 返回的序号，但不独立分配序号。实际违规点是 W1/W2：`memory-storage-sqlite/src/lib.rs:1098-1112,1194-1196`。

### UNVERIFIABLE — `crates/memory-storage-sqlite/src/authoritative_fence.rs:87-110,179-210`

Storage API 接受调用方提供的 D 权威字段并持久化。输入校验和水位检查不能证明所声称的签发者身份。要确认调用方提供的值均由 D 真实签发，需要经过身份认证的调用方身份、签名签发记录或等价的可验证来源证据。

### UNVERIFIABLE — `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58,427,475,507-550`

Event-store 投影实现检查 `issuer == "D"`，但 issuer 是调用方提供的字符串。要证明实际 D 签发，必须提供签名或凭据验证证据；现有实现事实中不存在该证据。

### UNVERIFIABLE — `crates/memory-event-store-sqlite/src/authoritative_fence.rs:242-252`

namespace 级投影路径同样只检查 issuer 字符串。现有证据不能证明 D 身份经过认证，也不能证明权威值具有经过签名的来源。

## 4. UNVERIFIABLE

以下问题不能仅根据现有静态实现证据作出判定。

1. **D 签发值的真实性。** 所需证据：可验证的签发机制，例如 D 签名密钥、签名验证、经过身份认证的服务凭据或等价的可信签发通道。相关位置：`memory-storage-sqlite/src/authoritative_fence.rs:87-110,158-194`；`memory-event-store-sqlite/src/authoritative_fence.rs:58,242-252,411-550`。

2. **权威投影输入的实际运行时来源。** 所需证据：完整生产调用点清单、调用方身份及认证配置，以及能够显示 `AuthoritativeCanonicalFence` 和 `AuthoritativeFenceProjection` 来源的运行时追踪。相关位置：`memory-storage-sqlite/src/authoritative_fence.rs:21-29,87`；`memory-event-store-sqlite/src/authoritative_fence.rs:411`；`brain-cli/src/main.rs:1167-1185`。

3. **本地 admission fence 是否属于独立领域 fence，还是 D 逻辑 Fence。** 所需证据：明确规定 `admission_meta.fence_generation` 语义和权威域的架构决策，以及它与 D 逻辑 Fence 值之间经过批准的映射或隔离定义。相关位置：`memory-compiler/src/admission.rs:916-939,944-982`。

4. **Authoritative projection 写入的确切事务及原子性边界。** 所需证据：完整外围事务实现、连接所有权、commit/rollback 行为，以及相关跨组件协调机制。相关位置：`memory-storage-sqlite/src/authoritative_fence.rs:179-210`；`memory-storage-sqlite/src/fts5.rs:148-174`；`memory-storage-sqlite/src/projection_gate.rs:78-96,234-266`；`memory-event-store-sqlite/src/authoritative_fence.rs:507-550`。

5. **跨服务线性化与一致性保证。** 所需证据：实际实现的 D 服务 API 或明确的跨服务协调协议，包括 commit/visibility 保证以及故障和恢复语义。现有事实表明仓库内没有 D 服务实现；相关本地实现文档位于 `memory-compiler/src/admission.rs:944-946`。

6. **Compiler 侧 authoritative publication 接口的完整语义。** 所需证据：完整实现及调用方，证明 compiler fence 值如何获取、持久化、刷新，以及如何与 D 权威值进行校验。相关位置：`memory-compiler/src/authoritative_fence.rs:67,80,138`。

7. **Storage projection generation 是否被外部当作逻辑权威值消费。** 所需证据：完整调用点及 API 消费者分析，证明 `rebuild_projection_from_authority` 返回值仅用于物理投影 generation，或明确显示它被暴露为逻辑 Fence/Cursor 值。相关位置：`memory-storage-sqlite/src/projection_gate.rs:204-266`。

8. **所有签发和投影路径的完整生产可达性。** 所需证据：覆盖 `forget_memory`、`forget_version`、`record_forget`、`install_fence`、`apply_authoritative_forget_fence`、`apply_projection` 和 `apply_target_projection` 的生产调用图及运行时执行追踪。相关位置：`memory-storage-sqlite/src/lib.rs:1055-1196`；`memory-event-store-sqlite/src/forget_fence.rs:102-150`；`memory-compiler/src/admission.rs:916-939`；`memory-event-store-sqlite/src/authoritative_fence.rs:242-550`。

## 5. Verdict

**不成立 — 当前审计代码不能证明 D 是唯一逻辑 Fence/Cursor 签发者，且已存在明确的独立签发违规。** SQLite Storage 在 `memory-storage-sqlite/src/lib.rs:1098-1112,1194-1196` 独立分配并返回逻辑 fence 序号；Event-store SQLite 在 `memory-event-store-sqlite/src/forget_fence.rs:125-150` 独立推进 `fence_meta.next_seq`；Compiler admission 在 `memory-compiler/src/admission.rs:930-939` 独立推进 `fence_generation`。此外，权威投影路径仅验证调用方提供的 issuer 字符串相等，不能证明经过身份认证的 D 签发来源：`memory-storage-sqlite/src/authoritative_fence.rs:94-110`、`memory-event-store-sqlite/src/authoritative_fence.rs:427,475`。
