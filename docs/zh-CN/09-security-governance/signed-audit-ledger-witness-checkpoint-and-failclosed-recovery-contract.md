---
title: 签名只追加审计账本、独立 Witness 检查点与 AUDIT_UNAVAILABLE 失败封闭恢复契约
status: Active
owner: Owner I
version: 1.0.0
last_updated: 2026-12-10
domain: security-governance
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
  en: docs/en/09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
  zh-CN: docs/zh-CN/09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md
---

- Source: [规范源文档](../../../09-security-governance/signed-audit-ledger-witness-checkpoint-and-failclosed-recovery-contract.md)
- Source revision: bc242b8d68c5733d096475867f4b5561d549f2d4

# 签名只追加审计账本、独立 Witness 检查点与 `AUDIT_UNAVAILABLE` 失败封闭恢复契约（SEC17-02）

## 1. 范围、归属与零重叠边界
- **收口目标**：Stage 1 零碰撞独立契约，补齐 `09-security-governance/audit-and-exception-governance.md`（L29、L49、L64、L85）在 RFC 9162 Merkle 链、C2SP 同步 Witness 联签、`AUDIT_UNAVAILABLE` 失败封闭恢复与 `I-20` 零 PII 脱敏上的规范空白。
- **零重叠边界**：不重复 `SEC16-06`（`#3489` GDPR Art. 15/20 主体导出包）或 `SEC15-04`（`#3449` TEE RATS）。
- **责任归属**：**Owner I**（主责）、**Owner G**（存储/上下文）、**Owner D**（Memory Brain）。
- **锚定不变量**：`I-13`、`I-16`、`I-20`、`I-22`（所有时延/批次/超时阈值标 `TO_VALIDATE`）、`I-23`、`I-24`。

## 2. `SignedAuditEntryEnvelope` 与 RFC 9162 Merkle 哈希链
- **域分离 Merkle 树**：按 RFC 9162 计算叶子哈希 `SHA-256(0x00 || entry_bytes)` 与内部节点哈希 `SHA-256(0x01 || left || right)`。
- **必填字段**：`sequence_number`（1-indexed 严格连续）、`prev_entry_digest_sha256`、`merkle_root_sha256`（非循环）、`event_class`、`commit_phase ∈ { PRE_COMMIT_INTENT, FINAL_DECISION, COMMIT_CONFIRMED, COMPENSATED_ABORT }`、`idempotency_key_hash`、`actor_ref_hash` 与 `scope_ref_hash`（基于可按主体粉碎的 `subject_audit_pepper_epoch` HMAC）、`decision_outcome`、`zero_pii_payload_digest`、`signer_key_id`、`signature`。
- **零 PII 铁律（`I-20`）**：严禁写入原始记忆明文、Prompt、向量或原始邮箱；粉碎 `subject_audit_pepper_epoch` 后主体不可反查，同时全树 Merkle 根与 Witness 检查点仍 `100%` 可校验。

## 3. `IndependentWitnessCheckpointContract`（C2SP Signed Note）
- **信任分层**：Phase 1（`DECIDED`）强制至少 1 个独立宿主机/独立 KMS/独立存储域的 Witness 同步联签；Phase 2（`CANDIDATE`）扩展至 M-of-N 仲裁 Witness 组与监控端点。
- **只追加校验**：Witness 返回联签前必须校验规范 Base64、日志签名与 RFC 9162 `prove_append_only` 并先本地 `fsync` 落盘。
- **分叉欺诈隔离**：发生回退（`new_size < W_last`）、同 `tree_size` 不同 `merkle_root_sha256` 或一致性证明失败时，立即触发 `ERR_AUDIT_EQUIVOCATION_DETECTED`，转入 `QUARANTINED_EQUIVOCATION`，保留双签欺诈证据并严禁自动恢复。

## 4. `AuditUnavailableFailClosedAndRecoveryProtocol`
- **五态状态机**：`HEALTHY | DEGRADED_PROBING | FAIL_CLOSED_AUDIT_UNAVAILABLE | RECOVERING_RECONCILE | QUARANTINED_EQUIVOCATION`。
- **禁止降级缓冲（`I-13`）**：磁盘 `ENOSPC`、KMS 故障或 Witness 不可达时必须返回 `AUDIT_UNAVAILABLE` 且 `Owner D`/`Owner G` 状态零变更，严禁异步内存队列或 best-effort 降级。
- **入口防 DoS 与有界微批（`I-22`）**：未鉴权拒绝洪泛在入口聚合为 `DENY_RATE_LIMIT_AGGREGATE`；已鉴权关键决策绝不丢弃，有界同步微批（`T_batch_max_ms [TO_VALIDATE]`、`N_batch_max_entries [TO_VALIDATE]`）必须阻塞全部调用方直至 Witness 联签覆盖其 `sequence_number`。
- **崩溃孤儿幂等对账（`I-16`）**：Witness 联签后发生崩溃并重放 `idempotency_key` 时，对照 `Owner G` 提交回执追加 `RECOVERY_COMMIT_CONFIRMED` 或 `RECOVERY_COMPENSATED_ABORT`，绝不删改原 `PRE_COMMIT_INTENT`。

## 5. 可证伪红队验收门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-SEC17-02-01` | 本地账本尾部截断、重排或字段篡改，`100%` 被 Witness `prove_append_only` 检出并触发 `ERR_AUDIT_EQUIVOCATION_DETECTED`。 |
| `GATE-SEC17-02-02` | 提交同 `tree_size` 不同 `merkle_root_sha256` 的双签检查点，立即进入 `QUARANTINED_EQUIVOCATION`、保留欺诈证据并拒绝自动恢复。 |
| `GATE-SEC17-02-03` | 注入 `ENOSPC`、KMS 故障或 Witness 黑洞，`100%` 返回 `AUDIT_UNAVAILABLE`，`Owner D`/`Owner G` 零状态变更且零内存缓冲降级。 |
| `GATE-SEC17-02-04` | 在 `Owner G` 提交前后注入崩溃并重放 `idempotency_key`，零重复变更、保留原 `PRE_COMMIT_INTENT` 并精确追加 `RECOVERY_COMMIT_CONFIRMED` 或 `RECOVERY_COMPENSATED_ABORT`（`I-16`）。 |
| `GATE-SEC17-02-05` | 全量信封扫描零明文 PII/邮箱/Prompt；粉碎 `subject_audit_pepper_epoch` 后 `actor_ref_hash` 不可反查且全树 Merkle 与 Witness 仍 `100%` 通过校验（`I-20`）。 |
| `GATE-SEC17-02-06` | 所有 SLO/批次/超时阈值标 `TO_VALIDATE`（`I-22`），且 EN/zh-CN 双语镜像 1:1 对等（`I-23`、`I-24`）。 |
