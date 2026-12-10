---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "面向 Issue #2621 的中文镜像（锁定 Root blob SHA d1235a349a84e3d9b7961cc408337907f8570e6f）；待 Owner 裁决与运行时核验。"
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
    en: "docs/en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
---

# V3 附录 D 16 项处置与跨模块规范权威收敛契约（`#2621`）

- 文档 ID：DEC-V3-APPD-CONV-001
- 状态：`DRAFT / CANDIDATE`（Issue `#2621`，纳入 Task-10 `A11`/`A12` 收口；待独立 Owner 评审）
- Owner：A — Architecture Authority + 跨模块治理
- 锚定发布基线：`origin/release/2026-12-10`（`acf223d174a5894b200f029751b61f0e90e15177`）
- 源规范：[13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md](../../../13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)
- 源版本：d1235a349a84e3d9b7961cc408337907f8570e6f
- 对应英文：[V3 Appendix D 16-Item Disposition & Cross-Module Authority Convergence Contract (#2621)](../../en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)

## 1. 范围与零碰撞边界

已合入 PR `#3168`（`6f0a4b814d082638fdfc6394874e96f1e7e052c5`）已收口附录 D 基线锚定子单 `#3190`。本独立契约收口 P0 Issue `#2621` 剩余全部验收标准（含 Task-10 `A11-1..A11-4` 与 `A12` 共享门禁）：（1）V3 附录 D 16 处冲突/漏登与 `BR-06` 逐项裁决；（2）`01`–`10` 与 `13` 模块当前有效规范与历史归档边界、跨文档幂等身份与双语单向同步护栏；（3）基于实证的 `#1865`–`#1875` Umbrella 状态快照。为与并行开放 PR `#3379` 与 `#3359`（修改 `architecture-freeze-v3-contract.md`/`.en.md`）保持零重叠，本契约对上述文件及 `crates/**` 均保持 `0` 修改。

## 2. V3 附录 D 16 项处置与 `BR-06` 核验裁决

| 分组 | # | 依赖边 / 条目 | 规范裁决 | 约束规则 |
|---|---|---|---|---|
| A（规则） | 1 | `agent-integration -> memory-runtime` | `SUPERSEDED`（仅规则） | 保留 `rules_version: 4` 中 `DEP-UP-04` 唯一 exception；严禁宣称 Cargo 生产依赖已实现。 |
| B（V3 要求） | 2 | `bmcp-server -> memory-authorization` | `RETAIN_V3` | 当前仅 dev-dependency；保留 V3 目标，不得将 dev 依赖升格为生产证明。 |
| B（V3 要求） | 3 | `bmcp-server -> memory-domain` | `SUPERSEDED` | baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 4 | `bmcp-server -> memory-event-store` | `RETAIN_V3` | 未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 5 | `bmcp-server -> memory-event-store-sqlite` | `RETAIN_V3` | 未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 6 | `bmcp-server -> memory-runtime` | `RETAIN_V3` | 当前仅 dev-dependency；生产读路径接入 `VerifiedReadAuthority` 必需。 |
| B（V3 要求） | 7 | `bmcp-server -> memory-storage` | `RETAIN_V3` | 当前仅 dev-dependency；保留 V3 目标，不得提前篡改 baseline。 |
| B（V3 要求） | 8 | `bmcp-server -> memory-storage-sqlite` | `SUPERSEDED` | baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 9 | `bmcp-server -> memory-store` | `SUPERSEDED` | baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 10 | `memory-compiler -> memory-authorization` | `RETAIN_V3` | 未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 11 | `memory-compiler -> memory-store` | `SUPERSEDED` | baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 12 | `memory-event-store-sqlite -> memory-storage-sqlite` | `SUPERSEDED` | 严格限定于共享 `SqliteUnitOfWork` handle，不授权任意 Storage 职责。 |
| B（V3 要求） | 13 | `memory-runtime -> memory-store` | `SUPERSEDED` | baseline 与 Cargo normal dependency 已对齐。 |
| C（历史） | 14 | `agent-integration -> memory-context` | `SUPERSEDED` | 允许访问已验证上下文边界；MUST NOT 绕过 `memory-runtime` 或直连 SQLite。 |
| C（历史） | 15 | `memory-compiler -> memory-storage` | `SUPERSEDED` | baseline 与 Cargo 均不存在；MUST NOT 重新引入。 |
| C（历史） | 16 | `memory-runtime -> memory-storage` | `SUPERSEDED` | 已通过 `9f3f3e8ae7` 迁至 `memory-store`；legacy 盲区消除。 |
| 非冲突项 | — | `memory-compiler -> memory-event-store-sqlite` | `RATCHET_RETAINED` | 不计入 16 项；`DEP-ADAPTER-02` 棘轮 MUST 持续保留。 |
| `BR-06` | — | `architecture-freeze-v3-contract.md` §A.6 | `SOURCE_VERIFICATION_OPEN` | 保留 `BR-06` 编号，MUST NOT 将其他 BR 改配给 `BR-06`；原始红队正文待原文核验。 |

## 3. `01`–`10` 与 `13` 规范权威边界及 Task-10（`A11`/`A12`）护栏

1. **唯一规范来源（`A11-2`）**：在 `01-system-architecture` 至 `10-storage-consistency` 与 `13-engineering-decisions` 各模块内，仅 `canonical_status: Canonical` 且 `normative_status: Normative` 文档构成现行有效约束；`04-memory-compiler`、`06-memory-context`、`07-agent-integration` 与 `13-engineering-decisions` 历史审计笔记中与 V3 冻结契约矛盾的 `OPEN`/`BLOCKED`/`PARTIAL` 旧条款统一视为 `SUPERSEDED`。
2. **双语单向同步拦截（`A11-3`）**：根目录规范文档为唯一权威源；`docs/en/` 与 `docs/zh-CN/` 镜像 MUST 将 `Source revision`/`源版本` 精确锚定至权威源 blob SHA，且 MUST NOT 引入互斥规范条款。
3. **跨文档幂等身份对照（`A11-4`）**：跨 `02`/`03`/`04`/`07`/`08`/`09` 四类核心标识严格不可互换：（a）提交/准入身份、（b）投递三元组身份、（c）协议版本（`BMCP` 与 `ContextVersion`）、（d）`ForgetFence` 与游标/纪元令牌。
4. **阶段门禁隔离（`A12`）**：Phase 2 候选项（全图遍历、多策略域原子性、`JF-10` 扩展、91 份旧安全文档）MUST NOT 混入 Phase 1 必交清单。

## 4. 基于实证的 `#1865`–`#1875` Umbrella 状态快照（`acf223d174a5894b200f029751b61f0e90e15177`）

| Umbrella | 线上状态 | 勾选进度 | 实证状态与防虚标规则 |
|---|---|---|---|
| `#1865` | `OPEN` | `0/6` | 纯架构契约已收敛；Rust `RT-19`/`RT-20` 解冻债务仍为 `PARTIAL`。 |
| `#1866` | `OPEN` | `0/45` | `RT-04` 已 `PROVEN`；`RT-05`/`RT-17` 待接入 `VerifiedReadAuthority` 仍为 `PARTIAL`。 |
| `#1867` | `OPEN` | `0/11` | `RT-01..03`、`RT-12..14` 待 `AdmissionLedgerPort` 与在线 Forget 接线仍为 `PARTIAL`。 |
| `#1868` | `OPEN` | `0/8` | `04-memory-compiler` 旧规范冲突已被 V3 取代；`RT-19` 解冻复核待完成。 |
| `#1869` | `OPEN` | `0/8` | `RT-05..07`、`RT-17` 仍为 `PARTIAL`；无运行时实证不得勾选完成。 |
| `#1870` | `OPEN` | `0/15` | `06-memory-context` 旧冲突已被 V3 取代；`RT-08` `UNVERIFIED`，`RT-09..11` `PARTIAL`。 |
| `#1871` | `OPEN` | `0/6` | `07-agent-integration` 旧冲突已被 V3 取代；`RT-09..11` 端到端证明待补。 |
| `#1872` | `OPEN` | `0/11` | `RT-06`、`RT-14..16` 待崩溃擦除审计与 `VerifiedReadAuthority` 接线仍为 `PARTIAL`。 |
| `#1873` | `OPEN` | `0/4` | `RT-15`、`RT-16`、`RT-18` 待 `OutputTaintPolicy`/`EffectParity` 运行时证明仍为 `PARTIAL`。 |
| `#1874` | `CLOSED` | `0/9` | GitHub 已关闭；`nt10.rs` 3 处 `unsupported` 桩归口 `RT-20`/`#3147`/`#3634` 追踪。 |
| `#1875` | `OPEN` | `0/71` | 非阻塞 P2 治理/文档积压单；MUST 仅凭逐项一手实证方可勾选。 |
