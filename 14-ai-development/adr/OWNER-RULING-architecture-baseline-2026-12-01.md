---
document_metadata:
  domain: "ai-development"
  role: "decision-record"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approval_applicability: "Applicable-To-Current-Version"
      approved_version:
        scheme: "content-hash"
        value: "f689602211140c407d765e4a444078649e7b19677a69afb154500f6d0cfc2362"
      approval_scope:
        type: "Full-document"
    evidence_verification:
      verification_status: "Unverified"
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

decision_reference_id: OWNER_RULING_20261201

# Owner Architecture Ruling (2026-12-01)

> 适用仓库：`oahcom/AiMemoryBrainArchitecture`
>
> 裁决状态：**`V3_APPROVED_EXECUTION_UNLOCKED`**
>
> Owner 批准时间：`2026-12-02 18:10`
>
> 批准依据：`ARCH_FREEZE_2180_2186_V3.md` 的 `OD-01..OD-04`。
>
> 本裁决正式解除 `ARCHITECTURE_REVIEW_FREEZE`，授权按 `#2180`–`#2186` 与 `RT-01..RT-20` 门禁有序推进工程实现与门禁修复。

**执行原则：** 架构设计与调研收敛由 ChatGPT 与三方红队完成；OpenCode 仅可依据已批准的 V3 冻结契约（`#2180`–`#2186`）推进重构与实现 PR。严禁偏离 V3 契约或跳过 `RT-01..RT-20` 验收门禁。

## 裁决 1：Crate 拓扑对齐（4 逻辑支柱 → 13 物理 Crate）

**裁决：** 保留现有 `Cargo.toml` 中的 13 个物理 Crate，不进行破坏性合并，以避免代码返工。在 `ARCHITECTURE_ROADMAP.md` 中正式固化以下 4 逻辑支柱到 13 物理 Crate 的权威映射：

| 逻辑支柱 | 物理 Crate |
|---|---|
| `brain-ingress` | `crates/bmcp-protocol`、`crates/bmcp-server`、`crates/memory-authorization` |
| `brain-storage` | `crates/memory-storage`、`crates/memory-storage-sqlite`、`crates/memory-event-store`、`crates/memory-event-store-sqlite`、`crates/memory-store` |
| `brain-context` | `crates/memory-domain`、`crates/memory-compiler`、`crates/memory-context` |
| `brain-adapter-sdk` | `crates/agent-integration` |

**垂直切片总装入口：**

`crates/brain-cli`，承担 `E2E-VS-01` 端到端可执行闭环。

**动态基线注记：**

`#2108`（提交 `8464ba3be4`）合入后，`origin/main:Cargo.toml` 已新增第 14 个物理 Crate：`crates/memory-runtime`。

该 Crate 同样适用以下原则：

- 保留物理边界。
- 不进行破坏性合并。
- 纳入对应运行态及逻辑支柱映射。

因此，13 个 Crate 是本裁决原始拓扑映射的基线，后续动态增加的物理 Crate 不得被理解为违反该裁决。

## 裁决 2：BMCP 协议基线锁定为 1.2.17

<a id="ruling-2-baseline"></a>

**裁决：** Phase 1 唯一 `DECIDED` 协议基线锁定为 **`BMCP 1.2.17`**，对应 GitHub Issue `#2062`、`#1999`。

`bmcp.coc-jf10-unified-1.2.17` 是 Phase 1 唯一 `DECIDED` BMCP 协议基线。

<a id="ruling-2-phase-2-demotion"></a>

### 超出 1.2.17 的特性降标

现有文档（包括 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`）中超出 `1.2.17` 的 `1.3.0` 特性，统一降标并归类为 **Phase 2 演进项**。

不得以 `1.3.0` 特性阻塞 Phase 1 基线冻结、验收或合入。

## 裁决 3：安全、身份与撤销语义冻结（09-security-governance 与 02-domain-model）

### Reinstatement（撤销后恢复）

Phase 1 **禁止静默恢复**。

如需恢复，必须作为带有新 provenance 的新 Revision/Claim 追加，严格遵守 append-only 原则。

### ActorRef、ScopeRef 与 Epoch

以当前 `crates/memory-domain` 和 `crates/memory-authorization` 已合入的强类型 `ActorRef`、`ScopeRef` 及单调 Epoch 校验为权威基准。

将 `09-security-governance` 中对应条目由 `CANDIDATE/OPEN` 升格为 **`DECIDED`**。

其余外部联邦及密钥轮换细节归类为 **Phase 2**，不作为 Phase 1 的阻塞条件。

## 裁决 4：存储单一权威与 FTS5 准入（10-storage-consistency）

### 逻辑 Fence/Cursor 权威

正式裁定 **D 为唯一逻辑 Fence/Cursor 签发者**，状态为 `DECIDED`。

禁止本地 SQLite 自增序列形成独立的 Fence/Cursor 权威分叉。

### FTS5

FTS5 保持 **`TO_VALIDATE`**。

允许作为外部内容索引合入并发测试，但必须满足以下验收条件后才能自动升格为 `DECIDED`：

- `SC-04..18` 全部通过。
- `TAB-G1..G5` 全部通过。
- Forget 擦除一致性全部通过。

在上述条件全部满足之前，不得将 FTS5 宣称为 `DECIDED`。

## 裁决 5：上下文注入出口硬前提（06-memory-context 与 07-agent-integration）

### 硬前提 A：模型约束

**不支持隐藏思考的模型。**

宿主接入的模型必须提供可见的 `thinking/reasoning` 轨迹。

不得将隐藏推理兼容作为架构妥协点。

### 硬前提 B：动态触发器

**必须实时读取 Agent 当前思考内容、思考方向与工作逻辑，作为动态召回及注入触发器。**

不得采用仅 User Turn 注入、工具循环一律屏蔽的静态一刀切策略。

当 Agent 在工具循环中出现以下任一情况时，必须允许动态触发重召回与更新注入：

1. 推理方向切换。
2. 工作假设变化。
3. 新实体或符号跃迁。
4. 连续报错形成卡点。

以下具体机制由 `R20` 调研后拍板：

- Zone B 视图生命周期采用 `Ephemeral` 还是历史保留。
- 工具循环触发频次。
- 防回声室防线。

### 硬前提 C：缓存单调布局与可配成本-自由度档位

#### C.1 缓存单调布局

稳定性必须由前向后递减：

- 越固定、变化频率越低的信息越靠前，放置于 Static Anchor 前缀。
- 越易变、高频动态召回或退化的信息越靠后，放置于 Tail 尾部。

严禁默认采用频繁破坏前缀 KV-Cache 的设计。

#### C.2 Cache Policy Tiers

必须支持缓存档位配置（Cache Policy Tiers），允许宿主或用户按预算与任务价值选择不同档位：

| 档位 | 缓存与操作策略 |
|---|---|
| 高缓存命中/低成本档 | 严格保留前缀，仅允许尾部轮替 |
| 平衡档 | 在缓存命中率与操作自由度之间平衡 |
| 低命中/高操作自由度高成本档 | 愿意牺牲前缀缓存命中率，以换取全上下文任意高注意力区动态插入、原位简化与重排精度 |

三种档位均属于必须支持的配置能力，不得将高缓存命中档固化为唯一可用策略。

## 架构评审期汇总与未决跟踪单

### 当前批准状态

**`V3_APPROVED_EXECUTION_UNLOCKED`**

截至 `2026-12-02 18:10`，V3 终稿已获 Owner 批准，架构冻结正式解除。

已完成与 ChatGPT（Round 1–3b，`6b0fb002`）及独立盲审红队（`acct3 / 6b0fb240`）的全量对抗收敛。

Owner 已批准以下四项决定：

| 决定 | 已批准内容 |
|---|---|
| `OD-01` | 单一 `brain.sqlite` 默认；`memory-event-store-sqlite` → `memory-storage-sqlite` 共享 UoW |
| `OD-02` | T1/T2 双 SLA；加密验证落地前最高仅宣称 L3 |
| `OD-03` | `CachePolicy::Balanced` 默认；`Ephemeral` vs `K-turn` 与数值参数按 `#2184` 校准决定 |
| `OD-04` | Phase 2 `bitemporal` 与 BMCP 写入 |

### 向量索引补充治理注记

依据 `origin/main @ 44b05c15dc`：

`#2206` 已在 `memory-storage-sqlite/src/vector_index.rs` 合入 `SqliteVectorIndex`。

该实现基于 SQLite 和调用方传入的 `Vec<f32>` 进行暴力余弦召回，不属于外置 ANN 向量库，也不包含本地 Embedding。

必须一并纳入 `#2180/#2181/#2182` 的 V3 治理范围：

- 纳入单一 `SqliteUnitOfWork` 治理。
- 纳入 `DAuthorityPort` 治理。
- 消除独立 `vector_forget_fences` 权威分叉。
- 消除自带事务形成的独立事务边界。

以下能力维持 **Phase 2**，依赖 `R13`：

- 外置向量库，包括 `sqlite-vec`、`usearch` 及 ANN。
- 本地 Embedding。

不得将当前 `SqliteVectorIndex` 实现误述为已经交付外置 ANN 向量库或本地 Embedding。

### 工程推进 GitHub 跟踪 Issue

以下 Issue 属于本次架构批准后的工程推进跟踪清单：

| Issue | 标题与实质范围 | 关联项 |
|---|---|---|
| `#2180` | 14-Crate 拓扑对齐（包含 `#2108 memory-runtime`）、DDL 所有权及 `R4` OPEN 清单收口 | `#1865` |
| `#2181` | D 唯一 Fence/Cursor 权威矩阵、Outbox 原子闭环及 `R14` 简化对象调用链审查 | `#1867`、`#1868` |
| `#2182` | FTS5 公开检索 Port 接入、Lexical Fallback 及 Forget 全链路物理擦除证明 | `#1867`、`#1869` |
| `#2183` | 上下文注入四对象正交架构定稿：Balanced 确认、ThinkingView 历史边界、宿主 thinking 链路及退化边界 | `#1870`、`#1871` |
| `#2184` | 上下文注入与检索关键参数离线校准套件：16+ 项 `[待实测校准]` 与 ModelProfile 注意力甜区 | `#1870`、`#1871` |
| `#2185` | Fact/Claim 双身份不变量、时间字段语义及 CAS/Lease 最终线性化边界 | `#1866` |
| `#2186` | BMCP 1.2.17 Schema-to-Dispatch Parity 与不可信 Agent 接入安全强制链 | `#1872`、`#1873` |

### Pillar A 批量收敛执行口径

由 ChatGPT 处理以下目录中卡在 `PENDING CROSS-OWNER ACCEPTANCE` 的条目：

- `04-memory-compiler/`
- `13-engineering-decisions/`
- `03-memory-brain/`
- `07-agent-integration/`
- `09-security-governance/`

按本裁决 1–4 的决定执行批量收敛：

1. 属于 Phase 1 范围且符合裁决 1–4 的，状态升格为 `DECIDED`。
2. 属于 `1.3.0`、外部联邦、高扇出优化等非 Phase 1 阻塞项的，明确标记为 `CANDIDATE (Phase-2)`。
3. 优先推动以下 Issue 和 Roadmap 映射 PR 推绿并合入 `main`：
   - `#2062`（转 Ready）
   - `#2022`
   - `#1988`
   - `#2001`
   - `#2043`
   - `#1999`
   - Roadmap 映射 PR

上述执行口径不得被解释为允许跳过 V3 冻结契约或 `RT-01..RT-20` 验收门禁。

## 内容摘要与规范化说明

本文件是依据 Owner 提供的原始裁决文本规范化形成的仓内载体。

规范化规则：

1. 移除原文中的 `file:///D:/...` 本机绝对路径，改用仓内相对路径、仓内文档名或纯文本描述。
2. 统一标题层级为 `##` 与 `###`。
3. 统一列表、表格、代码标识和加粗格式。
4. 不改变裁决的实质内容、批准状态、适用范围、版本门槛及执行条件。
5. 保留全部五项裁决、V3 状态、OD-01..OD-04 和工程跟踪 Issue 的实质内容。

内容来源元数据：

- `source_bytes: 8066`
- `source_sha256: 82145f3e0f6d6bf702209f4d14a25bc02528620f050d562c37a744fbb552c110`
- `content_digest: sha256:a1cbce09e16b4aca96d79b7668ec307f6332ac5d90ceda7383bc1320f6c56d77`

本文件的摘要占位符不代表已经完成源文件哈希验证或内容完整性验证。

## 与仓内既有登记的边界

本文件是 `OWNER_RULING_20261201` 裁决正文的仓内规范载体，保存裁决的实质内容、批准状态及稳定引用锚点。

`14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md` 仍然是仓内既有消费登记文件，其职责是记录治理消费关系。

两份文件职责不同：

- 本文件承载裁决正文。
- 既有 consumption register 承载消费登记。
- 本文件不批准、不追认、不修订既有登记。
- 既有登记不因本文件存在而自动批准、追认或修订本裁决。
- 两份文件互不替代，不得将消费登记解释为裁决正文，也不得将裁决正文解释为消费登记。

本文件的仓内存在不改变既有治理登记的 `Draft/Unverified` 状态。
