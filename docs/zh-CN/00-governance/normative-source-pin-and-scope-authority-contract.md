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
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "00-governance/normative-source-pin-and-scope-authority-contract.md"
    en: "docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md"
---
# 规范源锚定、隔离 Schema 与作用域权威契约
- 文档 ID：GOV-REG-SSOT-001
- 状态：`DRAFT / CANDIDATE`（Issue `#3397`，波次 `PG3-02`；待独立 Owner 评审）
- Owner：A — Architecture Authority + `META_GOV`
- 源规范：[00-governance/normative-source-pin-and-scope-authority-contract.md](../../../00-governance/normative-source-pin-and-scope-authority-contract.md)
- 源版本：ae33f6f704248063494a0ec2e69ab6d95a65e3dc
- 对应英文：[Normative Source Pinning, Isolation Schema, and Scope Authority Contract](../../en/00-governance/normative-source-pin-and-scope-authority-contract.md)
## 1. 范围、权威标准与上游挂载登记
本规范契约面向 Owner A（`Architecture Authority`）与 `META_GOV`（`Governance & Registry Compliance`），收口 `PG3-02`（Issue `#3397`）所涉 `DEC-14`、`DEC-16`、`DEC-17`、`DEC-18` 四项开放治理决议。本契约对标 IETF RFC 8126（BCP 26）/ `draft-ietf-ianabis-rfc8126bis`、JSON Schema Draft 2020-12（Core & Validation）、ISO/IEC/IEEE 42010、TOGAF Architecture Governance、CNCF Governance、Git 内容寻址对象模型与 SLSA v1.0 Provenance。
为保持与并行开放 PR（含 `#3466`/`#3369`、`#3157`、`#3379`、`#3551`）零文件碰撞，既有 `work-item-registry.schema.json`、`00-governance/document-scope-registry.yaml` 与 `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` 的机械挂载延后至前述 PR 合入后以最小 PR 完成。
## 2. `SYS-*` 与 `Owner A-I` 机械隔离 Schema（`DEC-14`）
子系统能力命名空间（`SYS-*`）与责任角色（`Owner A` 至 `Owner I` 及 `META_GOV`）MUST 基于 JSON Schema Draft 2020-12（`unevaluatedProperties: false`）执行机械隔离：
```yaml
$schema: "https://json-schema.org/draft/2020-12/schema"
type: object
unevaluatedProperties: false
required: [capability_namespace, owner_role, implementation_binding]
properties:
  capability_namespace:
    type: string
    pattern: "^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$"
    not: { pattern: "^(Owner [A-I]|META_GOV)$" }
  owner_role:
    type: string
    enum: ["Owner A", "Owner B", "Owner C", "Owner D", "Owner E", "Owner F", "Owner G", "Owner H", "Owner I", "META_GOV"]
    not: { pattern: "^SYS-" }
  implementation_binding:
    const: "DEFERRED_TO_ENGINEERING_PHASE"
```
任何将 `SYS-*` 混入 `owner_role` 或将 Owner 角色混入 `capability_namespace` 的登记条目 MUST 在 Schema 校验阶段 fail-closed 拒绝。
## 3. Owner I / Owner H 规范根文件逐文件恢复矩阵与 `blob_sha` 契约（`DEC-16`、`DEC-17`）
`DEC-16` 与 `DEC-17` 严格约束 `09-security-governance/`（Owner I）与 `08-bmcp-protocol/`（Owner H）规范根文件的逐文件恢复资格，与冻结的 `I-01..I-24` 架构不变量集合相互独立。绝对禁止整分支 `git merge` 或 `git rebase` 回灌（`whole_branch_merge_prohibited: true`），仅允许经审计的单文件 40 位 `blob_sha` 精确提取。
| 资格状态 | 适用范围与必需证据 | 准入规则 |
| --- | --- | --- |
| `ELIGIBLE_PINNED` | 经审计的 `09-security-governance/`（Owner I）或 `08-bmcp-protocol/`（Owner H）历史规范根文件 | 强制校验 40 位 `source_commit_sha` + `expected_blob_sha`（三方比对 `git hash-object` 与 `git ls-tree`），并获 `Owner A + 对应域 Owner (I/H) + META_GOV` 审批 |
| `CONDITIONAL_REVIEW` | 跨作用域的历史规范根文件 | 除满足 `ELIGIBLE_PINNED` 全部证据外，须附带作用域去重冲突报告 |
| `FROZEN_NO_RESTORE` | 已被后续 ADR 替代的废弃根文件 | 严格禁止恢复 |
| `FORBIDDEN_ADDITION` | 冻结的规范不变量集合（`I-01..I-24`）及顶层登记编号 | 绝对禁止新增第 25 条不变量或任何未注册顶层编号 |
## 4. 纯架构语义冻结红线（`DEC-18`）
本纯架构仓库内每份受治理契约 MUST 显式声明 `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`，并严格遵守五条红线：
1. 零 Rust/Python 实现源码修改与零物理 crate 路径绑定。
2. 零特定运行时库或厂商 SDK 内部耦合。
3. 零对下游工程仓库的反向依赖。
4. 顶层不变量与决策命名空间冻结（`I-01..I-24` 封闭）。
5. 具体工程实现细节显式延后至下游工程阶段。
## 5. SSOT 三级全序仲裁与镜像锚点
当规范根文件、登记表与双语镜像出现分歧时，权威裁决严格遵循三级全序：
1. **Level 1**：规范目录下的根目录规范文件。
2. **Level 2**：`00-governance/document-scope-registry.yaml` 的作用域与权威声明。
3. **Level 3**：`docs/en/` 与 `docs/zh-CN/` 下的派生双语镜像视图。
每份派生镜像 MUST 声明 `normative_source_path` 与裸 40 位 `normative_source_blob_sha` 并与 Level 1 规范根 blob 一致；任何漂移 MUST fail-closed 标为 `STALE_DERIVED_VIEW`。
## 6. 可证伪验收门禁（`GATE-GOV-REG-01..06`）
- **`GATE-GOV-REG-01`**：校验 `DEC-14` JSON Schema Draft 2020-12 机械隔离（零 `SYS-*` / `Owner` 角色混写）。
- **`GATE-GOV-REG-02`**：校验 `DEC-16/17` 逐文件恢复资格矩阵（零整分支 merge 回灌、零 `FROZEN_NO_RESTORE` 恢复、零超出 `I-01..I-24` 的新增编号）。
- **`GATE-GOV-REG-03`**：校验 `expected_blob_sha` 与 `git hash-object`、`git ls-tree` 三方 100% 一致。
- **`GATE-GOV-REG-04`**：校验 `DEC-18` `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` 声明与零 Rust/Python 源码变更。
- **`GATE-GOV-REG-05`**：校验 Level 1–3 单一规范源仲裁与根/镜像 `normative_source_blob_sha` 锚点一致性。
- **`GATE-GOV-REG-06`**：校验作用域无重复键且与并行 PR `#3466`/`#3369`、`#3157`、`#3379`、`#3551` 路径零碰撞。
