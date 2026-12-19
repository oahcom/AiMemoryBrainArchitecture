---
source_blob_sha: "4c903c07489e650e40e1bc1c6c655b320d8495d3"
source_commit_sha: "a32cad470b6d3a717bfbe1eeab3d34266825869d"
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3396"
        - "Issue #1873"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 PG3-01 (#3396) 的候选纯架构治理契约；已锁定根规范 blob 6fe496b5b4b157e7861e569b08d43f02fa232e6a；运行时 CI 切换按阶段推进。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Architecture: 双语语义等价与 GOV-DOC-001 v1.2 采纳"
    canonical_scope_id: "architecture/bilingual-semantic-parity-v1-2-adoption"
    canonical_scope_keywords:
      - "governance"
      - "bilingual-parity"
      - "gov-doc-001"
      - "migration-debt"
      - "bcp-14"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md"
    en: "docs/en/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md"
---
- 源规范：[规范性原文](../../../00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md)
- 源版本: 07757f94268ed5b91f530be41b1bc8728d113bd5
# 双语语义等价与 `GOV-DOC-001` v1.2 采纳契约

- 契约 ID：GOV-BILINGUAL-PARITY-001
- 版本：1.2.0
- 状态：Under-Review / Candidate（针对 `#3396` / PG3-01 的纯架构规范；待 Owner A 批准）
- 责任方：Owner A（首席集成 / 架构治理）
- 关联不变量：`I-23`、`I-24`（严格保留 24 条规范不变量 `I-01`–`I-24`；不引入 `I-24` 之外的新增不变量）

## 1. 目的、范围与零碰撞边界

本规范定义了 Issue `#3396`（`PG3-01`）所要求的确定性四维双语语义等价契约、`GOV-DOC-001` v1.1 至 v1.2 四阶段切换状态机、`MIGRATION_DEBT` 防扩散棘轮以及可证伪验收门禁 `GATE-GOV-BIL-01..06`。

1. **治理权威**：本契约锚定 `I-23`（可追溯治理）与 `I-24`（规范文档与双语镜像间的故障关闭语义等价），在不引入第 25 条不变量的前提下定义可执行等价规则。
2. **零碰撞伴随范围**：本次变更不修改既有治理与 CI 文件（`00-governance/architecture-invariants.md`、`13-engineering-decisions/decision-register.md` 与 `scripts/**`）。
3. **规范边界**：本文档为纯架构治理契约；运行时门禁激活遵循第 3 节定义的四阶段切换计划。

## 2. 确定性四维双语语义等价契约

每一份规范文档 $D_{\text{canonical}}$ 及其双语镜像 $D_{\text{mirror}}$（`docs/en/` 与 `docs/zh-CN/`）必须（MUST）同时满足以下全部四个等价维度。

### 2.1 维度 1：稳定 ID 集合相等性

提取的标识符集合必须（MUST）在以下范围内满足 $\text{IDSet}(D_{\text{canonical}}) = \text{IDSet}(D_{\text{mirror}})$：

1. 匹配 `I-\d{2}`、`GOV-DOC-\d{3}`、`ADR-*` 与 `GATE-*` 的规范与治理标识符。
2. 反引号包裹的协议、Schema 与错误码标识符，依据 W3C ITS 2.0 `translate="no"` 与 `id-value` 语义原样保留。

### 2.2 维度 2：有序键值状态位置绑定

每一张受治理的决策或状态表必须（MUST）在受控五值集合（`DECIDED`、`CANDIDATE`、`OPEN`、`BLOCKED`、`TO_VALIDATE`）内保留有序列表 `[(key, status_token)]`。$D_{\text{canonical}}$ 与 $D_{\text{mirror}}$ 之间的键、位置顺序与状态值必须（MUST）1:1 一致。

### 2.3 维度 3：条款级 BCP 14 规范强度向量守恒

对于每一编号条款或章节，BCP 14（`RFC 2119` / `RFC 8174`）规范强度向量 `(MUST, MUST_NOT, SHOULD, SHOULD_NOT, MAY)` 必须（MUST）保持 1:1 守恒。中文镜像必须（MUST）使用双标词元（`必须（MUST）`、`严禁（MUST NOT）`、`应当（SHOULD）`、`不应当（SHOULD NOT）`、`可以（MAY）`），以确保自动化解析器跨语言统计出完全一致的强度向量。

### 2.4 维度 4：双锚点 Frontmatter（`STALE_MIRROR_DRIFT`）

镜像 Frontmatter 必须（MUST）符合 `additionalProperties: false` 的 JSON Schema Draft 2020-12 约束，并强制校验两个密码学锚点：

| 锚点字段 | 验证谓词 | 失败处置 |
| :--- | :--- | :--- |
| `source_blob_sha` | 等于 `git hash-object <canonical_path>` | 以 `STALE_MIRROR_DRIFT` 拒绝 |
| `source_commit_sha` | 当前 `HEAD` 的可达祖先提交 | 以 `STALE_MIRROR_DRIFT` 拒绝 |

## 3. `GOV-DOC-001` v1.1 至 v1.2 四阶段切换状态机

从 `GOV-DOC-001` v1.1 向 v1.2 的迁移必须（MUST）按顺序经过四个阶段：

| 阶段 | 状态名称 | 门禁执行行为 |
| :--- | :--- | :--- |
| `Phase 0` | `v1.1 ACTIVE` | 现行 v1.1 结构检查生效；v1.2 等价规则未激活 |
| `Phase 1` | `v1.2-SHADOW` | v1.2 检查以影子遥测模式运行；记录发现但不阻断合并 |
| `Phase 2` | `v1.2-ENFORCED` | 新增与触及文件必须（MUST）通过 v1.2 等价检查；未触及遗留文件保持不溯及既往 |
| `Phase 3` | `v1.2-FULL` | 全仓强制执行，零豁免 |

**单一激活态守卫**：在任意提交上，至多只能有一个阶段必须（MUST）处于激活态。任何双激活配置或跳阶段转换均必须（MUST）故障关闭。

## 4. `MIGRATION_DEBT` 防扩散棘轮（四条铁律）

在 `Phase 2` 期间追踪的遗留等价偏差必须（MUST）遵守四条不可妥协的棘轮铁律：

1. **铁律 1（单调递减上限）**：允许的 `MIGRATION_DEBT` 计数在连续提交间必须（MUST）满足 $\text{ceiling}_{t+1} \le \text{ceiling}_t$。
2. **铁律 2（新文件零豁免）**：任何新增文件在任何情况下均严禁（MUST NOT）申请 `MIGRATION_DEBT` 豁免。
3. **铁律 3（Touch-to-Pay）**：任何修改既有遗留债务文件的拉取请求，必须（MUST）在同一拉取请求内清偿该文件的 `MIGRATION_DEBT` 条目。
4. **铁律 4（强制债务溯源）**：每一条遗留债务条目必须（MUST）绑定 `debt_id`、`baseline_blob_sha`、`owner` 与 `target_retirement_train`。

## 5. 可证伪验收门禁（`GATE-GOV-BIL-01..06`）

| 门禁 ID | 维度 / 范围 | 可证伪通过 / 失败谓词 |
| :--- | :--- | :--- |
| `GATE-GOV-BIL-01` | 稳定 ID 集合相等性 | $\text{IDSet}(D_{\text{canonical}}) = \text{IDSet}(D_{\text{mirror}})$ 成立，零缺失或多余 ID |
| `GATE-GOV-BIL-02` | 有序键值状态绑定 | `[(key, status_token)]` 在五值受控集合内 1:1 匹配 |
| `GATE-GOV-BIL-03` | BCP 14 向量守恒 | 每条款 `(MUST, MUST_NOT, SHOULD, SHOULD_NOT, MAY)` 计数 1:1 一致 |
| `GATE-GOV-BIL-04` | 双锚点 Frontmatter | `source_blob_sha` 与 `source_commit_sha` 校验通过，无 `STALE_MIRROR_DRIFT` |
| `GATE-GOV-BIL-05` | `MIGRATION_DEBT` 棘轮 | 四条铁律全部满足（上限不增、零新豁免、Touch-to-Pay 强制迁出、完整溯源） |
| `GATE-GOV-BIL-06` | 切换状态与边界守卫 | `GOV-DOC-001` 在 `Phase 0..3` 仅单一激活态（无跳阶段或双激活状态）、双语路径对称、零 `crates/**` 且零 `I-01`–`I-24` 之外不变量 |
