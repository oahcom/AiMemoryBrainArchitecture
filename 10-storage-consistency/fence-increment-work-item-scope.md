---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "静态取证基于 origin/main @ 7ecd1d5955；仅核对源码、调用关系、脚本存在性与矩阵脚本离线运行结果，不主张运行期、签名、D 服务或数据库迁移证据。"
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
    canonical_scope: "Fence 剩余 4 处本地签发或推进越权面的增量工作项范围，以及 D issuer 从字符串比较升级为可验证绑定的范围"
    canonical_scope_id: "consistency-recovery/fence-increment-work-item-scope"
    canonical_scope_keywords:
      - forget-fence
      - fence-generation
      - protocol-sequence
      - issuer-binding
      - regression-gate
      - migration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Fence 剩余越权与 Issuer 绑定：增量工作项范围说明

- 文档 ID：STORAGE-FENCE-INCREMENT-SCOPE-001
- 工作项：M20-FENCE-INCREMENT
- 基线：`origin/main @ 7ecd1d5955`（2026-12-02 静态取证）
- 对应英文：[Fence Remaining Over-Issuance and Issuer Binding: Increment Work-Item Scope](fence-increment-work-item-scope.en.md)
- **Status: CANDIDATE**
- 读者：实现者、评审者、治理闸门维护者
- 边界：只定义范围、改造契约与验收判据；不含可粘贴的 Rust 实现，也不构成任何实现已完成、已验证或已批准的声明。

## §1 增量工作项范围

### 1.1 标题与目标

**目标：消除剩余 4 处本地签发或推进逻辑 Fence 值的越权面，并为权威 Fence 投影建立可验证的 issuer 身份绑定；矩阵清零是辅助审计结果，不是本工作项的目标本身。**

本工作项以 `origin/main @ 7ecd1d5955`（2026-12-02 取证）为唯一基线。`#2129` 已合并至 main（`9e9aa5312f`），其对 `record_forget` 的 fail-closed 改造不代表生产 Fence 签发链已经收敛。该函数没有 production 调用方，因此不能将其视为剩余生产越权面的解决。

本工作项遵循 `AID-2026-707/prompt-v1.md` §4 与 `storage-physical-consistency-contract.md` 的权威边界：D 是 logical Fence/Cursor 的唯一签发者；Storage 可以持久化、验证和执行精确的 D 值，但不得独立创建、递增、重建或替代 logical authority sequence。

### 1.2 In-scope

| 编号 | 组件 | 当前问题 | 交付结果 |
|---|---|---|---|
| FENCE-01 | `memory-compiler/src/admission.rs`：`AdmissionStore::install_fence` | 本地计算 `fence_generation + 1` 和 `protocol_sequence + 1` | 消除本地 Fence/Protocol 权威值签发，改为消费可验证的 D 权威回执 |
| FENCE-02 | `memory-compiler/src/admission.rs`：`final_publication_gate` | 本地 `protocol_sequence + 1` 并写入 `admission_meta` | 消除生产发布路径中的本地逻辑 Protocol 序列推进 |
| FENCE-03 | `memory-storage-sqlite/src/lib.rs`：`next_fence_sequence`、`forget_memory`、`forget_version` | 通过 `MAX(fence_sequence)+1` 分配本地 Fence 序号 | 将本地序号与 D 签发的 logical Fence 值分离，保留目标级幂等及原回执语义 |
| FENCE-04 | `memory-storage-sqlite/src/projection_gate.rs`：`rebuild_projection_from_authority` | 通过 `MAX(generation)+1` 分配 projection 本地 generation | 明确物理 projection generation 的本地版本属性，不允许其被解释为 D 权威水位；评估是否需要独立物理版本分配机制 |
| ISSUER-01 | `memory-event-store-sqlite/src/authoritative_fence.rs` | issuer 使用可由本地 CLI 自行填写的字符串 `"D"` | 建立 issuer 凭据验证入口，拒绝仅凭调用方自报字符串建立 D 权威身份 |
| ISSUER-02 | `brain-cli/src/main.rs`：`restore-authoritative` | 将本地已有投影行重新标记为 `D_AUTHORITY_ISSUER` | 恢复流程必须验证原始凭据或 D 服务回执，不得通过本地重盖章提升信任级别 |
| ISSUER-03 | 三份 `authoritative_fence.rs` 的生产读取与写入边界 | 写入侧存在 issuer 字符串检查，但读取侧 `projection_for` 不验证 issuer | 建立一致的验证入口，覆盖投影读取、恢复、重放和权威消费路径 |

**关于 FENCE-01 与 FENCE-02 的边界判断：建议纳入同一增量工作项，但分成两个独立交付与验收项。**

`install_fence` 当前 production 调用方为 0，仅有本文件内 2 个测试调用。其 `FenceInstallReceipt` 的 production 消费者包括只读的 `observe_fence` 和 `final_publication_gate` 请求构造。它并非 BMCP wire 回执，也不是幂等键。

但 `final_publication_gate` 是真实生产发布路径：`memory-compiler/src/lib.rs:788-822` 先调用 `observe_fence()`，再构造 `PublicationGateRequest` 并调用 `final_publication_gate`。其中 `admission.rs:1018` 的 `let next_sequence = meta.protocol_sequence + 1` 虽未被现有矩阵规则匹配，却与 `install_fence` 的 `:932` 一样，属于本地推进逻辑 Protocol 权威值。

因此，**`:1018` 必须纳入 FENCE-02，不应因矩阵漏报而排除。** 只修 `install_fence` 会留下真实生产发布链上的同类越权；只清除矩阵报告的两条 admission 违规也不能证明 Protocol 推进权已经回归 D。

FENCE-04 则采用不同分类：`storage_projections.generation` 是 `projection_key` 作用域内的本地物理版本号，真正的 D 权威水位是 `d_fence_generation`，D commit 位置是 `d_commit_cursor`。不应仅为清零矩阵而删除物理版本号；应明确其命名、持久化、比较和对外可见性边界。

### 1.3 Out-of-scope

1. 不修改 BMCP wire 格式、消息类型、字段布局及协议兼容性。
2. 不修改 BMCP schema，不将本地回执重新包装为 D 权威回执。
3. 不重构 `memory-compiler`、`memory-event-store-sqlite`、`memory-storage-sqlite` 的整体 crate 分层。
4. 不将三份 `authoritative_fence.rs` 直接合并为一个文件作为本工作项的前置条件。
5. 不重写与生产实现无关的测试替身或通用测试框架。
6. 不删除、清空或重建既有 canonical Fence 历史记录。
7. 不通过修改历史数据使旧本地序号看起来像 D 签发值。
8. 不在 `#2129` 的旧 head 或任何未合并分支上继续开发。
9. 不将 `origin/docs/m20-fence-authority-matrix` 的未合并脚本直接视为 main 已有的 CI 门禁。
10. 不以删除规则、缩小扫描范围、增加忽略列表等方式实现表面矩阵清零。
11. 不将 `storage_projections.generation` 与 D 的 logical `d_fence_generation` 混为同一字段。
12. 不改变 forget 的目标级幂等身份，不将 Fence sequence 变成幂等键。
13. 不改变 publication 的 `publication_id` 幂等语义。
14. 不改变 `request_digest` 不匹配时返回 `IdempotencyConflict` 的既有契约。
15. 不在本工作项中重新定义 Forget、Publication 或 Restore 的业务生命周期。
16. 不声称任何尚未实施的签名验证、D 服务接线或 CI required check 已经完成。

### 1.4 三份 authoritative_fence.rs 的组织方案

三份文件不是同源副本，而是不同职责的实现：

| 文件 | 实际职责 | issuer 现状 |
|---|---|---|
| `memory-compiler/src/authoritative_fence.rs` | 适配器：`AuthoritativeCompilerFenceGate::evaluate_scopes`、`AuthoritativeFencePublicationAuthority`，委托 event-store | 无 issuer 逻辑 |
| `memory-event-store-sqlite/src/authoritative_fence.rs` | 唯一权威投影存储：投影、恢复门禁、写入与读取 | 存在 D issuer 字符串判断 |
| `memory-storage-sqlite/src/authoritative_fence.rs` | 独立 canonical Fence 写入器及水位查询 | 无 issuer 字段及 SQL issuer 列 |

三种组织方案：

**A. 保留三文件。**

- 优点：维持现有 crate 边界和职责归属，改造范围较小。
- 缺点：需要明确统一验证入口及调用契约，避免各模块分别解释权威性。
- 风险：如果只统一接口而不统一实际验证逻辑，仍可能产生信任语义分叉。

**B. 提取共享验证模块。**

- 优点：将凭据验证、issuer 身份判定、密钥轮换规则集中管理；各文件保留原有业务职责。
- 缺点：需要处理 crate 依赖方向、公共类型暴露、测试依赖及编译边界。
- 风险：共享模块若被不恰当地放入高层 crate，可能引入反向依赖或扩大基础 crate 的职责。

**C. 完全合并。**

- 优点：有机会减少重复的数据类型和分散的验证入口。
- 缺点：三个组件的持久化职责和业务语义不同，完全合并可能扩大依赖、增加迁移复杂度。
- 风险：文件减少并不自动消除多条写入路径，也不自动保证所有读取路径执行验证。

**本工作项不对 A/B/C 拍板。** 评审判据为：是否能够证明所有权威数据的创建、恢复、重放及消费均经过唯一且不可绕过的验证边界。

必须明确：**合并文件 ≠ 验证入口唯一化。** 即使保留三个文件，只要验证入口及其强制调用关系可以被证明，也可能满足治理目标；反之，即使完全合并，若仍存在绕过验证的调用路径，也不满足要求。

---

## §2 逐点改造契约

### 2.1 FENCE-01：Admission Fence 安装权回归

**现状语义**

`crates/memory-compiler/src/admission.rs:916-940`，`AdmissionStore::install_fence` 使用 Immediate 事务读取 `admission_meta`，比较 `expected_protocol_sequence`，成功后本地计算 `fence_generation + 1` 与 `protocol_sequence + 1`，写回并返回 `FenceInstallReceipt`。

该函数 production 调用方为 0，仅有同文件 2 个测试调用。

**目标语义**

待评审候选：

- 候选 A：由 D 提供经过验证的 Fence 安装回执，AdmissionStore 只校验前置状态并持久化精确值。
- 候选 B：由 D 提供不可伪造的安装授权，Storage 在事务内验证授权与当前状态的一致性。
- 候选 C：由独立 Authority Adapter 负责请求及验证，AdmissionStore 不直接接触 D 服务。

所有候选均须禁止本地推导下一代 logical Fence/Protocol 值。

**需新增/修改的符号名**

- `FenceInstallReceipt`：明确权威来源及可验证性。
- `AdmissionStore::install_fence`：转为接受权威安装结果或授权。
- `AdmissionError::StaleFence`：表达 Fence 前置水位冲突。
- `AdmissionError::StaleProtocol`：独立表达 Protocol 前置水位冲突。

**调用方影响清单**

- `crates/memory-compiler/src/admission.rs`：`AdmissionStore::install_fence`，调整参数和持久化契约。
- `crates/memory-compiler/src/admission.rs`：2 处测试调用，调整测试输入及回执断言。
- `crates/memory-compiler/src/lib.rs`：`observe_fence`、`final_publication_gate` 请求构造，确保只消费可信权威值，不从本地安装回执推导新值。

不得将 `StaleFence` 与 `StaleProtocol` 合并成一个无差别错误。

**验收命令**

```bash
cargo test -p memory-compiler admission
rg -n 'fence_generation\s*[:=].*\+\s*1|protocol_sequence\s*[:=].*\+\s*1' crates/memory-compiler/src/admission.rs
```

验收应同时检查新增权威回执验证及 stale 错误分支，不能只以 rg 无匹配作为通过依据。

### 2.2 FENCE-02：Final Publication Gate 的 Protocol 推进权回归

**现状语义**

`crates/memory-compiler/src/admission.rs:952-1043`，`final_publication_gate` 校验已观察到的 Fence 与 Protocol 水位、work 存在性及依赖回执集合相等，随后在 `:1018` 本地执行 `meta.protocol_sequence + 1`，更新 `admission_meta` 并返回 `PublicationReceipt`。

该路径存在真实生产调用：`crates/memory-compiler/src/lib.rs:788-822`。

**目标语义**

待评审候选：

- 候选 A：D 在 publication 授权阶段签发精确 Protocol sequence，Storage 验证并持久化。
- 候选 B：D 提供 publication 授权凭据，Admission Gate 验证凭据并确保 sequence 与请求绑定。
- 候选 C：将权威 sequence 分配封装在独立 Publication Authority 中，Gate 仅执行条件提交。

所有候选均不得保留 `:1018` 的本地逻辑序列推进。

**需新增/修改的符号名**

- `PublicationGateRequest`：明确权威回执或授权输入。
- `PublicationReceipt`：保留 publication 身份、精确 Protocol 值及权威来源。
- `final_publication_gate`：验证权威推进结果，不自行分配。
- `PublicationIdempotencyRecord`：若现有等价记录已存在则复用，不重复建立另一套身份机制。

**调用方影响清单**

- `crates/memory-compiler/src/admission.rs`：`final_publication_gate`，修改 sequence 获取与持久化语义。
- `crates/memory-compiler/src/lib.rs`：生产编译发布调用路径，传递权威授权并消费回执。
- `crates/memory-compiler` 对应 admission/publication 测试：调整成功、冲突、重试和重复提交用例。

必须保持：

1. `publication_id` 仍是 publication 幂等身份。
2. 相同 `publication_id`、相同请求重试必须维持原有幂等结果。
3. 相同 `publication_id` 对应不同 `request_digest` 时必须返回 `IdempotencyConflict`。
4. `StaleProtocol` 与 `StaleFence` 必须分别表达各自水位冲突。
5. 不得通过重试重新签发另一个 logical sequence 来掩盖冲突。

**验收命令**

```bash
cargo test -p memory-compiler publication
cargo test -p memory-compiler admission
rg -n 'protocol_sequence\s*\+\s*1|next_sequence' crates/memory-compiler/src/admission.rs
```

验收须证明重复 publication 不改变原回执，并证明 digest 冲突没有退化为静默覆盖。

### 2.3 FENCE-03：Forget Fence 序号与 D 权威值分离

**现状语义**

`crates/memory-storage-sqlite/src/lib.rs:216-231` 的 `next_fence_sequence` 通过 `MAX(fence_sequence)+1` 本地分配序号。

`forget_memory`（`:1058-1129`）和 `forget_version`（`:1131-1216`）在 Immediate 事务中完成目标检查、幂等查询、状态更新及 Fence 行插入。相同目标重复调用时返回已有 `fence_sequence`。

其返回值经 `MemoryStorage` trait（`memory-storage/src/lib.rs:151/159`）、`MemoryStore::forget_memory/forget_version`（`memory-store/src/lib.rs:190/203`）透传至 `brain-cli/src/main.rs:1111-1135`，最终作为用户可见回执输出。

**目标语义**

待评审候选：

- 候选 A：引入 D 签发的 logical Fence 值，另保留仅供本地排序的物理记录 ID。
- 候选 B：由 D 提供精确的 canonical Fence 序号，本地事务只持久化该值。
- 候选 C：分离 canonical target identity 与本地 append position，禁止把本地 position 解释为 D logical sequence。

候选必须明确跨 crate trait 返回值是否仍代表权威 Fence 值，不得仅更改变量名而保留原语义。

**需新增/修改的符号名**

- `next_fence_sequence`：取消本地 logical sequence 分配职责。
- `AuthoritativeCanonicalFence`：明确其权威来源和可验证性。
- `ForgetReceipt`：评估是否用于区分权威回执与物理存储位置。
- `MemoryStorage::forget_memory`、`MemoryStorage::forget_version`：明确返回值契约。
- `MemoryStore::forget_memory`、`MemoryStore::forget_version`：保持门面语义一致。

**调用方影响清单**

- `crates/memory-storage-sqlite/src/lib.rs`：`next_fence_sequence`、`forget_memory`、`forget_version`。
- `crates/memory-storage/src/lib.rs`：`MemoryStorage::forget_memory`、`MemoryStorage::forget_version`，共 2 个 trait 方法。
- `crates/memory-store/src/lib.rs`：对应 2 个门面方法。
- `crates/brain-cli/src/main.rs`：对应 2 处生产调用，修改用户可见回执的字段语义。
- 约 12 个测试文件：涉及 `memory-context`、`memory-store/tests`、`memory-storage-sqlite/tests`、`brain-cli/tests` 等，需逐项识别并调整断言。

必须保留：重复 forget 返回原回执，不得因为更换 D 授权而重复创建 Fence；幂等身份继续由目标本身及已有 canonical 行决定，而非 `fence_sequence`。

**验收命令**

```bash
cargo test -p memory-storage-sqlite forget
cargo test -p memory-store forget
cargo test -p brain-cli forget
rg -n 'MAX\s*\(\s*fence_sequence\s*\)|next_fence_sequence' crates/memory-storage-sqlite/src
```

应增加重复 forget 的回执相等测试，并验证不存在本地逻辑 Fence 序号分配。

### 2.4 FENCE-04：Projection Generation 分类与边界收敛

**现状语义**

`crates/memory-storage-sqlite/src/projection_gate.rs:204-267`，`rebuild_projection_from_authority` 首先读取 canonical authority watermarks，再根据 `commit_log` 和 `authoritative_canonical_fences` 计算 required cursor，验证 D 水位与 cursor 后，通过 `MAX(generation)+1` 计算本地 projection generation。

`record_projection` 强制 generation 严格递增，同时要求 D cursor 和 D Fence 水位不倒退。

该函数 production 调用方为 0，仅 `tests/sc12_projection_fail_closed.rs` 有 3 处调用；`record_projection` 只由它调用。

**目标语义**

待评审候选：

- 候选 A：保留 `generation` 作为明确标记的 projection-local physical version。
- 候选 B：由存储引擎维护物理版本号，但不得将其暴露为 logical authority。
- 候选 C：如果后续不再需要独立物理版本，则通过投影快照身份和 D 水位组合替代。

建议优先评审 A/B，而非直接删除字段。D 的 `d_fence_generation` 和 `d_commit_cursor` 必须保持独立，不能被 `generation` 替代。

**需新增/修改的符号名**

- `rebuild_projection_from_authority`：明确本地 generation 的物理属性。
- `record_projection`：限制 generation 的用途与可见性。
- `ProjectionGeneration`：评估是否引入独立类型，以阻止其与 D logical generation 混用。
- `CanonicalAuthorityWatermarks`：保持 D 权威水位的独立表达。

**调用方影响清单**

- `crates/memory-storage-sqlite/src/projection_gate.rs`：`rebuild_projection_from_authority`、`record_projection`。
- `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs`：3 处调用，调整物理 generation 与 D 水位断言。

本项不得为清空矩阵而删除 `generation`，也不得放松现有 cursor、水位单调性检查。

**验收命令**

```bash
cargo test -p memory-storage-sqlite sc12_projection_fail_closed
rg -n 'MAX\s*\(\s*generation\s*\)' crates/memory-storage-sqlite/src/projection_gate.rs
```

rg 结果需要人工分类：本地物理版本号可以保留，但不得存在将其作为 D 权威水位的逻辑。

---

## §3 Issuer 绑定的最小形态

### 3.1 基本契约

当前 `memory-event-store-sqlite/src/authoritative_fence.rs:58` 定义 `D_AUTHORITY_ISSUER = "D"`；`AuthoritativeFenceProjection.issuer` 与 `AuthoritativeTargetFenceProjection.issuer` 是普通字符串字段。

当前验证逻辑仅比较 `projection.issuer != D_AUTHORITY_ISSUER`。这只能证明字符串相等，不能证明该投影确由 D 签发。

更严重的是，生产侧唯一写入 issuer 的路径位于 `brain-cli/src/main.rs:1300-1312` 的 `restore-authoritative`：它遍历本地已有投影行，将 issuer 直接写为 `"D"`，再调用 `restore_backup_with_gate`。因此本地操作者可以重新盖章，裸字符串比较不能构成身份验证。

本工作项要求将 issuer 从调用方自报字段升级为**可验证凭据及其验证结果**。调用方不得通过设置 issuer 字段自行获得权威身份。

### 3.2 三种候选形态

**候选 A：可信密钥表 + 数字签名。**

- D 使用受控私钥对 Fence 投影或完整权威回执签名。
- 本地验证器持有可信公钥表，根据 `kid` 选择验证密钥。
- 签名范围必须绑定 issuer、目标身份、Fence generation、commit cursor、相关版本和必要的请求上下文。
- 优点：可离线验证、可持久化验证材料、可跨进程恢复。
- 缺点：需要密钥管理、签名格式、轮换机制及安全存储。

**候选 B：进程内 capability/token。**

- D 授权组件创建不可由普通调用方伪造的进程内凭据。
- Storage 只接受由可信 Authority Adapter 创建或验证的 capability。
- 优点：实现边界相对较小，适合进程内调用。
- 缺点：跨进程持久化和备份恢复需要额外可信机制；不能仅凭进程内 token 验证离线历史投影。

**候选 C：外部 D 服务回执。**

- D 服务对每次签发、恢复或授权操作返回可验证回执。
- Storage 依据回执绑定目标、版本及请求摘要。
- 优点：权威签发责任明确，能够集中管理授权和撤销。
- 缺点：依赖 D 服务可用性、网络协议及重试机制；离线恢复必须定义回执验证方式。

### 3.3 最小可行边界

最小可行交付不得低于以下要求：

1. 普通业务调用方无法仅通过填写 `"D"` 获得权威身份。
2. issuer 身份与实际 Fence 内容绑定，不能复制有效 issuer 字符串后替换目标或水位。
3. `apply_projection`、`apply_target_projection`、`restore_backup_with_gate` 及读取投影的权威消费路径使用同一验证契约。
4. `projection_for` 不得只按 namespace 取行后直接将其交给权威消费逻辑。
5. 无法验证的投影必须 fail-closed，不能降级为普通可信数据。
6. `LEGACY_UNVERIFIED` 不得通过恢复流程自动升级为已验证 D 投影。

### 3.4 共享验证入口与 crate 依赖

待评审方案是提取稳定的验证契约，而不是立即合并三份文件。

建议优先评估将纯验证类型和验证接口放在不依赖三个业务实现的底层 crate，或者由独立 Authority Adapter crate 承担验证职责。

依赖方向必须满足：

- `memory-event-store-sqlite` 可以消费验证接口，但不能自行将调用方提供的字符串解释为凭据。
- `memory-compiler` 的适配器继续委托 event-store，不重复实现 issuer 身份判断。
- `memory-storage-sqlite` 的 canonical Fence 写入器必须能验证其接受的权威凭据，不能因为当前无 issuer 字段而绕过权威边界。
- `brain-cli` 只能传递经验证的凭据或 D 服务回执，不负责自行创建可信 issuer 身份。

不得假定仓内已经存在 `crates/memory-authorization/src/authoritative_fence.rs`。该路径当前不存在。

是否复用现有 issuer trust 能力，应先检查现有 crate 的实际接口、密钥生命周期及其是否支持投影内容签名；不得仅因存在类似名称就认定可直接复用。

### 3.5 密钥轮换与测试夹具

如选择签名方案，至少应定义：

- `kid`：唯一标识签名密钥。
- `epoch`：密钥版本或信任周期。
- 双钥窗口：新旧公钥在约定窗口内同时可验证。
- 旧钥策略：旧钥只验不签，不再签发新凭据。
- 撤销策略：被撤销密钥的历史投影如何验证，必须区分历史有效性与当前签发权限。
- 持久化策略：签名材料与其绑定的投影内容必须能够一并恢复。

测试夹具应使用固定测试密钥，禁止测试中临时生成不稳定密钥作为唯一覆盖方式。至少包含：

1. 正确签名和正确目标绑定通过。
2. 修改 issuer 后验证失败。
3. 修改 target identity 后验证失败。
4. 修改 generation、cursor 或请求摘要后验证失败。
5. 使用未知 `kid` 失败。
6. 使用过期或撤销密钥签发失败。
7. 双钥窗口内旧钥历史签名仍可按规则验证。
8. `LEGACY_UNVERIFIED` 无法通过简单恢复操作变成已验证投影。

---

## §4 check_fence_authority_matrix.py 接 CI

### 4.1 阻塞式 required check

阻塞式方案将矩阵脚本作为 required check 接入 CI。脚本扫描 production Rust，发现禁止的本地 logical Fence/Cursor 签发或推进模式即失败。

接入前提是：脚本目前只存在于未合并分支 `origin/docs/m20-fence-authority-matrix`（tip `b8f23cb939`），不在 `origin/main @ 7ecd1d5955`。因此必须先将经过审查的脚本及其规则正式落地到 main，才能讨论将其设为 required check。

失败语义应区分：

- 已确认的 logical authority 本地签发：阻塞。
- 物理 projection-local generation：不得仅因匹配通用 `MAX(generation)` 就自动阻塞，应依据语义分类。
- 测试代码、历史迁移代码及明确隔离的兼容逻辑：只有经过规则定义及审查后才能豁免。
- 规则解析失败或扫描不完整：不得静默成功。

对现有 PR 的影响是：新引入本地签发逻辑的 PR 会被阻止合并；历史存量违规则需要先明确基线和豁免政策，否则可能造成无明确修复路径的全局阻塞。

迁移路径应先确定脚本的规则契约、测试样例和误报处理机制，再逐步设为 required check。

### 4.2 告警式 advisory check

告警式方案先将矩阵作为 advisory check 接入 CI，只输出命中位置、分类、规则及差异报告，不直接阻止合并。

接入位置可选择现有 architecture/governance 检查工作流，独立生成 artifact，保留每次 PR 的扫描结果。失败语义包括扫描执行失败、规则解析失败和实际违规命中，但三者分别报告，不能混为一个成功状态。

对现有 PR 的影响较小：已有 4 条命中会显示在报告中，新引入的命中也会被记录，但暂不改变 required checks 的合并资格。

迁移路径为：先收集误报、漏报和语义分类问题，再建立稳定基线及明确的例外规则，最后由治理评审决定是否转为阻塞式。

### 4.3 推荐顺序与待批准事项

建议采用**先 advisory、后 blocking**：

1. 将脚本从未合并分支正式审查并落地 main。
2. 补齐规则测试，特别是 `final_publication_gate` 的 `:1018` 及 projection-local generation 的分类。
3. 以 advisory 方式收集实际 CI 结果。
4. 明确 logical authority 违规与物理版本号的判定边界。
5. 形成 required check 迁移提案，再由治理流程决定是否阻塞。

此顺序是本范围说明提出的建议，不代表已经获得批准。矩阵命中数为 0 也不能替代对调用图、持久化语义和 issuer 验证的独立审查。

---

## §5 已持久化旧值的兼容策略

历史值必须保留其真实来源，不能因新契约建立而重解释为 D 签发值。兼容策略以 append-only 为约束，不通过覆盖旧行、删除旧记录或重建伪造历史来获得新格式。

| 历史数据 | 兼容处理 | 禁止事项 | 恢复与重放规则 |
|---|---|---|---|
| `canonical_forget_fences.fence_sequence` | 保留既有序号，明确标记为历史本地签发序号；必要时增加来源分类 | 不得回填 D 签名，不得将原序号重新解释为 D logical sequence | 旧记录可用于历史存在性、目标幂等及本地排序；不得单独作为 D 权威水位 |
| `admission_meta.fence_generation` / `protocol_sequence` | 保留已有水位及其历史来源，区分旧本地推进与新 D 授权值 | 不得因值较大而认定已获得 D 授权，不得用新值覆盖历史事实 | 新授权必须验证来源；旧值只作为兼容状态，不得自动提升为已验证水位 |
| `storage_projections.generation` | 保留为 projection-key 作用域内的本地物理版本 | 不得将其转换成 `d_fence_generation`，不得参与 D 权威水位比较 | 重建时继续独立维护物理版本与 D 水位；两类值分别比较 |
| `authoritative_*` 中 `LEGACY_UNVERIFIED` 记录 | 保留旧行及原有 `LEGACY_UNVERIFIED` 来源标记 | 禁止批量盖章为 `"D"`，禁止在恢复、导入或重放时自动填入新凭据 | 未验证行不得进入权威消费路径；只有能够提供可验证原始凭据或重新取得 D 正式授权的记录，才能按新契约进入可信路径 |

### 5.1 Canonical Fence 的历史兼容

`canonical_forget_fences.fence_sequence` 已同时承担排序键、本地持久化序号、跨 crate trait 返回值及 CLI 可见回执等职责。

改造时必须区分：

- 历史记录的目标身份与生命周期事实；
- 历史本地序号的存储和排序用途；
- 新契约下由 D 签发的 logical Fence 值。

不能为了让历史记录符合新字段语义而重新分配 sequence，也不能删除旧记录后再以 D 名义重建。

重复 forget 必须继续返回原回执，不能因为历史记录尚未具备新凭据而重复签发或重复插入。

### 5.2 Admission 水位兼容

旧 `admission_meta` 中的 Fence/Protocol 值不能因为满足单调递增就被认定为权威值。

迁移必须明确旧水位与新 D 水位的比较规则。尤其不得采用“取两者最大值”的方式将旧本地水位提升为 D 权威水位。

在缺少可信 D 授权的情况下，系统应拒绝需要权威推进的操作，而不是通过自动补齐或回填制造连续性假象。

### 5.3 Projection 物理版本兼容

`storage_projections.generation` 与 D 的 `d_fence_generation`、`d_commit_cursor` 属于不同维度。

物理版本可继续用于投影记录的局部更新顺序，但必须排除在 D 权威水位比较、授权判定和恢复授权计算之外。

恢复时可以根据可信 D 水位重建投影，但不能将本地 generation 当作 D 已经签发的证据。

### 5.4 LEGACY_UNVERIFIED 的信任边界

当前 `memory-event-store-sqlite/src/authoritative_fence.rs:147-159` 的旧行迁移使用 `LEGACY_UNVERIFIED` 默认值，读取时非 `"D"` issuer 会被拒绝。这一 fail-closed 方向应保留。

新凭据机制上线后，旧记录不能通过简单字符串更新获得可信身份。若需要重新建立权威关系，必须有独立、可验证的 D 授权来源，并保留原始记录的审计链。

Append-only 的边界是：可以追加新的授权记录、验证结果或迁移元数据；不能为了改变历史信任状态而无痕覆盖旧记录。对于无法验证的历史记录，允许其保留为历史事实，但不允许将其作为新的权威签发依据。

---

## §6 工作量与待校准

以下估算以当前静态取证的文件、函数及调用方数量为基础，不代表已完成代码评估或已确认实施路径。所有区间均为初始规划值，必须在选定目标契约、检查完整调用图及测试矩阵后重新校准。

| 编号 | 主要范围 | 预计文件数 | 预计函数数 | 人日区间 |
|---|---|---:|---:|---:|
| FENCE-01 | Admission Fence 安装权回归、回执验证及 stale 分离 | 3-5 | 5-9 | 2-4 [待实测校准] |
| FENCE-02 | Final Publication Gate Protocol 授权、幂等与 digest 冲突 | 3-6 | 6-11 | 3-5 [待实测校准] |
| FENCE-03 | Forget Fence 权威值与物理序号分离、跨 crate 接口调整 | 7-14 | 8-16 | 4-8 [待实测校准] |
| FENCE-04 | Projection generation 分类、类型及边界约束 | 2-4 | 3-6 | 1-3 [待实测校准] |
| ISSUER-01 | 凭据模型、签名或 token 验证、密钥信任管理 | 3-7 | 6-12 | 4-8 [待实测校准] |
| ISSUER-02 | CLI 恢复路径取消本地重盖章，接入可信授权 | 1-3 | 2-5 | 2-4 [待实测校准] |
| ISSUER-03 | 三份文件的共享验证入口及读写、恢复、重放覆盖 | 4-8 | 7-14 | 3-7 [待实测校准] |

**初始总工作量：19-39 人日 [待实测校准]。**

该区间不包含独立 D 服务开发、外部安全评估及大规模历史数据修复。若 D 服务当前没有可用的签发和验证接口，或需要新增密钥管理基础设施，实际工作量可能超过上述区间。

最大不确定性来源：

1. **Issuer 最小形态选型。** 采用可信密钥表与签名、进程内 capability，还是外部 D 服务回执，会直接改变跨进程恢复、持久化格式、密钥管理及测试范围。
2. **D 服务可用性。** 当前材料能够证明本地存在签发逻辑和 issuer 字符串信任缺口，但不能证明已有可调用的 D 签发服务、稳定接口或可离线验证的凭据格式。若需要补建 D 服务能力，必须另行核算。
3. **旧值迁移测试。** `canonical_forget_fences`、`admission_meta`、`storage_projections` 和 `authoritative_*` 的历史数据具有不同语义。迁移测试必须覆盖旧数据库、部分迁移、恢复备份、重复重放、旧值与新凭据混合及失败回滚，不能仅以新建空数据库测试代替。
4. **真实生产调用图。** `install_fence` 和 `rebuild_projection_from_authority` 当前 production 调用方均为 0，但 `final_publication_gate`、Forget 门面及 CLI 路径存在实际生产调用。实现前仍需对跨 crate 间接调用、恢复入口和测试夹具进行完整复核。
5. **组织方案选择。** 三份文件保留、提取共享验证模块或完全合并，会影响依赖方向和接口改造范围；当前不预设最终方案，相关估算应在架构评审后重新校准。

所有人日均按完成契约设计、生产代码改造、必要迁移、针对性测试及代码审查计算，不包含未经确认的外部 D 服务建设工作。
