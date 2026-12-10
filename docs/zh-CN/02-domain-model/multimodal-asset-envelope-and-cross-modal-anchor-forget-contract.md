---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3337"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "CM13-05 多模态资产统一封装与跨模态锚点级联遗忘契约中文镜像（#3345，Root blob 6d5242864ad4381081ec21535287417f3e34e771）。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md"
    en: "docs/en/02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md"
    zh-CN: null
---

# 多模态资产统一封装与跨模态锚点级联遗忘契约

- 源规范：[规范源文档](../../../02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md)
- 源版本: 6d5242864ad4381081ec21535287417f3e34e771

- **关联 Issue：** `#3345`（`CM13-05`）
- **父级 Umbrella：** `#1865`
- **状态：** 生效规范契约（纯架构）
- **范围与 DM-14 边界：** 作为历史冻结基线 `02-domain-model/phase-2-domain-extension.md`（受 DM-14 冻结保护）的生效配套规范契约，并与 `04-memory-compiler/extraction-and-normalization.md`（§6.4 `CanonicalSourceSpan`、`GATE-COMP-03`）、`13-engineering-decisions/adr/ADR-TEC-005.md` 及 `13-engineering-decisions/adr/ADR-TEC-006.md` 保持对齐。全文严格遵守既有 24 条冻结不变量（`I-01`–`I-24`，特别是 `I-04`、`I-07`、`I-20`、`I-21`），不新增任何新不变量。

## 1. 目的与边界

本契约通过以下四项内容收口 `CM13-05`（`#3345`）：
1. 定义统一多模态载荷接入与内容寻址存储的规范封装 `MultimodalAssetEnvelope`。
2. 定义与 `CanonicalSourceSpan`（`Text | Image | Media | Stream`）对齐的 `CrossModalAnchor` 跨模态锚点绑定模型。
3. 定义 `I-20` 跨模态级联遗忘契约，确保原始二进制对象、衍生转写/OCR/向量与图谱边满足 B4 零暴露要求。
4. 对齐已收口的本地推理后端 ADR（`ADR-TEC-005` 与 `ADR-TEC-006`）以及 Phase-2 领域验收门禁（`B-P2-CDZ-02`、`B-P2-CDZ-03`）。

## 2. 统一多模态资产封装 `MultimodalAssetEnvelope` 契约

所有进入 Memory Compiler 或 Memory Brain 的非文本与混合模态制品均必须 (MUST) 封装为 `MultimodalAssetEnvelope`：

| 字段 | 类型 | 规范要求 |
| --- | --- | --- |
| `asset_id` | `AssetId`（UUIDv7） | 逻辑多模态资产的全局唯一标识。 |
| `modality` | `enum { Image, Audio, Video, DocumentPdf, StructuredBinary }` | Phase-2 封闭模态枚举；未知模态在接入端必须 fail-closed 拒绝。 |
| `mime_type` | `String` | 经魔数（magic bytes）校验的规范 IANA MIME 类型（禁止仅信任文件扩展名）。 |
| `content_sha256` | `[u8; 32]` | 内容寻址摘要，用于去重、防篡改校验与对象存储寻址。 |
| `byte_size` | `u64` | 精确字节长度；暂存前必须通过租户/作用域配额检查。 |
| `storage_tier` | `enum { InlineCanonical, ContentAddressedBlobStore }` | 超过内联阈值的载荷必须 (MUST) 存放于加密内容寻址对象存储；规范库仅存元数据、`content_sha256` 与 `blob_ref`。 |
| `encryption_key_ref` | `KeyId` | 作用域绑定的信封加密密钥引用（支持 `I-20` 密码学擦除）。 |
| `provenance_span` | `CanonicalSourceSpan` | 必须与 `04-memory-compiler/extraction-and-normalization.md` §6.4（`Text \| Image \| Media \| Stream`）一致。 |
| `retention_class` | `RetentionClass` | 控制保留期限、墓碑资格与遗忘围栏级联优先级。 |
| `forget_fence_epoch` | `u64` | 单调递增遗忘围栏纪元（`I-07` / `I-20`）；`forget_fence_epoch > 0` 的资产永久不可召回。 |

### 2.1 Fail-Closed 接入与一致性规则
- **禁止将大二进制直接内嵌规范 SQLite 行：** 大媒体二进制对象严禁 (MUST NOT) 直接内嵌规范 SQLite 行；超过内联阈值的媒体对象应走 `storage_tier = ContentAddressedBlobStore`，以保障 WAL 吞吐与备份确定性。
- **不可变摘要校验：** 读路径水合或送入本地推理（`ADR-TEC-005` / `ADR-TEC-006`）前必须 (MUST) 校验 `content_sha256`；不匹配时 fail-closed 返回 `IntegrityMismatch` 并隔离。
- **不支持模态禁止静默降级：** 不支持的 `mime_type` 或损坏容器必须 (MUST) 返回强类型 `UnsupportedModalityError`，禁止静默丢弃非文本载荷。

## 3. `CrossModalAnchor` 与 `I-20` 级联遗忘契约

所有衍生文本或向量记忆（OCR 文本、ASR 转写、VLM 描述、关键帧、CLIP/多模态向量）均必须 (MUST) 维护指向父级 `MultimodalAssetEnvelope` 的显式非空 `CrossModalAnchor`：

| 字段 | 类型 | 规范要求 |
| --- | --- | --- |
| `anchor_id` | `AnchorId`（UUIDv7） | 跨模态溯源链接唯一标识。 |
| `asset_id` | `AssetId` | 指向源 `MultimodalAssetEnvelope` 的外键引用。 |
| `derived_memory_id` | `MemoryId` | 由该资产衍生的 `MemoryRecord`、`FactClaim` 或 `VectorEntry`。 |
| `source_span` | `CanonicalSourceSpan` | 精确模态坐标（`Image` 边界框、`Media` 时间区间 `[start_ms, end_ms]`、`DocumentPdf` 页码区域、`Text` 字节/字符范围）。 |
| `extractor_profile` | `String` | 提取模型/引擎标识与摘要（例如 `ADR-TEC-005`/`006` 规定的 `whisper.cpp`、`llama.cpp` VLM、OCR 引擎）。 |
| `cascade_policy` | `enum { StrictCascadeForget }` | Phase-2 规范默认值：遗忘父资产必须 (MUST) 级联遗忘所有锚定衍生物。 |

### 3.1 `I-20` B4 零暴露级联遗忘时序
当遗忘请求命中某个 `asset_id`（或其所属作用域/主体）时，执行必须 (MUST) 满足以下原子可见性与物理回收契约：
1. **围栏发布（同步，Ack 之前完成）：** 在单一规范事务中推进 `MultimodalAssetEnvelope` 以及所有通过 `CrossModalAnchor` 关联的 `derived_memory_id` 的 `forget_fence_epoch`。提交瞬间即成立 **B4 零暴露**：任何词法、向量、图谱或对象读路径均不得返回原始资产、缩略图/关键帧或衍生转写/描述/论断。
2. **密码学与物理对象擦除：** 通过持久化 Outbox 调度对象墓碑与密钥版本吊销（或在租户合规要求下执行物理删除与覆写）；对象读路径在解密前必须检查 `forget_fence_epoch`（fail-closed）。
3. **衍生索引与缓存清理：** 将墓碑传播至 FTS5 词法索引、ANN 向量索引、跨模态向量缓存及本地推理 KV/媒体缓存。
4. **恢复围栏不变量：** 任何恢复操作均不得 (MUST NOT) 复活父资产已被围栏隔离的 `CrossModalAnchor` 衍生物（`I-07`、`I-20`）。

## 4. 与本地推理 ADR 及 Phase-2 门禁对齐

- **本地 LLM / VLM 执行（`ADR-TEC-005`）：** 本地多模态推理后端（`llama.cpp` / GGUF / ONNX Runtime）仅通过已校验的只读描述符消费 `MultimodalAssetEnvelope`，严禁直接写入规范记忆库或绕过 `forget_fence_epoch`。
- **本地嵌入与重排（`ADR-TEC-006`）：** 多模态与文本嵌入后端产出的版本化向量均携带 `(model_id, dim, asset_id, anchor_id)` 标签，确保 `I-20` 级联遗忘与零停机迁移具备确定性。
- **Phase-2 验收门禁：**
  - `B-P2-CDZ-02`：验证 `MultimodalAssetEnvelope` 在 `Image`、`Audio`、`Video`、`DocumentPdf` 四类模态下与 `CanonicalSourceSpan` 的往返一致性。
  - `B-P2-CDZ-03`：验证 `I-20` 级联遗忘 B4 零暴露测试——遗忘父级 `asset_id` 后，原始对象、OCR/ASR 文本、VLM 描述与衍生向量在全读路径召回率为 0%。
