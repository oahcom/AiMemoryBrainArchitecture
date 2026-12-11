---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Owner H (BMCP Protocol) / Owner I (Security Governance) / Owner D (Canonical Memory) / Owner A (Architecture Governance)"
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
        - "Issue #3398 (PG3-03): BMCP 1.3.0 NFKC 命名空间规范化安全流水线、Phase 1 零回流隔离与 14 组一致性向量契约"
        - "08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构规范契约（PG3-03）中文镜像；运行时一致性测试尚未执行。"
    usage_status: Active
    modification_status: Unchanged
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
    source: "08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    en: "docs/en/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md)
- Source revision: e3cfb3470ab524486169be43606fd70b1e4355b3

# BMCP 1.3.0 命名空间规范化安全流水线与一致性向量契约（`BMCP-NS-CANON-v2`）


## 1. 规范范围与外部权威标准

本契约作为 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（1.3.0 `CANDIDATE` Phase-2）的单向安全与一致性补充规范，严格保持 Phase 1（`1.2.17`）冻结语义不变，严守 24 条不变量上限（`I-01..I-24`）。归属划分：**Owner H** 主责规范化流水线、能力协商与 `ns_key` 前缀隔离；**Owner I** 审定 UTS #39 与 Bidi/Trojan Source 安全防线；**Owner D** 承接 `owner_snapshot` 与单调 `fence_epoch` 绑定；**Owner A** 把关 `Unverified -> Verified` 晋级治理。

依据 **UAX #15**（NFKC `U+FDFA` 达 `11.0x` UTF-8 膨胀并派生 3 个空格、§12.1 NPSS 拒收 `Cn`、§13 Stream-Safe `<= 30` 从严收紧至 `<= 4`）、**UTS #39**（§4 `skeleton(X)`、§5.2 `Highly Restrictive`、§5.3 混合数字）、**RFC 8264**（§3 Preparation/Enforcement 分离、§6.3 分层段、§7 六步序与 `<= 3` 次收敛）、**RFC 5893**（Bidi 规则）、**RFC 3986**（禁分隔符切分后百分号解码）与 **CVE-2021-42574**（Trojan Source，CVSS 8.3 HIGH）。

## 2. 五阶段 Fail-Closed 规范化流水线（`BMCP-NS-CANON-v2`）

| 阶段 | 强制检查与转换 | Fail-Closed 错误码 |
| --- | --- | --- |
| **Stage 0：原始 UTF-8 预检** | 原始输入 `<= 256 B`；禁止 `%XX` 百分号编码；在 NFKC 前即拒绝 Bidi 控制符（`U+202A..202E`/`U+2066..2069`/`U+200E`/`U+200F`/`U+061C`）、零宽/BOM（`U+200B..200D`/`U+FEFF`）、`Cc`/`Co`/`Cs`/`Cn` 及所有非 ASCII `Zs` 空白。 | `NS_ERR_PERCENT_ENCODING_FORBIDDEN`、`NS_ERR_FORBIDDEN_CODEPOINT`、`NS_ERR_RAW_LENGTH_EXCEEDED` |
| **Stage 1：逻辑段切分** | 仅按字面 `U+002F`（`/`）切分；拒绝空段及深度 `> 8` 段。 | `NS_ERR_INVALID_SEGMENT_STRUCTURE`、`NS_ERR_MAX_DEPTH_EXCEEDED` |
| **Stage 2：段级 PRECIS + 限流** | 按 RFC 8264 §7 序执行 `toLowerCase()` -> NFKC -> RFC 5893 Bidi；若 NFKC 后出现 `U+002F`/`U+2044`/`U+2215`/`U+29F8` 或空白直接拒绝；单段 `<= 64 B`、全路径 `<= 256 B`、膨胀比 `<= 3.0x`、连续组合标记 `<= 4`。 | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION`、`NS_ERR_EXPANSION_OR_BOUND_EXCEEDED`、`NS_ERR_COMBINING_MARK_STORM` |
| **Stage 3：UTS #39 防护** | 强制 `Highly Restrictive` 脚本限制与单脚本数字；注册/`owner_snapshot` 写入执行租户内 `skeleton()` 碰撞阻断。 | `NS_ERR_MIXED_SCRIPT_OR_DIGITS`、`NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| **Stage 4：幂等收敛与重组** | 要求 `canon(x) == x`（`<= 3` 次重跑收敛）且 `isNFKC(full_ns) == true`。 | `NS_ERR_NON_IDEMPOTENT` |

## 3. Phase 1（`1.2.17`）零回流隔离与 Phase 2（`1.3.0`）协商

- 双轨键隔离：`v1` 采用 `sha256("v1:" + nfc_ns)`，`v2` 采用 `sha256("v2:" + canon_v2_ns)`。
- 握手显式协商 `namespace_canon_profile` 与不可变 `unicode_version_pin`。
- 已升级 `v2` 命名空间拒绝 `v1` 降级请求（`NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`），迁移须原子绑定 Owner D 严格递增的 `fence_epoch`。

## 4. 一致性测试向量（`TV-NS-01..14`）与可证伪门禁（`GATE-BMCP-NS-01..06`）

| 向量 | 用例 | 预期 | 向量 | 用例 | 预期 |
| --- | --- | --- | --- | --- | --- |
| `TV-NS-01` | 纯 ASCII 分层路径 | `ACCEPT` | `TV-NS-08` | ZWJ/ZWNJ/BOM（`U+200B..200D`/`U+FEFF`） | `REJECT` |
| `TV-NS-02` | 合法多语言（`Highly Restrictive`） | `ACCEPT` | `TV-NS-09` | `U+FDFA` `11.0x` 膨胀炸弹 | `REJECT` |
| `TV-NS-03` | NFD 分解 + 大写 | `ACCEPT` | `TV-NS-10` | 非 ASCII 空白（`Zs`） | `REJECT` |
| `TV-NS-04` | 半角片假名 | `ACCEPT` | `TV-NS-11` | 跨脚本同形字（`skeleton()`） | `REJECT` |
| `TV-NS-05` | 兼容派生 `/`（`U+FF0F`） | `REJECT` | `TV-NS-12` | 私有区 `Co` / 未分配 `Cn` | `REJECT` |
| `TV-NS-06` | `U+2044`/`U+2215`/`U+29F8` | `REJECT` | `TV-NS-13` | `%2F` 或 `> 4` 连续组合标记 | `REJECT` |
| `TV-NS-07` | Trojan Source Bidi 控制符 | `REJECT` | `TV-NS-14` | `v1` 降级或非幂等输入 | `REJECT` |

- `GATE-BMCP-NS-01`：Phase 1（`1.2.17`）零回流双轨键隔离与降级拒绝校验。
- `GATE-BMCP-NS-02`：Bidi、零宽/BOM、兼容 `/`、`Cc/Co/Cs/Cn`、非 ASCII 空白与 `%2F` 100% Fail-Closed 拒收。
- `GATE-BMCP-NS-03`：膨胀比 `<= 3.0x`、单段 `<= 64 B`、全路径 `<= 256 B`、深度 `<= 8` 与组合标记 `<= 4` 限流校验。
- `GATE-BMCP-NS-04`：UTS #39 `Highly Restrictive` 与租户内 `skeleton()` 碰撞阻断校验。
- `GATE-BMCP-NS-05`：幂等收敛（`<= 3` 次重跑）与固定 `unicode_version_pin` 握手校验。
- `GATE-BMCP-NS-06`：`Unverified -> Verified` 晋级门禁（14/14 向量全绿、双语一致、严守 24 条不变量上限、Owner H/I/D/A 联签）。
