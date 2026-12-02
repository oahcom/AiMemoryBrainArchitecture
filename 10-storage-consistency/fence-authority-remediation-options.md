---
document_metadata:
  domain: consistency-recovery
  role: decision-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "仅有静态源码扫描，基线 5a7e9f969e，另加审计分支 docs/m20-fence-authority-matrix（b8f23cb939）。不主张任何运行时溯源、签名、D 服务或工作量标定证据。"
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
    canonical_scope: "针对「Owner 裁决 4（D 为唯一逻辑 Fence/Cursor 签发者）与代码实测冲突」的面向 Owner 的备选方案集"
    canonical_scope_id: "consistency-recovery/fence-authority-remediation-options"
    canonical_scope_keywords:
      - d-sole-issuer
      - fence-authority
      - remediation-options
      - admission-protocol-sequence
      - issuer-verification
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# D Fence/Cursor 唯一签发权失效的补救备选方案

- 工作项：M20-FENCE-REMED
- 版本：0.1.0-draft
- 日期：2026-12-02
- Status: **CANDIDATE**
- 归属：user-authorized operator（受账号所有者委托）；仅为代理登记，非自然人 Owner 签署
- 中文源侧（Shape-3 side by side）：本文件；英文渲染：`10-storage-consistency/fence-authority-remediation-options.en.md`
- 输入证据：审计分支 `docs/m20-fence-authority-matrix`，tip `b8f23cb939`；静态源码扫描基线 `5a7e9f969e`
- 本文档边界：只列方案供 Owner 选择。不改代码、不改裁决文本、不授权任何实现。

## 1. 评审结论与设计边界

### 1.1 当前架构事实

根据审计基线与补充取证，当前实现不满足 Owner 裁决 4：

> D is the sole issuer and authority for logical Fence/Cursor values.

问题不止四处非 D 签发路径，还包括生产路径上第五处 `protocol_sequence` 自增，以及 `issuer == "D"` 背后缺乏不可伪造的身份凭据。

必须区分以下三类问题：

| 类别 | 当前问题 | 架构影响 |
|---|---|---|
| 逻辑 Fence 越权签发 | `forget_memory`、`forget_version`、`record_forget` | 多个本地分配器形成独立序列 |
| Admission 协议序列越权 | `install_fence`、`final_publication_gate` | 本地协议序列与 D 权威概念混用 |
| 签发身份不可验证 | `issuer == "D"` | 调用方可伪造 D 身份 |

`final_publication_gate` 虽然只增加 `protocol_sequence`、没有增加 `fence_generation`，但它处于生产发布路径，并且将自增结果写入持久化回执。因此不能因为 `install_fence` 没有生产调用点就忽略它。

### 1.2 评审原则

1. D 签发的逻辑 Fence/Cursor 必须有唯一权威来源。
2. Storage 可以持久化、验证并执行 D 签发的精确值，但不得自行生成逻辑值。
3. 本地物理记账序列与跨进程逻辑权威值必须具有不同的数据类型、字段语义和 API。
4. 历史持久化数据不得因架构纠偏被静默重写成 D 签发值。
5. 身份字段、身份声明与可验证的签发凭据必须区分。
6. 尚未实现的跨服务事务、D 持久化能力、生产全路径接入，不得描述为已完成。

---

## 2. 方案 A：全面收紧代码，D 成为唯一逻辑签发入口

### 2.1 核心设计

保留 Owner 裁决 4 原文，不调整其权威边界。

所有可能产生逻辑 Fence/Cursor 的生产路径，必须先取得 D 签发的权威值，再由 Storage 持久化。

建议引入统一抽象：

```rust
pub trait FenceIssuer {
    fn issue_fence(
        &self,
        request: FenceIssueRequest,
    ) -> Result<AuthoritativeFenceReceipt, FenceIssueError>;
}
```

其中：

- `FenceIssuer`：签发能力抽象。
- `FenceIssueRequest`：明确目标、namespace、reason digest、操作幂等标识。
- `AuthoritativeFenceReceipt`：携带 D 签发的 generation、cursor、epoch 及可验证凭据。
- Storage：仅接受已验证的签发结果，不自行分配逻辑序列。

`memory-store` 可以作为调用编排层，但不能因为统一了入口就被视为权威签发者。实际签发权仍属于 D。

### 2.2 四处越权点逐点改造

| 越权点 | 具体改法 | 调用方改造范围 | 历史数据处理 |
|---|---|---|---|
| `memory-storage-sqlite::forget_memory` | 删除 `next_fence_sequence` 的逻辑签发用途；先向 D 获取 Fence，再在 SQLite 事务内持久化 D 原值 | `MemoryStore::forget_memory`、`brain-cli::run_forget` 及相关测试；具体调用点数量待全仓复核 | 原 `fence_sequence` 保留为历史本地序列，增加来源分类或迁移标记 |
| `memory-storage-sqlite::forget_version` | 与 Memory Forget 使用同一 D 签发接口，确保 Memory 已 Forgotten 时拒绝继续签发 | `MemoryStore::forget_version`、相关 CLI 与测试 | 保留原始序列，不将其转换成 D generation |
| `memory-event-store-sqlite::record_forget` | 改为接受 D 签发凭据；删除 `fence_meta.next_seq` 的逻辑签发语义 | 全仓测试调用方及未来生产接入点 | 原 `forget_fence.fence_seq` 保留为历史本地序列；恢复门禁识别历史来源 |
| `memory-compiler::AdmissionStore::install_fence` | 改为接收 D 签发的 `FenceInstallReceipt`，不再本地自增 generation 或 protocol sequence | Admission 内部测试及可能的未来调用方 | 原 `admission_meta` 中历史值保留，明确其旧版本本地来源 |

上述调用方数量及具体文件总数均为 `[待实测校准]`。

### 2.3 必须额外处理 `final_publication_gate`

这是方案 A 不可遗漏的生产路径。

当前：

```rust
let next_sequence = meta.protocol_sequence + 1;
```

应调整为：

- 从 D 获取对应 publication 所需的权威协议值。
- 验证签发凭据和 publication 上下文。
- 在本地事务中原子持久化 publication receipt 与对应 D 签发值。
- 不允许 Admission 自行推进逻辑 `protocol_sequence`。

需要特别注意：如果 D 签发与 SQLite publication 写入不能构成分布式原子事务，必须定义明确的失败恢复与幂等协议，不能假设两者天然原子。

### 2.4 迁移策略

建议采用三阶段迁移。

**阶段 A1：历史值识别**

- 保留现有 `canonical_forget_fences.fence_sequence`。
- 保留 `forget_fence.fence_seq`。
- 保留 `admission_meta` 历史值。
- 为历史记录建立明确的 legacy/local 来源标识。
- 不为历史数据补造 D 签发凭据。

**阶段 A2：新旧读写隔离**

- 新写入必须携带 D 签发凭据。
- 历史记录继续支持存在性判断和兼容读取。
- 历史值不得进入 D 权威 watermark 比较。
- 不允许通过字符串 `"D"` 将历史记录升级为权威记录。

**阶段 A3：收敛旧 API**

- 删除本地逻辑 Fence 分配入口。
- 删除旧序列作为逻辑权威值的返回语义。
- 保留必要的历史数据兼容读取。
- 完成恢复、重放及跨副本一致性测试。

### 2.5 量化利弊

| 量化列 | 评估 |
|---|---|
| 改动面（文件数/函数数） | 预计 10–18 个文件、12–22 个函数；`[待实测校准]` |
| 迁移风险 | 中高。涉及历史序列识别、跨服务调用失败、重试和 publication 原子性 |
| 是否破坏 append-only | 不要求破坏。通过保留历史值及来源分类实现兼容 |
| 对已持久化数据的影响 | 原值保留；新增来源分类或独立历史标识；不补造 D 凭据 |
| 验证方法 | 单元测试、SQLite 迁移测试、并发 Forget 测试、D 不可用故障注入、重复请求测试、恢复重放测试、跨副本一致性测试 |
| 工作量区间（人日） | 15–25 人日 `[待实测校准]` |

### 2.6 优点与缺点

**优点**

- 与 Owner 裁决 4 完全一致。
- 从根本上消除多个逻辑签发者。
- 可以建立统一的 D 权威值验证入口。
- 为未来跨进程、跨副本 Fence/Cursor 一致性提供明确基础。

**缺点**

- 对 D 的可用性、接口和幂等能力提出更高要求。
- 分布式签发与本地持久化之间存在失败窗口。
- 历史本地序列不能直接作为新的 D 权威值。
- 需要处理现有 CLI、Admission 和 Storage API 的兼容性。

---

## 3. 方案 B：收窄裁决，将本地单调序列定义为物理记账

### 3.1 核心设计

重新定义 D 唯一签发权的适用范围：

> D 是跨进程、跨副本及跨服务可见的逻辑 Fence/Cursor 的唯一签发者。本地组件可以生成仅用于自身物理持久化、事务排序及局部记账的序列，但该序列不得被解释为 D 权威值，不得作为跨服务一致性依据。

这一方案不要求所有本地自增全部删除，而是要求严格区分：

- Logical Fence/Cursor。
- Local Physical Sequence。
- Admission Local Protocol Counter。
- D-issued Authority Watermark。

### 3.2 裁决 4 的建议替换文本

```text
4. Logical Fence/Cursor authority:

   - D is the sole issuer and authority for logical Fence/Cursor
     values visible across processes, replicas or services.

   - Storage projections may persist and enforce exact D-issued
     logical Fence/Cursor values.

   - Local storage components may maintain physical bookkeeping
     sequences for local transactional ordering, uniqueness,
     idempotency or persistence bookkeeping.

   - Local physical sequences must not be exposed, serialized,
     propagated or interpreted as D-issued logical Fence/Cursor
     values.

   - Local physical sequences must not independently advance
     logical generation, commit cursor or cross-service
     authority watermarks.

   - `authoritative_fence` may carry a D-issued authoritative
     value but must not become an independent logical clock,
     second issuer or divergent cross-service authority source.
```

该措辞是建议稿，不代表 Owner 已经批准修改裁决。

### 3.3 四处越权点的重新分类

| 当前实现 | 方案 B 的重新定义 | 必要防线 |
|---|---|---|
| `forget_memory` | `fence_sequence` 可以作为 SQLite 本地唯一记账序列 | 返回值改名或改类型，不得称为 D Fence |
| `forget_version` | 与 Memory Forget 共用本地物理记账语义 | 不允许与 D generation 比较 |
| `record_forget` | `fence_meta.next_seq` 可以保留为 event-store 局部物理序列 | 不得用于跨副本恢复时的逻辑水位判断 |
| `install_fence` | 可以作为本地 Admission 状态推进机制 | `fence_generation` 和 `protocol_sequence` 必须改为明确的 local 类型 |
| `final_publication_gate` | 可以生成本地 publication 事务序号 | 回执中的序号不得被其他服务作为 D 权威值消费 |

### 3.4 防止本地序列被误用为对外权威

方案 B 的关键不在于文档重新命名，而在于建立可执行的隔离机制。

**防线一：类型隔离**

建议使用不同类型：

```rust
pub struct DLogicalFenceGeneration(u64);

pub struct DLogicalCommitCursor(u64);

pub struct LocalFenceSequence(u64);

pub struct LocalAdmissionSequence(u64);
```

禁止使用裸 `i64` 或 `u64` 在不同语义之间隐式转换。

**防线二：序列化隔离**

- Local 类型不得实现对外 BMCP 权威字段的序列化映射。
- Local 类型不得写入 `forget_fence_generation_high_water`。
- 不允许使用本地 sequence 填充 D 签发字段。
- Publication receipt 必须区分 local sequence 与 D authority watermark。

**防线三：消费端验证**

- 跨服务消费者只接受 D 权威类型。
- Storage 只对经过 D 身份验证的逻辑值执行权威水位更新。
- Restore gate 不得通过本地 sequence 判断跨副本逻辑新旧。
- 禁止将本地单调性等同于跨副本一致性。

**防线四：文档与 CI**

所有 `10-storage-consistency` 文档必须明确：

- Local sequence 的物理用途。
- 不具备 D authority 的原因。
- 不得传播的字段边界。
- 恢复和重放时的处理规则。

### 3.5 必须修改的裁决与文档

| 文件或条款 | 修改内容 | 必要性 |
|---|---|---|
| `14-ai-development/work-items/AID-2026-707/prompt-v1.md` §4 | 修改 D 唯一签发权的适用范围 | 必须 |
| `10-storage-consistency/fence-cursor-authority-matrix.md` | 将四处 VIOLATION 重新评估为 local physical bookkeeping 或保留 VIOLATION | 必须 |
| `10-storage-consistency/storage-physical-consistency-contract.md` | 明确物理序列和逻辑权威值的区别 | 必须 |
| `10-storage-consistency` 中涉及 Fence/Cursor 的其他文档 | 清除本地 sequence 与 D watermark 的混用表述 | 必须 |
| BMCP 相关规格 | 明确 wire 字段只能携带 D 签发值 | 必须 |
| Admission publication 相关文档 | 明确本地 protocol sequence 的作用域 | 必须 |

这里需要强调：不能因为裁决变更，就自动将所有四处 VIOLATION 改为合规。

特别是 `final_publication_gate`，其回执已经持久化 `protocol_sequence`。必须先证明该字段没有被跨服务消费者当作权威值使用。

### 3.6 量化利弊

| 量化列 | 评估 |
|---|---|
| 改动面（文件数/函数数） | 预计 8–15 个文件、10–18 个函数；`[待实测校准]` |
| 迁移风险 | 中。裁决收窄后需要排除现存隐式跨服务依赖 |
| 是否破坏 append-only | 不需要破坏 |
| 对已持久化数据的影响 | 原有 sequence 保留，但必须标记为 local/legacy，不得解释为 D 权威值 |
| 验证方法 | 全仓字段传播扫描、wire 序列化测试、跨副本重放测试、类型隔离测试、恢复门禁测试 |
| 工作量区间（人日） | 8–14 人日 `[待实测校准]` |

### 3.7 优点与缺点

**优点**

- 能最大限度保留已有本地持久化机制。
- 不需要立即将所有本地事务变成远程 D 调用。
- 可以减少对现有 SQLite 事务和本地 API 的侵入。
- 更贴近实际生产调用链中部分本地序列仅用于记账的事实。

**缺点**

- 必须修改 Owner 已明确批准的权威边界。
- 文档、类型、wire 和消费者必须同时收敛。
- 如果本地 sequence 已经被其他组件解释为逻辑权威值，风险会显著增加。
- 容易形成名义上的物理序列、实际上的第二权威时钟。

---

## 4. 方案 C：混合治理，按实际消费边界决定是否收紧

### 4.1 核心设计

方案 C 不简单地将 A 与 B 的工作量相加，而是根据已经实测的生产调用关系进行分类。

核心原则：

- 对已经进入逻辑权威语义、跨服务传播或生产回执的值，执行方案 A。
- 对已经证明仅承担本地物理记账、没有权威传播能力的值，允许在明确修改 Owner 裁决后执行方案 B。
- 对没有充分证据证明其局部性的值，暂时按方案 A 的严格边界处理。

### 4.2 五处自增点分类

| 位置 | 当前事实 | C 方案处理 | 理由 |
|---|---|---|---|
| `forget_memory` | 本地分配序列，返回 CLI stdout，持久化后用于存在性判定 | A：删除逻辑签发语义；可保留独立物理行号 | `forget_memory` 对外返回值目前被命名为 fence sequence，存在语义混淆 |
| `forget_version` | 与 Memory Forget 相同的本地签发模式 | A：改为 D 签发逻辑值，或彻底改为物理记账类型 | 必须保持与 Memory Forget 一致的权威边界 |
| `record_forget` | 生产零调用点；本地 DB 位于 event-store 备份/恢复之外 | B：可保留本地物理记账序列 | 目前没有生产调用方，也没有跨服务权威消费证据 |
| `install_fence` | 生产零调用点，仅内部测试调用 | B：可改名为 local admission bookkeeping，或作为待废弃 API | 不应将未投入生产的本地机制描述为 D 权威签发 |
| `final_publication_gate` | 生产发布路径；每次发布都会自增 protocol sequence 并持久化 receipt | A：必须收紧逻辑权威语义 | 是当前最明确的生产路径问题 |

这里的分类不意味着 `forget_memory` 和 `forget_version` 的本地物理序列可以继续以原来的 `fence_sequence` 语义存在。

建议将其分解为：

```rust
pub struct LocalFenceRowId(i64);

pub struct DLogicalFenceGeneration(u64);

pub struct DLogicalCommitCursor(u64);
```

原有本地序列只允许作为 `LocalFenceRowId`，不能直接填入 D 权威字段。

### 4.3 方案 C 的分阶段实施

**阶段 C1：先切断权威语义混用**

1. `final_publication_gate` 不再自行生成可被解释为 D 权威的 `protocol_sequence`。
2. `forget_memory`、`forget_version` 的本地返回值与逻辑 Fence 类型分离。
3. `record_forget` 明确为 local-only。
4. `install_fence` 明确为 local-only 或 deprecated。
5. 建立类型层面的 authority boundary。

**阶段 C2：补齐 D 签发接入**

1. 引入 `FenceIssuer`。
2. 建立统一 D 签发凭据验证入口。
3. 对必须成为逻辑 Fence 的生产路径进行接入。
4. 统一幂等请求标识。
5. 定义 D 签发成功但 Storage 提交失败的恢复协议。

**阶段 C3：历史数据兼容**

1. 保留原始 append-only 记录。
2. 将历史本地值归类为 legacy/local。
3. 禁止将其回填为 D 签发值。
4. 保证旧记录仍能支持必要的 Forgotten 状态及存在性判断。
5. 对新旧记录分别执行恢复验证。

### 4.4 量化利弊

| 量化列 | 评估 |
|---|---|
| 改动面（文件数/函数数） | 预计 9–16 个文件、11–20 个函数；`[待实测校准]` |
| 迁移风险 | 中。需要分类正确，尤其要验证 publication receipt 的真实消费者 |
| 是否破坏 append-only | 不需要破坏 |
| 对已持久化数据的影响 | 保留历史值，明确 local/legacy 身份；新权威值必须来自 D |
| 验证方法 | A 的 D 签发测试 + B 的类型隔离测试 + 历史数据迁移和恢复测试 |
| 工作量区间（人日） | 11–19 人日 `[待实测校准]` |

### 4.5 优点与缺点

**优点**

- 根据实际生产调用情况确定收紧范围。
- 不必将生产零调用点的本地机制立即改造成远程签发服务。
- 优先处理真正进入生产发布路径的权威值问题。
- 能保留历史 append-only 数据。
- 为后续全面执行方案 A 留出迁移空间。

**缺点**

- 需要额外建立分类标准。
- 必须严格审计本地序列的传播路径。
- 混合架构需要更严格的类型和文档治理。
- 若 Owner 不批准调整裁决 4，方案中允许保留 local-only 自增的部分仍然不能直接获得合规性。

---

## 5. 三方案横向比较

| 比较维度 | A：全面收紧 | B：收窄裁决 | C：混合治理 |
|---|---|---|---|
| 与当前 Owner 裁决一致性 | 完全一致 | 不一致，需要修改 | 部分一致，需要明确例外边界 |
| D 唯一逻辑签发权 | 严格执行 | 仅跨服务范围执行 | 对逻辑权威值严格执行 |
| 本地 sequence | 不允许承担逻辑签发 | 允许承担物理记账 | 按点分类 |
| 历史数据兼容 | 需要来源分类 | 主要需要语义分类 | 两者结合 |
| 生产路径风险 | 需要 D 接入和故障恢复 | 需要证明不发生权威传播 | 优先收紧生产路径 |
| 架构复杂度 | 中 | 中 | 中高 |
| 工作量 | 15–25 人日 | 8–14 人日 | 11–19 人日 |
| 长期一致性 | 最强 | 取决于隔离机制 | 较强，但治理要求高 |

以上工作量均为架构估算，尚未基于完整调用图、测试覆盖率及 D 接口现状实测，全部标记为 `[待实测校准]`。

---

## 6. 推荐项及三条前置条件

### 6.1 推荐：方案 C，作为待裁决的优先评审方案

推荐方案 C，而不是直接执行方案 A 或 B。

理由：

1. 目前已经确认 `final_publication_gate` 是生产路径，必须优先治理。
2. `record_forget` 和 `install_fence` 均为生产零调用点，没有必要将其与生产逻辑签发路径视为相同紧急程度。
3. `forget_memory`、`forget_version` 的本地序列目前没有进入 BMCP wire、幂等键或回执，但其名称和返回语义仍然存在逻辑权威混淆。
4. 可以通过类型隔离保留本地物理持久化能力，同时消除逻辑权威语义越权。
5. 方案 C 能兼顾 Owner 当前裁决、生产事实和历史 append-only 数据兼容。

**重要边界：方案 C 是推荐评审方向，不是对 Owner 裁决 4 的自动豁免。**

如果 Owner 不批准对 local-only 物理序列的定义进行明确收窄，则方案 C 中涉及保留自增的部分必须回退到方案 A。

### 6.2 三条前置条件

**前置条件 1：Owner 明确批准权威边界**

Owner 必须书面确认：

- D 对逻辑 Fence/Cursor 的唯一签发权保持不变。
- 是否允许本地物理记账序列独立自增。
- `final_publication_gate` 的 `protocol_sequence` 是否属于 D 逻辑权威字段。
- local-only 字段不得进入跨服务权威协议。

未完成该裁决前，不得以方案 C 宣布当前实现合规。

**前置条件 2：完成生产字段传播审计**

必须完成以下字段的全仓传播审计：

- `fence_sequence`
- `fence_seq`
- `fence_generation`
- `protocol_sequence`
- `forget_fence_generation_high_water`
- `commit_cursor`
- `authoritative_fence`

至少覆盖：

- Rust 类型和函数参数。
- SQLite schema 和持久化。
- BMCP wire 编解码。
- Publication receipt。
- Restore gate。
- 跨进程、跨副本和恢复重放。

尤其需要证明 `final_publication_gate` 的 `protocol_sequence` 没有被隐藏消费者解释为 D 权威值。

**前置条件 3：完成历史数据兼容设计**

必须提供可验证的迁移方案：

- 历史本地 sequence 不得伪装成 D 签发值。
- append-only 数据不得静默覆盖。
- 新旧数据必须可区分。
- 恢复流程必须识别 legacy/local 数据。
- 迁移失败必须能够安全回滚，不产生双重权威。

---

## 7. Q1：`issuer == "D"` 是否升级为不可伪造证明？

### 7.1 当前问题

当前：

```rust
pub const D_AUTHORITY_ISSUER: &str = "D";
```

校验：

```rust
if projection.issuer != D_AUTHORITY_ISSUER {
    return Err(AuthoritativeFenceError::NonAuthoritativeIssuer(
        "projection was not issued by D",
    ));
}
```

这只能证明调用方提供的字符串等于 `"D"`。

不能证明：

- projection 实际由 D 产生。
- generation 和 cursor 没有被调用方篡改。
- namespace 和 target 没有被替换。
- 签发值与请求上下文绑定。
- 同一凭据没有被用于其他操作。

因此，当前 `issuer` 校验不能被描述为 D 身份认证或签发来源验证。

### 7.2 建议：升级为可验证的签发凭据

建议采用非对称数字签名。

建议定义：

```rust
pub struct DAuthorityCredential {
    pub issuer_id: String,
    pub key_id: String,
    pub credential_type: CredentialType,
    pub signature: Vec<u8>,
}

pub struct SignedAuthoritativeFence {
    pub projection: AuthoritativeFenceProjection,
    pub credential: DAuthorityCredential,
}
```

签名必须覆盖完整、规范化后的权威载荷，至少包含：

| 签名字段 | 目的 |
|---|---|
| `issuer_id` | 标明 D 身份 |
| `key_id` | 选择受信任公钥 |
| `namespace_key` | 防止跨 namespace 重放 |
| `target_kind` | 防止目标类型替换 |
| `target_id` | 防止目标替换 |
| `d_fence_generation` | 保护逻辑 generation |
| `d_commit_cursor` | 保护逻辑 cursor |
| `i_permission_epoch` | 保护权限 epoch |
| `reason_digest` | 保护 Forget 原因摘要 |
| `operation_id` | 绑定幂等操作 |
| `issued_at` / `expires_at` | 限制凭据有效期，具体策略待定 `[待实测校准]` |

签名方案可选择 Ed25519 等非对称签名算法，具体算法和依赖版本需要进行仓库兼容性评估。

### 7.3 复用已有实现

不建议重新建立一套与现有 Authorization 体系无关的可信签发者注册表。

优先评估：

- `crates/memory-authorization/src/issuer_trust.rs`
- `TrustedIssuer`
- `CredentialType`
- `TrustedKey`
- `IssuerTrustRegistry::register_issuer`

建议的验证链：

```text
D
 |
 | Sign(authoritative payload)
 v
SignedAuthoritativeFence
 |
 v
Storage / Compiler
 |
 | issuer_id + key_id lookup
 v
IssuerTrustRegistry
 |
 | signature verification
 v
Payload binding validation
 |
 v
Persist exact D-issued values
```

`payload_binding.rs` 中已有的 `issuer_id` 与 claim 上下文比对可以作为上下文绑定基础，但不能替代密码学签名。

### 7.4 最小可行实施

第一阶段不需要立即引入复杂的证书链。

建议：

1. D 持有私钥，Storage 和 Compiler 仅持有可信公钥。
2. 通过 `IssuerTrustRegistry` 注册 D 的 `TrustedIssuer`。
3. 每个签发凭据携带 `issuer_id`、`key_id`、`credential_type` 和签名。
4. 签名覆盖完整规范化 projection。
5. `apply_projection` 和 `apply_target_projection` 在写入前验证签名。
6. 读取持久化数据时，重新验证凭据，而不是只检查数据库里的 issuer 字符串。
7. 支持公钥轮换及旧密钥验证。
8. 历史无签名记录标记为 legacy/unverified，不得自动升级。

### 7.5 HMAC 与数字签名比较

| 维度 | HMAC | 非对称数字签名 |
|---|---|---|
| D 持有密钥 | 共享密钥 | 私钥 |
| Storage 持有密钥 | 共享密钥 | 公钥 |
| Storage 能否伪造 D 签名 | 能，因为持有共享密钥 | 不能直接伪造 |
| 跨服务信任边界 | 较弱 | 较强 |
| 密钥管理 | 需要共享密钥分发 | 需要公钥注册及轮换 |
| 实现复杂度 | 较低 | 中 |
| 适用场景 | 完全受控的服务间共享秘密 | 明确区分签发者和验证者的架构 |

**推荐数字签名，而不是 HMAC。**

原因是这里需要证明 Storage 不是签发者。使用 HMAC 时，Storage 为了验证签名也持有能够生成有效签名的秘密，这削弱了签发者与验证者的权限分离。

### 7.6 量化成本

| 工作项 | 估算 |
|---|---:|
| 复用 `IssuerTrustRegistry` | 1–2 人日 `[待实测校准]` |
| 凭据类型及签名载荷设计 | 1–2 人日 `[待实测校准]` |
| D 签名与 Storage 验证接入 | 2–4 人日 `[待实测校准]` |
| 历史无凭据记录兼容 | 1–3 人日 `[待实测校准]` |
| 密钥轮换与负向测试 | 1–2 人日 `[待实测校准]` |
| **合计** | **6–13 人日 `[待实测校准]`** |

### 7.7 Q1 建议问题及待裁决项

**提交 Owner 的问题：**

是否将 `issuer == "D"` 从字符串身份声明升级为基于可信密钥的不可伪造签发证明？

推荐选择：

- `issuer_id` 继续保留，作为身份标识。
- `IssuerTrustRegistry` 作为信任根注册机制。
- `TrustedKey` 用于公钥验证。
- 使用非对称数字签名保护完整权威载荷。
- 历史无签名数据保持 legacy/unverified。

这不是要求所有 Storage 数据都必须附带新的签名字段，而是要求所有新产生的 D 权威 Fence/Cursor 都能验证其签发来源。

---

## 8. Q2：新镜像文档被 `check_bilingual_docs.py` 判红

### 8.1 更正后的问题定位

此前「在 `check_bilingual_docs.py` 的 `NORMATIVE_ROOTS` 中加 `docs`」的方案是错的。

`check_document_management.py` 会 import 该元组，追加 `docs/en` 与 `docs/zh-CN`，并用结果做递归元数据扫描；DM-14 再在比较「执行集」与 registry 的 `governed:` 列表之前，把这两个镜像根减掉。

因此加 `docs` 会带来三个后果：

1. `docs` 进入 DM-14 的 `enforced` 集合，`00-governance/document-scope-registry.yaml` 就必须为 `docs` 补一条 `governed:`。
2. 文档管理扫描会递归扫描整棵 `docs/` 树并要求元数据，包括当前归类在 `docs` backlog 下的内容。
3. 由于 `docs` 进入 `check_bilingual_docs.py` 的 `NORMATIVE_ROOTS`，`docs/` 下改动的 Markdown 会变成 `normative_changes`，触发 PR body 清单声明与规范 counterpart 配对。

这不是最小化的镜像登记改动，而是改变整棵 `docs/` 树的治理范围。

### 8.2 出路 A：只登记两个镜像根

`NORMATIVE_ROOTS` 的最小改法，是向 `scripts/check_bilingual_docs.py` 只加这两条：

```python
"docs/en",
"docs/zh-CN",
```

**不要**加 `docs`。

`scripts/check_document_management.py` 的组合式应去重（import 的根 + 两个运行时镜像根）：

```python
NORMATIVE_ROOTS = tuple(sorted(
    set(_BILINGUAL_ROOTS) | {"docs/en", "docs/zh-CN"}
))
```

这样两个根进了 `_BILINGUAL_ROOTS` 之后，镜像树不会被扫两遍。

**registry 不改。** `00-governance/document-scope-registry.yaml` 保持原样：`docs` 仍留在既有 `backlog` 条目下，`docs/en` 与 `docs/zh-CN` 都不加进 `governed:`。

这与既有 DM-14 实现一致：

```python
enforced = set(NORMATIVE_ROOTS) - {"docs/en", "docs/zh-CN"}
```

改完之后 `enforced` 仍等于「import 的双语根（去掉两个镜像根）」。于是：

| 问题 | 结果 |
|---|---|
| DM-14 的 `declared == enforced` 是否仍成立？ | 成立，前提是既有 `governed:` 列表其余部分不动 |
| 整棵 `docs/` 树是否进入元数据扫描？ | 否 |
| `docs/en` 与 `docs/zh-CN` 是否被递归元数据扫描？ | 是；它们本来就经 `check_document_management.py` 的运行时追加进入 |
| 镜像 Markdown 的改动是否变成 `normative_changes`？ | 是 |
| 是否触发 PR body 清单声明要求？ | 是，除非 PR 提供 `BILINGUAL-MANIFEST: COMPLETE` 或已批准的例外 |
| 是否触发 counterpart 配对？ | 是；`check_normative_pairing(...)` 会作用于这些改动的镜像 Markdown |

这条路能消掉 raw 检查器的 `outside NORMATIVE_ROOTS` 判红，但它有意把镜像根纳入双语规范变更流程，并不免除清单声明与配对义务。

### 8.3 出路 B：保持既有 registry 与规范范围不变

如果目的只是让新镜像文件被一个独立的镜像漂移检查看见、而不把它们声明为规范源，就不要把任何镜像根加进 `NORMATIVE_ROOTS`。

改为在 `scripts/check_bilingual_docs.py` 中引入一个单独命名的镜像范围，例如：

```python
MIRROR_ROOTS = ("docs/en", "docs/zh-CN")
```

用 `MIRROR_ROOTS` 识别允许的镜像路径并校验预期的镜像关系，同时保持既有 `NORMATIVE_ROOTS` 分类不变。

该设计下：

- `check_document_management.py` 继续追加并递归扫描 `docs/en`、`docs/zh-CN` 的元数据。
- DM-14 继续用既有 `governed:` 列表对比既有规范根。
- `docs` 仍是 backlog 根；不会发生整棵树元数据范围扩张。
- 镜像 Markdown 不会仅因为它是镜像就被自动计入 `normative_changes`，也就不会凭空背上规范 PR body 声明要求。
- 任何 counterpart / 对等要求必须以镜像专用规则显式实现，而不是从 `check_normative_pairing(...)` 隐式继承。

这是一种独立的治理模型，不是「把镜像登记为规范根」的等价做法。其确切的对等策略与失败行为需先获批准再实施。

### 8.4 出路 C：规范源治理与镜像同步分离

如果目标政策是「镜像文件留在规范源范围之外，但仍要求同步」，就采用独立的镜像同步门禁。

需要的改动：

1. `scripts/check_bilingual_docs.py`
   - 保持 `NORMATIVE_ROOTS` 不变。
   - 把 `docs/en`、`docs/zh-CN` 识别为独立镜像范围。
   - 把纯镜像改动从 `normative_changes` 中排除。
   - 增加显式的镜像同步校验，规则与诊断独立定义。
2. `scripts/check_document_management.py`
   - 保留运行时追加 `docs/en`、`docs/zh-CN`。
   - 保留 DM-14 对这两个根的减法。
   - 不把 `docs` 加进规范根或 registry 的 `governed:` 列表。
3. `00-governance/document-scope-registry.yaml`
   - `docs` 保持当前 `backlog` 分类。
   - 本次改动不把 `docs` 或任一镜像目录提升进 `governed:`。
   - 若 registry 需要把「镜像同步」表述为独立范围，只能在 registry schema 与 DM-14 校验被有意扩展支持之后再新增镜像范围条目。`[待实测校准]`
4. `.github/workflows/gates.yml` 与相关 CI 门禁/ratchet 配置
   - 新增或接线独立镜像同步检查。
   - 其基线与失败语义独立于既有双语全量扫描 ratchet。`[待实测校准]`

**需要批准：** 仓库架构 Owner 必须批准「规范源权威」与「镜像同步义务」的区分；文档治理 owner 必须批准镜像策略与 registry 表述；CI/门禁 owner 必须批准工作流与基线改动。需要这些批准，是因为这条路改的是治理语义，而不只是补一个根目录名单遗漏。

### 8.5 推荐

按目标政策二选一：

- 若 `docs/en` 与 `docs/zh-CN` 本就应参与既有双语规范流程，选 **出路 A**：只把这两个根加进 `scripts/check_bilingual_docs.py`，在 `check_document_management.py` 里对组合去重，registry 不动。接受清单声明与 counterpart 配对义务。
- 若镜像同步应独立于规范源治理，选 **出路 C**。不要只为压掉 raw 检查器当前的报错就把 `docs`、`docs/en`、`docs/zh-CN` 塞进 `NORMATIVE_ROOTS`。先把独立镜像门禁定义好并获得批准。

出路 A 是代码改动最小的做法。若项目明确不希望纯镜像改动触发规范 PR body 声明与配对要求，出路 C 才是合适的治理设计。两者之间的取舍需要 Owner 批准。`[待实测校准]`

### 8.6 实测证据

以下结果在本地分支 `docs/m20-fence-remediation-options`、对比 `origin/main` 测得：

| 检查 | 实测结果 | 含义 |
|---|---|---|
| `python scripts/check_bilingual_docs.py` | exit 1 | 两条 `::error::` 把 `docs/en/...` 与 `docs/zh-CN/...` 判为 `new Markdown file is outside NORMATIVE_ROOTS` |
| 同一 raw 检查器 | 另有一条清单声明错误 | `Normative source files changed but PR body lacks 'BILINGUAL-MANIFEST: COMPLETE'`；根文件 `10-storage-consistency/...` 本来就在 `NORMATIVE_ROOTS` 内 |
| `python scripts/ci/gate_ratchet.py --baseline-id bilingual-docs --baseline scripts/ci/baselines/bilingual-docs.txt --baseline-ref origin/main --format paths --command "python scripts/check_bilingual_docs_full.py"` | exit 0；`base=76 candidate=76 added=0 removed=0 current=76 regressions=0` | 通过的 ratchet 包的是 `check_bilingual_docs_full.py`，不是 raw `check_bilingual_docs.py` |
| `.github/workflows/gates.yml` 的 "Ratchet the GOV-DOC-001 full scan" | 用的是 `check_bilingual_docs_full.py` | CI ratchet 结果不能证明 raw 检查器通过 |
| 当前 registry 分类 | `docs` 属 `backlog`，带 `documents` 计数与 `kind: not-yet-migrated` 理由 | 把 `docs` 提升为规范根会改变既有范围分类 |
| 当前镜像处理 | `docs/en`、`docs/zh-CN` 被描述为 governed mirrors，由 `check_document_management.py` 在运行时追加 | 镜像被元数据扫描，但并不在 `check_bilingual_docs.py` 当前的 `NORMATIVE_ROOTS` 中 |
| `python scripts/check_document_management.py --require-changed <base>` | 在 `origin/main` 上就有两条既有 FAIL | 都出在 `14-ai-development/work-items/AID-2026-822/prompt-v1.md`：`role: prompt-snapshot` 与 `approval_scope.type: Not-Applicable` 不在枚举内。与本次镜像根改动无关 |

Shape-3 说明：上表是在本次改动仍带 `docs/en`、`docs/zh-CN` 镜像时测得的。改用 Shape-3 侧列对（`fence-authority-remediation-options.md` + `fence-authority-remediation-options.en.md`）之后，同一个 raw 检查器 exit 0 并输出 `2 changed paths inspected`，因为两个文件都在 `10-storage-consistency/` 内、经 `side_by_side_partner` 成对。也就是说，落地受治理文档并不需要 `docs/` 镜像布局：`outside_root_additions` 规则与 DM-12「`en` 只能指向 `docs/en/`」两者叠加，对新镜像文档构成结构性死锁。出路 A 与出路 C 都未实际执行，只静态读了它们的代码后果。

---

## 9. 待 Owner 裁决的问题汇总

| 编号 | 问题 | 推荐方向 | 裁决前状态 |
|---|---|---|---|
| D-AUTH-01 | 是否保留 D 唯一逻辑 Fence/Cursor 签发权 | 保留 | 待确认 |
| D-AUTH-02 | 是否允许 local-only 物理记账序列自增 | 方案 C 的前提是明确批准 | 待确认 |
| D-AUTH-03 | `final_publication_gate` 是否必须改为 D 签发协议值 | 是，优先收紧 | 待确认 |
| D-AUTH-04 | 历史本地 sequence 如何标识 | 保留 append-only，标记 legacy/local | 待确认 |
| D-AUTH-05 | `issuer == "D"` 是否升级为不可伪造证明 | 是，优先采用非对称签名 | 待确认 |
| DOC-01 | `docs/en` 与 `docs/zh-CN` 镜像如何治理 | 出路 A：只登记两个镜像根；若镜像同步需独立治理则走出路 C | 待确认 |

## 10. 最终评审意见

当前代码不能证明 D 是唯一逻辑 Fence/Cursor 签发者。

问题已经从单纯的 Storage 本地分配扩展到 Admission 生产发布路径，并且现有 `issuer == "D"` 只验证字符串，无法证明签发身份。

建议采用以下治理方向：

1. 以方案 C 作为优先评审方案，但不得在 Owner 批准之前宣称符合现有裁决 4。
2. 优先治理 `final_publication_gate`，切断本地 `protocol_sequence` 与逻辑权威字段之间的混用。
3. 将 `forget_memory`、`forget_version` 的历史本地 sequence 与 D 权威 Fence 类型分离。
4. 对生产零调用点的 `record_forget` 和 `install_fence` 明确 local-only 或废弃边界。
5. 将 `issuer == "D"` 升级为基于 `IssuerTrustRegistry` 的密码学签发验证。
6. 历史数据保留 append-only 属性，不补造 D 签名、不伪造权威来源。
7. 双语文档检查按 Q2 走出路 A（只登记 `docs/en`、`docs/zh-CN`，绝不登记 `docs`）或出路 C（独立镜像门禁），由 Owner 择一。

**本轮结论仅为架构方案推荐，不构成代码变更授权，也不构成对 Owner 裁决 4 的修改或豁免。**

---

## 附录 A：本次评审的取证记录（实测）

除特别说明外，行号均在 commit `5a7e9f969e` 实测。审计矩阵取的是 `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`，故行号略有偏移。

### A.1 五处签发点

| # | 位置 | 代码事实 | 生产可达性（实测） | 矩阵判定 |
|---|---|---|---|---|
| 1 | `memory-storage-sqlite/src/lib.rs:1098`（`forget_memory`） | `Self::next_fence_sequence(&tx)?`，`:1124` 返回 `Ok(sequence)` | 可达：`brain-cli run_forget` → `MemoryStore::forget_memory` → `SqliteMemoryStorage::forget_memory` | VIOLATION |
| 2 | `memory-storage-sqlite/src/lib.rs:1194`（`forget_version`） | 同一分配器，commit 后返回 | 经 `brain-cli run_forget --forget-version` 可达 | VIOLATION |
| 3 | `memory-event-store-sqlite/src/forget_fence.rs:125-150`（`record_forget`） | `SELECT next_seq FROM fence_meta` → `UPDATE fence_meta SET next_seq=?1` → `Ok(next)` | **生产零调用点**：仅该 crate 自身测试与 `tests/forget_fence*.rs` 引用 | VIOLATION |
| 4 | `memory-compiler/src/admission.rs:930-939`（`install_fence`） | `fence_generation + 1`、`protocol_sequence + 1`，落库后返回 | **生产零调用点**：仅 `admission.rs` 内部测试 | VIOLATION |
| 5 | `memory-compiler/src/admission.rs:1018-1040`（`final_publication_gate`） | `let next_sequence = meta.protocol_sequence + 1;` → 写入 `PublicationReceipt.protocol_sequence` 并持久化 | **生产发布路径可达**：`memory-compiler/src/lib.rs:788-822` 每次发布都调用 `observe_fence()` 再调 `final_publication_gate()` | **矩阵未记录（准备本文档时发现的缺口）** |

`fence_meta` schema：`fence_seq INTEGER NOT NULL UNIQUE CHECK(fence_seq > 0)`、`next_seq INTEGER NOT NULL CHECK(next_seq > 0)`、`INSERT OR IGNORE … VALUES(1,1)`；`forget_fence.rs:1-5` 明确该 fence 数据库位于 event-store 备份/恢复之外。

### A.2 `issuer` 校验（仅字符串相等）

| 位置 | 代码 | 能证明什么 |
|---|---|---|
| `memory-event-store-sqlite/src/authoritative_fence.rs:58` | `pub const D_AUTHORITY_ISSUER: &str = "D";` | 本身不能证明任何事 |
| `:252`（`apply_projection`） | `if projection.issuer != D_AUTHORITY_ISSUER { NonAuthoritativeIssuer }` | 仅证明调用方字符串等于 `"D"` |
| `:299`（已存行复核，namespace 级） | 对存储列做同一比较 | 同一段未经认证的字符串被再读一遍 |
| `:427`（`apply_target_projection`） | 同一比较 | 同 |
| `:475`（已存行复核，target 级） | 同一比较 | 同 |
| `memory-storage-sqlite/src/authoritative_fence.rs:20-29,38-58` | `AuthoritativeCanonicalFence` **没有 issuer 字段**，表 **没有 issuer 列** | canonical 存储路径连 issuer 声明都不携带；只校验 digest、三个正值、target/memory 同一性与 watermark 非回归 |

两个投影结构体都把 `issuer` 暴露为 `pub issuer: String`，任何调用方都能写字面量 `issuer: "D".to_owned()`。

### A.3 签发值的流向

| 值 | 生产消费者 | 是否进 BMCP wire / 幂等键 / 回执 |
|---|---|---|
| `forget_memory` / `forget_version` → `i64` | `MemoryStore::forget_memory`/`forget_version`（`memory-store/src/lib.rs:185-208`，纯委托）→ `brain-cli::run_forget`（`main.rs:984-1008`）只 `println!` | **否**。持久化为 `canonical_forget_fences.fence_sequence` 的唯一/单调列；另一读取点 `is_fenced`（`lib.rs:170-185`）只判存在性，不比大小 |
| `record_forget` → `i64` | 生产无调用方 | 否。`load_fences`（`forget_fence.rs:225-258`）只校验 `seq < next` 与命名空间唯一；恢复门禁按命名空间集合判定 |
| `install_fence` → `FenceInstallReceipt` | 生产无调用方 | 否 |
| `final_publication_gate` → `PublicationReceipt` | `memory-compiler/src/lib.rs:819-825` 只消费 `receipt.visible`；整份回执持久化于 `publication_receipts.receipt_json` | `protocol_sequence` 在 `bmcp-protocol` 中只以规格字段名 `forget_fence_generation_high_water` 出现，未找到绑定实现 |
| `apply_authoritative_forget_fence` → `CanonicalAuthorityWatermarks` | `brain-cli run_forget_authoritative`（`main.rs:1102-1117`）打印 watermark | 否 |
| `AuthoritativeFenceProjection` | `brain-cli run_restore_authoritative`（`main.rs:1167-1199`）用 `D_AUTHORITY_ISSUER` 常量 + 操作者提供的 generation/epoch 构造；`memory-compiler/src/authoritative_fence.rs:80-130` 用于 scope 抑制 | 部分：进入 restore gate |

对每个方案的含义：四个签发值的对外消费面很窄（stdout、一个本地 SQLite 列、一个进程内布尔），但持久化列是 append-only 的单调源，因此每个方案都必须处理已写入值。

### A.4 仓库中既有的可信签发者素材

- `crates/memory-authorization/src/issuer_trust.rs`：`TrustedIssuer { issuer_id, credential_type, trusted_keys }`、`IssuerTrustRegistry::register_issuer`、`CredentialType`、`TrustedKey`。
- `crates/memory-domain/src/canonical_commit.rs:15`：`DEV_BASELINE_ISSUER = "d-owner-proxy/dev-baseline-v1"`，按允许列表校验，而非仅判非空。
- `crates/memory-authorization/src/payload_binding.rs:96`：`issuer_id` 与 claim 上下文比对（仍是字符串层绑定，不是签名）。

Owner 裁决 4 原文：`14-ai-development/work-items/AID-2026-707/prompt-v1.md:84-91`。
