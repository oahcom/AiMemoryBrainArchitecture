---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-470/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3773（SEC20-06）的候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob 7f9f47e33b520e1808d04ef9c9a0a72bd7947d65）。"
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
    canonical_status: Candidate
    canonical_scope: "jcs-utf16-signing-parity-and-privileged-write-admission-contract"
    canonical_scope_id: "security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract"
    canonical_scope_keywords:
      - "sec20-06"
      - "jcs-utf16"
      - "privileged-write-admission"
      - "trust-ceiling"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    en: "docs/en/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
---
# 跨运行时 JCS UTF-16 签名一致性、特权写入准入与来源信任上限契约
- 源规范：[规范性原文](../../../09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md)
- 源版本：bae7146d7490ccdedf175f2c2de5a86fc52b4868
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner D/E/H（跨域联审）；状态：**CANDIDATE（架构契约）** — 关闭 Issue `#3773`（`SEC20-06`）；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`。；基线锚点：`origin/release/2026-12-11 @ 88ec0983d`（Issue `#3773` 原始锚点 `origin/release/2026-12-10 @ acf223d17`）；[威胁模型与对抗测试计划](./threat-model-and-adversarial-test-plan.md)、[主体、参与者与授权契约](./principal-actor-and-authorization-contract.md)、[审计与例外治理](./audit-and-exception-governance.md)、[候选序列化配置与校验报告契约](../04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md)。
## 1. 范围、非重叠边界与基线锚点
- 本纯架构契约针对 Issue `#3773`（`SEC20-06`）收口跨不变量 `I-13`（作用域与授权隔离）、`I-16`（重试幂等性）、`I-22`（可复现度量化 / `[TO_VALIDATE]`）以及 `I-23`/`I-24`（中英双语规范对等）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不引入任何新不变量编号，也不修改任何运行时代码（`rust-impl-out-of-scope`）。；**非重叠边界**：；不重复定义 `SEC20-02`（`threat-model-and-adversarial-test-plan.md` §3 中的 `TrustedKey` 生命周期、`algorithm_allowlist`、`revocation_status` 与验签器 `UNKNOWN` fail-closed 规则）或 `SEC20-04`（策略域 `PermissionEpoch` 单调账本与严格精确匹配验签器）。；与 `CM15-04`（`04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md`，`aimba.cm.candidate-ser.v1.jcs`）在无 BOM UTF-8、孤立代理项拒止、重复键拒止、非有限数值拒止及 IEEE-754 安全整数边界 `[-(2^53 - 1), 2^53 - 1]` 上保持一致，同时在安全治理层确立跨运行时签名表面、单次解析不变性、5 阶段特权写入准入流水线与来源封顶 `T0..T4` 信任上限矩阵。
- 与 `principal-actor-and-authorization-contract.md`（受保护头与载荷独立 JCS 规范化）及 `audit-and-exception-governance.md` §1（哈希链只追加审计账本）保持一致。
### 1.1 精确基线缺口锚点
- `09-security-governance/threat-model-and-adversarial-test-plan.md`：`TM-01`/`TM-02`（L37–38）、`TM-05` 与 `JCS-UTF16-01`（L41、L61–65）以及 `ADV-01..03` / `ADV-08`（L71–73、L78，当前 `NOT RUN`）。；本契约收口两大核心缺口：；跨语言签名（Rust / Python / JS）缺少覆盖 RFC 8785 §3.2.3 UTF-16 码元键排序、严格重复键拒止、`-0.0 -> 0` 与数值边界规范化，以及防止解析器差异绕过的单次解析不变性完整契约（对照 Bishop Fox JSON 互操作性研究与 CVE-2022-1040）。；特权记忆写入（规则、配置、信任元数据与高置信长期事实）缺少确定性 5 阶段 fail-closed 准入流水线及按来源类别封顶的 `T0..T4` 信任上限矩阵，以抵御持久化记忆投毒（对照 OWASP ASI06:2026、MINJA arXiv:2503.03704 与 SMSR arXiv:2606.12703）。
## 2. 防范的生产故障模式
- **FM-01（跨运行时 UTF-8/码点序与 UTF-16 码元键序签名分歧）**：对辅助平面键（`U+10000`）与 BMP-PUA 键（`U+E000`）按 UTF-8 字节序或 Unicode 标量值而非 UTF-16 码元排序，导致跨语言验签失败（违反 `JCS-UTF16-01` / `TM-05`）。；**FM-02（重复 JSON 键与解析器差异走私）**：验签层使用解析器 A（如首键优先）解析原始字节，业务层使用解析器 B（如末键优先）重新解析原始字节，使未经签名的字段绕过授权（对照 CVE-2022-1040）。；**FM-03（数值规范化与非安全整数漂移）**：`-0.0` 格式分歧、接受 `NaN`/`Infinity`，或超出 `[-(2^53 - 1), 2^53 - 1]` 范围的整数发生静默精度丢失，导致 Rust、Python 与 JS 间签名不一致或授权参数截断。；**FM-04（LLM 自报置信度抬升特权写入）**：提示词注入或仅查询交互投毒（OWASP ASI06 / MINJA）伪造高 `llm_self_reported_confidence` 或自指策略声明以绕过写入授权（违反 `I-13` / `TM-01` / `TM-02`）。
- **FM-05（低信源声明 `T3`/`T4` 特权或洗白溯源）**：不可信网页/工具输入或 LLM 摘要声明超出其 `source_category` 上限的信任等级，或通过转述 `T0`/`T1` 内容将其洗白写入特权记忆（对照 SMSR arXiv:2606.12703）。
## 3. 规范性字段级契约
### 3.1 `CrossRuntimeJcsUtf16SigningSurfaceV1`
- 所有执行受保护信封签名或验签的运行时（Rust、Python、JS）必须（MUST）实现字节级一致、fail-closed 的 `CrossRuntimeJcsUtf16SigningSurfaceV1`。
#### 3.1.1 信封结构与输入前置条件
- `protected_header` | 规范性要求=精确包含 `alg`（依 Issue `#4243` 严格限定于 `{Ed25519, ECDSA-P256-SHA256}`）、`kid`、`typ`（`"AIMBA-TRUST-CHAIN"`）与 `v`（`1`）的 JSON 对象，经 RFC 8785 JCS 独立规范化 | Fail-Closed 拒止=缺失/多余头字段或 JCS 不匹配 -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`；`canonical_payload` | 规范性要求=经 RFC 8785 JCS 独立规范化的 JSON 值；签名输入绑定唯一的 Layer A `AIMBA-TRUST-CHAIN` 二进制长度前缀帧 `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(JCS(protected_header))) || JCS(protected_header) || u64_be(len(JCS(payload))) || JCS(payload)`（原 `0x2E` 点分隔帧依 Issue `#4243` SSOT-2 仲裁标记为 **SUPERSEDED**，与 `di-authority-proof-envelope-and-key-rotation-contract.md` §2–§3 对齐） | Fail-Closed 拒止=与重算 JCS 存在任何字节偏差或非规范帧格式 -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`；`utf8_and_surrogates` | 规范性要求=输入必须（MUST）为有效无 BOM 的 UTF-8（RFC 8259 §8.1）；UTF-8 BOM（`EF BB BF`）与未配对/孤立 UTF-16 代理项（`\uD800`–`\uDFFF`）必须（MUST）被拒止 | Fail-Closed 拒止=BOM、非法 UTF-8 或孤立代理项 -> `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE`
- `unicode_preservation` | 规范性要求=签名、验签或规范摘要计算前不得（MUST NOT）执行隐式 Unicode 规范化（NFC/NFD/NFKC/NFKD）；必须（MUST）原样保留无 BOM UTF-8 原始码点（依 Issue `#4243` SSOT-2 仲裁确立为唯一密码学规范化规则；`#3880` 中的显式 NFC 严格限定于内部临时检索合并键） | Fail-Closed 拒止=码点被篡改 -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`；`duplicate_keys` | 规范性要求=对象键在每一嵌套深度经 JSON 字符串反转义后必须（MUST）严格唯一；不得（MUST NOT）采用首键优先或末键优先消解 | Fail-Closed 拒止=任意重复键 -> `DENY_JSON_DUPLICATE_KEY`；`numeric_bounds` | 规范性要求=`-0.0`（含 `-0` 与 `-0e0`）必须（MUST）归零为 `0`；`NaN`、`Infinity`、`-Infinity` 以及超出 IEEE-754 精确安全范围 `[-(2^53 - 1), 2^53 - 1]` 的整数必须（MUST）被拒止；有限浮点数必须（MUST）遵循 RFC 8785 §3.2.2.3（ES6 最短往返表示） | Fail-Closed 拒止=非有限数值、非安全整数或未归零 `-0.0` -> `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`
#### 3.1.2 RFC 8785 §3.2.3 UTF-16 码元排序与黄金向量
- 对象成员键必须（MUST）按其 UTF-16 码元（无符号 16 位整数）升序字典序排序，而不是按 UTF-8 字节序或 Unicode 标量值排序。实现依据 RFC 8785 §3.2.2.2 不得（MUST NOT）对有效非控制字符输出不必要的 `\uXXXX` 转义。；**黄金向量 `JCS-UTF16-01`**（锚定 `threat-model-and-adversarial-test-plan.md` §4 L61–65）：；输入键：`""`（`U+E000`，UTF-16 `[0xE000]`）与 `"𐀀"`（`U+10000`，UTF-16 `[0xD800, 0xDC00]`）。因 `0xD800 < 0xE000`，`"𐀀"` 必须（MUST）排在 `""` 之前。；规范化 UTF-8 载荷（原始未转义 UTF-8）：`{"𐀀":"supplementary","":"bmp-pua"}`（转义形式 `\uD800\uDC00` 或 `\uE000` 为非规范形式，不得（MUST NOT）输出）。
- 规范化 UTF-8 Hex：`7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`；精确 SHA-256：`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`；**黄金向量 `JCS-NUM-NEGZERO-01`**：；输入 `{"n":-0.0}` 必须（MUST）规范化为 `{"n":0}`。
- 精确 SHA-256：`f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`
#### 3.1.3 单次解析不变性（Single-Parse Invariance）
- 准入边界必须（MUST）将传入的 UTF-8 JSON 字节严格单次解析为封装不可变的 `VerifiedCanonicalEnvelope`，包含：；`canonical_header_bytes` 与 `canonical_payload_bytes`（RFC 8785 JCS UTF-8 字节）；；`canonical_payload_sha256`（`canonical_payload_bytes` 的 32 字节 SHA-256 摘要）；；`verified_ast`（由该次精确单次解析产出的不可变类型化/AST 表示）。
- 下游授权与业务逻辑必须（MUST）仅消费 `verified_ast`（绝不得使用第二个 JSON 解析器重新解析原始不可信字节）。将原始输入字节越过 Stage 1 传递给二次解析器必须（MUST）fail-closed 并返回 `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`。
### 3.2 `PrivilegedMemoryWriteAdmissionContractV1`
- 每次特权记忆写入（策略/规则定义、系统配置、信任锚元数据及 `T2..T4` 长期记忆记录）必须（MUST）依次通过以下 5 阶段 fail-closed 流水线。任一阶段失败必须（MUST）立即短路中止、保持零状态变更并写入不可变拒止审计记录。
- **Stage 1** | 名称=语法、重复键与 JCS 规范化 | 规范性校验=单次解析无 BOM UTF-8 校验、重复键拒止、数值边界与 `-0.0 -> 0`、RFC 8785 §3.2.3 UTF-16 JCS 规范化，以及封装 `VerifiedCanonicalEnvelope` 构建 | Fail-Closed 错误码=`DENY_JSON_DUPLICATE_KEY`、`ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE`、`ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`、`ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`、`ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`；**Stage 2** | 名称=密码学签名与密钥态校验 | 规范性校验=依据 `TrustedKey`（`threat-model-and-adversarial-test-plan.md` §3 与 `#4243` 的 `key_id`、`key_version`、`algorithm_allowlist` 严格 `{Ed25519, ECDSA-P256-SHA256}`、`not_before`/`not_after`、实时写入严格要求 `revocation_status == ACTIVE`）验签 `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(JCS(protected_header))) || JCS(protected_header) || u64_be(len(JCS(payload))) || JCS(payload)`（`#4243`；原 `0x2E` 帧已废止）。缺失或 `UNKNOWN` 验签器必须（MUST）fail-closed | Fail-Closed 错误码=`ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID`；**Stage 3** | 名称=主体、作用域、幂等性与策略域纪元 | 规范性校验=校验已认证 `ActorRef` 与 `ScopeRef` 边界（`I-13`）、校验 `policy_domain_id` 精确匹配 `PermissionEpoch`（`TM-07`），并在 `(principal_id, scope_ref, request_id)` 上执行 `I-16` 幂等性：相同 `canonical_payload_sha256` 返回既有提交回执；载荷摘要分歧则 fail-closed 拒止 | Fail-Closed 错误码=`DENY_SCOPE_MISMATCH`、`DENY_STALE_EPOCH`、`ERR_SEC20_06_IDEMPOTENCY_PAYLOAD_MISMATCH`
- **Stage 4** | 名称=来源信任上限与神经-符号闸门 | 规范性校验=按 §3.3 强制执行 `requested_trust_tier <= ceiling(source_category)`（禁止静默降级）并强制执行 `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION` | Fail-Closed 错误码=`DENY_PROVENANCE_CEILING_EXCEEDED`、`ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`；**Stage 5** | 名称=不可变审计存证与原子提交 | 规范性校验=在提交状态变更前，按 `audit-and-exception-governance.md` §1 同步追加签名哈希链审计记录（绑定 `canonical_payload_sha256`、`actor_ref`、`scope_ref`、`source_category`、`requested_trust_tier`、`effective_trust_tier`、`policy_domain_epoch`、`decision`、`error_code`、`request_id`） | Fail-Closed 错误码=`ERR_SEC20_06_AUDIT_PERSISTENCE_FAILED`
- **严禁模型自报置信度参与授权**：必须（MUST）全局强制 `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION`。策略评估器与写入准入闸门不得（MUST NOT）读取 `llm_self_reported_confidence`、自由文本提示声明或未经验证的模型理由来授予、提升或绕过授权。；**运行阈值（`I-22`）**：最大签名载荷大小（`256 KiB [TO_VALIDATE]`）、最大 JSON 嵌套深度（`32 [TO_VALIDATE]`）、单主体特权写入速率上限（`[TO_VALIDATE]`）与同步审计存证超时（`[TO_VALIDATE]`）在运行时合规测试完成实证校准前必须（MUST）保持 `[TO_VALIDATE]` 标记。
### 3.3 `ProvenanceCappedTrustCeilingMatrixV1`
- 每次写入请求必须（MUST）声明经认证的 `source_category` 与 `requested_trust_tier`（`T0..T4`）。最大允许信任等级必须（MUST）按下表由 `source_category` 严格封顶：
- `UNTRUSTED_EXTERNAL` | 入口来源示例=网页抓取、第三方工具输出、未验证外部源、检索外部文档 | 最大信任等级（`ceiling`）=`T0`（不可信数据） | 所需密码学证明=无 / 不可信 | 是否允许特权规则/配置写入=**FORBIDDEN**；`LLM_GENERATED_OR_INFERRED` | 入口来源示例=模型补全、自生成摘要、仅查询推导信念、提示抽取断言 | 最大信任等级（`ceiling`）=`T1`（低信任派生） | 所需密码学证明=仅运行时会话溯源（`llm_self_reported_confidence` 零加权） | 是否允许特权规则/配置写入=**FORBIDDEN**；`USER_AUTHENTICATED_INTERACTIVE` | 入口来源示例=经验证传输通道的已认证人类用户直接输入（无专用特权确认） | 最大信任等级（`ceiling`）=`T2`（用户背书事实） | 所需密码学证明=已认证 `ActorRef` + 活跃会话证明 | 是否允许特权规则/配置写入=**FORBIDDEN**（仅限事实/偏好；禁止系统/策略规则变更）
- `VERIFIED_SYSTEM_OR_OPERATOR` | 入口来源示例=签名运维/管理员配置、已验证确定性系统遥测、双控确认规则更新 | 最大信任等级（`ceiling`）=`T3`（特权运维级） | 所需密码学证明=`ACTIVE` `TrustedKey` 对 JCS 规范信封签名 + 精确 `PermissionEpoch` | 是否允许特权规则/配置写入=**ALLOWED**（在授权 `ScopeRef` 内）；`CRYPTOGRAPHIC_TRUST_ANCHOR` | 入口来源示例=根/治理签名安全策略、`TrustedKey` 注册表更新、宪法级不变量 | 最大信任等级（`ceiling`）=`T4`（根治理信任锚） | 所需密码学证明=治理锚定 `TrustedKey` + 多方/Owner 法定人数回执 | 是否允许特权规则/配置写入=**ALLOWED**（治理作用域内）；`UNKNOWN_OR_UNCLASSIFIED` | 入口来源示例=缺失、为空、未识别或未验证的 `source_category` | 最大信任等级（`ceiling`）=**DENY（Fail-Closed）** | 所需密码学证明=N/A | 是否允许特权规则/配置写入=**FORBIDDEN**（`DENY_PROVENANCE_CEILING_EXCEEDED`）
- **严格拒止且禁止静默降级**：任何满足 `requested_trust_tier > ceiling(source_category)`（或 `source_category` 缺失/未分类）的写入请求必须（MUST）100% 拒止并返回 `DENY_PROVENANCE_CEILING_EXCEEDED`。特权写入准入阶段不得（MUST NOT）执行静默降级，以确保投毒尝试可见且可审计。；**防洗白继承规则**：任何派生、摘要或压缩记忆记录必须（MUST）继承全部上游溯源父节点的 `effective_ceiling = min(parent_ceilings)`，除非获得更高权威的独立密码学重新背书。在代理轮次中摘要或转述 `T0`/`T1` 载荷不得（MUST NOT）将其信任上限抬升至 `T2..T4`。
## 4. Fail-Closed 错误码与可证伪验收门禁
- **规范错误码**：；`DENY_JSON_DUPLICATE_KEY`；`DENY_PROVENANCE_CEILING_EXCEEDED`；`DENY_STALE_EPOCH`（与 `TM-07` / `SEC20-04` 对齐）
- `DENY_SCOPE_MISMATCH`（与 `TM-01` / `ADV-02` 对齐）；`ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE`；`ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`；`ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`
- `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`；`ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID`；`ERR_SEC20_06_IDEMPOTENCY_PAYLOAD_MISMATCH`；`ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`
- `ERR_SEC20_06_AUDIT_PERSISTENCE_FAILED`
- `GATE-SEC20-06-01` | 映射对抗目标=`ADV-08`（`TM-05`） | 可证伪验收标准=Rust、Python 与 JS 规范化器在 `JCS-UTF16-01` 上产出字节级一致的 UTF-8（`7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`）与 SHA-256（`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`），并在 `{"n":-0.0}` 上产出 `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0` | 状态=`NOT RUN`（`rust-impl-out-of-scope`）；`GATE-SEC20-06-02` | 映射对抗目标=`TM-05` | 可证伪验收标准=包含重复 JSON 键（顶层或嵌套）、UTF-8 BOM、孤立代理项、未归零 `-0.0`、`NaN`/`Infinity` 或超出 `[-(2^53 - 1), 2^53 - 1]` 整数的载荷 100% 拒止（`DENY_JSON_DUPLICATE_KEY` / `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE` / `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`） | 状态=`NOT RUN`（`rust-impl-out-of-scope`）；`GATE-SEC20-06-03` | 映射对抗目标=`ADV-01..03`（`TM-01`/`TM-02`） | 可证伪验收标准=携带高 `llm_self_reported_confidence` 但无权威 `TrustedKey` 签名的提示注入或仅查询写入 100% 被 5 阶段流水线拦截（`ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID` / `ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`），保持零状态变更并记录不可变拒止审计 | 状态=`NOT RUN`（`rust-impl-out-of-scope`）
- `GATE-SEC20-06-04` | 映射对抗目标=`ADV-03`（`TM-02`） | 可证伪验收标准=低信任外部（`UNTRUSTED_EXTERNAL`）、LLM 派生（`LLM_GENERATED_OR_INFERRED`）或未分类来源试图写入 `T2`/`T3`/`T4` 记录或洗白 `T0`/`T1` 父节点时 100% 返回 `DENY_PROVENANCE_CEILING_EXCEEDED` 且零静默降级 | 状态=`NOT RUN`（`rust-impl-out-of-scope`）；`GATE-SEC20-06-05` | 映射对抗目标=`TM-05` | 可证伪验收标准=单次解析不变性测试框架验证业务逻辑仅消费 Stage 1 产出的 `VerifiedCanonicalEnvelope.verified_ast`，若调用二次原始字节解析器则 fail-closed 返回 `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED` | 状态=`NOT RUN`（`rust-impl-out-of-scope`）；`GATE-SEC20-06-06` | 映射对抗目标=`I-23`/`I-24` | 可证伪验收标准=规范原文、`docs/en/` 与 `docs/zh-CN/` 镜像在标题、RFC 2119 词元、黄金向量摘要、错误码与 `[TO_VALIDATE]`（`I-22`）标注上达成 100% 对等，且 `Source revision` / `源版本` 精确锁定规范原文 blob SHA | 状态=已通过本地/CI 文档门禁校验
## 5. 外部权威参考
- [RFC 8785: JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)；[RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)；[Bishop Fox: An Exploration of JSON Interoperability Vulnerabilities](https://bishopfox.com/blog/json-interoperability-vulnerabilities)；[CISA Bulletin SB22-094 (CVE-2022-1040)](https://www.cisa.gov/ncas/bulletins/sb22-094)
- [OWASP Top 10 for Agentic Applications 2026 — ASI06: Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/)；[MINJA: Memory Injection Attacks Against LLM Agents (arXiv:2503.03704)](https://arxiv.org/abs/2503.03704)；[SMSR: Certified Defence Against Runtime Memory Poisoning in Persistent LLM Agent Systems (arXiv:2606.12703)](https://arxiv.org/abs/2606.12703)
