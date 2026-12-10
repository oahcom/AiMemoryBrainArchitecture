---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责）；Owner D（主责联建）；Owner H / E / C（联审）"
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
        - "14-ai-development/work-items/AID-2027-154/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3409（SEC14-06）的 Stage 1 候选安全契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_id: "security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_keywords:
      - "closed-world-producer-inventory"
      - "spiffe-pop-ghost-writer-defense"
      - "late-derivative-quarantine-fsm"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
    en: "docs/en/09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
---

# 封闭世界生产者注册表、SPIFFE 持有证明防幽灵写入与晚到派生隔离恢复契约

- 源规范：[规范性原文](../../../09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md)
- 源版本：6728c3fb840f750a7668842c4be5fa04585a042b
- 责任人：Owner I（主责）；Owner D（主责联建）；Owner H / E / C（联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3409`（`SEC14-06`）；同域政策前伞单 `#1872`；不变量 `I-05`、`I-12`、`I-13`、`I-20`、`I-23`、`I-24`。
- 基线锚点：`03-memory-brain/forget-fence-operation-and-publication-gate.md`（L125、L177、L239–240、L286–287）。

## 1. 范围、权责归属与 Stage 1 边界

本 Stage 1 规范收口 `03-memory-brain/forget-fence-operation-and-publication-gate.md` 中锚定的封闭世界生产者完备性、无持有证明重放 / 代理混淆（CWE-441 / CVE-2026-27124 / CVE-2025-32711）以及晚到派生复活缺口。Owner I 主责全局生产者注册表与零信任工作负载身份；Owner D 主责本地注册表对账、同步 Forget Fence 绑定与隔离区执行；Owner H、E、C 联审协议与编译器边界。本契约不引入 Owners A–I 之外的第十 Owner，也不新增 `I-05`、`I-12`、`I-13`、`I-20`、`I-23`、`I-24` 之外的不变量编号。`03-memory-brain/forget-fence-operation-and-publication-gate.md` 的 Stage 2 反向指针与运行时 Rust 实现（`crates/**`）均延后处理（`rust-impl-out-of-scope`）。

## 2. `GlobalProducerClassRegistry` 与 `DLocalRegistryReconciliationProof`

- **全局权威清单（Owner I）**：Owner I 必须（MUST）发布经密码学签名的 `GlobalProducerClassRegistry`，完整列举所有合法生产者类别、验签公钥或 SPIFFE ID 信任前缀、严格单调递增的 `registry_epoch: u64`、规范 `merkle_root` 及硬过期上限 `expires_at <= 300s`。
- **双签本地对账（Owner D）**：Owner D 必须（MUST）按 `<= 60s` 心跳周期拉取 `GlobalProducerClassRegistry`，并与 Owner I 交换双签 `DLocalRegistryReconciliationProof`，绑定 `(registry_epoch, merkle_root, reconciled_at_utc, expires_at)`。
- **超期/漂移 Fail-Closed 冻结**：当 Owner D 本地注册表缓存超期（`now > expires_at`，即 `> 300s`）或本地 `merkle_root` 与 Owner I 签名根不一致时，Owner D 必须（MUST）立即降级为 `BLOCKED_REGISTRY_INCOMPLETE`，严禁（MUST NOT）签发 `D_CANONICAL_SUPPRESSION_PROVEN`，且必须（MUST）阻断任何未验明生产者的新增发布。

## 3. `AuthenticatedProducerIdentity` 与同步 `ForgetFenceBinding`

- **短效 SPIFFE 工作负载身份**：每个写入记忆的生产者必须（MUST）出示有效的 SPIFFE X.509-SVID 或 JWT-SVID，其 TTL 在在线路径上严禁（MUST NOT）超过 `900s`（15 分钟），在批处理路径上严禁超过 `3600s`（1 小时）（`I-05`）。
- **持有证明（PoP）防代理混淆锁**：每次写入请求必须（MUST）携带 `sender_proof_of_possession`，将 SVID 绑定至 mTLS 客户端证书指纹与单次防重放 `nonce`；缺少匹配 PoP 的纯 Bearer 令牌严禁（MUST NOT）被接受（`I-12`、`I-13`）。委派链必须（MUST）满足 `delegation_depth <= 2`，任何 `delegation_depth >= 3` 的请求必须（MUST）按 fail-closed 拒绝。
- **同步 `ForgetFenceBinding`**：向规范记忆或派生记忆提交任何写入前，Owner D 必须（MUST）同步核验 `ForgetFenceBinding`，证明该生产者处于当前有效 `registry_epoch` 内并声明已消费最新 `forget_fence_epoch`（`I-20`）。

## 4. `LATE_DERIVATIVE` 与 `REGISTRY_GAP` 五态隔离及双签恢复状态机

任何来自未登记生产者的写入（`REGISTRY_GAP`）或遗忘生效后携带过期 `forget_fence_epoch` 抵达的晚到派生（`LATE_DERIVATIVE`），严禁（MUST NOT）进入可读主索引；Owner D 必须（MUST）将载荷原子分流至不可检索隔离区，并执行严格五态状态机：

`DETECTED_QUARANTINED -> ROOT_CAUSE_TRIAGED -> DUAL_SIGNED_DISPOSITION -> PURGED_OR_REBOUND -> AUDIT_CLOSED`

- **`LATE_DERIVATIVE` 不可逆销毁**：归类为 `LATE_DERIVATIVE` 的载荷必须（MUST）唯一流转至 `PURGED`（不可逆销毁），严禁（MUST NOT）重新绑定或暴露至主检索路径（`I-20`）。
- **`REGISTRY_GAP` 双签处置**：归类为 `REGISTRY_GAP` 的载荷仅在 Owner I 与 Owner D 共同签署 `DUAL_SIGNED_DISPOSITION`、补录经核验的合法生产者类别并确认零 Forget 覆盖重叠与零污点/越权违规（`I-12`、`I-13`）后，可以（MAY）流转至 `REBOUND`；否则必须（MUST）流转至 `PURGED`。严禁（MUST NOT）单方 Owner 越权解冻隔离区。

## 5. Fail-Closed 反例断言与红队验收门禁（`GATE-SEC-GHOST-01..06`）

1. **幽灵生产者零直通**：未登记生产者绝不可绕过（MUST NEVER）`DETECTED_QUARANTINED`。
2. **超期或漂移零抑制宣称**：缓存超期（`> 300s`）或 Merkle Root 不一致时，严禁（MUST NOT）签发 `D_CANONICAL_SUPPRESSION_PROVEN`。
3. **无 PoP 重放与超深委派零通过**：缺失/不匹配 mTLS PoP、重放旧 `nonce` 或 `delegation_depth >= 3` 必须（MUST）fail-closed 拒绝。
4. **单签解冻与晚到复活零允许**：单方签名解除 `REGISTRY_GAP` 隔离或重新绑定任何 `LATE_DERIVATIVE` 必须（MUST）fail-closed 拒绝。

| 门禁编号 | 可证伪红队断言 | 状态 |
| :--- | :--- | :--- |
| `GATE-SEC-GHOST-01` | 未登记生产者尝试发布记忆 100% 被阻断并转入 `DETECTED_QUARANTINED`（`REGISTRY_GAP`）。 | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-02` | 阻断心跳 `> 300s` 或篡改本地 `merkle_root`，强制降级 `BLOCKED_REGISTRY_INCOMPLETE` 并拒绝 `D_CANONICAL_SUPPRESSION_PROVEN`。 | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-03` | 窃取 SVID 且无匹配 mTLS 指纹/新鲜 `nonce`，或发送 `delegation_depth == 3`，100% 拒绝。 | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-04` | 投递过期 `forget_fence_epoch` 派生写入直接落入隔离区、仅允许 `PURGED`，主索引命中为 0。 | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-05` | 仅凭 Owner D 或仅凭 Owner I 单方签名尝试解除 `REGISTRY_GAP` 隔离，100% 拒绝。 | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-06` | 根规范、`docs/en` 与 `docs/zh-CN` 的 TTL 上限、五态机与不变量映射 `I-05`/`I-12`/`I-13`/`I-20` 100% 一致（`I-23`/`I-24`）。 | `SPECIFIED / NOT RUN` |

参考依据：NIST SP 800-207 / 800-207A、SPIFFE/SPIRE Server Architecture、OWASP Top 10 for Agentic Applications (2026)、CVE-2026-27124（FastMCP OAuthProxy）、CVE-2025-32711（EchoLeak）、arXiv:2503.03704v5。
