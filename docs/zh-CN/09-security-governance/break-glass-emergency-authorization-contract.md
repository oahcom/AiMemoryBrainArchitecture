---
document_metadata:
  domain: security-governance
  role: normative-standard
  steward: "Owner I（安全与治理）；会签：Owner B（领域模型）"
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
        - "Issue #3247：Break-Glass 紧急授权跨层契约与源码撕裂缺口登记"
        - "保留 Owner #1128 Option B（收敛路径 3）与 #1191 Option C 边界"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构规范契约，仅关闭 #3247；Phase 1 Rust 实现对齐仍属独立后续工作。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: "确立 Break-Glass 紧急授权跨层契约（#3247）。"
      effective_date: "2026-12-09"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Break-Glass 紧急授权跨层契约与源码/规范偏差登记"
    canonical_scope_id: "security-governance/break-glass-emergency-authorization"
    canonical_scope_keywords:
      - break-glass
      - emergency-authorization
      - permission-epoch
      - anti-replay
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/break-glass-emergency-authorization-contract.md"
---
- 源版本：fde1138028dad5660bce0f730ed7b40401dcfabb
- 源规范：[规范源文件](../../../09-security-governance/break-glass-emergency-authorization-contract.md)

# Break-Glass 紧急授权契约

- **主导 Owner：** Owner I（安全与治理）；**会签：** Owner B（领域模型）
- **闭环目标：** Issue #3247 — Break-Glass 紧急授权跨层契约与源码/规范偏差登记。
- **基线：** `release/2026-12-10`
- **边界：** 仅定义规范性架构契约。运行时实现与符合性验证仍是独立后续工作。

## 1. 权威与范围

本文定义规范的 Break-Glass 签名载荷、审批证明与 fail-closed 校验契约。本文细化并完整保留 [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary) 中的全部七项强制 Break-Glass 条件，不削弱任何既有要求，也不改变其他安全契约的权威归属。实测实现缺口 BG-GAP-01..03 仍未关闭；本文不宣称运行时已符合规范。

Break-Glass grant 是短时、明确、仅适用于单次操作的人类/管理员授权。它不得被视为超级用户权限、常规自动化凭证、委派授权，或绕过 fail-closed 检查的豁免。

## 2. 必需 Grant 字段

| 字段 | 规范要求 |
|---|---|
| `schema_version` | 固定为 `BreakGlassGrantSigningPayloadV1`。 |
| `grant_ref`、`tenant_id`、`policy_domain` | 稳定 Grant 身份及精确租户/策略域绑定。 |
| `principal`、`operation`、`resource`、`audience` | 精确的已认证调用方、单一操作、单一目标和单一服务受众。 |
| `scope_set` | 显式且经过验证的所有权/适用范围；不得推断或扩大。 |
| `permission_epoch`、`revocation_handle` | 签发时 Epoch 及权威撤销身份/高水位绑定。 |
| `nonce` | 至少 128 位熵；绑定租户、策略域、Grant、操作和资源且只能使用一次。 |
| `reason` | 有效原因码及至少 16 个非空白字符的说明。 |
| `approvers` | 至少两个不同的人类 PrincipalRef，且均不得等于请求 principal。 |
| `approver_attestations` | 每位审批人恰有一份有效、可独立验证的签名证明。 |
| `issued_at_secs`、`expires_at_secs` | `issued_at_secs` 为记录的 Break-Glass 激活时间戳；自记录激活起算的正有效期，且不超过 900 秒（15 分钟）。 |
| `obligations` | 非空，并必须包含 `Audit`、`NotifySecurity`、`Review`、`RevokeAfterUse`。 |

## 3. 规范化签名载荷

`BreakGlassGrantSigningPayloadV1` 包含上述全部授权边界字段，但排除 `approver_attestations`。缺少必需字段或出现未知/额外字段均必须拒绝。

序列化前，必须拒绝数组中的任何重复完整规范对象（包括经 RFC 8785 JCS 规范化后相同的对象）；不得静默去重。每个数组均按完整复合键排序：

1. **`approvers`：** 按 `(issuer_id, security_domain, principal_id)` 升序；各字段使用精确 wire 值并按无符号 UTF-8 字节比较；键相同时，再按完整 `PrincipalRef` 对象的 RFC 8785 JCS UTF-8 字节无符号字典序决胜。
2. **`scope_set`：** 按 [Scope and Permission Model](../../../02-domain-model/scope-and-permission-model.md) 定义的 Owner B 规范 Scope 身份三元组 `(scope_id, scope_kind, namespace_key)` 升序；各字段使用精确 wire 值并按无符号 UTF-8 字节比较；序列化前必须拒绝任何重复的 `(scope_id, scope_kind, namespace_key)` 身份三元组，即使非身份元数据不同亦不得接受。
3. **`obligations`：** 按每项义务条目（无论是规范义务标识串如 `"Audit"`、`"NotifySecurity"`、`"Review"`、`"RevokeAfterUse"`，还是结构化义务对象）的完整规范 RFC 8785 JCS UTF-8 字节无符号字典序升序排列。

所有字节比较均与区域设置无关、区分大小写、不执行 Unicode 规范化；相同前缀时较短字节串在前。完整复合排序键必须具有单射性：若两个元素的完整排序键仍相同，必须拒绝数组并 fail-closed。禁止依赖实现定义的 map、set、区域设置、插入顺序或合并重复项。

使用 RFC 8785 JCS 将完整载荷序列化为 UTF-8。Grant 域字符串定义为精确的 ASCII 字节序列 `aimba.break_glass.grant.v1`（不含 NUL 字节），其与 JCS UTF-8 载荷之间以且仅以一个 NUL 字节（octet `0x00`，1 byte，绝非四字符转义文本 `\x00`）分隔：

`canonical_grant_digest = SHA-256(ASCII("aimba.break_glass.grant.v1") || 0x00 || JCS_UTF8(payload))`。

每位审批人还必须独立签署 `ApproverAttestationSigningPayloadV1`，其字段严格为 `schema_version`（固定值 `"ApproverAttestationSigningPayloadV1"`）、`canonical_grant_digest`、`approver_id`（与同一 `(tenant_id, policy_domain)` 下 `approvers` 中某一唯一条目精确一致的规范 `PrincipalRef` `(issuer_id, security_domain, principal_id)`）、`approver_key_id`、`algorithm_version`、`role_claim_ref` 和 `signed_at_secs`。Attestation 域字符串定义为精确的 ASCII 字节序列 `aimba.break_glass.attestation.v1`（不含 NUL 字节），其与 JCS UTF-8 证明载荷之间以且仅以一个 NUL 字节（octet `0x00`，1 byte，绝非 `\x00`）分隔：

`attestation_digest = SHA-256(ASCII("aimba.break_glass.attestation.v1") || 0x00 || JCS_UTF8(attestation_payload))`。

**签名输入与信封关系：** 本 Break-Glass 证明配置是专用的域分隔签名配置，区别于 [Principal, Actor, and Authorization Contract](../../../09-security-governance/principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope) 中的通用 `AIMBA-SIGNED-PAYLOAD` 受保护请求信封（证明载荷已绑定 `approver_key_id`、`algorithm_version`、`role_claim_ref` 和 `signed_at_secs`，且由 `aimba.break_glass.attestation.v1 || 0x00` 绑定域分隔）。审批人签名必须按 `algorithm_version` 对应的已注册规范签名输出编码，直接对精确的 32 字节原始 `attestation_digest` 计算（签名本身不得包含在自身载荷中；不得替换为通用 `AIMBA-SIGNED-PAYLOAD` 信封或重复封装）。验证器必须独立由 Grant 载荷重算 `canonical_grant_digest`，校验其与 `attestation_payload.canonical_grant_digest` 逐字节相等，独立重算 32 字节 `attestation_digest`，按已注册密钥策略校验 `approver_key_id`/`algorithm_version` 及规范签名编码，并直接针对该 32 字节 `attestation_digest` 验证原始签名。

验证器必须在同一 `(tenant_id, policy_domain)` 内按规范 `PrincipalRef` 精确相等（`approver_id == (issuer_id, security_domain, principal_id)`）强制执行 `approvers` 与 `approver_attestations` 的严格一对一绑定，验证每个密钥属于该确切审批人及租户/策略域，并拒绝重复、缺失/未列出的证明、已撤销密钥、元数据替换或无效签名。

## 4. Fail-Closed 校验顺序

每项受保护操作必须按以下唯一权威顺序执行全部检查，并将其作为原子提交/披露决议的输入。首个失败项即拒绝操作：

1. **系统状态：** `RESTORE_FENCED` 或 `QUARANTINED` 立即阻断。
2. **ForgetFence：** Owner D 对目标或其血缘的有效 Fence（或 ForgetFence 状态不可用/不确定）立即阻断，早于任何 Epoch 或 Grant 评估。
3. **权威连续性：** 策略权威及连续的 `PermissionEpoch` 高水位必须可用且确定。
4. **撤销与 Epoch 有效性：** Grant、issuer/key、`PermissionEpoch`、每位审批人的有效角色以及每位审批人的已注册签名密钥在当前权威高水位上均须未被撤销且保持有效。
5. **租户/策略域：** Grant 租户和策略域必须与已认证上下文完全一致。
6. **有效期：** `issued_at_secs <= now < expires_at_secs`；自记录激活时间（`issued_at_secs`）起算的时长必须大于零且不超过 900 秒（15 分钟），且受最早适用的凭证、策略、会话或 Scope 到期时间约束；时钟偏差必须满足策略。
7. **原因、义务与可审计性：** 原因格式及四项强制义务必须齐全，且激活、使用、到期与终止的持久化审计记录写入能力必须可用（审计持久化不可用或不确定时 fail-closed 拒绝）。
8. **审批人与签名证明：** 在第 4 步撤销校验之后，quorum、活跃人类角色绑定、已注册密钥归属、`canonical_grant_digest` 及每份 `attestation_digest` 密码学签名均必须一对一验证通过。
9. **精确绑定：** principal、operation、resource、audience 和 scope 必须完全匹配；禁止委派和常规自动化。
10. **单次使用与持久化审计提交：** 对于共享原子事务边界的受保护状态提交，nonce 消耗、强制激活/使用审计记录的持久化落盘与受保护提交必须作为单一原子条件事务执行（若持久化审计写入或事务中止，则受保护变更与 nonce 消耗均不生效）。对于非事务性或外部披露边界，必须在跨越披露边界前先完成持久化激活/使用审计落盘与持久化 nonce 消耗：若在 nonce 消耗前持久化审计失败，则 fail-closed 中止且不消耗 nonce 亦不披露；一旦 nonce 已持久化标记为已消耗/执行中，即使下游失败或崩溃亦绝不得回滚或复用（必须申请新的 Grant 与新 nonce）。重复或不确定的 nonce 或审计提交状态一律 fail-closed 拒绝，且 Grant 到期与终止同样必须按 [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary) 发出持久化审计记录。

所有不可用、格式错误、过期、含糊或不确定的安全证据均必须 fail-closed。先前的 ALLOW、缓存条目或本地快照不能替代当前权威状态。

## 5. 撤销与决策优先级

Grant 在以下最早时点自动失效：自记录激活（`issued_at_secs`）起算的 900 秒上限、声明的 `expires_at_secs`、凭证到期、策略到期、会话到期或 Scope 到期，且必须按 [Scope and Revocation Policy §15](../../../09-security-governance/scope-and-revocation-policy.md#15-capability-propagation-and-break-glass-boundary) 发出持久化到期或终止审计记录。Grant、issuer/key、PermissionEpoch，或任一审批人的有效角色或已注册签名密钥被撤销时，Grant 立即失效。必须履行 `RevokeAfterUse`。

决策优先级与 §4 严格一致：Restore/Quarantine Fence（第 1 步）→ ForgetFence（第 2 步）→ 权威连续性与 Grant/issuer/审批人角色/审批人密钥撤销及 Epoch 有效性（第 3–4 步）→ 租户/策略域、有效期、原因/义务/可审计性、审批人证明与精确绑定（第 5–9 步）→ 原子 nonce 消耗与持久化审计提交（第 10 步）。后续的正向条件不得覆盖先前拒绝。

## 6. Fail-Closed 负向向量

| 情况 | 预期结果 |
|---|---|
| 缺少/额外载荷字段、已签字段变更、证明域分隔符不匹配、JCS 重复对象或数组顺序非规范 | 拒绝；`SIGNATURE_INVALID`。 |
| 预检审计通道不可用，或在 nonce 消耗前/原子提交内持久化审计记录落盘失败 | fail-closed 拒绝/中止且不执行受保护操作（原子中止不消耗 nonce；披露前已持久化消耗的 nonce 永不复用）。 |
| 审批人重复、证明缺失/未列出或密钥属于其他审批人 | 拒绝；`BREAK_GLASS_APPROVER_UNVERIFIED`。 |
| 缺少强制义务或原因无效 | 拒绝；`GRANT_INVALID`。 |
| Grant 过期、Epoch 过期、issuer/key 或审批人角色已撤销 | 拒绝；不得执行受保护操作。 |
| 租户、策略域、资源、受众或 Scope 不匹配 | 拒绝；`SCOPE_DENIED`。 |
| Restore/Quarantine 或 ForgetFence 生效 | 在执行 Grant 前拒绝。 |
| nonce 重放或重放状态不确定 | 拒绝；`IDEMPOTENCY_CONFLICT` 或 `GRANT_REVOCATION_UNAVAILABLE`。 |
| 尝试委派、验证下游委派或执行常规自动化 | 拒绝；`GRANT_INVALID`。 |

跨模块错误码注册仍由 Issue #3116 管理；本文不另建错误码注册表。

## 7. 回滚与非目标

这是仅修改文档的原子 LIFO 变更。回滚本变更即可恢复此前 Break-Glass 文档状态，不修改实现或关键路径代码。本文不实现 Rust 运行时行为，不改变 Forget/Restore 政策，也不宣称具备时序侧信道防护。
