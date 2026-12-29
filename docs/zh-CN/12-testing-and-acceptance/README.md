---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: index
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "中文镜像已锚定至规范根目录 12-testing-and-acceptance/README.md（DOC-TEST-000，Issue #3112 AC-1）。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "12-testing-and-acceptance/README.md"
    en: "docs/en/12-testing-and-acceptance/README.md"
    zh-CN: null
---

# Layer-12 测试与验收权威根目录索引

- 文档 ID：DOC-TEST-000
- 版本：1.0
- 关联 Issue：`#3112`（与 `#2620` 协同；纯架构收敛，`0 crates/**`）
- 协调方：A — Principal Integration
- 参与方：Owners B/C/D/E/F/G/H/I、Architecture Governance、Testing/QA
- 源规范：[Layer-12 测试与验收权威根目录索引（规范源）](../../../12-testing-and-acceptance/README.md)
- 源版本：7a8aa525385ab2006d7bc510fed18b32f3c9d666
- 对应英文：[Layer-12 Testing & Acceptance Canonical Authority Index](../../en/12-testing-and-acceptance/README.md)
- 状态：`Draft` / `TO_VALIDATE`（Layer-12 规范根入口；不宣称任何未闭环 `RT` 为 `PROVEN` 或任何测试为 `PASS`）

## 1. 目标与无根源治理分裂消除

`12-testing-and-acceptance/` 是 Layer-12 测试、一致性、故障注入与验收治理的唯一规范根目录，已注册于 `scripts/bilingual_config.py`（`NORMATIVE_ROOTS`）及 `00-governance/document-scope-registry.yaml`。`docs/en/12-testing-and-acceptance/` 与 `docs/zh-CN/12-testing-and-acceptance/` 下的全部双语镜像均通过精确 40 位十六进制 Git blob `源版本` 指针锚定至根目录源规范，彻底消除历史遗留的 `NO_AUTHORITATIVE_SOURCE` 悬置状态。

## 2. 统一权威层级索引（整合四处历史资产与现行机器契约）

原先分散在四处的测试与验收资产——连同 `#4131` De-Rust 后生效的机器可验证三轴裁决契约——统一纳入以下明确优先级层级（历史记录完整保留，不做删除）：

| 资产层级 | 仓库路径 | 权威定位与边界 |
|---|---|---|
| **L12-0 规范根目录索引** | [`12-testing-and-acceptance/README.md`](../../../12-testing-and-acceptance/README.md)（`DOC-TEST-000`）及镜像 `docs/{en,zh-CN}/12-testing-and-acceptance/README.md` | Layer-12 权威根总入口与资产优先级索引（本文档）。 |
| **L12-1 跨模块一致性与裁决指南** | [`12-testing-and-acceptance/cross-module-conformance-guide.md`](../../../12-testing-and-acceptance/cross-module-conformance-guide.md)（`DOC-TEST-001`）及镜像 | Layer-12 权威规范根，定义统一三轴裁决状态机、`AV-01..AV-06` 反空洞红线、`TC-01..TC-12` 套件、关键故障注入场景与 PASS 证据字段契约。 |
| **L12-2 逐条不变量双向覆盖矩阵** | [`12-testing-and-acceptance/invariant-coverage-matrix.md`](../../../12-testing-and-acceptance/invariant-coverage-matrix.md)（`DOC-TEST-002`）及镜像 | Layer-12 权威规范根，定义 `I-01..I-24` ↔ `TC-01..TC-12` ↔ `RT-01..RT-20` 双向追踪矩阵与未闭环项可证伪纯架构判据。 |
| **L12-3 治理 ADR 与证据 Schema** | [`13-engineering-decisions/layer-12-testing-and-acceptance-governance.md`](../../../13-engineering-decisions/layer-12-testing-and-acceptance-governance.md)、[`00-governance/schemas/verification-evidence-envelope.schema.yaml`](../../../00-governance/schemas/verification-evidence-envelope.schema.yaml)、[`13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.zh-CN.md`](../../../13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.zh-CN.md) | 工程决策记录、`in-toto`/`SLSA` + `DSSE-v1` 证据信封 Schema 以及 `TLA+`/`Quint` + DST 双钥匙证明契约。 |
| **L12-4 实时 RT 证据台账与 Verdict v2** | [`13-engineering-decisions/rt-evidence-ledger.md`](../../../13-engineering-decisions/rt-evidence-ledger.md)、`scripts/ci/rt_verdict_v2.py`、`scripts/ci/schemas/rt_verdict_v2.schema.json`、`scripts/ci/rt_gates_provenance.py` | `RT-01..RT-20` 实时覆盖裁决、基线 SHA 与 fail-closed 三轴 CI 校验的唯一权威源（替代已在 `#4131` De-Rust 移除的 Rust 时代 `scripts/ci/rt_contract.json`、`scripts/ci/rt_gates.json` 与 `scripts/ci/check_rt_gates.py`）。 |
| **L12-5 对抗测试场景清单** | [`docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md`](../../architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md) | 跨层故障注入与对抗场景清单（`Draft` / `Unverified`），作为 `DOC-TEST-001` 测试设计输入。 |
| **L12-6 历史存储验收工作记录** | [`00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`](../../../00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md) | 历史存储验收工作记录（`work-record`），不构成规范批准或实时运行时 PASS 证明。 |

## 3. 统一三轴裁决模型摘要

全部 Layer-12 验收评估均采用 `DOC-TEST-001` 第 1 节与 `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md` 规范定义的唯一三轴裁决状态机：

- **Axis 1（设计就绪态）**：`TO_VALIDATE` → `DESIGN_FROZEN`（须对应域 Owner 与 Architecture Governance 签批并绑定精确 40 位十六进制 `spec_commit_sha`）。
- **Axis 2（执行与证据完整性）**：`NOT_RUN` | `BLOCKED` | `FAIL` | `PASS`（受 `AV-01..AV-06` 反空洞红线 Fail-Closed 约束；0 用例退出码 0、跳测、`UNKNOWN` SHA 或绕过生产边界一律强制判为 `BLOCKED`）。
- **Axis 3（证明深度 / 覆盖态）**：`UNVERIFIED` | `TESTED`（对应既有台账过渡态 `PARTIAL`）| `DST_CHECKED` | `PROVEN`（晋升 `PROVEN` 须同时满足 `Axis 1 == DESIGN_FROZEN`、`Axis 2 == PASS`、`evidence_freshness == FRESH` 与形式化 + DST 双钥匙实证）。

## 4. 非声明边界（Non-Claims）与纯架构约束

- 本文档为 `NORMATIVE_ROOTS` 规范根的中文镜像，当前 `decision_status: Draft`、`verification_status: Unverified`，待 Owner A 与 Owners B–I 签批。
- 本契约严格遵守 `0 crates/**`、`0 benchmarks/**`、`0 .github/**`，不宣称任何未闭环 `RT` 已达 `PROVEN`，亦不宣称任何测试套件已达 `PASS`。
