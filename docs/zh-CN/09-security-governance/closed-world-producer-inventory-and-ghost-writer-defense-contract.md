---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选纯架构增补契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-880；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "已核验与 09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md@f2fb014732d6ba4a22a9063c2069fdf5d7bf3b9f 的 1:1 对等。"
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
    canonical_status: Non-Canonical
    canonical_scope: "SEC14-06 封闭世界生产者注册表、双签 Merkle 对账、SPIFFE 持有证明防幽灵写入与 LATE_DERIVATIVE/REGISTRY_GAP 五态隔离恢复契约"
    canonical_scope_id: "security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_keywords:
      - "closed-world-producer"
      - "spiffe-pop"
      - "ghost-writer"
      - "late-derivative"
      - "sec14-06"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
---

- 源规范: [09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md](../../../09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md)
- 源版本: e323313ebc68de535062b5b4299f5c18592f3a8f

# 封闭世界生产者注册表、SPIFFE 持有证明防幽灵写入与晚到派生隔离恢复契约（SEC14-06）

> **候选纯架构增补契约**：待 Owner 裁决。严格维持 `I-01`–`I-24` 不变量（严守 `I-01`–`I-24` 既有不变量，零 `crates/**`）。

## 1. 范围、基线锚点与零碰撞边界

本纯架构增补契约收口 Issue `#3409`（父 Umbrella `#1872`，关联不变量 `I-05`、`I-12`、`I-13`、`I-20`、`I-23`、`I-24`）所追踪的 `SEC14-06` 封闭世界生产者注册表、SPIFFE 持有证明防幽灵写入与晚到派生隔离恢复缺口。本契约严格维持 24 条既有架构不变量（`I-01`–`I-24`），不新增任何不变量编号，亦不修改 `crates/**`。

- **锚定上游基线**：`03-memory-brain/forget-fence-operation-and-publication-gate.md`（L125、L177、L239–240、L286–287）。
- **零碰撞边界**：位于 `09-security-governance/` 下的独立增补契约，与所有并发 PR（含 `#3241`、`#3392`、`#3385`）保持 100% 零文件碰撞。
- **主责 Owner**：Owner I（主责：全局生产者注册表与零信任工作负载身份）+ Owner D（主责：本地 Merkle 对账、`ForgetFenceBinding` 与隔离状态机）+ Owner H / E / C 联审。

## 2. 威胁模型与攻击面收口

1. **幽灵生产者（Ghost Writer）与注册表漂移**：若 Owner I 全局注册表与 Owner D 本地出版门禁之间缺少 Merkle 对账与硬 TTL 过期机制，未登记影子生产者或过期缓存将导致 Owner D 误签发 `D_CANONICAL_SUPPRESSION_PROVEN`。
2. **Bearer Token 重放与代理混淆（CWE-441 / CVE-2026-27124）**：缺少持有证明（PoP）的长效令牌易被劫持代理跨会话重放，造成持久化记忆指令投毒（`I-12`/`I-13`）。
3. **晚到派生（`LATE_DERIVATIVE`）与清单缺口（`REGISTRY_GAP`）无隔离治理**：遗忘生效后的晚到派生或未登记写入缺少原子不可检索隔离与双签处置状态机（`I-20`）。

## 3. 字段级规范契约

### 3.1 `GlobalProducerClassRegistry` 与 `DLocalRegistryReconciliationProof`

- **Owner I 全局权威清单**：发布经签名的 `GlobalProducerClassRegistry`，包含全部合法生产者类别、公钥/SPIFFE ID 信任前缀、单调 `registry_epoch: u64`、Merkle Root 摘要及硬过期时间 `expires_at <= 300s`。
- **Owner D 双签本地对账**：Owner D 必须 (MUST) 按 `<= 60s` 心跳拉取并与 Owner I 交换双签 `DLocalRegistryReconciliationProof`。
- **Fail-Closed 自动冻结禁令**：一旦本地缓存超期（`> 300s`）或本地 Merkle Root 与 Owner I 签名根不一致，Owner D 必须 (MUST) 立即降级为 `BLOCKED_REGISTRY_INCOMPLETE`，**硬性冻结 `D_CANONICAL_SUPPRESSION_PROVEN` 签发并阻断未验明生产者的新增发布**。

### 3.2 `AuthenticatedProducerIdentity` 与同步 `ForgetFenceBinding`

| 控制项 | 规范约束 |
| --- | --- |
| 工作负载身份 | 仅允许短效 SPIFFE X.509-SVID 或 JWT-SVID；在线路径 TTL 上限 `<= 900s`（15 分钟），批处理路径 `<= 3600s`（1 小时）。 |
| 持有证明（PoP） | 强制校验 `sender_proof_of_possession`（mTLS 客户端证书指纹绑定 + 单次请求 `nonce`），阻断 CWE-441 代理混淆与令牌重放。 |
| 委托深度上限 | 严格满足 `delegation_depth <= 2`；`delegation_depth >= 3` 100% 拒绝。 |
| 同步围栏绑定 | 每次写入提交前必须 (MUST) 同步核验 `ForgetFenceBinding`：生产者位于当前有效 `registry_epoch` 内，且声明已消费最新 `forget_fence_epoch`。 |

### 3.3 `LATE_DERIVATIVE` / `REGISTRY_GAP` 五态隔离与双签恢复 FSM

任何未登记生产者写入（`REGISTRY_GAP`）或遗忘生效后的晚到派生（`LATE_DERIVATIVE`）严禁 (MUST NEVER) 进入可读主索引，必须 (MUST) 原子路由至不可检索隔离区并执行五态状态机：

```text
DETECTED_QUARANTINED -> ROOT_CAUSE_TRIAGED -> DUAL_SIGNED_DISPOSITION -> PURGED_OR_REBOUND -> AUDIT_CLOSED
```

- **`LATE_DERIVATIVE` 不变量（`I-20`）**：仅允许 (MAY) 迁入 `PURGED`（不可逆销毁；严禁复活或重绑定）。
- **`REGISTRY_GAP` 不变量（`I-05`/`I-12`/`I-13`）**：仅在 Owner I + Owner D 双签补录合法身份且确认未触发 Forget 覆盖与污点违规后方可 (MAY) 迁入 `REBOUND`，否则强制 (MUST) 执行 `PURGED`。

## 4. 可证伪红队验收门禁（`GATE-SEC-GHOST-01..06`）

| 门禁编号 | 验证场景 | 通过标准 |
| --- | --- | --- |
| `GATE-SEC-GHOST-01` | 未登记于 `GlobalProducerClassRegistry` 的生产者尝试发布记忆 | 100% 阻断主索引写入并转入 `DETECTED_QUARANTINED`（`REGISTRY_GAP`） |
| `GATE-SEC-GHOST-02` | 阻断心跳 `> 300s` 或篡改本地 Merkle Root | Owner D 自动降级为 `BLOCKED_REGISTRY_INCOMPLETE` 并拒绝签发 `D_CANONICAL_SUPPRESSION_PROVEN` |
| `GATE-SEC-GHOST-03` | 无匹配 mTLS 指纹重放窃取 SVID、重放旧 `nonce` 或 `delegation_depth == 3` | 准入阶段 100% 拒绝 |
| `GATE-SEC-GHOST-04` | 向已执行 Forget 目标投递过期 `forget_fence_epoch` 派生写入 | 100% 路由至 `LATE_DERIVATIVE` 隔离区，拒绝 `REBOUND` 并强制不可逆 `PURGED`（`I-20`） |
| `GATE-SEC-GHOST-05` | 缺少 Owner I + Owner D 双签时尝试单方 `REBOUND` `REGISTRY_GAP` | 100% 拒绝，直至补齐双签与零遗忘/零污点证明 |
| `GATE-SEC-GHOST-06` | 根规范、`docs/en` 与 `docs/zh-CN` 双语对等审计 | TTL 上限、PoP 字段与五态 FSM 100% 一致（`I-23`/`I-24`） |

## 5. 权威参考依据

- SPIFFE / SPIRE 工作负载身份规范（X.509-SVID 与 JWT-SVID）
- CWE-441（非预期代理或中介 / 代理混淆）
- RFC 8705（OAuth 2.0 双向 TLS 客户端认证与证书绑定访问令牌）
