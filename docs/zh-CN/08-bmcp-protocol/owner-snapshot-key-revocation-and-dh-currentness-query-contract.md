---
title: Owner 快照密钥吊销与 D-H 现行性查询契约
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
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
  source: 08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md
  en: docs/en/08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md
---

- Source: [规范源文档](../../../08-bmcp-protocol/owner-snapshot-key-revocation-and-dh-currentness-query-contract.md)
- Source revision: 2f7ed54611706d8e1e9bba152ee8c17e9e4e7159

# Owner 快照密钥吊销与 D-H 现行性查询契约（PG5-04）

## 1. 范围、收口目标与归属
- **收口目标**：补齐 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` §9 中 `NOT_DECIDED` 项 **#2、#3、#5、#8、#10**（明确排除 #4/`SR20` 与 #6/`PG3-03`），独立成文零碰撞。
- **责任归属**：**Owner H**（主责）、**Owner D**（ForgetFence 与现行性权威）、**Owner I**（密钥注册表与权限纪元）。
- **锚定不变量**：`I-13`（故障闭锁验签）、`I-16`（确定性优先级）、`I-20`（ForgetFence 绝对优先）、`I-22`（有界传播与查询超时）、`I-23`（域隔离信任）、`I-24`（纯协议层，零物理代码绑定）。

## 2. `KeyRegistryEntry` 生命周期与吊销语义（#2）
注册表中的每把签名密钥必须（MUST）声明：
`{ key_id, owner_domain, status, activated_at_utc, retired_at_utc, revoked_at_utc, retroactive_cutoff_utc, revocation_reason_code, i_permission_epoch }`
其中 `status ∈ { ACTIVE, ROTATED_RETIRED, REVOKED_COMPROMISED }`：
- `ROTATED_RETIRED`：禁止签发新证明，此前签发的证明保持 `VALID`。
- `REVOKED_COMPROMISED`：追溯性作废所有由该 `key_id` 签发且 `issued_at_utc >= retroactive_cutoff_utc` 的证明。

## 3. 混合推拉 `KeyRegistrySnapshot` 分发（#3）
- **TUF 风格防回滚与防冻结**：每份 `KeyRegistrySnapshot` 携带单调递增的 `snapshot_version`、`this_update_utc` 与 `next_update_utc`，并由注册表根/时间戳权威签名。验证方必须（MUST）跨重启持久化可信最高版本基准 `highest_verified_snapshot_version`，且必须（MUST）拒收任何 `snapshot_version < highest_verified_snapshot_version` 的快照（`ROLLBACK_DETECTED -> DENY_FAIL_CLOSED`）。
- **有界新鲜度（`I-22`）**：目标传播延迟 `T_prop_p99 <= 10s`（`TO_VALIDATE`）；硬过期窗口 `next_update_utc - this_update_utc <= 300s`。
- **过期闭锁（`I-13`）**：验证方持有过期或回滚的 `KeyRegistrySnapshot` 时必须（MUST）故障闭锁（`UNKNOWN -> DENY_FAIL_CLOSED`）。

## 4. `CurrentnessProof` 信封与裁决优先级（#5）
- **规范 JCS + DSSE v1 结构**：DSSE v1 信封 `{ payloadType: "application/vnd.aimba.currentness-proof+json", payload: base64url(JCS(body)), signatures: [{ keyid, sig }] }`，其中 RFC 8785 JCS `body` 包含 `{ proof_schema_version, key_id, issued_at_utc, expires_at_utc, authoritative_forget_fence_generation, installed_high_water, captured_high_water, i_permission_epoch, barrier_epoch }` 并保持 Owner D/I/G 计数器严格正交。
- **严格裁决优先级（`I-16`）**：状态裁决必须（MUST）严格遵循：
  `INVALID > UNKNOWN > STALE > VALID`。

## 5. D–H `QueryFenceCurrentness` 协议（#8 / #10）
- **双向认证 RPC**：`QueryFenceCurrentnessRequest` 与 `QueryFenceCurrentnessResponse` 必须（MUST）经由 mTLS 传输，且 `QueryFenceCurrentnessResponse` 必须（MUST）附带 DSSE v1 签名（对齐 Issue `#3478` §4；`QueryFenceCurrentnessRequest` 使用 mTLS 客户端身份认证，不强制 DSSE v1 请求签名）。
- **重试与超时预算（`I-22`）**：最多 `<= 3` 次指数退避重试，总端到端超时硬上限 `<= 1500ms`。
- **零 Stale-While-Revalidate（`I-13`、`I-20`）**：当 Owner D 不可达、超时或证明验签失败时，Owner H 必须（MUST）判定为 `UNKNOWN` 并执行 `DENY_FAIL_CLOSED`，严禁返回陈旧缓存证明。
- **单飞单调恢复**：并发未命中必须（MUST）通过 Single-Flight 合并，并单调推进本地 `installed_high_water`，禁止水位回退。

## 6. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-PG5-04-01` | `ROTATED_RETIRED` 保持既往证明 `VALID`，`REVOKED_COMPROMISED` 将 `issued_at_utc >= retroactive_cutoff_utc` 的证明追溯标为 `INVALID`。 |
| `GATE-PG5-04-02` | `snapshot_version` 回滚或 `KeyRegistrySnapshot` 超期（窗口 `> 300s` 或超过 `next_update_utc`）均故障闭锁返回 `DENY_FAIL_CLOSED`。 |
| `GATE-PG5-04-03` | `CurrentnessProof` 通过 JCS + DSSE v1 校验，正交保留 `authoritative_forget_fence_generation`、`installed_high_water`、`captured_high_water`、`i_permission_epoch` 与 `barrier_epoch`，严格执行 `INVALID > UNKNOWN > STALE > VALID`。 |
| `GATE-PG5-04-04` | 非 mTLS 的 `QueryFenceCurrentnessRequest`/`Response` 或未签名的 `QueryFenceCurrentnessResponse` 被拒收；重试 `<= 3` 次且端到端总超时 `<= 1500ms`。 |
| `GATE-PG5-04-05` | Owner D 不可达或验签失败必落入 `UNKNOWN -> DENY_FAIL_CLOSED`，实证 `0` 次 Stale-While-Revalidate 放行。 |
| `GATE-PG5-04-06` | 并发未命中合并为 Single-Flight 查询并单调更新 `installed_high_water`，零水位回退。 |
