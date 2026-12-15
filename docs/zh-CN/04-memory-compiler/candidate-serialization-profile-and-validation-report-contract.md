---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    source: "04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
    en: "docs/en/04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md"
    zh-CN: null
---

- 源规范：[04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md](../../../04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md)
- 源版本： 8288a2899503bea661ae6dec844a3ddeaa5b4db8

# 候选记忆序列化 Profile（JCS/Unicode）与 16 类零回显脱敏 ValidationReport 契约（CM15-04）

## 1. 范围、责任人、不变量与零重叠边界
- **范围**：关闭 `#3420`（`CM15-04`）并针对 `#3616`（`88ec0983d2d39b085fe346dda07566c610d26a84`）之后检出的 3 项 P1 契约缺陷进行 forward-fix，完整冻结确定性候选序列化配置（`aimba.cm.candidate-ser.v1.jcs`）、双轨 Unicode 规范化与 UTS #39 混淆检测配置、全量规范集合与扩展袋排序规则，以及严格对齐 `04-memory-compiler/compiler-overview.md`（§20.3，L319；历史行号 L316）16 类规范顶层错误码的零回显调用方域隔离脱敏 `ValidationReport`。与 `CM14`（`#3391`）及 `#3398` 保持零重叠。
- **责任人**：主责 `Owner E`（Memory Compiler）；联合会签 `Owner B`（Domain Model，双轨文本与未知元数据）及 `Owner H`（Security，零回显脱敏、域隔离指纹与 Unicode 混淆防御），并由 `Owner I` 治理域绑定密钥生命周期（`K_scope`）。
- **不变量**：严格对齐 `00-governance/architecture-invariants.md`，强制执行 `I-05`（通过 `surface_form_raw` 与 `raw_surface_digest` 保留源证据溯源）、`I-12`（记忆内容属于不可信数据，绝不获取指令权限且严禁原样回显至错误日志/报告）、`I-13`（通过零回显脱敏与 `scfp1:` 域隔离 HMAC 强制执行显式调用方域隔离）、`I-16`（通过冻结 NFC、规范集合排序与确定性 `canonical_candidate_digest` 保障幂等重试确定性）以及 `I-23`/`I-24`（双语语义一致性与可追溯源版本）。回写 `04-memory-compiler/compiler-overview.md`（§6.2 L140/L147、§20.3 L321、§24 `validate` L415、§24 `serialize` L432）及其 `docs/en/` 与 `docs/zh-CN/` 双语镜像的阶段 2 反向指针已在 `release/2026-12-15` 落地。

## 2. `CandidateSerializationProfileV1`（`aimba.cm.candidate-ser.v1.jcs`）
- **规范编码（RFC 8785 JCS + RFC 7493 I-JSON）**：
  - 仅接受合法的无 BOM UTF-8。凡包含 UTF-8 BOM、孤立代理项（lone surrogates）、重复对象键、非有限数（`NaN`、`Infinity`、`-Infinity`）、超出 IEEE 754 安全整数范围 `[-(2^53 - 1), 2^53 - 1]` 的整数，或 JSON 嵌套深度超过 `32`（规范闭合为 `32`，用于约束递归解析/规范化栈帧深度并防范序列化资源耗尽，同时充分覆盖有界 `CandidateEnvelope` 模式深度；fail-closed 硬拒绝映射至 `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`）的输入，一律硬拒绝。
- **双轨 Unicode 保真与冻结规范化配置（`I-05`/`I-16`）**：
  - `surface_form_raw`：按码点精确保留原始 UTF-8；严禁隐式 NFKC/NFKD/NFD 重写。
  - `normalized_form_versioned`：`{ text, norm_profile, unicode_version, uts39_profile, intrinsic_confusable_flag }`（严格上下文无关且参与摘要），所有参数在 v1 注册表中规范冻结：
    - **权威版本注册表（`v1`）**：
      - `norm_profile`：严格冻结为 `"aimba.unicode.nfc.v1"`（仅允许 Unicode UAX #15 **NFC**；`v1` 严禁 NFD/NFKC/NFKD）。
      - `unicode_version`：严格锚定为 **`"15.1.0"`**（Unicode Standard `15.1.0`，UAX #15 NFC 表）。
      - `uts39_profile`：严格锚定为 **`"aimba.uts39.v15.1.0.moderately-restrictive"`**（对应 Unicode `15.1.0` 的 UTS #39 Revision `28` 数据文件 `confusables.txt`、`IdentifierStatus.txt` 与 `IdentifierType.txt`；严格绑定 UAX #31 Table 5 Recommended Scripts / UTS #39 默认标识符配置，严禁任何实现自定义脚本或字符例外）。
      - **版本兼容性与升级规则**：严禁静默回退至宿主机 OS locale/ICU 默认值。未来升级 Unicode 版本必须分配新版本 profile ID（如 `aimba.unicode.nfc.v2`）并执行显式重规范化；在不同 `unicode_version` 下规范化的产物严禁静默视为等价。任何未知 `norm_profile` 或与 v1 注册表不匹配的 `unicode_version`/`uts39_profile` 一律 fail-closed 硬拒绝（`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE` 或 `SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`）。
    - **确定性两段式 `confusable_flag` 推导**：将上下文无关字符策略检测与命名空间相关碰撞检测严格拆分为两个纯函数：
      1. `intrinsic_confusable_flag = intrinsic_confusable(nfc_text, unicode_version="15.1.0", uts39_profile="aimba.uts39.v15.1.0.moderately-restrictive")`：当且仅当 `nfc_text` (a) 违反严格基于 Unicode `15.1.0` `Identifier_Status=Allowed`、`Script_Extensions` 以及 UAX #31 Table 5 Recommended Scripts / 默认标识符配置（**零实现自定义例外**）评估的 UTS #39 Revision `28` §5.2 **Moderately Restrictive** 混合脚本规则，或 (b) 包含任意 `Default_Ignorable_Code_Point` 或 Bidi 覆盖/隔离控制符（`U+202A..U+202E`、`U+2066..U+2069`）时为 `true`；否则为 `false`。
      2. `namespace_collision_flag = namespace_skeleton_collision(nfc_text, namespace_id, canonical_identifier_set, unicode_version="15.1.0")`：当 `namespace_id` 非空时，基于 Unicode `15.1.0` `confusables.txt` 计算 UTS #39 §4 `skeleton(nfc_text)`，当且仅当在预排序的 NFC `canonical_identifier_set(namespace_id)` 中存在 `existing_id` 满足 `skeleton(nfc_text) == skeleton(existing_id)` 且 `nfc_text != existing_id` 时为 `true`；若 `namespace_id` 为空或无碰撞则为 `false`。
      3. **摘要隔离、上下文分离与仅限内部边界**：`contextual_confusable_assessment = { namespace_id, namespace_snapshot_version, namespace_collision_flag, confusable_flag }`（其中 `confusable_flag = intrinsic_confusable_flag OR namespace_collision_flag`）作为独立版本化的上下文校验结果，**严格限定于独立鉴权的内部准入元数据（internal admission metadata）中**；严禁向调用方可见的 `ValidationReport` 透出 `contextual_confusable_assessment` 或任何 `namespace_id`、`namespace_snapshot_version`、`namespace_collision_flag` 及跨作用域碰撞信号（保持与 §3 零回显不披露边界、`compiler-overview.md` §20.3 及 `I-13` 严格一致），且**严格排除在 `normalized_form_versioned` 与 `canonical_candidate_digest` 之外**。因此，变更 `canonical_identifier_set(namespace_id)` 绝不会改变 `canonical_candidate_digest`。严禁启发式或模型猜测取值。
    - **底层摘要算法及规范化前后输入参与规则**：两类摘要均采用 **SHA-256**（精确 32 字节原始二进制输出；内部元数据序列化格式为 `"sha256:" || lowercase_hex(32 bytes)`）：
      1. `raw_surface_digest = SHA-256(b"aimba.cm.raw-surface.v1\x00" || surface_form_raw_utf8_bytes)`：基于规范化前原始 UTF-8 字节计算，仅用于溯源（`I-05`）、规范化前原始字节跨度校验（`raw_span_start_byte`/`raw_span_end_byte`）与无损往返审计。
      2. `canonical_candidate_digest = SHA-256(b"aimba.cm.canonical-candidate.v1\x00" || jcs_canonical_utf8_bytes)`：基于 RFC 8785 JCS UTF-8 规范字节流计算，其中每个双轨文本字段仅以严格上下文无关的**规范化后** `normalized_form_versioned` 元组（`{ text, norm_profile, unicode_version, uts39_profile, intrinsic_confusable_flag }`）参与，严格排除未规范化 `surface_form_raw` 差异、`raw_surface_digest`、规范化前原始字节偏移（`raw_span_start_byte`/`raw_span_end_byte`）以及可变 `contextual_confusable_assessment`。因此，NFC 等价输入（如 `U+00E9` 与 `U+0065 U+0301`）必须独立于可变命名空间状态产生唯一确定的 `canonical_candidate_digest`，同时无损保留 `surface_form_raw` 与 `raw_surface_digest`。
    - **字节跨度坐标基准（`span_start_byte` / `span_end_byte` 与规范化前原始偏移）**：
      - 所有参与 `canonical_candidate_digest` 的规范字节跨度字段——明确涵盖 `entity_mentions[]` 与 `evidence_drafts[]`（二者均为 `@order: canonical-set`，上述坐标同时参与规范排序键）以及嵌套 `evidence_drafts[*].segment_spans[]`（依据下文排序表与 `GATE-CM-SER-03` 严格保持 `@order: preserved` 原始输入顺序，严禁重排）中的 `span_start_byte` 与 `span_end_byte`——必须为基于其**唯一解析的 `(source_ref, source_field_path)` 目标文本缓冲区**之**规范化后 NFC** 文本（`aimba.unicode.nfc.v1`、Unicode `15.1.0` 下的 `normalized_form_versioned.text`）的 0 基半开区间 `[start, end)` UTF-8 字节偏移，满足 `0 <= span_start_byte <= span_end_byte <= len(utf8(nfc_text))` 且对齐 UTF-8 码点边界。因此，原始 UTF-8 字节长度不同的 NFC 等价输入（例如 11 字节 `"caf\u00e9 latte"` 与 12 字节 `"cafe\u0301 latte"`）必须映射到完全相同的规范 `(span_start_byte, span_end_byte)` 坐标、相同的 `@order: canonical-set` 排序顺序及字节级完全一致的 `canonical_candidate_digest`。
      - **多源跨度锚点与 `source_ref` 绑定契约**：由于单个 `CandidateEnvelope` 可引用多个已接收源事件（`source_event_refs[]`）及多个双轨文本字段，裸 `[start, end)` 偏移严禁相对隐式全局文本缓冲区解析；每个承载跨度的结构必须无歧义绑定至唯一 `(source_ref, source_field_path)` 目标文本缓冲区：
        1. `evidence_drafts[]`：必须显式携带与 `source_event_refs[]` 中某条 `(kind, id, version)` 匹配的 `source_ref`，以及标识该源目标双轨文本字段的显式 `source_field_path`（仅当该源事件为 Schema 仅暴露单一规范文本字段的单正文文本事件且省略 `source_field_path` 时，默认解析为 `"payload.body"`；多字段源严禁隐式回退）。
        2. 嵌套 `evidence_drafts[*].segment_spans[]`：默认确定性继承外层 `evidence_draft` 已解析的 `(source_ref, source_field_path)`；允许在同一 `source_ref` 内指定更窄的 `source_field_path`，但严禁在单个 `evidence_draft` 内执行跨 `source_ref` 覆盖。当与父级 `evidence_draft` 共享同一 `(source_ref, source_field_path)` 时，每条 `segment_span` 必须满足 `parent.span_start_byte <= segment.span_start_byte <= segment.span_end_byte <= parent.span_end_byte`。
        3. `entity_mentions[]`：凡 `len(source_event_refs[]) > 1` 时，必须显式携带匹配 `source_event_refs[]` 条目的 `source_ref`（及遵循与 `evidence_drafts[]` 相同单正文 `"payload.body"` 缺省规则的 `source_field_path`）。仅当 `len(source_event_refs[]) == 1` 时允许 `entity_mention` 省略 `source_ref`，此时规范化必须确定性将其绑定至 `source_event_refs[0]`，确保 `[0, 5)` 在多源包络中绝无歧义。
      - 面向已解析 `(source_ref, source_field_path)` 对应 `surface_form_raw` 的规范化前原始字节偏移（在随 `raw_surface_digest` 一并保留用于来源溯源与无损往返审计时）必须承载于独立的仅溯源字段（`raw_span_start_byte`/`raw_span_end_byte`），严格绑定该目标缓冲区的 `surface_form_raw_utf8_bytes`，且**严格排除**在 `canonical_candidate_digest` 与 `@order: canonical-set` 排序键之外。
      - **Fail-Closed 跨度拒绝条件（`DIGEST_OR_SPAN_MISMATCH`）**：任何跨度记录只要出现以下任一情形，一律以 `DIGEST_OR_SPAN_MISMATCH` fail-closed 硬拒绝：(a) 引用未在 `source_event_refs[]` 中声明的 `source_ref`；(b) 在 `evidence_drafts[]` 中省略 `source_ref`，或在 `len(source_event_refs[]) != 1` 时于 `entity_mentions[]` 中省略 `source_ref`；(c) 在缺少唯一规范正文字段的多字段源上省略 `source_field_path`；(d) 嵌套 `segment_spans[]` 携带冲突的 `source_ref` 或在同一 `(source_ref, source_field_path)` 上超出父级 `evidence_draft` 的 `[span_start_byte, span_end_byte)` 范围；或 (e) 规范 `span_start_byte`/`span_end_byte` 对已解析 `utf8(nfc_text)` 越界、起止倒置（`span_start_byte > span_end_byte`）、未对齐 UTF-8 码点边界，或使用与 NFC 切片不一致的未规范化 NFD 原始偏移。
- **规范集合排序契约（在 RFC 8785 保留数组顺序之上）**：
  - 由于 RFC 8785 仅按 UTF-16 码元顺序排序对象键而原样保留数组顺序，`CandidateEnvelope`（`compiler-overview.md` §6.2）及其嵌套结构中的每个 JSON 数组均规范分类为 `@order: preserved`（原样保留输入顺序，严禁重排）或 `@order: canonical-set`（在 JCS 输出与 `canonical_candidate_digest` 计算前递归规范化并确定性排序）：

| 数组路径（`CandidateEnvelope` §6.2 及嵌套） | 分类 | 规范排序键元组 | 重复元素策略 |
| --- | --- | --- | --- |
| `source_event_refs[]` | `@order: canonical-set` | `(kind, id, version)` | `dedup-exact`；同 `(kind, id)` 存在版本冲突则硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`） |
| `scope_refs[]` | `@order: canonical-set` | `(scope_kind, scope_id)` | `dedup-exact`；同 `(scope_kind, scope_id)` 存在载荷冲突则硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`） |
| `propositions[]` | `@order: canonical-set` | `(proposition_id)` | `reject-duplicate-id`（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`）；严禁静默去重 |
| `entity_mentions[]` | `@order: canonical-set` | `(source_ref, span_start_byte, span_end_byte, mention_id)` *（已解析 `source_ref` + NFC 字节偏移）* | `dedup-exact`；`mention_id` 冲突则硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`） |
| `relation_proposals[]` | `@order: canonical-set` | `(subject_ref, predicate, object_ref, proposal_id)` | `dedup-exact`；`proposal_id` 冲突则硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`） |
| `evidence_drafts[]` | `@order: canonical-set` | `(source_ref, span_start_byte, span_end_byte, evidence_id)` *（已解析 `source_ref` + NFC 字节偏移）* | `dedup-exact`；`evidence_id` 冲突则硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`） |
| `temporal_qualifications[]` | `@order: canonical-set` | `(qualifier_kind, interval_start, interval_end, precision)` | `dedup-exact` |
| `uncertainty[]` | `@order: canonical-set` | `(target_path, uncertainty_kind)` | `dedup-exact` |
| `unresolved_questions[]` | `@order: canonical-set` | `(nfc_text)` | `dedup-exact` |
| `provenance_draft.stage_chain[]` | `@order: preserved` | N/A（原样保留） | 原样保留 |
| `evidence_drafts[*].segment_spans[]` | `@order: preserved` | N/A（原样保留） | 原样保留 |
| `propositions[*].ordered_arguments[]` | `@order: preserved` | N/A（原样保留） | 原样保留 |
| `preserved_unknown_metadata.**[*]` | `@order: preserved`（默认） | 除非存在已锚定描述符，否则 N/A | 原样保留 |

  - **确定性排序键元组编码与 Tie-Breaking**：对 `@order: canonical-set`，每个排序键分量（标量或结构化值）均冠以 1 字节类型标签以建立统一全序关系（`0x00 < 0x01 < 0x02 < 0x03 < 0x04 < 0x05`）：
    - `0x00` = 缺失字段（0 字节载荷）；`0x01` = JSON `null`（0 字节载荷）；`0x02` = 布尔值（`0x00` false < `0x01` true）；`0x03` = RFC 8785 有限 IEEE 754 `binary64` 数值（等价 JSON 写法如 `1`、`1.0`、`1e0` 解析为相同 `binary64` 位模式；`-0.0` 归一化为 `+0.0`），序列化为精确 8 字节保序大端序 `u64_be(encoded)`，其中 `bits = to_be_u64(f64)`，若 `bits >> 63 == 1`（负数）则 `encoded = (~bits & 0xFFFFFFFFFFFFFFFF)`，否则（非负数）`encoded = (bits ^ 0x8000000000000000)`，严格按无符号字节字典序比较；`0x04` = NFC UTF-8 字符串（`u32_be(utf8_byte_len) || utf8_bytes`，按无符号字节字典序比较）；`0x05` = 结构化 JSON 对象或数组（含 `relation_proposals[]` / `evidence_drafts[]` 中的类型化引用分量 `subject_ref`、`object_ref`、`source_ref`），经递归规范化（NFC 字符串、§2 集合排序及 RFC 8785 JCS 键排序）后编码为 `u32_be(len(jcs_utf8_bytes)) || jcs_utf8_bytes` 并按无符号字节字典序比较。
    - 复合元组逐分量字典序比较：先比较 1 字节 `type_tag`（`0x00..0x05`），再按上述类型对应载荷顺序比较。当主排序键元组相等时，严格按元素完整 RFC 8785 JCS UTF-8 字节流（`jcs_bytes`）的无符号字节升序执行 tie-breaking。严禁依赖运行时哈希表遍历顺序或不稳定排序。
  - **重复元素处理**：`dedup-exact` 对完整 `jcs_bytes` 字节级完全相同的元素去重；`reject-duplicate-id` 及键冲突规则一律硬拒绝（`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`）。
- **前向兼容扩展袋（`preserved_unknown_metadata`，`I-05`/`I-16`）**：
  - `preserved_unknown_metadata` 是序列化层 `CandidateEnvelope` 线协议/JCS 表示上的顶层可选 JSON 对象成员（键名 `"preserved_unknown_metadata"`，缺省时为 `{}`；Stage-2 反向指针已在 `compiler-overview.md` §6.2 L140/L147 落地）。其不可变，作为顶层键完整纳入规范 JCS 序列化边界，且必须参与 `canonical_candidate_digest` 计算；严禁静默丢弃未知字段。
  - `preserved_unknown_metadata` 内部所有嵌套 JSON 对象（须服从全局 JSON 嵌套深度上限 `<= 32`，用于约束有界递归/栈帧安全并防范序列化资源耗尽；深度 `> 32` 一律以 `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED` 硬拒绝）均须按 RFC 8785 JCS 递归键排序，重复键一律硬拒绝（`MALFORMED_SOURCE/DUPLICATE_KEY`）。
  - `preserved_unknown_metadata` 内部所有嵌套 JSON 数组默认采用 `@order: preserved`；仅当活跃序列化配置中注册了带版本与完整性锚定的扩展描述符 `(extension_id, extension_version, descriptor_sha256)` 时，方可声明为 `@order: canonical-set`。任何未注册或摘要不匹配的描述符一律 fail-closed 硬拒绝（`SERIALIZATION_PROFILE_UNSUPPORTED/UNREGISTERED_EXTENSION_DESCRIPTOR`）。

## 3. `ValidationReportContract`（16 类规范错误码、零回显脱敏与域隔离指纹）
- **六类处置结论**：`ACCEPTED | ACCEPTED_WITH_WARNINGS | REJECTED_PERMANENT | REJECTED_RETRYABLE | QUARANTINED | DEFERRED`。
- **16 类规范顶层错误码**（严格绑定 `compiler-overview.md` §20.3，L319［历史行号 L316］；严禁新增并行顶层错误码）：
  1. `EMPTY_INPUT`
  2. `MALFORMED_SOURCE`（子原因：`MALFORMED_SOURCE/UTF8_BOM`、`MALFORMED_SOURCE/LONE_SURROGATE`、`MALFORMED_SOURCE/DUPLICATE_KEY`、`MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY`、`MALFORMED_SOURCE/INVALID_JSON`）
  3. `UNSUPPORTED_CONTENT_TYPE/SCHEMA_VERSION`
  4. `MISSING_REQUIRED_FIELD`
  5. `DIGEST_OR_SPAN_MISMATCH`
  6. `INVALID_TYPED_REFERENCE`
  7. `SCOPE_MISMATCH`
  8. `AMBIGUOUS_OR_UNRESOLVED`
  9. `MISSING_EVIDENCE_OR_PROVENANCE`
  10. `IDEMPOTENCY_CONFLICT`
  11. `STALE_PERMISSION_EPOCH`
  12. `FORGET_FENCE_BLOCKED`
  13. `CANONICAL_VERSION_CONFLICT`
  14. `ADR_MAPPING_BLOCKED`
  15. `SERIALIZATION_PROFILE_UNSUPPORTED`（子原因：`SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`、`SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNREGISTERED_EXTENSION_DESCRIPTOR`、`SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`）
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **零回显脱敏（`I-12`/`I-13`）**：每份调用方可见的 `ValidationReport` 必须设置 `redacted_for_caller_scope: true`，且仅允许输出 JSON Pointer 字段路径、规范错误大类、子原因与调用方域隔离 `digest_fingerprint`。严禁回显原始载荷片段、跨作用域标识符，或任何内部 `contextual_confusable_assessment` 字段（`namespace_id`、`namespace_snapshot_version`、`namespace_collision_flag` 及跨作用域碰撞信号——上述字段严格限定于独立鉴权的内部准入元数据），确保与 `compiler-overview.md` §20.3 及 `I-12`/`I-13` 严格一致。
- **调用方域分离摘要指纹与抗离线猜测保护**：
  - **权威对齐说明**：`compiler-overview.md` §20.3 确立了不披露受保护内容或超权对象存在性的规范安全边界；本契约（`CM15-04`）定义用于 `ValidationReport` 落地该边界的具体密码学指纹协议。
  - **禁止裸摘要输出**：严禁在 `ValidationReport` 中输出裸摘要、无密钥哈希或跨 caller-scope 全局可关联的指纹（如裸 `SHA-256(payload)` 或裸 `canonical_candidate_digest`）。
  - **无歧义字节级 HMAC-SHA-256 构造**：`ValidationReport` 输出的每个 `digest_fingerprint` 必须通过 `HMAC-SHA-256(K_scope, M)` 计算，其中消息 `M` 使用无歧义的 **4 字节无符号大端序（`u32_be`）UTF-8 字节长度前缀**：
    `M = u32_be(byte_len(domain_tag)) || domain_tag || u32_be(byte_len(key_version_id)) || utf8(key_version_id) || u32_be(byte_len(caller_scope_id)) || utf8(caller_scope_id) || u32_be(byte_len(digest_kind)) || utf8(digest_kind) || u32_be(32) || raw_digest_bytes`
    - `domain_tag`：精确 ASCII 字节 `b"aimba.validation.fingerprint.v1"`（31 字节）。
    - `key_version_id`：匹配 `^[a-z0-9._-]{1,32}$` 的 ASCII 密钥轮换纪元标识（如 `"kv1"`），密码学绑定至 `M`。
    - `caller_scope_id`：来自入口/安全上下文（`Owner I`）的已认证非空 UTF-8 域标识符，UTF-8 字节长度 `1..=256`。
    - `digest_kind`：封闭 ASCII 注册表——仅允许 `"canonical_candidate_digest"`、`"raw_surface_digest"` 或 `"evidence_span_digest"`（任何未知值一律 fail-closed 拒绝）。
    - `raw_digest_bytes`：被引用摘要的精确 32 字节原始二进制 `SHA-256` 输出（非 hex ASCII）。
    - **输出编码**：`digest_fingerprint = "scfp1:" || key_version_id || ":" || lowercase_hex(HMAC-SHA-256(K_scope, M))`（完整 256 位 / 64 位小写十六进制；严禁截断）。
  - **域密钥生命周期（`K_scope`）与安全保障**：
    - `K_scope` 为由 `Owner I` / `Owner H` KMS 管理的不可导出服务端私钥（熵值 `>= 256` 位），唯一绑定至 `(caller_scope_id, key_version_id)`，严禁由调用方输入派生或跨 scope 共享。
    - 相同载荷在不同 `caller_scope_id` 下生成密码学不可关联的指纹；由于 `K_scope` 保密，针对低熵载荷的离线字典/存在性探测在计算上不可行。
    - `digest_fingerprint` 仅用于诊断（绝不作为规范身份键）；密钥轮换仅分配新 `key_version_id`，不破坏候选身份。
    - **缺失 Scope/Key 时的 Fail-Closed**：若 `caller_scope_id` 未经认证或 `K_scope` 缺失/撤销/不可用，编译器严禁回退至无密钥哈希或共享密钥，必须输出 `digest_fingerprint: null` 或按 `SCOPE_MISMATCH` / `RETRYABLE_DEPENDENCY_UNAVAILABLE` fail-closed 拒绝。

## 4. 可证伪验收门禁（`GATE-CM-SER-01..06`）与一致性断言
| 门禁编号 | 验证目标 | 规范通过标准与可证伪测试向量 |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` 硬拒绝项 | 拒绝 UTF-8 BOM（`EF BB BF`）、孤立代理项（`\uD800`）、重复对象键、`NaN`/`Inf`、超出 `[-(2^53-1), 2^53-1]` 的整数、未知 `norm_profile`、`unicode_version != "15.1.0"`、`uts39_profile != "aimba.uts39.v15.1.0.moderately-restrictive"`（`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`）、未注册扩展描述符及 JSON 嵌套深度 `> 32`（深度 `= 32` 通过；深度 `= 33` 须以 `SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED` 硬拒绝）。 |
| `GATE-CM-SER-02` | 冻结 Unicode `15.1.0` 溯源、NFC 跨度基准与摘要确定性（`I-05`/`I-16`） | 输入对 `"caf\u00e9"`（NFC）与 `"cafe\u0301"`（NFD）须保留不同的 `surface_form_raw` 与 `raw_surface_digest`，同时产出字节级完全一致的 `canonical_candidate_digest`。**含字节跨度的 `CandidateEnvelope` 测试向量**：携带指向 `"caf\u00e9"` 与 `"latte"` 之 `entity_mentions[]`、`evidence_drafts[]` 及嵌套 `evidence_drafts[*].segment_spans[]` 跨度的 NFC 输入 `"caf\u00e9 latte"`（11 字节 UTF-8）与 NFD 输入 `"cafe\u0301 latte"`（12 字节 UTF-8）须均规范化为 NFC 字节偏移 `[0, 5)` 与 `[6, 11)`（同时仅在规范摘要之外保留各自不同的 `raw_span_start_byte`/`raw_span_end_byte`：`[0, 5)`/`[6, 11)` 与 `[0, 6)`/`[7, 12)`），在 `entity_mentions[]`/`evidence_drafts[]` 上产出相同的 `@order: canonical-set` 排序结果、同时在嵌套 `evidence_drafts[*].segment_spans[]` 上严格保留输入顺序（`@order: preserved`），并产出字节级完全一致的 `canonical_candidate_digest`；在多源包络（`len(source_event_refs[]) > 1`）中，绑定至不同 `source_ref` 目标的相同 `[0, 5)` 跨度须按 `(source_ref, span_start_byte, span_end_byte, ...)` 无歧义解析与排序，而在 `entity_mentions[]`/`evidence_drafts[]` 上省略 `source_ref`、引用未声明的 `source_ref`、在嵌套 `segment_spans[]` 中覆盖 `source_ref` 或超出父级 `[span_start_byte, span_end_byte)` 范围，以及提交未规范化 NFD 偏移（如针对 11 字节 NFC 文本提交 `[7, 12)`）或非 UTF-8 码点边界偏移均须以 `DIGEST_OR_SPAN_MISMATCH` fail-closed 硬拒绝。输入 `"p\u0430ypal"`（西里尔 `U+0430` 混排拉丁字母）须产出 `intrinsic_confusable_flag=true` 与 `confusable_flag=true`；Bidi 覆盖符 `U+202E` 须产出 `intrinsic_confusable_flag=true`。向 `canonical_identifier_set(namespace_id)` 写入骨架碰撞标识须使内部准入元数据中的 `contextual_confusable_assessment.namespace_collision_flag` 翻转（`false -> true`），同时保持 `canonical_candidate_digest` 字节级完全不变且调用方可见 `ValidationReport` 不含任何 `contextual_confusable_assessment` 字段。 |
| `GATE-CM-SER-03` | 全量集合排序与扩展袋确定性（`I-05`/`I-16`） | 反转全部 9 条 `@order: canonical-set` 路径中的任意一条（`source_event_refs[]`、`scope_refs[]`、`propositions[]`、`entity_mentions[]`、`relation_proposals[]`、`evidence_drafts[]`、`temporal_qualifications[]`、`uncertainty[]`、`unresolved_questions[]`）均须产出字节级完全一致的 `canonical_candidate_digest`；反转全部 3 条显式 `@order: preserved` 嵌套路径中的任意一条（`provenance_draft.stage_chain[]`、`evidence_drafts[*].segment_spans[]`、`propositions[*].ordered_arguments[]`）或 `preserved_unknown_metadata.ext_list[]` 均须产出不同的 `canonical_candidate_digest`；所有 `dedup-exact` 路径上的完全重复元素须去重为字节级完全一致的 `canonical_candidate_digest`，而重复的 `proposition_id`（`reject-duplicate-id`）或 `source_event_refs[]`、`scope_refs[]`、`entity_mentions[]`、`relation_proposals[]`、`evidence_drafts[]` 上的冲突版本/载荷须一律以 `MALFORMED_SOURCE/DUPLICATE_CANONICAL_KEY` 硬拒绝。排序键比较器一致性向量须在全部六类标签（`0x00..0x05`）上断言逐字节编码相等与严格无符号字节升序字典序：`missing (00) < null (01) < false (0200) < true (0201) < -1e308 (03001e330c7a14375f) < -1.5 (034007ffffffffffff) < -1 (03400fffffffffffff) < -0.0 == 0.0 (038000000000000000) < 0.5 (03bfe0000000000000) < 1 == 1.0 == 1e0 (03bff0000000000000) < 1e308 (03ffe1ccf385ebc8a0) < "a" (040000000161) < {"id":"r1","kind":"entity"} (050000001b7b226964223a227231222c226b696e64223a22656e74697479227d) < {"id":"r2","kind":"entity"} (050000001b7b226964223a227232222c226b696e64223a22656e74697479227d)`。 |
| `GATE-CM-SER-04` | 16 类错误码对齐 | 与 `compiler-overview.md` §20.3（L319；历史行号 L316）100% 1:1 对齐；零并行顶层错误码；全部序列化/Unicode/重复键/扩展/深度错误严格嵌套为子原因。 |
| `GATE-CM-SER-05` | 零回显脱敏与 `scfp1:` 域隔离 HMAC（`I-12`/`I-13`，§20.3） | 强制 `redacted_for_caller_scope: true`；零原始载荷片段回显；零裸 SHA-256 输出；相同 32 字节 `raw_digest_bytes` 在 `caller_scope_id="scope-a"` 与 `"scope-b"` 下须产出不同 `scfp1:<kv>:<64-hex>`；缺失 `K_scope` 须 fail-closed（`digest_fingerprint: null` / `RETRYABLE_DEPENDENCY_UNAVAILABLE`）。**零回显边界负向断言**：当候选触发命名空间骨架碰撞（内部准入元数据中 `contextual_confusable_assessment.namespace_collision_flag=true`）时，调用方可见 `ValidationReport` 须断言 `0` 处出现 `contextual_confusable_assessment`、`namespace_id`、`namespace_snapshot_version`、`namespace_collision_flag` 或任何跨作用域碰撞信号，且无论其他命名空间是否存在碰撞标识，调用方可见报告外显面均须完全一致。**标准已知答案向量（KAT）**：测试 `K_scope=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef`（32B）、`key_version_id="kv1"`、`caller_scope_id="scope-a"`、`digest_kind="canonical_candidate_digest"`、`raw_digest_bytes=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`（`SHA-256(b"")`，32B）必须序列化为精确 119 字节 `M=0000001f61696d62612e76616c69646174696f6e2e66696e6765727072696e742e7631000000036b76310000000773636f70652d610000001a63616e6f6e6963616c5f63616e6469646174655f64696765737400000020e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`，并产出精确 `digest_fingerprint="scfp1:kv1:03c03ce5ed2c2ea54765a74757f3ea97fea1611650aa75483af60615b0d24702"`。 |
| `GATE-CM-SER-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 的语义、标识符、元数据键（`archival_reason`）及 `Source revision` / `源版本` blob SHA 100% 一致。 |

## 5. 规范性参考
- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 7493 — The I-JSON Message Format](https://www.rfc-editor.org/info/rfc7493/)
- [RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [RFC 8949 — Concise Binary Object Representation (CBOR)](https://www.rfc-editor.org/info/rfc8949/)
- [Unicode Standard Annex #15 — Unicode Normalization Forms](https://unicode.org/reports/tr15/)
- [Unicode Technical Standard #39 — Unicode Security Mechanisms](https://www.unicode.org/reports/tr39/)
- [RFC 9457 — Problem Details for HTTP APIs](https://www.rfc-editor.org/info/rfc9457/)
