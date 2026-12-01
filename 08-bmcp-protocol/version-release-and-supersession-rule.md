---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft proposal; pending formal review and dual-owner approval."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Candidate
    canonical_scope: "BMCP protocol artifact version release and supersession"
    canonical_scope_id: "protocol/version-release-and-supersession"
    canonical_scope_keywords:
      - BMCP
      - version-release
      - supersession
      - canonical-current
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "08-bmcp-protocol/version-release-and-supersession-rule.en.md"
    zh-CN: "08-bmcp-protocol/version-release-and-supersession-rule.md"
---

# BMCP 版本发布与废止规则

## 1. 文档状态与适用范围

**状态：DRAFT — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION。**

本文定义 BMCP schema artifact 的版本登记、版本排序、canonical current 声明、supersession 和 archival 规则。

本文当前仅为提案，不构成已经批准的协议规则，不建立 canonical baseline，不废止任何既有 artifact，也不授权任何 artifact 进入 `SUPERSEDED` 或 `ARCHIVED` 状态。

正式生效必须同时满足：

1. BMCP Protocol Owner（Owner H）签署并批准本文规定的发布与废止规则。
2. Architecture Owner 签署并批准 canonical-current 声明机制。
3. 对具体 canonical 声明或 supersession 决策，存在符合本文要求的完整签名记录。
4. 相关机器可校验策略、schema artifact 和协议索引相互一致。

任何单方意见、文件名顺序、版本号大小、Git 提交时间或目录排列均不能代替上述批准。

## 2. 版本标识与排序

### 2.1 版本标识

BMCP schema artifact 使用：

`bmcp.<family>-<major>.<minor>.<patch>`

作为逻辑 artifact 标识。

版本号由三个非负整数构成：

- `major`：主版本。
- `minor`：次版本。
- `patch`：修订版本。

版本号比较必须采用三个整数构成的元组：

`(major, minor, patch)`

禁止采用字符串字典序比较。

例如：

- `1.2.9` 小于 `1.2.10`。
- `1.9.0` 小于 `1.10.0`。
- `2.0.0` 大于 `1.99.99`。

版本号必须使用规范十进制表示，不允许前导零，不允许负数，不允许缺少组成部分。

### 2.2 文件名与逻辑标识

逻辑 artifact 标识、磁盘文件名和 JSON Schema `$id` 是三个不同的身份字段。

机器策略必须逐 artifact 登记：

1. family。
2. version。
3. 完整磁盘文件名。
4. 完整 `$id`。

不得假定文件名一定以 `-<version>.schema.json` 结束。

不得假定 `$id` 必须使用统一域名。

不得根据文件名后缀推导 `$id` 后缀。

已有 artifact 的文件名和 `$id` 属于既存身份事实。修改这些字段必须作为独立的受控变更处理。

### 2.3 版本登记

每个版本族必须具有明确的登记集合。

检查器必须验证：

- 登记版本没有重复。
- 登记顺序严格按数值升序。
- 同一 major/minor 修订序列不得出现 patch 空洞。
- 策略登记的 artifact 在磁盘上存在。
- 磁盘上存在的 artifact 均已登记。
- 文件名、逻辑版本和 `$id` 与策略登记完全一致。

无法识别的文件名、版本号、族或 `$id` 必须导致检查失败。

不得静默忽略未知 artifact。

## 3. Artifact 状态

### 3.1 默认状态

没有有效批准记录的 artifact，其状态一律为：

`CANDIDATE`

`CANDIDATE` 是默认状态。

它不等同于：

- `CURRENT`
- `CANONICAL`
- `SUPERSEDED`
- `ARCHIVED`

版本号最高、发布时间最新或文件名排序最后的 artifact 不会自动获得 canonical 状态。

### 3.2 Canonical 状态

只有经过 H Owner 和 Architecture Owner 双签的 canonical 声明才能建立 canonical current。

canonical 声明至少必须包含：

- 声明记录 ID。
- artifact 逻辑标识。
- canonical scope。
- canonical scope ID。
- 签署日期。
- 依据及证据引用。
- artifact 内容 SHA-256 摘要。
- 签名记录。
- H Owner 签署信息。
- Architecture Owner 签署信息。

两名签署方必须是不同的签署记录，分别具有可识别的签署身份、角色、日期和签名证据引用。

缺少任一签署方、签署身份、签署日期、签名证据或决策依据时，canonical 声明无效。

### 3.3 内容摘要

canonical 声明中的 SHA-256 必须针对磁盘 artifact 的原始字节计算。

计算范围为完整文件内容，包括换行符和文件末尾字节。

禁止对 JSON 重新序列化后计算摘要。

摘要不匹配时必须拒绝 canonical 声明。

### 3.4 索引一致性

`protocol-index.md` 中的 `canonical current version:` 必须与机器策略一致。

当策略没有有效 canonical 声明时，索引必须明确使用：

`NOT DECLARED`

当策略存在有效 canonical 声明时，索引必须声明对应 artifact 的逻辑标识。

索引不得通过文件名排序、版本号大小或候选基线推导 canonical 状态。

## 4. Supersession 规则

### 4.1 唯一触发条件

Supersession 只能由完整、有效的双签名决策记录触发。

版本号递增、schema 内容变化、目录新增文件、Git 提交、测试通过或候选基线提议均不能单独触发 supersession。

### 4.2 必需记录字段

每条 supersession 记录必须包含：

- `record_id`：唯一决策记录 ID。
- `artifact`：被废止 artifact 的逻辑标识。
- `successor`：后继 artifact 的逻辑标识。
- `signed_on`：签署日期。
- `evidence_refs`：决策依据和证据引用。
- `content_summary`：内容变化及废止理由摘要。
- `superseded_sha256`：被废止 artifact 的原始文件 SHA-256。
- `successor_sha256`：后继 artifact 的原始文件 SHA-256。
- `record_signature`：决策记录签名证据。
- `signers`：H Owner 与 Architecture Owner 的独立签署记录。

签署记录必须包括：

- `role`
- `identity`
- `signed_on`
- `signature_ref`

两名签署方必须齐全，且各自签署身份有效。

### 4.3 版本关系

被废止 artifact 与后继 artifact 必须属于同一版本族。

后继版本必须在数值版本顺序上严格大于被废止版本。

后继 artifact 必须实际存在，且其内容摘要必须与记录一致。

禁止对不存在的 artifact 执行 supersession。

禁止将 artifact 指向自身作为后继。

禁止通过单条记录建立循环废止关系。

### 4.4 状态转移

只有有效 supersession 记录才能使被废止 artifact 进入：

`SUPERSEDED`

后继 artifact 不因被废止关系自动成为 canonical。

Canonical 状态仍必须单独满足双签批准要求。

任何记录缺失、摘要不一致或签署不完整，都必须保持 fail-closed，不得改变 artifact 状态。

## 5. 等价性保护

以下 schema 族及相关协议语义必须保留显式等价性审查：

- Recovery Cutoff。
- Recovery Join。
- I Owner Snapshot Attestation。

这些 artifact 之间的语义关系不能仅通过版本排序推断。

即使出现更高版本，也不能自动废止较低版本。

涉及 Recovery Cutoff、Recovery Join、attestation 及其关联 schema 的 supersession，必须提供明确的等价性分析证据，并由规定的双签批准记录确认。

等价性要求未闭合时，supersession 必须拒绝。

## 6. Archival 规则

Archival 与 supersession 是不同的决策。

`ARCHIVED` 表示 artifact 不再作为正常活动维护对象，不代表它被另一个版本替代。

Archival 必须具备：

- 明确的归档对象。
- 归档原因。
- 生效日期。
- 决策依据。
- 对应授权记录。

不得因为某个 artifact 不再是最高版本就自动归档。

不得把 proposed archival 当作已批准 archival。

## 7. 机器策略与检查器

`version-release-policy.yaml` 是本规则对应的机器可校验策略登记文件。

`check_version_release_policy.py` 必须执行以下检查：

1. 策略文件结构和字段完整性。
2. 版本号规范性和数值单调性。
3. 版本族登记连续性。
4. 策略登记与磁盘 artifact 双向一致性。
5. 文件名和 `$id` 精确匹配。
6. canonical 双签批准有效性。
7. supersession 双签、证据和摘要有效性。
8. 协议索引 canonical 声明一致性。

策略无法解析、存在重复键、未知字段、缺少必需字段或出现未支持的构造时必须失败。

检查器不得依赖 PyYAML 或其他第三方运行时依赖。

检查器通过只表示当前登记与策略约束一致，不表示本文已经批准，也不表示任何 artifact 已获得 canonical 身份。

## 8. 当前基线判定

当前状态：

- 尚无经过 H Owner 与 Architecture Owner 双签的 canonical-current 声明。
- `bmcp.coc-jf10-unified-1.2.17` 是该版本族当前最高已观察版本。
- `bmcp.coc-jf10-unified-1.2.17` 的状态为 `CANDIDATE`。
- `1.2.17` 不得标记为 `CANONICAL` 或 `CURRENT`。
- `1.2.0` 至 `1.2.16` 不得标记为 `SUPERSEDED`。
- `bmcp.applied-ack-1.1.0` 与 `1.1.1` 的既有 artifact 身份必须保持原样。
- `bmcp.applied-delivery-evidence-1.0.0` 的既有 `$id` 域必须保持原样。
- 不存在有效 supersession 决策记录。

当前机器策略必须表达：

`canonical_declaration: null`

`supersession_records: []`

当前协议索引继续声明：

`canonical current version: NOT DECLARED`

以上是当前基线事实，不构成 Owner H 或 Architecture Owner 的批准。

## 9. 批准与生效

本文正式生效需要分别记录：

1. H Owner 对版本发布、版本废止和签名记录机制的批准。
2. Architecture Owner 对 canonical-current 声明机制及其治理边界的批准。

批准必须具有可追溯的签名证据和日期。

批准本文不自动批准某个具体 schema 为 canonical。

批准本文也不自动废止任何既有 schema。

每一次 canonical 声明、supersession 或 archival 均须按照相应决策类型独立记录。

在上述批准尚未完成前，本文保持 Draft，机器策略保持当前无 canonical 的状态。
