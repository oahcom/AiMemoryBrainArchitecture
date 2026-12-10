---
document_metadata:
  domain: "architecture"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract draft; implementation and conformance runs deferred to engineering phase."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Normative source pin, SYS-Owner isolation schema, and I/H root recovery matrix"
    canonical_scope_id: "governance/normative-source-pin-and-scope-authority"
    canonical_scope_keywords:
      - normative-source-pin
      - dec-14
      - dec-16
      - dec-17
      - dec-18
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/normative-source-pin-and-scope-authority-contract.md"
    en: "docs/en/00-governance/normative-source-pin-and-scope-authority-contract.md"
    zh-CN: null
---
# 规范源锚定与作用域权威契约（`PG3-02`）

- **文档编号**：`PG3-02`（收口 `DEC-14`、`DEC-16`、`DEC-17`、`DEC-18`）
- **状态**：`Draft / CANDIDATE`（`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`）
- **归属 Owner**：`Owner A`（架构权威） + `META_GOV`（治理与注册表合规）
- **不变量冻结**：严格冻结 `I-01..I-24`；绝对禁止（**MUST NOT**）新增 `I-25` 或未注册顶级不变量编号。
- **零碰撞集成说明**：本文件为独立新增规范契约；挂载至 `00-governance/document-scope-registry.yaml` 与 `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` 延后至合入后的最小 PR 执行。

## 1. 适用范围、审计缺口与权威标准

本契约用于收口 `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` 与 `00-governance/document-scope-registry.yaml` 中的四项治理缺口：

1. `DEC-14`（`OPEN`）：`SYS-*` 子系统能力命名空间与 `Owner A..I` 责任角色缺乏机械隔离 Schema。
2. `DEC-16` / `DEC-17`（`OPEN`）：`09-security-governance/`（Owner I）与 `08-bmcp-protocol/`（Owner H）历史规范性根文件恢复缺乏逐文件资格矩阵与 `blob_sha` 强校验，存在整分支合并回灌污染风险。
3. `DEC-18`（`OPEN`）：纯架构语义冻结边界（`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`）尚未字段化强制约束。
4. `SSOT 漂移`：根目录规范文件、`document-scope-registry.yaml` 与 `docs/{en,zh-CN}/` 派生镜像视图缺乏全序仲裁规则与 `normative_source_blob_sha` 锚点。

一手权威外部标准参考：
- 注册表与命名空间隔离：IETF RFC 8126 (BCP 26)、`draft-ietf-ianabis-rfc8126bis`。
- 机器可验证契约：JSON Schema Draft 2020-12（Core & Validation）。
- 架构描述边界与治理分层：ISO/IEC/IEEE 42010、TOGAF Architecture Governance、CNCF Governance。
- 内容寻址溯源：Git Objects（`git hash-object` / `git ls-tree`）、SLSA v1.0 Provenance。

## 2. `SYS-*` 与 `Owner A–I` 机械隔离 Schema（`DEC-14`）

所有治理注册表条目 **MUST** 通过如下 `unevaluatedProperties: false` 的 JSON Schema Draft 2020-12 契约校验：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "unevaluatedProperties": false,
  "required": ["capability_namespace", "owner_role", "implementation_binding"],
  "properties": {
    "capability_namespace": {
      "type": "string",
      "pattern": "^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$",
      "not": { "pattern": "^(Owner [A-I]|META_GOV)$" }
    },
    "owner_role": {
      "type": "string",
      "enum": [
        "Owner A", "Owner B", "Owner C", "Owner D", "Owner E",
        "Owner F", "Owner G", "Owner H", "Owner I", "META_GOV"
      ],
      "not": { "pattern": "^SYS-" }
    },
    "implementation_binding": {
      "type": "string",
      "const": "DEFERRED_TO_ENGINEERING_PHASE"
    }
  }
}
```

- `capability_namespace` **MUST** 匹配 `^SYS-[A-Z0-9][A-Z0-9_-]{1,31}$`，且 **MUST NOT** 混用任何 `Owner A..I` 或 `META_GOV` 标识。
- `owner_role` **MUST** 属于封闭枚举 `{Owner A..Owner I, META_GOV}`，且 **MUST NOT** 携带 `SYS-` 前缀。
- `implementation_binding` 在所有纯架构文档中 **MUST** 恒为 `DEFERRED_TO_ENGINEERING_PHASE`。

## 3. Owner I / Owner H 规范根文件逐文件恢复资格矩阵与 `blob_sha` 契约（`DEC-16`、`DEC-17`）

严禁（**MUST NOT**）对历史分支执行整分支 `git merge` 或 `git rebase` 回灌（`whole_branch_merge_prohibited: true`）。恢复操作 **MUST** 严格通过单文件级内容寻址 `blob_sha` 精确提取。

特此明确：`DEC-16` 与 `DEC-17` 约束的是 `09-security-governance/`（Owner I）与 `08-bmcp-protocol/`（Owner H）的规范性根文件，而非 `I-01..I-24` 不变量编号。

| 资格状态 | 适用范围与条件 | 强制校验与审批要求 |
| --- | --- | --- |
| `ELIGIBLE_PINNED` | 经审计的 `09-security-governance/`（Owner I）与 `08-bmcp-protocol/`（Owner H）历史规范根文件 | 40 位 `source_commit_sha` + `expected_blob_sha` 三方一致（`git hash-object` == `git ls-tree` == 锚点）+ `Owner A` + 对应域 Owner（`I` 或 `H`）+ `META_GOV` 审批 |
| `CONDITIONAL_REVIEW` | 跨作用域历史规范根文件 | 锚定前须提交作用域去重冲突报告 |
| `FROZEN_NO_RESTORE` | 已被后续 ADR 替代的废弃根文件 | 严禁（**MUST NOT**）恢复 |
| `FORBIDDEN_ADDITION` | `I-01..I-24` 不变量集合及未注册顶级编号 | 绝对禁止（**MUST NOT**）新增 `I-25` 或未注册顶级编号 |

## 4. 纯架构语义冻结红线（`DEC-18`）

本仓所有纯架构契约 **MUST** 显式声明 `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`，并 **MUST** 遵守五条硬红线：

1. 零 `crates/**`、`*.rs` 或 CI `*.py` 执行代码改动。
2. 零运行时库或二进制 crate 耦合。
3. 零对下游工程仓的反向依赖。
4. 严格冻结 `I-01..I-24` 不变量编号空间（零 `I-25` 新增）。
5. 显式将具体运行时算法、存储引擎与部署绑定延后至工程阶段。

## 5. SSOT 三级全序仲裁与镜像锚点

规范性权威遵循严格的三级全序仲裁：

1. **Level 1**：根目录规范文件（`00-governance/`、`08-bmcp-protocol/`、`09-security-governance/` 等）。
2. **Level 2**：`00-governance/document-scope-registry.yaml`（作用域分类与受治理根目录权威）。
3. **Level 3**：`docs/en/` 与 `docs/zh-CN/` 派生双语镜像视图。

所有 Level 3 派生镜像 **SHOULD** 携带 `normative_source_path` 与 40 位 `normative_source_blob_sha`（或 `bilingual_counterpart.source` 锚点）。一旦镜像相对 Level 1 源 blob 发生漂移，门禁 **MUST** Fail-Closed 并将其标为 `STALE_DERIVED_VIEW`。

## 6. 可证伪验收门禁（`GATE-GOV-REG-01..06`）

- `GATE-GOV-REG-01`：`DEC-14` JSON Schema Draft 2020-12 机械隔离校验通过，零 `SYS-*` / `Owner` 混写。
- `GATE-GOV-REG-02`：`DEC-16/17` 逐文件恢复资格矩阵校验通过，零整分支 merge、零 `FROZEN_NO_RESTORE`、零 `I-25`。
- `GATE-GOV-REG-03`：`expected_blob_sha` 与 `git hash-object` / `git ls-tree` 三方 100% 一致。
- `GATE-GOV-REG-04`：`DEC-18` `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` 声明存在且零 Rust/Python 变更。
- `GATE-GOV-REG-05`：Level 1 / Level 3 单一规范源 `normative_source_blob_sha` 锚点一致性校验通过（无 `STALE_DERIVED_VIEW`）。
- `GATE-GOV-REG-06`：作用域无重复键，且与 `#3369`、`#3157`、`#3379` 路径零碰撞。
