---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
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
    source: "07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md"
    en: "docs/en/07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md"
    zh-CN: null
---

- 源规范：[07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md](../../../07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md)
- 源版本：2d1ef27789ea6aeabcb17e42bdc9dc3db996854f

# 封闭区域注册表鉴权绑定、中间件最终请求可见性分档与多阶段流式 Turn 关联契约（`PG5-03`）

- **跟踪 Issue**：`#3477`（`PG5-03`）
- **Stage 1 零碰撞交付**：独立规范契约，闭合 `07-agent-integration/applied-evidence-contract.md` 与 `07-agent-integration/inference-boundary-model.md` 的 `OPEN / NOT_IMPLEMENTED` 缺口（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：不重复 `PG4-03`（`#3425` 托管区字节流与边界租约）或 `PG2-04`（`#3367` H-C-G 提交回执联合）。
- **关联不变量**：`I-10`、`I-11`、`I-12`、`I-18`、`I-23`、`I-24`。
- **责任人**：主责 `Owner C`（Agent Integration）；协审 `Owner H`（BMCP Protocol）、`Owner I`（Security/Trust）、`Owner G`（Context）。

## 1. `AuthenticatedRegionInventoryEnvelope` 与 7 步 `UNKNOWN_REGION` 校验

1. **封套格式**：in-toto Statement v1 + DSSE v1.0 PAE。
2. **三级强制重复绑定**：`region_registry_id: "agent-integration/context-region-registry"` 与 `region_registry_version: 1` 必须同时出现在并密码学绑定于：（a）顶层封套、（b）每个 `logical_regions[]` 项、（c）每个 `physical_fragments[]` 项。
3. **7 步 Fail-Closed 验证算法**：
   1. 校验 DSSE v1.0 PAE 签名与签发者身份。
   2. 校验顶层 `region_registry_id` 与 `region_registry_version`。
   3. 校验每个 `logical_regions[]` 项与顶层注册表 ID/版本一致。
   4. 校验每个 `physical_fragments[]` 项与顶层注册表 ID/版本一致。
   5. 校验物理片段字节/Token 跨度连续且不越界。
   6. 校验逻辑区与物理片段类型的注册表封闭枚举成员资格。
   7. 任一字段遗漏、失配或校验失败一律返回 `UNKNOWN_REGION`（Fail-Closed），**严禁以当前最新注册表版本静默替换或降级修补**。

## 2. 最终请求可见性证明三档分类（`I-10`、`I-18`）

| 可见性档位 | 必需密码学证明 | 允许的最高协议声明 |
| :--- | :--- | :--- |
| `VIS_TIER_1_PRE_DISPATCH_ADAPTER` | 受信 Adapter 在最终推理载荷组装完成后、发出前本地签发 `AuthenticatedRegionInventoryEnvelope` | 满足协议级 Full `Applied` 条件 |
| `VIS_TIER_2_WIRE_EGRESS_MIDDLEWARE` | 出口中间件同时提供 RFC 9421 HTTP Message Signature（覆盖请求摘要与目标路径）+ mTLS Peer SPKI 身份绑定 | 可作为独立 Verifier 回执 |
| `VIS_TIER_3_UNVERIFIED_PROXY` | 无密码学出口证明 | **严禁静默提权为 Full `Applied`**；最高仅记为 `OBSERVED_UNVERIFIED` |

- **`I-18` 语义护栏**：上述三档证明均仅证明协议级载荷送达，永不宣称模型内部语义理解或遵循。

## 3. 提交后 `Applied` 发射时机与多阶段流式 Turn 关联

1. **发射时机冻结**：固定于**最终区域物化且提交路径承诺后（Post-Materialization & Submission-Commit）**，强制绑定 `submission_commit_receipt_ref`，严禁在未物化草稿期提前发射 `Applied`。
2. **单 Turn 多请求哈希链关联**：
   - `turn_correlation_id`：W3C 16-byte `trace-id`。
   - `inference_request_seq`：从 `1` 起步严格单调递增、无跳号。
   - `prior_request_receipt_ref`：将同 Turn 内每次推理请求回执与前序请求回执串联的密码学摘要指针。
3. **四态流式中止处置**：
   `partial_stream_abort_disposition ∈ {COMPLETED_FULL, ABORTED_PRE_COMMIT, ABORTED_MID_STREAM_AFTER_COMMIT, UNKNOWN_TRANSPORT_DROP}`，显式区分是否已越过提交边界。

## 4. 可证伪验收门禁（`GATE-PG5-03-01..06`）

- `GATE-PG5-03-01`：三级注册表绑定与 7 步验证算法对任意遗漏/失配必返 `UNKNOWN_REGION`，且严禁静默替换为当前注册表。
- `GATE-PG5-03-02`：`VIS_TIER_3_UNVERIFIED_PROXY` 严禁映射为 Full `Applied`，`VIS_TIER_2` 强制绑定 RFC 9421 + mTLS SPKI。
- `GATE-PG5-03-03`：三档证明定义均显式声明恪守 `I-18`（不构成模型语义理解证明）。
- `GATE-PG5-03-04`：发射时机强制要求最终区域物化 + `submission_commit_receipt_ref`，禁止草稿期预发射。
- `GATE-PG5-03-05`：多阶段流式关联校验 `turn_correlation_id`、无跳号 `inference_request_seq`、`prior_request_receipt_ref` 连续性及 4 态中止枚举。
- `GATE-PG5-03-06`：严守纯架构红线且同变更集双语 100% 对等（`I-23`/`I-24`）。

## 5. 一手规范参考

- [IETF RFC 9334 — Remote ATtestation procedureS (RATS) Architecture](https://www.rfc-editor.org/info/rfc9334/)
- [in-toto Attestation Framework v1 — Envelope Specification](https://github.com/in-toto/attestation/blob/main/spec/v1/envelope.md)
- [DSSE — Dead Simple Signing Envelope](https://github.com/secure-systems-lab/dsse)
- [SLSA Provenance v1](https://slsa.dev/provenance/v1)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
