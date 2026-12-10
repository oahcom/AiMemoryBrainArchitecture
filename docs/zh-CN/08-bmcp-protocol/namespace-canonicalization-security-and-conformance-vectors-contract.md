---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract draft; implementation and conformance runs deferred to engineering phase."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "BMCP 1.3.0 namespace canonicalization security pipeline and conformance vectors"
    canonical_scope_id: "protocol/bmcp-namespace-canonicalization-security"
    canonical_scope_keywords:
      - bmcp
      - namespace-canonicalization
      - precis
      - uts-39
      - conformance-vectors
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    en: "docs/en/08-bmcp-protocol/namespace-canonicalization-security-and-conformance-vectors-contract.md"
    zh-CN: null
---
# BMCP 1.3.0 命名空间规范化安全流水线与一致性向量契约（`PG3-03` / `BMCP-NS-CANON-v2`）

- **文档编号**：`PG3-03`（`BMCP-NS-CANON-v2`）
- **状态**：`CANDIDATE (Phase-2) / IMPLEMENTATION NOT VERIFIED / CONFORMANCE NOT RUN`（`IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`）
- **归属 Owner**：`Owner H`（BMCP 协议）、`Owner I`（安全治理）、`Owner D`（规范记忆 / Forget Fence）、`Owner A`（系统架构）
- **配套基线**：作为 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（1.3.0 CANDIDATE Phase-2；Phase 1 DECIDED 基线 = BMCP 1.2.17）的单向安全与一致性补充契约。
- **不变量冻结**：冻结 `I-01..I-24`；绝对禁止（**MUST NOT**）新增 `I-25`。

## 1. 适用范围、审计缺口与权威标准

`08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（1.3.0 CANDIDATE Phase-2）当前标注 `verification_status: Unverified`，仅描述了 `NFC -> NFKC`、后置 trim 与拒绝兼容派生 `/`，缺少对 Unicode 同形异义字（UTS #39）、双向控制符（Bidi / Trojan Source）、零宽字符 / BOM、NFKC 字节膨胀（如 `U+FDFA` 3 B 膨胀至 33 B 达 **11.0×** UTF-8 膨胀）、非 ASCII 空白、`%2F` 百分号编码、Phase 1（`1.2.17`）零回流隔离边界与标准化一致性向量的 Fail-Closed 边界。

一手权威外部标准：
- **UAX #15**（Unicode Normalization Forms）：NFC 最大膨胀 3×；NFKC 无 3× 保证（`U+FDFA` 3 B -> 33 B 达 11.0× 且派生 3 个空格）；§12.1 NPSS 遇 `Cn` 报错；§13 Stream-Safe 限连续非起始组合标记 ≤ 30。
- **UTS #39**（Unicode Security Mechanisms）：§4 `skeleton(X)` 同形异义检测、§5.2 `Highly Restrictive` 脚本限制、§5.3 混合数字检测。
- **RFC 8264 与 RFC 5893**：PRECIS 框架（§3 区分客户端 Preparation 与服务端 Enforcement、§6.3 分层段模型、§7 强制 6 步序与最多 3 次重跑收敛）及 Bidi Rule。
- **RFC 3986 与 CVE-2021-42574**：禁止在分隔符切分后做百分号解码；Trojan Source CVSS 8.3 HIGH 防护。

## 2. 五阶段 Fail-Closed 规范化流水线（`BMCP-NS-CANON-v2`）

所有 `v2` 命名空间输入 **MUST** 按严格顺序通过全部五个 Fail-Closed 阶段：

1. **Stage 0（原始 UTF-8 预检）**：
   - 原始 UTF-8 输入 **MUST** `≤ 256` 字节。
   - 任何 `%` 百分号编码 **MUST** 被拒绝（`NS_ERR_PERCENT_ENCODING_FORBIDDEN`）。
   - 在 NFKC 前即 **MUST** 拒绝 Bidi 控制符（`U+202A..202E`、`U+2066..2069`、`U+200E`、`U+200F`、`U+061C`）、零宽 / BOM（`U+200B..200D`、`U+FEFF`）、`Cc` / `Co` / `Cs` / `Cn` 与非 ASCII `Zs` 空白。
2. **Stage 1（逻辑段切分）**：
   - 输入 **MUST** 仅按字面 `U+002F`（`/`）切分，最大深度 `8` 段。
3. **Stage 2（段级 RFC 8264 §7 序与膨胀限流）**：
   - 每段 **MUST** 执行 `toLowerCase()` -> `NFKC` -> RFC 5893 Bidi 校验。
   - 若 NFKC 后出现 `U+002F`、`U+2044`、`U+2215`、`U+29F8` 或任何空白，流水线 **MUST** 直接拒绝（`NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION`）。
   - 单段 **MUST** `≤ 64` 字节、全路径 `≤ 256` 字节、NFKC 字节膨胀比 `≤ 3.0×`、连续组合标记 `≤ 4`（严于 UAX #15 的 `≤ 30`）。
4. **Stage 3（UTS #39 同形字与脚本防护）**：
   - 单段 **MUST** 满足 UTS #39 `Highly Restrictive`，且 **MUST NOT** 混用十进制数字脚本。
   - 注册与 `owner_snapshot` 写入 **MUST** 校验租户内 `skeleton()` 碰撞（`NS_ERR_CONFUSABLE_SKELETON_COLLISION`）。
5. **Stage 4（幂等收敛与重组）**：
   - 流水线 **MUST** 在最多 3 次重跑内验证 `canon(x) == x`（否则以 `NS_ERR_NON_IDEMPOTENT` 拒绝），并 **MUST** 验证全路径 `isNFKC(full_ns) == true`。

## 3. Phase 1（`1.2.17`）零回流隔离与 Phase 2（`1.3.0`）协商契约

- 双轨存储键前缀隔离：`v1`（BMCP 1.2.17）**MUST** 使用 `sha256("v1:" + nfc_ns)`，`v2`（BMCP 1.3.0）**MUST** 使用 `sha256("v2:" + canon_v2_ns)`，确保对 Phase 1 零回流。
- 能力握手 **MUST** 显式协商 `namespace_canon_profile` 与 `unicode_version_pin`。
- 命名空间一旦升级至 `v2`，任何 `v1` 降级请求 **MUST** 被拒绝（`NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN`）。
- 任何 `v1 -> v2` 迁移 **MUST** 伴随由 Owner D 管控的 `fence_epoch` 严格单调递增。

## 4. 14 组标准化正/反例一致性测试向量（`TV-NS-01..14`）

| 向量编号 | 输入类别 / 示例 | 预期结果 | 规范性错误码 / 属性 |
| --- | --- | --- | --- |
| `TV-NS-01` | 纯 ASCII（`"org/team-a/mem1"`） | `ACCEPT` | `org/team-a/mem1` |
| `TV-NS-02` | 合法多语言（`"org/日本語/ns1"`） | `ACCEPT` | 单脚本 `Highly Restrictive` 通过 |
| `TV-NS-03` | NFD + 大小写（`"Org/Cafe\u0301"`） | `ACCEPT` | 规范化为 `"org/café"` |
| `TV-NS-04` | 半角片假名（`"org/ｶﾀｶﾅ"`） | `ACCEPT` | NFKC 为 `"org/カタカナ"` |
| `TV-NS-05` | 兼容派生 `/`（`"org/a\uFF0Fb"`） | `REJECT` | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-06` | 分数斜杠（`"org/a\u2044b"`） | `REJECT` | `NS_ERR_COMPAT_DELIMITER_OR_SPACE_INJECTION` |
| `TV-NS-07` | Trojan Source Bidi（`"org/a\u202Eb"`） | `REJECT` | Stage 0 Bidi 控制符拒收 |
| `TV-NS-08` | ZWJ / ZWNJ / BOM（`"org/a\u200Db"`、`"\uFEFF"`） | `REJECT` | Stage 0 零宽 / BOM 拒收 |
| `TV-NS-09` | 11.0× `U+FDFA` 膨胀（`"org/\uFDFA"`） | `REJECT` | 膨胀比 `> 3.0×` 与兼容空格拒收 |
| `TV-NS-10` | 非 ASCII 空白（`"org/a\u3000b"`） | `REJECT` | Stage 0 非 ASCII `Zs` 拒收 |
| `TV-NS-11` | 跨脚本同形字（西里尔 `а` vs 拉丁 `a`） | `REJECT` | `NS_ERR_CONFUSABLE_SKELETON_COLLISION` |
| `TV-NS-12` | PUA / `Cn` 未分配字符（`"org/\uE000"`） | `REJECT` | Stage 0 `Co` / `Cn` 拒收 |
| `TV-NS-13` | 百分号编码 + 组合标记风暴（`"%2F"`、5 个标记） | `REJECT` | `NS_ERR_PERCENT_ENCODING_FORBIDDEN` / 组合标记 `> 4` |
| `TV-NS-14` | 跨轨 `v2 -> v1` 降级 / 非幂等 | `REJECT` | `NS_ERR_PROTOCOL_DOWNGRADE_FORBIDDEN` / `NS_ERR_NON_IDEMPOTENT` |

## 5. 可证伪验收门禁（`GATE-BMCP-NS-01..06`）

- `GATE-BMCP-NS-01`：Phase 1（`1.2.17`）零回流双轨隔离（`v1:` vs `v2:` 前缀）校验通过。
- `GATE-BMCP-NS-02`：全部 Bidi、零宽 / BOM、百分号编码与兼容派生 `/` 100% Fail-Closed 拒收。
- `GATE-BMCP-NS-03`：膨胀比 `> 3.0×`、单段 `> 64` B、全路径 `> 256` B 与组合标记风暴（`> 4`）拒收。
- `GATE-BMCP-NS-04`：UTS #39 `Highly Restrictive` 强制执行与租户内 `skeleton()` 碰撞检测阻断。
- `GATE-BMCP-NS-05`：幂等收敛（`≤ 3` 次重跑）与固定 `unicode_version_pin` 校验通过。
- `GATE-BMCP-NS-06`：`Unverified -> Verified` 晋级证据门禁（14 组向量全绿 + 双语镜像同步，零 `crates/**`、零 `I-25`）。
