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

# Prompt v1 — AID-2026-631

Executed prompt (operator instruction to the implementing session), reproduced
verbatim except for this heading.

---

你是 M08 分区的执行子代理。**Windows PowerShell，禁止 WSL**。仓库 `D:\code\AiMemoryBrainArchitecture`，
token `D:\code\_aimb\.ghtok`。

## 硬边界
- 只准改 `crates/memory-authorization/`（+ 必要的 `14-ai-development/work-items/<你的AID>/`）。
  绝不碰 `ai-memory-adapter`、`chatgpt-session-ops`。
- 不新开治理/CI/INDEX 类 PR；本 PR 是**代码 + 单测**。不 merge。PR ≤ 400 行。
- 查 PR 只用 `oc_tools.py pr-status <N>`；跑测只用 `oc_tools.py cargo-check --test -p memory-authorization`。

## 唯一交付
新增 `crates/memory-authorization/src/break_glass.rs`：把
`09-security-governance/principal-actor-and-authorization-contract.md` 第 3 节第 8 条
（human/admin break-glass 是独立的、短时、有理由、被审计的路径，**不是隐式超级用户**）
+ 第 4.2 节 fail-closed 规则落成可执行 Rust 契约 + 单测。

## 必须覆盖（每条至少 1 个测试）
1. 必须有非空 reason（长度下限 ≥16 字符，拒绝纯空白）。
2. 生命周期有硬上限，且不得长于普通授权租约。
3. 必须有审批人（至少 1 个；实现四人眼时要求 2 个，用测试钉死阈值）。
4. 必须绑定到具体 principal / operation / resource / audience，不能复用到别的资源。
5. 单次使用：重复使用 → 拒绝（复用或包装 `CapabilityReplayGuard`，说明隔离域）。
6. 过期 → 拒绝；时间不可判定 → 拒绝（fail-closed）。
7. 永远携带审计义务（`Obligation::AuditRequired` 或等价），审计记录不含 reason 之外的敏感原文。
8. 无法把 break-glass 降级为"普通 ALLOW 能力"绕过 scope 检查。

## 实现要求
- 只依赖 `memory-domain`，不新增依赖。`BreakGlassError` 派生 `Clone, Debug, Eq, PartialEq` + `Display`/`Error`。
- 公开 API 尽量小：`BreakGlassGrant`、`BreakGlassGrantRef`、`BreakGlassError`、`Obligation`、`validate_break_glass(...)`。
- fail-closed：缺字段/歧义一律错误，不 `unwrap_or(true)`。
- `lib.rs` 只加 `mod break_glass;` + `pub use`，不动既有逻辑。
- 测试写在模块内 `#[cfg(test)] mod tests`，命名 `break_glass_*`。
