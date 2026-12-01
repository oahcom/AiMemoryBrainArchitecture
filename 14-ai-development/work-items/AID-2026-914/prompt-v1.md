---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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

# Executed prompt (verbatim)

# 交付请求：BMCP 1.2.17 生产者准入判定模块（crates 补丁）

请只输出下固定三节，不要额外前言/总结。所有 Rust 代码逐字可用于仓库，不要省略号占位。

## 背景（原样）

- 目标仓库 oahcom/AiMemoryBrainArchitecture，crate `crates/memory-compiler`。
- 现有文件：src/{lib.rs, admission.rs, evidence.rs, authoritative_fence.rs, publication_authority.rs}，tests/{evidence.rs, authorization_authority.rs, feature_matrix.rs, ...}。
- 新增模块文件 `crates/memory-compiler/src/producer_admission.rs`，并在 `src/lib.rs` 追加 `pub mod producer_admission;` 与 re-export（只加模块声明，不改既有契约）。
- 约束：纯逻辑，无 I/O、无时钟、无网络、无 async；依赖仅 `memory-domain` 与 std；新增代码含测试 ≤260 行；不得修改既有公共 API 的签名；不得修改 CI/工作流/checker；不得触碰 memory-domain。
- 语义要求来自规范 §4.1 九级判定顺序（逐级执行，后级成功不得抹掉前级 INVALID；UNKNOWN 仅用于无定论的情形）与 §4.3 写入顺序。

补充说明：上面给出的规范摘录仅到语义级别（九级判定顺序 + 写入顺序），没有附逐级条文。请按该语义自行定义 1→9 级的判定层次（建议顺序：生产者注册存在性 → Owner 冲突 → 命名空间冲突 → 注册高水位/cutoff 边界 → 注册计数器规范十进制 → 唯一性/幂等 → 快照材料完整性（缺失即 UNKNOWN）→ 签名验证 → 落定写入顺序），并在 notes 里点明每一级。

## 输出格式（严格遵守）

SECTION: file-lib-snippet
`src/lib.rs` 需要追加的确切行（模块声明 + re-export），标注插入位置。

SECTION: file-producer-admission
一个 ```rust 代码块，`crates/memory-compiler/src/producer_admission.rs` 的完整文件内容：类型（如 `ProducerRegistrationHighWater` 新类型、`AdmissionVerdict` 三态 `Valid`/`Invalid{reason}`/`Unknown{reason}`、输入结构体）与按 1→9 顺序执行的判定函数，`#[cfg(test)] mod tests` 内 ≥6 个单测，覆盖：
1. Owner 冲突 → INVALID
2. 缺快照材料 → UNKNOWN
3. 命名空间冲突 → INVALID
4. 计数器非规范十进制 → INVALID
5. 唯一性不等 → INVALID
6. cutoff 越界 → INVALID
7. 签名拒绝 → INVALID
8. 签名成功但前级已 INVALID → 仍为 INVALID

SECTION: notes
三行以内：测试数量、总行数、以及哪些地方刻意留 UNKNOWN 而不是猜。

## 硬性验收

- 判定函数必须是短路累积式：一旦某级给出 Invalid 就立即返回该 Invalid，后续级不得覆盖；只有"无定论"的级才返回 Unknown。
- 不得使用 unwrap/expect/panic 于生产路径（测试内可用）。
- 不新增 crate 依赖；不用 chrono/tokio/serde；时间与签名材料全部以入参形式传入。
- 行数上限 260（含 `#[cfg(test)] mod tests`），请在 notes 报告实际行数。
