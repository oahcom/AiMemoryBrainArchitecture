---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: Architecture Governance（候选审批信封 Schema；待 Owner I 审签）
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3384（SEC13-05）；仅为候选提案，不声明已获规范批准'
    evidence_verification:
      verification_status: Unverified
      last_verification_note: 中文镜像与英文源文档 1:1 语义同步；Owner 批准与实现核验尚待完成。
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: approval-records-schema-v2
    canonical_scope_id: security-governance/approval-records-schema-v2
    canonical_scope_keywords:
      - approval-records
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: 09-security-governance/approval-records/SCHEMA-v2.md
---
# 审批记录 Schema v2（`aimba.approval.envelope/v2`）与存量冷封存契约
- 源规范：[规范性原文](../../../../09-security-governance/approval-records/SCHEMA-v2.md)
- 源版本：cc9ebc3eeb89a2d87ce05db5fb9563fd517ffd5b
> **契约状态：** `Draft / Candidate`（待 Owner I 与 Architecture Governance 审签；对应 Issue `#3384` / `SEC13-05`）。本契约不改写既有 `APR-2026-0001..0043.yaml` 文件，也不声称已达成运行时实现。
## 1. 目的与范围
既有审批记录 `09-security-governance/approval-records/APR-2026-0001.yaml` 至 `APR-2026-0043.yaml`（共 43 份）为无签名纯文本 YAML（schema v1）。为彻底消除审批伪造、单签越权、静默篡改历史与跨目标重放风险（`RT-04`），本契约规定： - **零改写存量冷封存（`APR-2026-LEGACY-SEAL.dsse.yaml`）**：在不修改历史文件的前提下锚定 `APR-2026-0001..0043.yaml`； ; **强制 DSSE 多签审批信封（`aimba.approval.envelope/v2`）**：自 `APR-2026-0044` 起强制启用； ; **Fail-Closed 验签规则**：与 `ADR-TEC-008` §6 及 `GATE-SEC-04` 严格对齐。
## 2. 存量冷封存锚点（`APR-2026-0001..0043.yaml`）
- **历史记录零改写**：既有 `APR-2026-0001.yaml`..`APR-2026-0043.yaml` MUST NOT（严禁）原地修改或重新序列化。 ; **确定性 Merkle 根**：由双人治理按字典序（`APR-2026-0001.yaml`..`APR-2026-0043.yaml`）计算 RFC 9162 域分离 Merkle 根（叶节点 `0x00 || sha256(file_bytes)`、内节点 `0x01 || L || R`），并签发冷封存锚点 `09-security-governance/approval-records/APR-2026-LEGACY-SEAL.dsse.yaml`。 ; **创世摘要链锚定**：`APR-2026-0044` 的 `prev_apr_digest` MUST（必须）指向 `APR-2026-LEGACY-SEAL.dsse.yaml` 的 SHA-256 摘要，使存量记录与 v2 审批链形成不可断裂的密码学连续链。
## 3. `aimba.approval.envelope/v2` DSSE 信封规范
自 `APR-2026-0044` 起，每份审批记录 MUST（必须）封装为 DSSE PAE 信封（`payloadType = "application/vnd.aimba.approval.envelope.v2+json"`），其 base64 编码载荷必须满足以下字段约束： - 字段=`schema_version` | 类型=整数（`2`） | 强制约束=固定字面量 `2` ; 字段=`envelope_type` | 类型=字符串 | 强制约束=固定字面量 `"aimba.approval.envelope/v2"` ; 字段=`record_id` | 类型=字符串（`APR-YYYY-NNNN`） | 强制约束=自 `APR-2026-0044` 起严格单调递增，严禁复用 ; 字段=`prev_apr_digest` | 类型=64 位十六进制 SHA-256 | 强制约束=紧邻前序审批信封的 SHA-256 摘要（`APR-2026-0044` 绑定 `APR-2026-LEGACY-SEAL.dsse.yaml`） ; 字段=`target_scope_digest` | 类型=64 位十六进制 SHA-256 | 强制约束=被审批目标文档/提交/契约精确范围的密码学摘要 ; 字段=`decision` | 类型=枚举（`APPROVED\ | 强制约束=REJECTED\ ; 字段=`required_signatures` | 类型=整数（`>= 2`） | 强制约束=有效独立 DSSE 签名的最小门槛，MUST（必须）`>= 2` ; 字段=`distinct_roles_required` | 类型=布尔值（`true`） | 强制约束=固定为 `true`；至少两名有效签发者 MUST（必须）属于不同治理角色（如 `Owner-I` + `Architecture-Governance` 或 `Domain-Owner` + `Security-Reviewer`） ; 字段=`signers` | 类型=`{key_id, role, signed_at}` 数组 | 强制约束=声明与 DSSE `signatures[]` 绑定的预期签发者身份与角色 ; 字段=`transparency_anchor` | 类型=对象 `{log_id, log_index, sth_root_sha256, inclusion_proof}` | 强制约束=外部透明日志 / Witness 时间戳锚点（如 Sigstore Bundle / RFC 9162 STH），防倒签时间 ; 字段=`expires_at` / `revocation_ref` | 类型=可选 ISO-8601 / 摘要 | 强制约束=可选有效期边界或替代撤销指针
### 3.1 规范结构示意（信息性）
`payloadType: "application/vnd.aimba.approval.envelope.v2+json" ; payload: "<base64-encoded aimba.approval.envelope/v2 JSON>" ; signatures: ; - keyid: "<signer-1-key-id>" ; sig: "<base64-dsse-pae-signature-1>" ; - keyid: "<signer-2-key-id>" ; sig: "<base64-dsse-pae-signature-2>"`
## 4. Fail-Closed 验签规则与 `GATE-SEC-04`
验签端在采纳任何 `APR-2026-0044+` 记录前 MUST（必须）全部通过以下 6 项检查，任一失败 MUST（必须）fail-closed 拒收： - **DSSE PAE 完整性**：验证 `payloadType == "application/vnd.aimba.approval.envelope.v2+json"` 并基于 DSSE PAE 字节逐一验签。 ; **多签法定人数**：断言 `valid_signatures >= required_signatures >= 2`。 ; **不同角色隔离**：断言 `distinct_roles_required == true` 且至少两名有效签发者属于不同已鉴权治理角色（拒收单签或同角色双签）。 ; **前序摘要链连续**：断言 `prev_apr_digest` 精确等于前序记录（或 `APR-2026-LEGACY-SEAL.dsse.yaml`）的 SHA-256。 ; **目标范围绑定**：断言 `target_scope_digest` 与被审批产物精确摘要一致（阻断跨文档重放）。 ; **透明日志锚定核验**：针对受信任 Witness / 透明日志 STH 验证 `transparency_anchor` 包含证明。 ; **`GATE-SEC-04` 验收断言**：注入 (1) 载荷篡改、(2) 单签提交、(3) 同角色双签、(4) 跨目标/断链重放四类对抗样例，MUST（必须）实现 `100%` 拒收。
## 5. 外部一手权威参考
- [DSSE (Dead Simple Signing Envelope)](https://github.com/secure-systems-lab/dsse) ; [Sigstore Bundle Specification](https://docs.sigstore.dev/about/bundle/) ; [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/) ; [NIST SP 800-53 Rev. 5 AU-9: Protection of Audit Information](https://csf.tools/reference/nist-sp-800-53/r5/au/au-9/)
