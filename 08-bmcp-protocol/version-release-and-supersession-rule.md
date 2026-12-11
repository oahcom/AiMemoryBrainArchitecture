---
document_metadata:
  domain: "protocol"
  role: "normative-standard"
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approval_applicability: "Not-Applicable-To-Current-Version"
      approved_version:
        scheme: "content-hash"
        value: "ae7144b74ba612a3be4f57fcde2fcb15f63be3624520d53f92517b9489b9672c"
      approval_scope:
        type: "Full-document"
    evidence_verification:
      verification_status: "Unverified"
      last_verification_note: "H Owner 与 Architecture Owner 设计阶段双签已于 2026-12-02 批准；本文引用的 OWNER_RULING_20261201#2 是对 1.2.17 基线的裁决；实现与一致性检查器验证仍为 Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Candidate"
    canonical_scope_id: "protocol/version-release-and-supersession"
    canonical_conflict_status: "None"
    normative_status: "Informative"
---

# BMCP 版本发布与废止规则

> **Lifecycle authority update (Issue #2912):** The four values below describe the existing machine-checked artifact-registry status, not the complete BMCP lifecycle. The six independent lifecycle states, transition matrix, and request disposition are normatively defined in [BMCP Protocol Version Lifecycle State Machine](version-lifecycle-state-machine.md). Where the older shorthand is ambiguous, the six-state specification governs; the YAML registry schema remains closed and is not extended by this note.


## 1. 目的与适用范围

本规则定义 BMCP schema artifact 的版本排序、发布状态、权威裁决引用、双签要求和 supersession（废止/替代）条件。目标是让协议基线的状态可以由仓库内 policy 与磁盘 artifact 独立、可重复地审计，并在证据不完整或状态冲突时 fail-closed。

本规则适用于 `08-bmcp-protocol/schemas/` 中登记的 BMCP schema artifact。当前 Phase 1 唯一 `DECIDED` 协议基线为 `bmcp.coc-jf10-unified-1.2.17`，对应外部 Owner 裁决 `#2186`、`#2062`、`#1999`，裁决依据由符号引用 `OWNER_RULING_20261202#16`（及前序 `OWNER_RULING_20261201#2`）登记；全局 `Canonical Current` 显式保持 `NOT_DECLARED`。

本规则不把版本号最大值自动解释为当前权威版本。未获得合法裁决引用和完整双签的 artifact 不得标记为 `DECIDED`。

## 2. 权威来源与审计边界

本规则的判定权威来源仅有：

1. `version-release-policy.yaml` 中的 artifact 登记、状态、裁决引用登记、签署方和 supersession 记录；
2. `schemas/` 中实际存在的 schema artifact 文件及其 `$id`、精确文件字节。

**`protocol-index.md` 不是本规则的权威来源。** 本规则的检查器不得读取、解析或依赖 `protocol-index.md`，也不得修改该索引。索引状态由 `#2062` / `#1999` 对应工作线独立维护；本规则只验证 policy 与 `schemas/` 磁盘事实是否一致。

外部裁决文件可以位于仓库之外。policy 不要求把外部文件复制进仓库，也不得伪造其仓库内路径。外部裁决通过符号化 `decision_reference` 引用，并由 policy 顶层 `decision_references` 登记表提供可脱离外部文件阅读的审计摘要。

## 3. 版本排序与 artifact 身份

### 3.1 数值语义版本排序

BMCP artifact 版本采用 `MAJOR.MINOR.PATCH` 三段式语义版本。比较时必须先解析为三个非负整数，再按 `(MAJOR, MINOR, PATCH)` 元组进行数值比较。

禁止使用字符串字典序比较版本。举例：`1.0.10` 必须大于 `1.0.9`。

同一 family 的登记版本必须按数值升序排列；本规则要求已登记 patch 序列连续。发现重复版本、逆序版本或 patch 空洞时，检查必须失败。不得因文件名排序、目录枚举顺序或“最新观察到”的版本推断权威状态。

### 3.2 文件名与 `$id`

每个 artifact 必须在 policy 中登记唯一的 `family`、`version`、`filename` 和精确 `schema_id`。检查器必须确认：

- policy 登记的文件确实存在于 `schemas/`；
- `schemas/` 中每个受管 schema 文件都已登记，不能存在未知 artifact；
- 文件名解析出的 family 与 version 和登记值一致；
- 文件内容是有效 JSON，且 `$id` 与 policy 中登记的 `schema_id` 完全一致。

文件名允许在版本号后带有身份后缀；后缀本身不决定 `$id`。例如，`bmcp.applied-ack` 的两个现存 artifact 具有不同文件名后缀和各自独立登记的 `$id`。`bmcp.applied-delivery-evidence-1.0.0.schema.json` 的 `$id` 也按其实际登记值校验，不得按通用 `$id` 模板推导或改写。

### 3.3 当前登记基线

`bmcp.coc-jf10-unified` 的最高已登记版本为 `1.2.17`。它不是因为“版本最高”而自动成为基线；其 `DECIDED` 状态来自本规则登记的 Owner 裁决引用和 H Owner、Architecture Owner 双签。

## 4. 状态模型与判定顺序

每个登记 artifact 必须显式声明状态。允许的状态为：

- `CANDIDATE`：候选版本，尚未满足 `DECIDED` 条件；
- `DECIDED`：经合法权威裁决引用及完整双签确认的协议决策版本；
- `SUPERSEDED`：已被有效签名废止/替代记录明确取代；
- `ARCHIVED`：已归档，但不因此自动产生替代关系，也不代表曾经是当前基线。

### 4.1 状态判定优先级

检查器按以下顺序判定最终状态：

1. **先判定 `SUPERSEDED`**：若存在指向该 artifact 的有效 supersession 记录，最终状态为 `SUPERSEDED`，优先于其原有 `DECIDED` 状态。
2. **再判定 `DECIDED`**：只有 artifact 具有合法且已登记的 `decision_reference`，并且 H Owner 与 Architecture Owner 双签记录齐全，才允许 `DECIDED`。
3. **否则判定 `CANDIDATE`**：无合法 `decision_reference` 的 artifact 只能是 `CANDIDATE`，不得以版本号、文件名、提交历史或单方批准推升为 `DECIDED`。
4. `ARCHIVED` 必须显式登记；归档不能替代 supersession 证据，也不能绕过双签和裁决引用规则。

### 4.2 状态判定表

| policy 声明及证据情况 | 结果 | 规则 |
|---|---|---|
| `DECIDED` + 合法 `decision_reference` + H Owner 与 Architecture Owner 双签 | **PASS** | 满足权威决策条件 |
| `DECIDED`，但缺少 `decision_reference` | **FAIL** | 无权威裁决引用不得声明 `DECIDED` |
| `DECIDED`，但签署方不全或任一签署记录不完整 | **FAIL** | 必须同时具备两类签署方及其签署证据 |
| 未声明状态 | **FAIL** | 每个登记 artifact 都必须显式声明状态 |

有效 supersession 记录是状态优先级规则的独立条件：满足本规则第 6 节要求时，旧 artifact 的最终状态为 `SUPERSEDED`，即使它曾经是 `DECIDED`。

## 5. 权威裁决引用与双签

### 5.1 `decision_reference` 格式

`decision_reference` 必须符合以下格式：

`OWNER_RULING_<YYYYMMDD>#<n>`

例如：`OWNER_RULING_20261201#2`。

该值是符号化引用，不是仓库路径。被引用的 Owner 裁决文件可以位于仓库外部。policy 的 `decision_references` 登记表必须为每个被使用的符号引用提供：

- 符号 ID；
- 裁决名称；
- 裁决日期；
- 适用范围；
- 一句话裁决依据。

引用必须在登记表中存在，且日期、编号格式和适用范围必须与 artifact 的决策范围相符。未登记、格式不合法或适用范围不匹配的引用均视为无效。

### 5.2 必需签署方

`DECIDED` artifact 必须同时具有以下两个不同角色的签署记录：

- `H_OWNER`：H Owner；
- `ARCHITECTURE_OWNER`：Architecture Owner。

每条签署记录必须包含明确的角色、签署方身份、签署日期和签署证据引用。两条记录不能由同一角色重复满足。policy 中登记的签署证据必须关联到对应 `decision_reference`。

### 5.3 当前 Phase 1 决策

Phase 1 唯一 `DECIDED` 协议基线为：

- artifact：`bmcp.coc-jf10-unified-1.2.17`；
- `decision_reference`：`OWNER_RULING_20261202#16`（延续 `OWNER_RULING_20261201#2`）；
- 全局 `Canonical Current`：`NOT_DECLARED`；
- 关联工作项：`#2186`、`#2062`、`#1999`、`#3366`；
- 必需签署方：H Owner、Architecture Owner。

其他 artifact 不得因为与该基线同 family、版本更低或已被历史使用而自动获得 `DECIDED` 状态。

## 6. Supersession（废止与替代）

### 6.1 只能由显式签名记录触发

版本号较高、发布时间较晚、文件名相似、schema 内容变化或新 artifact 已经落盘，均不能单独触发 supersession。

每条 supersession 记录必须至少包括：

- 唯一记录 ID；
- 被替代 artifact 和 successor artifact；
- 签署日期；
- 决策证据引用；
- 变更内容摘要；
- 旧 artifact 与 successor 的 SHA-256 内容摘要；
- H Owner 与 Architecture Owner 双签记录；
- 记录本身的签名证据引用。

检查器必须确认两个 artifact 都已登记且存在、属于同一 family、身份不同，successor 版本在数值上高于旧版本，且两个摘要与磁盘文件的精确字节匹配。缺少任一证据、签署方不全、摘要不匹配或引用不存在时，supersession 无效并导致检查失败。

### 6.2 受保护的等价性敏感 family

以下 family 不得仅凭版本递增就被视为语义等价或自动废止：

- `bmcp.recovery-cutoff`
- `bmcp.recovery-join`
- `bmcp.i-owner-snapshot-attestation`

对这些 family 的 supersession，必须提供明确的等价性/迁移审查证据引用，并满足本节全部双签和摘要要求。没有该证据时，不得建立替代关系。

### 6.3 无记录时的状态

不存在有效 supersession 记录时，artifact 不得被检查器推断为 `SUPERSEDED`。未获权威决策的 artifact 保持 `CANDIDATE`；已获权威决策的 artifact 保持 `DECIDED`，直至出现有效 supersession 记录或显式归档状态。

## 7. Phase 1 冻结范围与 Phase 2 演进

Phase 1 唯一 `DECIDED` 基线锁定为 BMCP `1.2.17`。所有超出 `1.2.17` 基线范围的 `1.3.0` 特性统一归类为 `Phase-2` 候选演进。

policy 通过独立的 Phase 范围声明表达 `1.3.0` 特性候选状态，而不是把尚未存在于 `schemas/` 的 `1.3.0` 文件伪装成已登记 artifact。此类特性必须标记为 `CANDIDATE`、`phase: "Phase-2"`，并明确 `phase_1_blocking: false`。

Phase 2 候选特性不得成为 Phase 1 基线冻结、合入或验收的阻塞项。未来若发布实际 `1.3.0` schema artifact，必须先登记真实文件名、版本和 `$id`，再按本规则接受完整磁盘校验；它仍不会仅凭发布而成为 `DECIDED`。

## 8. 检查器行为与失败条件

检查器只读取本 policy 文件和 `schemas/` 磁盘 artifact，不读取 `protocol-index.md`。检查器必须使用 Python 标准库完成 JSON-compatible YAML 解析和校验，不要求 PyYAML 或其他第三方依赖。

policy 采用 JSON-compatible YAML 子集。JSON 是合法 YAML；本规则有意限制为标准库 `json` 可严格解析的形式。重复键、非法 JSON、缺失必需键、未知字段、类型错误或无效枚举均应 fail-closed，不得静默忽略。

至少以下情况必须失败：

- 未知磁盘 artifact 或 policy 登记 artifact 缺失；
- 重复版本、数值逆序、patch 空洞；
- 文件名 family/version 与登记不符；
- schema JSON 无效或 `$id` 不匹配；
- artifact 未声明状态；
- `DECIDED` 缺少合法裁决引用或双签；
- 裁决引用未登记或适用范围不匹配；
- supersession 引用不存在的 artifact、签署不全或摘要不匹配；
- 受保护 family 缺少等价性审查证据；
- policy 存在重复键、未知字段或结构错误。

检查器不得自动修复 policy、重写 schema、修改索引或推断签名。检查成功只表示结构、登记、证据引用和内容摘要满足本规则；除非另有独立密码学验证流程，不得将结构校验描述为已完成密码学签名验证。

## 9. 当前裁决状态摘要

| 项目 | 当前值 |
|---|---|
| Phase 1 唯一 `DECIDED` 基线 | `bmcp.coc-jf10-unified-1.2.17` |
| 全局 `Canonical Current` | `NOT_DECLARED` |
| 决策引用 | `OWNER_RULING_20261202#16`（及 `OWNER_RULING_20261201#2`） |
| 关联工作项 | `#2186`、`#2062`、`#1999`、`#3366` |
| 双签角色 | H Owner、Architecture Owner |
| `1.3.0` 特性 | `CANDIDATE`，`Phase-2` |
| `1.3.0` 是否阻塞 Phase 1 | 否 |
| supersession | 仅由有效签名记录触发 |
| 历史退役（`1.2.0–1.2.16`） | 不自动归类为 `Deprecated`/`Superseded`/`Archived`；当前 `version-lifecycle-state-machine.md` §3 6×6 矩阵禁止直接 `Candidate -> Archived`；Issue `#3366` 提出的 `archival_records` / 制品级 `sha256` 方案待 `#3184` 合入后与状态机修订及 `check_version_release_policy.py` 升级协同激活 |
| 索引权威性 | `protocol-index.md` 不属于本规则判定输入 |

## 10. 统一密码学验签基座、历史归档与 `1.2.17 -> 1.3.0` 晋升门禁（Issue #3366 / PG2-03）

1. **外层签名信封与 TUF 双角色信任根**：全仓 BMCP 协议制品外层签名统一采用 `DSSE-v1` + `DSSEv1-PAE` + `RFC 8785 JCS`，信任根锚定 `TUF-ROOT-METADATA-V1` 双角色法定人数（`H_OWNER` + `ARCHITECTURE_OWNER`）。算法白名单为 `Ed25519`（RFC 8032，首选）与 `ECDSA-P256-SHA256`；显式禁止 `none`、`RSA-PKCS1v1.5`、`SHA-1`、`Ed25519ph`。`AUTHORITY_SCOPE` 与 `KEY_SCOPE` 独立吊销，密钥轮换重叠窗口为 `30` 天，最大时钟偏移为 `300s`，离线验签包对齐 Sigstore Bundle 语义；任何验签失败、结果不确定、验签服务不可用或元数据缺失均 Fail-Closed 返回 `DENY`。该外层信封由 `PG2-06`（in-toto Statement v1）复用，并与 `PG2-04`（SCITT 透明日志收据）、`PG2-05`（运行期委托信任链）保持零循环依赖分层。
2. **制品摘要锁定、历史退役边界与跨 PR 顺序约束**：在目标规范中，`version-release-policy.yaml` 中所有已注册制品（含 `1.2.17` 所在全量 32 份制品）MUST 在注册表升级激活后钉死基于磁盘精确字节计算的实测 `sha256`；对 `1.2.0–1.2.16` 等历史 `CANDIDATE` 制品，依据 `version-lifecycle-state-machine.md` §3–§4（第 67、85、93 行），现行 6×6 矩阵严格禁止直接 `Candidate -> Archived` 且严禁自动归类为 `Deprecated`/`Superseded`/`Archived`，任何历史处置均须经 Owner H 与 Owner A 正式联合裁决并严格遵守 `allowed_artifact_statuses` 封闭四值枚举（`CANDIDATE` / `DECIDED` / `SUPERSEDED` / `ARCHIVED`），严禁伪造 `Superseded` 记录。**跨 PR 激活与零碰撞边界**：(a) 鉴于在途 PR `#3184` 尚未合入且现行 CI 校验器 `08-bmcp-protocol/scripts/check_version_release_policy.py` 严格拒绝未声明的顶层 `archival_records` 与制品级 `sha256` 键（且 Issue `#3366` 禁止在本纯规范 PR 中修改 Python CI 脚本），当前 `version-release-policy.yaml` 保持既有闭合 schema 与 `cryptographic_verification: NOT_IMPLEMENTED` 状态不变，待 `#3184` 合入后的协同 PR 联合修订状态机、升级校验器并激活落盘；(b) Issue `#3366` 提及的 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（§7/§9）当前由在途 OPEN PR `#3597` 独占维护，本 PR 不修改该文件以保证零合并冲突，相关密钥/权威分离条款在 `#3597` 合入后闭环对齐。
3. **`1.2.17 -> 1.3.0` 防静默降级晋升门禁**：`1.3.0` 及后续版本进入晋升评审时 MUST 强制满足 `JSON Schema Draft 2020-12` + `unevaluatedProperties: false`，并显式区分 `#3184` 确立的三条版本轴（`schema_artifact_revision` / `schema_version` / `protocol_version`），禁止任何隐式降级或跨轴混用。
