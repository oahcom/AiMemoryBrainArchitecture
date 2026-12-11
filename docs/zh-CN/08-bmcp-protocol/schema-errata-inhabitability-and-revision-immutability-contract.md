---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-523/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "中文镜像与根规范正本 blob SHA 2c9a91d4eee422a3e6ef18fa03e7ca6752735cd4 1:1 语义同步，对应 Issue #3727 (AID-2027-523)。"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    en: "docs/en/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    zh-CN: null
---

# BMCP Schema 勘误治理、非空可满足性见证门禁与摘要不可变修订契约

- Source: [Normative source specification](../../../08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- 源版本：2c9a91d4eee422a3e6ef18fa03e7ca6752735cd4
- **工作项：** `AID-2027-523`（关联 `#3727`，Wave `PG7-04`）
- **主责 Owner：** Owner H（BMCP 协议）；会签 Owner A、Owner I
- **关联不变量：** `I-05`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`（严格限定于 `I-01`–`I-24`；零 `I-01`–`I-24` 之外的不变量）
- **委托边界：** `PG3 #3399`（`1.2.0–1.2.16` 退役与 `LegacyCompatGrant`）；`PG6 #3628`（`CANONICAL_CURRENT` 唯一声明）；`PG7-03`（`recovery-cutoff 1.0.5 <-> 1.2.17` 等价映射与 `storage-prepared-participant-proof`）

## 1. 背景与基线实证缺陷

1. 已冻结 `1.2.17` 产物的原地字节修改（`08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md`，`sha256: 61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`）在未变更修订号与 ID 的情况下改写了冻结字节，违背 `08-bmcp-protocol/version-release-policy.yaml`（不可变策略章节）中的 `exact-artifact-file-bytes` 不可变承诺。
2. `ownerSnapshot/allOf[0]` 要求 `inventory_epoch_ref`，而封闭的 `ownerSpecificHighWatersI` 要求 `producer_domain_inventory_epoch_ref`，导致 `COC_RECOVERY_CUTOFF_BATCH` 不可满足；`08-bmcp-protocol/schema-nonempty-audit.md`（审计发现章节）出现陈旧漂移且漏检 `oneOf`/`allOf`/`propertyNames` 交集见证（含 `bmcp.recovery-cutoff-1.0.3..1.0.5` `secondary_high_waters`）。
3. `08-bmcp-protocol/protocol-index.md`（分歧记录章节）记录了 Divergence 2（`1.2.13–1.2.17` 复制粘贴 `/description` 漂移）与 Divergence 3（`1.2.15` 陈旧引用）。

## 2. 摘要不可变修订与 `errata_record_schema`

1. 任何 `DECIDED` 或 `CANONICAL` 冻结 Schema 文件严禁 (MUST NOT) 原地修改；冻结产物发生任何字节摘要变化必须 (MUST) Fail-Closed 返回 `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`。
2. 对已发布 Schema 的修正必须 (MUST) 遵循 Path 1（`CONTIGUOUS_PATCH_BUMP`，如 `1.2.18`），保持 `exact-artifact-file-bytes` SHA-256 不可变与连续补丁序列兼容。
3. Path 2（`-errata.<N>` 文件名后缀叠加账本整型字段 `errata_revision`）仅在获得 Phase-1 冻结裁决批准后方可以 (MAY) 启用；实现严禁 (MUST NOT) 依赖 SemVer `+errata.N` 构建元数据做版本优先级排序（SemVer 2.0.0 Rule 10），且必须 (MUST) 记录 `supersedes_sha256` 与 `replacement_sha256`。
4. 历史 `1.2.17-errata-01` 事件一次性封存为 `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED`；任何后续企图复用原地勘误豁免的行为必须 (MUST) 被 `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN` 拒绝。

## 3. `InhabitabilityWitnessManifest` 门禁

1. 合入前，任何新 Schema 修订或勘误必须 (MUST) 提供覆盖每个 `oneOf`、`anyOf`、`allOf`、`if-then` 分支与 `propertyNames` 交集（含 `additionalProperties: false` 或 `unevaluatedProperties: false` 封闭对象上的 `allOf` 合取）的 `InhabitabilityWitnessManifest`。
2. 每个受覆盖分支必须 (MUST) 包含至少一个正向有效见证（在 `oneOf` 下仅唯一命中目标分支）与至少一个定向负向回归见证。
3. 任一 `oneOf`、`anyOf`、`allOf`、`if-then` 或 `propertyNames` 分支/合取缺少有效正向见证（不可满足）必须 (MUST) 返回 `ERR_BMCP_BRANCH_UNINHABITABLE`，任一 `oneOf` 正向见证同时命中多个分支必须 (MUST) 返回 `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`。
4. `ownerSnapshot/allOf[0]` 与封闭 `ownerSpecificHighWatersI`（`COC_RECOVERY_CUTOFF_BATCH`）的 `allOf` 不可满足案例及 `bmcp.recovery-cutoff-1.0.3..1.0.5` `secondary_high_waters` 不可满足分支均必须 (MUST) 登记为永久负向回归基线（互引 `PG7-03`）。

## 4. `description_divergence_record` 裁决协议

1. 结构化 JSON Pointer 约束必须 (MUST) 绝对优先于 `/description` 散文描述，且 `/description` 文本严禁 (MUST NOT) 跨 Schema 修订盲目复制粘贴。
2. `/description` 与结构化 JSON Pointer 语义之间的任何冲突必须 (MUST) 触发 `ERR_BMCP_DESCRIPTION_COPY_DRIFT` 并开启 `DIVERGENT` 记录（`OPEN -> ADJUDICATED -> RESOLVED_IN_NEXT_REVISION`），要求 Owner H 签字裁决。
3. 任何包含未裁决 `DIVERGENT` 记录的冻结发布必须 (MUST) 被 `ERR_BMCP_UNADJUDICATED_DIVERGENCE_OPEN` 阻断。

## 5. Fail-Closed 错误码表

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_BMCP_FROZEN_ARTIFACT_MUTATION` | 冻结 Schema 文件字节 SHA-256 发生原地变化 | 阻断合入 |
| `ERR_BMCP_DIGEST_CHAIN_BROKEN` | 勘误账本 `supersedes_sha256` 与冻结摘要不匹配 | 阻断发布 |
| `ERR_BMCP_LEGACY_ERRATUM_REUSE_FORBIDDEN` | 企图对 `1.2.17-errata-01` 之外产物复用 `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` | 永久拒绝 |
| `ERR_BMCP_BRANCH_UNINHABITABLE` | 任一 `oneOf`/`anyOf`/`allOf`/`if-then`/`propertyNames` 分支或封闭对象合取缺少有效正向见证 | 阻断合入 |
| `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH` | `oneOf` 正向见证命中多个分支 | 阻断合入 |
| `ERR_BMCP_DESCRIPTION_COPY_DRIFT` | `/description` 与结构化 JSON Pointer 语义冲突 | 标记 `DIVERGENT` 并阻断静默放行 |
| `ERR_BMCP_UNADJUDICATED_DIVERGENCE_OPEN` | 冻结发布门禁存在未裁决 `DIVERGENT` 记录 | 阻断发布 |

## 6. 可证伪验收门禁（`GATE-PG7-04-01..06`）

1. `GATE-PG7-04-01`：冻结产物字节不可变性校验（原地篡改必须 (MUST) 返回 `ERR_BMCP_FROZEN_ARTIFACT_MUTATION`）。
2. `GATE-PG7-04-02`：勘误路径合法性校验（默认 `CONTIGUOUS_PATCH_BUMP`；禁用 `+errata.N` 排序；禁用 `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` 复用）。
3. `GATE-PG7-04-03`：覆盖 `oneOf`/`anyOf`/`allOf`/`if-then`/`propertyNames` 的全分支 `InhabitabilityWitnessManifest` 完备性校验（含 `allOf` 封闭对象不可满足性与 `recovery-cutoff` 负向基线）。
4. `GATE-PG7-04-04`：`oneOf` 单分支见证唯一性校验（多分支命中必须 (MUST) 返回 `ERR_BMCP_WITNESS_AMBIGUOUS_MATCH`）。
5. `GATE-PG7-04-05`：`/description` 与 JSON Pointer 一致性及 `DIVERGENT` 裁决状态门禁。
6. `GATE-PG7-04-06`：双语镜像 1:1:1 一致性与 `schema-nonempty-audit.md` 鲜度校验（`I-23`/`I-24`）。
