---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: normative-standard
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
    source: "08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md"
    en: "docs/en/08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md"
    zh-CN: null
---
- 源规范：[`08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md`](../../../08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md)
- 源版本：823695489b4c7008d7b3d28a358bc87045b29995

# Owner 快照密钥吊销与 D–H 最新性查询契约（PG5-04）

## 1. 范围、收口与权威边界
- **收口范围**：作为独立零碰撞契约收口 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` §9 中的 `NOT_DECIDED` 项 **#2、#3、#5、#8、#10**（`#3478`，显式排除 #4/`SR20` 与 #6/`PG3-03`）。
- **责任人**：**Owner H**（主责）、**Owner D**（ForgetFence 与最新性权威）、**Owner I**（密钥注册表与权限纪元）。
- **不变量**：`I-13`（失败封闭校验）、`I-16`（确定性优先级）、`I-20`（ForgetFence 主导）、`I-22`（有界传播与查询超时）、`I-23`（域作用域信任）、`I-24`（协议纯粹性；零物理代码绑定）。

## 2. `KeyRegistryEntry` 生命周期与吊销语义（#2）
注册表中的每个签名密钥 MUST 声明：
`{ key_id, owner_domain, status, activated_at_utc, retired_at_utc, revoked_at_utc, retroactive_cutoff_utc, revocation_reason_code, i_permission_epoch }`
其中 `status ∈ { ACTIVE, ROTATED_RETIRED, REVOKED_COMPROMISED }`：
- `ROTATED_RETIRED`：禁止用于新签名；先前签发的证明保持 `VALID`。
- `REVOKED_COMPROMISED`：立即使 `key_id` 签发的全部 `issued_at_utc >= retroactive_cutoff_utc` 的证明失效（溯及既往失效）。任何缺失 `retroactive_cutoff_utc` 的 `REVOKED_COMPROMISED` 记录、任何未知 `status` 或缺失 `issued_at_utc` 的证明 MUST 失败封闭（`INVALID -> DENY_FAIL_CLOSED`）。

## 3. 混合推拉式 `KeyRegistrySnapshot` 分发（#3）
- **TUF 风格防回滚与防冻结**：每个 `KeyRegistrySnapshot` 携带单调递增的 `snapshot_version`、`this_update_utc` 与 `next_update_utc`，并由注册表根/时间戳权威签名。校验方 MUST 跨重启持久化受信任的 `highest_verified_snapshot_version` 基线，且 MUST 拒绝任何 `snapshot_version < highest_verified_snapshot_version`、签名无效或窗口畸形（`next_update_utc <= this_update_utc`）的快照（`ROLLBACK_DETECTED -> DENY_FAIL_CLOSED`）。
- **有界新鲜度（`I-22`）**：目标传播延迟 `T_prop_p99 <= 10s`（`[TO_VALIDATE]`）；硬过期窗口 `next_update_utc - this_update_utc <= 300s [TO_VALIDATE]`。
- **过期失败封闭（`I-13`）**：持有过期或回滚 `KeyRegistrySnapshot` 的任何校验方 MUST 失败封闭（`UNKNOWN -> DENY_FAIL_CLOSED`）。

## 4. `CurrentnessProof` 信封与裁决优先级（#5）
- **规范 JCS + DSSE v1 模式**：DSSE v1 信封 `{ payloadType: "application/vnd.aimba.currentness-proof+json", payload: base64url(JCS(body)), signatures: [{ keyid, sig }] }`，其中 RFC 8785 JCS `body` 携带 `{ proof_schema_version, key_id, issued_at_utc, expires_at_utc, authoritative_forget_fence_generation, installed_high_water, captured_high_water, i_permission_epoch, barrier_epoch }`。`authoritative_forget_fence_generation`、`installed_high_water` 与 `captured_high_water` 保持 Owner D 权威，`i_permission_epoch` 保持 Owner I 权威，正交计数器 MUST NOT 被 Owner H 坍缩或伪造。
- **严格裁决优先级（`I-16`）**：求值 MUST 严格按 `INVALID > UNKNOWN > STALE > VALID` 顺序解决冲突。任何 `expires_at_utc <= issued_at_utc` 的证明 MUST 判定为 `INVALID`，且 `now >= expires_at_utc` MUST 判定为 `STALE`（`DENY_FAIL_CLOSED`，零 SWR）。

## 5. D–H `QueryFenceCurrentness` 协议（#8 / #10）
- **认证与防重放绑定 RPC**：`QueryFenceCurrentnessRequest` 与 `QueryFenceCurrentnessResponse` MUST 经由 mTLS 传输，且 `QueryFenceCurrentnessRequest` MUST 携带绑定至 DSSE v1 签名 `QueryFenceCurrentnessResponse` 载荷的 `request_nonce` / `correlation_id`（对齐 Issue `#3478` §4；`QueryFenceCurrentnessRequest` 使用 mTLS 客户端身份而无需 DSSE v1 签名）。
- **重试与超时预算（`I-22`）**：在 `<= 1500ms [TO_VALIDATE]` 硬端到端预算内最多 `<= 3 [TO_VALIDATE]` 次指数退避重试。
- **零陈旧重验证（Zero SWR，`I-13`、`I-20`）**：若 Owner D 不可达、超时或返回不可验证或 nonce 不匹配的证明，Owner H MUST 将状态归类为 `UNKNOWN` 并强制 `DENY_FAIL_CLOSED`；严格禁止提供陈旧缓存证明。
- **单飞（Single-Flight）单调恢复**：并发未命中 MUST 通过 Single-Flight 合并，并单调推进本地 `installed_high_water` 且不发生回退。

## 6. 可证伪校验门禁
| 门禁编号 | 可证伪验收判据 |
| :--- | :--- |
| `GATE-PG5-04-01` | `ROTATED_RETIRED` 保持先前证明为 `VALID`，而 `REVOKED_COMPROMISED` 溯及既往将 `issued_at_utc >= retroactive_cutoff_utc` 的证明标记为 `INVALID`；缺失截止时间或未知状态失败封闭。 |
| `GATE-PG5-04-02` | 回滚的 `snapshot_version`、畸形窗口或过期 `KeyRegistrySnapshot`（`next_update_utc - this_update_utc > 300s` 或超过 `next_update_utc`）失败封闭（`DENY_FAIL_CLOSED`）。 |
| `GATE-PG5-04-03` | `CurrentnessProof` 校验 JCS + DSSE v1、保留正交 Owner D/I 计数器、强制 `INVALID > UNKNOWN > STALE > VALID`，并拒绝过期/畸形证明。 |
| `GATE-PG5-04-04` | 拒绝非 mTLS `QueryFenceCurrentnessRequest`/`Response`、未签名 `QueryFenceCurrentnessResponse` 或 `request_nonce` 不匹配；重试在 `<= 1500ms [TO_VALIDATE]` E2E 超时内上限为 `<= 3 [TO_VALIDATE]` 次。 |
| `GATE-PG5-04-05` | Owner D 不可达或证明校验失败解析为 `UNKNOWN -> DENY_FAIL_CLOSED`，且验证 `0` 次陈旧重验证响应。 |
| `GATE-PG5-04-06` | 并发缓存未命中合并为单次 Single-Flight 查询并单调更新 `installed_high_water` 且不回退。 |
