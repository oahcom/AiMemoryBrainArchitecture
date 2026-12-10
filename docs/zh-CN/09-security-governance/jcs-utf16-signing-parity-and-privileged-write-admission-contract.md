---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3773 (SEC20-06)：JCS UTF-16 签名一致性与特权写入准入契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3773（SEC20-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "跨运行时 JCS UTF-16 签名一致性、特权记忆写入 5 阶段准入与来源封顶信任上限契约"
    canonical_scope_id: "security-governance/jcs-utf16-signing-parity-privileged-write-admission"
    canonical_scope_keywords:
      - "jcs-utf16-signing-parity"
      - "single-parse-invariance"
      - "privileged-write-admission"
      - "provenance-trust-ceiling"
      - "sec20-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    en: "docs/en/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner D, E, H"
---

# 跨运行时 JCS UTF-16 签名一致性、特权记忆写入 5 阶段准入与来源封顶信任上限契约（SEC20-06）

> 镜像自 `09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md` — Source revision: `c68781564af884546ceb03bd668d8a0d9730ff61`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3773` / `SEC20-06`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner D, E, H。

## 1. 目标与非目标

本中文镜像对应规范源契约，冻结跨运行时（Rust / Python / JS）RFC 8785 JCS UTF-16 签名一致性、单次解析不变性、特权记忆写入 5 阶段准入流水线及按来源封顶的 `T0..T4` 信任上限矩阵。

- **范围内**：JCS UTF-16 实测向量、JSON 互操作拒止守卫、5 阶段写入准入、`T0..T4` 封顶矩阵及 `GATE-SEC20-06-01..06`。
- **范围外**：运行时解析/验签代码、CI 脚本修改或超出 `I-01..I-24` 的不变量。

## 2. `CrossRuntimeJcsUtf16SigningSurfaceV1`（跨运行时 JCS UTF-16 签名表面契约）

- **RFC 8785 §3.2.3 UTF-16 码元排序**：三端必须与锚定向量 `JCS-UTF16-01` 字节级一致：
  - 规范化 UTF-8 载荷：`{"𐀀":"supplementary","":"bmp-pua"}`
  - 规范化 UTF-8 Hex：`7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`
  - 精确 SHA-256：`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`
  - 数值归零向量 `{"n":0}`（输入 `-0.0`）精确 SHA-256：`f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`
- **严格解析守卫**：重复键必须返回 `DENY_JSON_DUPLICATE_KEY`；`NaN`、`Infinity` 或超出 IEEE-754 安全整数范围的数值必须返回 `DENY_JSON_INVALID_NUMBER`；强制验签与业务消费共享「单次解析不变性」（Single-Parse Invariance）。

## 3. `PrivilegedMemoryWriteAdmissionContractV1`（特权记忆写入 5 阶段准入契约）

所有特权记忆写入（规则、配置/策略、高置信事实）必须顺序通过 5 阶段流水线：

1. 语法与 JCS 规范化校验（冻结单次解析 AST）
2. 签名与 `TrustedKey` 密钥态校验
3. 主体、Scope DAG 与 `policy_domain_id` 精确 `permission_epoch` 校验
4. 来源信任上限封顶校验（`T0..T4`）
5. 不可变审计存证落盘（`audit_flush_timeout_ms [TO_VALIDATE]`）

- **模型自报置信度禁令**：`llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION`，严禁以模型自报置信度或提示词声明作为提权或准入依据。

## 4. `ProvenanceCappedTrustCeilingMatrixV1`（来源封顶 `T0..T4` 信任上限矩阵）

| `source_category` | 最大允许信任等级 | 越级声明处置 |
| :--- | :--- | :--- |
| `EXTERNAL_UNTRUSTED_CONTENT` | `T0` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `USER_PROMPT_UNVERIFIED` | `T1` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `TOOL_OUTPUT_AUTHENTICATED` | `T2` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `VERIFIED_SYSTEM_RECORD` | `T3` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `CRYPTO_SIGNED_AUTHORITY_POLICY` | `T4` | `DENY_PROVENANCE_CEILING_EXCEEDED` |

## 5. 不变量与可证伪门禁（`GATE-SEC20-06-01..06`）

严格锚定 `I-13`、`I-16`、`I-22`（`[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-06-01` | Rust / Python / JS 三端 `JCS-UTF16-01` 一致性（`ADV-08`） | 字节级匹配 `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`。 |
| `GATE-SEC20-06-02` | 重复 JSON 键、未归零 `-0.0`、`NaN`/`Infinity` | `100%` 拒止（`DENY_JSON_DUPLICATE_KEY` / `DENY_JSON_INVALID_NUMBER`）。 |
| `GATE-SEC20-06-03` | 高 `llm_self_reported_confidence` 提示词注入写入（`ADV-01..03`） | `100%` 被 5 阶段准入门控拦截。 |
| `GATE-SEC20-06-04` | 低信源试图声明 `T3`/`T4` 特权记忆 | `100%` 返回 `DENY_PROVENANCE_CEILING_EXCEEDED`。 |
| `GATE-SEC20-06-05` | 单次解析不变性审计 | 验签与业务层之间 `0` 次双解析器重解析路径。 |
| `GATE-SEC20-06-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像向量、错误码与 `[TO_VALIDATE]` 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像。
- **Stage 2（后续收口）**：回链 `09-security-governance/threat-model-and-adversarial-test-plan.md`（`TM-01`/`TM-02`/`TM-05`、`JCS-UTF16-01`、`ADV-01..03`/`ADV-08`）。
