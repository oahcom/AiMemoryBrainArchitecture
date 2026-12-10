---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner D/E/H（跨域联审）"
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
      last_verification_note: "Issue #3773（SEC20-06）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob b103b2668b579d60e1600a4fc1894ca57455d4a6）。"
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
- 源版本：b103b2668b579d60e1600a4fc1894ca57455d4a6
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner D/E/H（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3773`（`SEC20-06`）；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/threat-model-and-adversarial-test-plan.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3773`（`SEC20-06`，关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 SEC20-02（TrustedKey 生命周期与验签 Fail-Closed），专攻跨运行时（Rust/Python/JS）RFC 8785 §3.2.3 UTF-16 码元排序与单次解析不变性、特权记忆写入 5 阶段准入流水线，以及来源封顶 `T0..T4` 信任上限矩阵。

### 1.1 精确基线缺口锚点

- `09-security-governance/threat-model-and-adversarial-test-plan.md`（L37–38 `TM-01`/`TM-02`、L41 & L61–65 `TM-05` / `JCS-UTF16-01`、L71–73 & L78 `ADV-01..03` / `ADV-08` `NOT RUN`）。
- 核心架构缺口：（1）跨语言（Rust / Python / JS）规范化签名缺少完整的 RFC 8785 §3.2.3 UTF-16 码元排序、重复键拒绝、`-0.0 -> 0` 与单次解析不变性契约（对照 CVE-2022-1040）；（2）特权记忆写入缺少 5 阶段写入准入门控及按来源类别封顶的 `T0..T4` 信任上限矩阵（对照 OWASP ASI06:2026、arXiv:2606.12703）。

## 2. 防范的生产故障模式

1. **FM-01（跨运行时 UTF-8 与 UTF-16 键序签名分歧）**：按 UTF-8 而非 UTF-16 码元排序辅助平面与 BMP-PUA 键，导致跨语言 JCS 验签失败（违背 `JCS-UTF16-01`）。
2. **FM-02（重复 JSON 键 / 解析器差异绕过）**：验签用解析器 A 而业务消费重解析用解析器 B（后键覆盖），夹带未验签载荷（对照 CVE-2022-1040）。
3. **FM-03（LLM 自报置信度提权特权写入）**：提示词注入伪造高 `llm_self_reported_confidence` 企图绕过规则/配置写入鉴权（违背 `I-13`）。
4. **FM-04（低信源声明 `T3/T4` 特权等级）**：不可信网页/工具接入未受来源类别天花板约束即写入高信任特权记忆。

## 3. 字段级规范契约

### 3.1 `CrossRuntimeJcsUtf16SigningSurfaceV1`

所有运行时（Rust / Python / JS）必须 (MUST) 严格遵循 RFC 8785 §3.2.3 UTF-16 码元排序（锚定仓库 L64 实测原样向量 `JCS-UTF16-01`）：规范化 UTF-8 载荷 `{"\ud800\udc00":"supplementary","\ue000":"bmp-pua"}`、规范化 UTF-8 Hex `7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`、精确 SHA-256 `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`，以及数值归零向量 `{"n":0}`（输入 `-0.0`）精确 SHA-256 `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`。

必须 (MUST) 严格拒绝重复键（`DENY_JSON_DUPLICATE_KEY`）、必须 (MUST) 拒绝 `NaN`/`Infinity`/超出 IEEE-754 安全整数范围的数值，并必须 (MUST) 强制验签与业务消费共享「单次解析不变性」（严禁 (MUST NOT) 二次重解析）。

### 3.2 `PrivilegedMemoryWriteAdmissionContractV1`

配置/策略/特权记忆写入必须 (MUST) 通过 5 阶段流水线：语法与 JCS 规范化校验 -> 签名与密钥态校验 -> 主体/作用域与策略域纪元校验 -> 来源信任上限封顶 -> 不可变审计存证。

必须 (MUST) 显式强制 `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION`（严禁 (MUST NOT) 以模型自报置信度或提示词声明作为提权/准入依据；速率/审计阈值标 `[TO_VALIDATE]`，`I-22`）。

### 3.3 `ProvenanceCappedTrustCeilingMatrixV1`

必须 (MUST) 按 `source_category` 强制封顶最大允许信任等级（`T0..T4`），任何声明等级超出其来源类别天花板的写入请求必须 (MUST) 100% 拒绝并返回 `DENY_PROVENANCE_CEILING_EXCEEDED`。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`DENY_JSON_DUPLICATE_KEY`、`DENY_PROVENANCE_CEILING_EXCEEDED`、`ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`、`ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`、`ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`

1. **`GATE-SEC20-06-01`**：Rust / Python / JS 三端对 JCS-UTF16-01 向量计算结果与 0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9 字节级一致（对应 ADV-08）。
2. **`GATE-SEC20-06-02`**：包含重复 JSON 键、-0.0 未归零或 NaN/Infinity 的载荷 100% 按规则拒绝（DENY_JSON_DUPLICATE_KEY 等）。
3. **`GATE-SEC20-06-03`**：模拟含高 llm_self_reported_confidence 但无权威签名的提示词注入写入，100% 被 5 阶段准入门控拦截（对应 ADV-01..03）。
4. **`GATE-SEC20-06-04`**：模拟外部低信源试图写入超出其 source_category 上限的 T3/T4 特权记忆，100% 返回 DENY_PROVENANCE_CEILING_EXCEEDED。
5. **`GATE-SEC20-06-05`**：验证单次解析不变性（禁止验签用解析器 A、业务层重解析用解析器 B）。
6. **`GATE-SEC20-06-06`**：验证中英双语规范、向量摘要、错误码与 [TO_VALIDATE] 标注 100% 对等（I-23/I-24）。

## 5. 外部权威参考

- [RFC 8785: JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 8259: JSON Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [Bishop Fox: JSON Interoperability Vulnerabilities](https://bishopfox.com/blog/json-interoperability-vulnerabilities)
- [CISA Bulletin SB22-094 (CVE-2022-1040)](https://www.cisa.gov/ncas/bulletins/sb22-094)
- [OWASP ASI06:2026 Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/)
- [MINJA (arXiv:2503.03704)](https://arxiv.org/abs/2503.03704)
- [SMSR (arXiv:2606.12703)](https://arxiv.org/abs/2606.12703)
