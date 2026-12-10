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
      archived_reason: null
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
- 源版本：5406619156742ef014d50382c36d37d475a2a342

# 候选记忆序列化 Profile（JCS/Unicode）与 16 类零回显脱敏 ValidationReport 契约（CM15-04）

## 1. 范围、责任方、不变量与无重叠边界
- **范围**：收口 `#3420`（`CM15-04`）并前向修复 `#3616`（`88ec0983d2d39b085fe346dda07566c610d26a84`）合入后检出的 3 项 P1 契约缺口，冻结确定性候选序列化 Profile（`aimba.cm.candidate-ser.v1.jcs`）、双轨 Unicode 规范化与混淆检测 Profile、规范集合与扩展袋排序规则，以及严格对齐 `04-memory-compiler/compiler-overview.md`（§20.3，L316）既有 16 类规范错误的零回显调用方作用域脱敏 `ValidationReport`；与 `CM14`（`#3391`）、`#3398` 零重叠。
- **责任方**：主责 `Owner E`（Memory Compiler）；协同会签 `Owner B`（Domain Model，双轨文本与未知元数据保真）及 `Owner H`（Security，零回显脱敏、作用域指纹与 Unicode 混淆防护），并由 `Owner I` 治理作用域绑定密钥（`K_scope`）生命周期。
- **不变量**：强制满足 `I-05`、`I-12`、`I-13`、`I-16`、`I-22` 及 `I-23`/`I-24`。向 `04-memory-compiler/compiler-overview.md` 补充反链指针延后至重叠 Open PR 合入后的阶段二执行。

## 2. `CandidateSerializationProfileV1`（`aimba.cm.candidate-ser.v1.jcs`）
- **规范编码（RFC 8785 JCS + RFC 7493 I-JSON）**：
  - 仅接受无 BOM 的合法 UTF-8；检测到 UTF-8 BOM、孤立代理项、重复对象键、非有限浮点（`NaN`/`Infinity`/`-Infinity`）、超出 IEEE 754 安全整数区间 `[-(2^53 - 1), 2^53 - 1]` 的整型数值，或 JSON 嵌套深度超过 `32`（`[TO_VALIDATE]`）时一律硬拒绝。
- **双轨文本保真与完整冻结的 Unicode 规范化 Profile（`I-05`）**：
  - `surface_form_raw`：以 UTF-8 逐 Unicode 码点精确保存，严禁隐式 NFKC/NFKD/NFD 改写。
  - `normalized_form_versioned`：`{ text, norm_profile, unicode_version, uts39_profile, confusable_flag }`，全部参数严格冻结：
    - **允许的规范化形式**：`norm_profile` 严格冻结为 `"aimba.unicode.nfc.v1"`（仅允许 Unicode UAX #15 **NFC**；`v1` 严禁 NFD/NFKC/NFKD）。任何未知或不受支持的 `norm_profile` 必须硬拒绝（`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`）。
    - **Unicode 版本锁定与兼容性约束**：`unicode_version` 必须显式声明精确锁定的 Unicode 标准版本（`MAJOR.MINOR.PATCH`，如 `"15.1.0"`，按 Profile 修订锁定），严禁静默回退到宿主 OS locale/ICU 默认版本。不同 `unicode_version` 下生成的规范化产物不得未经目标锁定版本显式重规范化即视为等价；不受支持或未锁定的版本必须硬拒绝（`SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`）。
    - **UTS #39 混淆检测 Profile 与 `confusable_flag` 确定性推导**：混淆检测严格冻结为 `"aimba.uts39.skeleton-mixed-script.v1"`，使用与 `unicode_version` 精确同版本的 UTS #39 `confusables.txt`。`confusable_flag` 必须作为 `(text, unicode_version, uts39_profile)` 的纯确定性函数推导：当且仅当（1）`skeleton(text)` 与候选声明命名空间内的另一规范标识符/引用发生碰撞，或（2）`text` 违反 UTS #39 Moderately Restrictive 混合文字规则或包含 `Default_Ignorable_Code_Point` / Bidi 覆盖隔离控制符（`U+202A..U+202E`、`U+2066..U+2069`）时为 `true`，否则为 `false`；严禁使用启发式或模型猜测值。
    - **规范化前后输入参与 Digest 计算规则**：冻结两类显式域分离的摘要，使逐字节溯源保真（`I-05`）与等价输入确定性无矛盾共存：
      1. `raw_surface_digest`：基于规范化前的 `surface_form_raw` UTF-8 原始字节计算（域前缀 `"aimba.cm.raw-surface.v1\0"`），仅用于溯源、字节 span 校验与无损往返审计。
      2. `canonical_candidate_digest`：基于 RFC 8785 JCS 规范字节流计算（域前缀 `"aimba.cm.canonical-candidate.v1\0"`），其中每个双轨文本字段仅以其**规范化后**的 `normalized_form_versioned` 元组参与计算（排除未规范化 `surface_form_raw` 差异）。由此确保 NFC 规范等价输入（如 `U+00E9` 与 `U+0065 U+0301`）生成唯一确定的 `canonical_candidate_digest`，同时 `surface_form_raw` 与 `raw_surface_digest` 在候选产物中无损并存。
- **规范集合排序契约（补齐 RFC 8785 仅保留数组顺序的缺口）**：
  - 鉴于 RFC 8785 仅对 JSON 对象键按 UTF-16 码元排序而原样保留数组顺序，候选 Schema 中的每个 JSON 数组必须显式分类为以下两类之一：
    - **有序数组（`@order: preserved`）**：元素位置具有语义（如 token 序列、有序溯源链、span 偏移列表）；序列化器必须原样保留输入顺序，严禁重排。
    - **逻辑无序集合（`@order: canonical-set`）**：元素顺序无语义（如 tags、scope refs、qualifier 集合、unresolved-reason 集合、实体提及集合）；在 JCS 编码与 `canonical_candidate_digest` 计算前，序列化器必须先递归规范化每个元素并执行确定性排序：
      1. **主排序键**：若 Schema 声明了显式标量键元组（如 `(ref_kind, ref_id)`），按各键分量的 UTF-8 字节字典序升序排列；否则按元素完整 JCS 规范化 UTF-8 字节串（`jcs_bytes`）的字节字典序升序排列。
      2. **确定性 Tie-Breaking 与去重**：当主排序键相等时，严格按完整 `jcs_bytes` 的 UTF-8 字节字典序升序打破平局，并对纯集合去重精确字节重复项（若 Schema 禁止重复键则硬拒绝）。严禁依赖运行时哈希表迭代顺序或不稳定排序。
- **前向兼容扩展袋（`preserved_unknown_metadata`，`I-16`）**：
  - `preserved_unknown_metadata` 不可变且必须纳入 `canonical_candidate_digest`，严禁静默丢弃未知字段。
  - `preserved_unknown_metadata` 内部所有嵌套 JSON 对象（任意深度 `<= 32` `[TO_VALIDATE]`）必须按 RFC 8785 JCS 递归按键排序，重复键一律硬拒绝（`MALFORMED_SOURCE/DUPLICATE_KEY`）；其内部所有嵌套 JSON 数组默认保持输入顺序（`@order: preserved`），除非未来扩展描述符显式声明 `@order: canonical-set`，严禁静默重排未知数组。

## 3. `ValidationReportContract`（16 类规范错误、零回显脱敏与作用域指纹）
- **6 种处置态**：`ACCEPTED | ACCEPTED_WITH_WARNINGS | REJECTED_PERMANENT | REJECTED_RETRYABLE | QUARANTINED | DEFERRED`。
- **16 类规范顶级错误**（严格绑定 `compiler-overview.md:316`，严禁另造平行顶级错误码）：
  1. `EMPTY_INPUT`
  2. `MALFORMED_SOURCE`（子原因：`MALFORMED_SOURCE/UTF8_BOM`、`MALFORMED_SOURCE/LONE_SURROGATE`、`MALFORMED_SOURCE/DUPLICATE_KEY`、`MALFORMED_SOURCE/INVALID_JSON`）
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
  15. `SERIALIZATION_PROFILE_UNSUPPORTED`（子原因：`SERIALIZATION_PROFILE_UNSUPPORTED/UNSAFE_INTEGER`、`SERIALIZATION_PROFILE_UNSUPPORTED/NON_FINITE_NUMBER`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNKNOWN_PROFILE`、`SERIALIZATION_PROFILE_UNSUPPORTED/UNSUPPORTED_UNICODE_VERSION`、`SERIALIZATION_PROFILE_UNSUPPORTED/MAX_DEPTH_EXCEEDED`）
  16. `RETRYABLE_DEPENDENCY_UNAVAILABLE`
- **零回显脱敏红线（`I-12`/`I-13`）**：每份报告必须强制携带 `redacted_for_caller_scope: true`，仅允许输出 JSON Pointer 字段路径、规范错误类、子原因与调用方作用域隔离的 `digest_fingerprint`，严禁回显原始 payload 片段或跨 Scope 标识符。
- **调用方作用域域分离 Digest Fingerprint 与抗离线猜测保护（对齐 `compiler-overview.md` §20.3）**：
  - 严禁在 `ValidationReport` 中输出裸摘要、无密钥摘要或跨 `caller_scope` 全局可关联的摘要指纹（如裸 `SHA-256(payload)` 或裸 `canonical_candidate_digest`）。
  - `ValidationReport` 输出的每个 `digest_fingerprint` 必须通过带密钥 PRF（`HMAC-SHA-256`）绑定已鉴权的 `caller_scope_id` 与服务端持有且不可导出的每作用域密钥 `K_scope`（最小 256 位熵，由 `Owner I` / `Owner H` KMS 派生与轮换）：
    `digest_fingerprint = "scfp1:" || hex(HMAC-SHA-256(K_scope, "aimba.validation.fingerprint.v1\0" || len(caller_scope_id) || caller_scope_id || "\0" || digest_kind || "\0" || raw_digest))`
  - **安全保证**：（1）相同底层载荷在不同 `caller_scope_id` 下生成密码学不可关联的指纹；（2）因 `K_scope` 为服务端秘密且不可导出，攻击者无法对低熵载荷（如短字符串、日期、枚举、标识符）实施离线字典/存在性探测；（3）`digest_fingerprint` 仅作诊断用途（不得作为规范身份键），`K_scope` 轮换不破坏候选身份稳定性。
  - **缺作用域/缺密钥 Fail-Closed**：若 `caller_scope_id` 未鉴权或 `K_scope` 不可用，编译器严禁回退至无密钥哈希，必须输出 `digest_fingerprint: null` 或按 `SCOPE_MISMATCH` / `RETRYABLE_DEPENDENCY_UNAVAILABLE` fail-closed 拒绝。

## 4. 可证伪验收门禁（`GATE-CM-SER-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM-SER-01` | `aimba.cm.candidate-ser.v1.jcs` 硬拒绝规则 | 拒绝 UTF-8 BOM、孤立代理项、重复键、`NaN`/`Inf`、超出 `[-(2^53-1), 2^53-1]` 的不安全整数、未知 `norm_profile`、不支持的 `unicode_version` 及超过 `32`（`[TO_VALIDATE]`）的嵌套深度。 |
| `GATE-CM-SER-02` | 冻结双轨 Unicode 与摘要确定性（`I-05`） | 精确保存 `surface_form_raw`（禁用隐式 NFKC，`raw_surface_digest`）；强制 `aimba.unicode.nfc.v1`、锁定 `unicode_version`、确定性 UTS #39 `confusable_flag`（`aimba.uts39.skeleton-mixed-script.v1`），且 NFC 等价输入产出一致的 `canonical_candidate_digest`。 |
| `GATE-CM-SER-03` | 规范集合排序与扩展袋纳入（`I-16`） | 强制区分 `@order: preserved` 与 `@order: canonical-set`（主键 + `jcs_bytes` tie-breaking）；`preserved_unknown_metadata` 不可变、对象递归 JCS 排序、未知数组保序并纳入 `canonical_candidate_digest`。 |
| `GATE-CM-SER-04` | 16 类规范错误对齐 | 与 `compiler-overview.md:316` 100% 一一对齐，序列化/Unicode/深度错误仅以子原因嵌套。 |
| `GATE-CM-SER-05` | 零回显脱敏与作用域指纹（`I-12`/`I-13`，§20.3） | 强制 `redacted_for_caller_scope: true`，`0` 处原始 payload 片段回显，`0` 处裸/无密钥全局摘要；`digest_fingerprint` 严格为 `scfp1:` HMAC-SHA-256（`K_scope` + `caller_scope_id` 域分离，缺作用域/密钥 fail-closed）。 |
| `GATE-CM-SER-06` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 语义、标识符与 `Source revision` / `源版本` blob SHA `100%` 对齐。 |
