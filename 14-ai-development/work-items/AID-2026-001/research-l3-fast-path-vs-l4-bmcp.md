---
document_metadata:
  domain: memory-runtime
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

# L3 Cognitive Runtime 与 L4 BMCP Protocol 分层架构收敛研究

## 0. 文档目的与研究边界

### 0.1 研究目标

本文研究并收敛 AiMemoryBrainArchitecture（AMBA）中两个相邻但职责不同的架构层：

- **L3 — Cognitive Runtime**：面向认知执行的同进程运行时，提供低延迟、并发安全、可共享的记忆操作能力。
- **L4 — BMCP Protocol**：面向跨所有权边界的统一协议层，提供异步协调、跨边界投递、回执确认及故障恢复能力。

核心问题是：

> 为什么认知运行时必须保留同进程 Trait 直通的 Fast Path，而不能将所有记忆操作统一转换成 BMCP 消息，通过 22 类消息序列化、传输和反序列化后再执行？

本文的研究结论是：**L3 应当是认知执行的轻量运行时抽象，L4 应当是跨边界协调与恢复协议。二者应当协作，但不能相互替代。**

统一协议不意味着所有内部调用都必须经过协议传输。

### 0.2 文档性质

| 属性 | 定义 |
|---|---|
| 文档角色 | Architecture Research |
| 决策状态 | Draft |
| 规范性质 | Informative |
| Canonical 状态 | Non-Canonical |
| 实现状态 | 不代表已完成实现 |
| Owner 裁决 | 待 Architecture Governance 确认 |

### 0.3 研究原则

1. 不将协议消息模型等同于进程内调用模型。
2. 不将传输成功等同于业务操作成功。
3. 不将外部投递回执等同于记忆操作完成。
4. 不将 ForgetFence 降级为普通请求参数。
5. 不允许跨租户、跨所有权边界绕过授权检查。
6. 不允许 SQLite FTS5 候选结果直接成为 Canonical Memory 写入依据。
7. 不将架构设计、接口草案和生产执行证据混为一谈。

---

## 1. 核心架构结论

### 1.1 总体分层与两条路径的分工

| 维度 | L3 Fast Path | L4 Protocol Path |
|---|---|---|
| 调用范围 | 同进程 | 跨边界 |
| 主要接口 | Rust Trait | BMCP 1.2.17 |
| 数据传递 | 类型化结构与引用 | 协议消息 |
| 执行方式 | 直接调用 | 异步协调 |
| 序列化 | 不要求 | 按协议要求 |
| 授权 | 本地可信授权上下文 (`VerifiedAuthorization`) | 跨边界身份与授权验证 |
| ForgetFence | 原子检查 | 协议操作必须保留其语义 |
| 完成语义 | 本地操作结果 | 外部 `Applied Ack` |
| 故障恢复 | 本地事务与存储恢复 | `recovery-cutoff` 截断恢复 |
| 主要目标 | 低延迟认知执行 | 跨所有权一致性 |

### 1.2 核心收敛原则

1. **Runtime Is Not Transport**：`CognitiveRuntime` 是执行抽象，不是消息传输层。
2. **Protocol Is Not a Local Function Call**：BMCP 是跨边界协调协议，不是内部函数调用的通用包装器。
3. **Authorization Is Not Optional**：Fast Path 必须在 `VerifiedAuthorization` 约束下执行，绝不因同进程而跳过授权。
4. **ForgetFence Is a Consistency Boundary**：遗忘与普通记忆操作遵循统一的并发一致性边界。
5. **Applied Is Stronger Than Transport Accepted**：传输成功 ≠ 接收成功 ≠ 业务应用成功。
6. **Recovery Must Have a Cutoff**：恢复必须有明确的 `recovery-cutoff` 边界，不能无界重放。

---

## 2. 精确分层边界与接口草案

### 2.1 L3 Fast Path：同进程 Trait 直通
- 入口：`brain-cli` / `agent-integration` → `Arc<CognitiveRuntime>` → `memory-store` / `memory-storage-sqlite`。
- 本地 `Recall` 执行顺序：
  1. 接收 `RecallRequest` 与操作上下文
  2. 验证 `VerifiedAuthorization`
  3. 建立 `ForgetFence` 读边界
  4. 查询存储/工作集
  5. 应用可见性与租户约束
  6. 复核一致性条件后返回类型化 `RecallResult`

### 2.2 L4 Protocol Path：BMCP Unified 1.2.17
- 适用场景：跨 Owner 协调、外部投递与 `Applied Ack` 确认、崩溃后 `recovery-cutoff` 截断对账。
- **禁止跨界清单**：
  - 禁止将 L3 本地高频 `recall` 强制封装为 BMCP Envelope 再解包；
  - 禁止 L4 直接绕过 `memory-authorization` 与 `ForgetFence` 读写 L2 存储；
  - 禁止将传输层 Accepted 状态当成业务 `Applied` 完成态。
