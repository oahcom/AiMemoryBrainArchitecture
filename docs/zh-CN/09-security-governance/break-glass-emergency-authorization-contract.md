---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Security & Governance); Co-sign: Owner B (Domain Model)"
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
        - "Issue #3247: Break-Glass 紧急授权跨层契约（自 PR #3251 原子拆包）"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构 #3247 Break-Glass 契约的非规范中文镜像；零物理源码行号绑定。"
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
    canonical_scope: "security-governance/break-glass-emergency-authorization bilingual mirror"
    canonical_scope_id: "security-governance/break-glass-emergency-authorization"
    canonical_scope_keywords:
      - break-glass
      - emergency-authorization
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/break-glass-emergency-authorization-contract.md"
---

# Break-Glass 紧急授权契约

- 源规范：[根目录 Break-Glass 紧急授权契约](../../../09-security-governance/break-glass-emergency-authorization-contract.md)
- 源版本：b3c0db5ee7cc34ad46d022a73d4614c9ceefddb8
- **追踪：** `#3247`（自 `#3251` 原子拆包；与 `#3259` 在 `scope-and-revocation-policy.md` 零重叠）
- **范围边界：** 零重叠前置独立规范纯架构契约（`0` 改动 `crates/**`、`scripts/ci/**`、`.github/workflows/**`、`INDEX.md`）；对既有 `scope-and-revocation-policy.md` §15、`principal-actor-and-authorization-contract.md` 及 `09-security-governance/README.md` 的挂载同步明确拆分为 `#3259` 合入后的下游独立 PR。

<a id="measured-source-vs-spec-gap-register"></a>
## 1. 逻辑符合性缺口登记表（`BG-GAP-01..03`）

| 缺口编号 | 逻辑组件 | 契约绕过缺口 | 分类 |
|---|---|---|---|
| `BG-GAP-01` | `memory-authorization`（`BreakGlassGrant`） | 缺失 `tenant_id`、`policy_domain`、`permission_epoch`、`revocation_handle`、`nonce` 与 `approver_attestations`。 | `CONTRACT_BYPASS_GAP`（Phase 1 实现跟进） |
| `BG-GAP-02` | `memory-authorization`（`validate_break_glass`） | 缺失密码学身份证明、角色鉴权、持久防重放 Nonce、系统状态优先级（`RESTORE_FENCED`/`QUARANTINED`）、授权机构/HWM 连续性、Tenant/Domain 隔离、`PermissionEpoch`、窗口内撤销与 `ForgetFence`。 | `CONTRACT_BYPASS_GAP`（Phase 1 实现跟进） |
| `BG-GAP-03` | `memory-authorization`（`validate_break_glass`） | 接受未核验的不同 `PrincipalRef` 值，未校验人类身份/角色/签名证明、四项强制义务或单次 Nonce 原子消费。 | `CONTRACT_BYPASS_GAP`（Phase 1 实现跟进） |

在独立 Phase 1 实现附带完整回归向量闭环 `BG-GAP-01..03` 之前，Break-Glass 校验器不得（MUST NOT）被视为符合规范或可投产。

<a id="part-i-break-glass-emergency-authorization-contract"></a>
## 2. 强制 `BreakGlassGrant` 结构与规范签名载荷

每份 `BreakGlassGrant` 必须（MUST）绑定以下全部 17 项字段（缺失、为空或畸形字段必须（MUST）fail-closed）：

| 字段 | 必需类型 / 约束 | 安全目的 |
|---|---|---|
| `grant_ref` | `BreakGlassGrantRef`（每次签发全局唯一） | 不可变审计与撤销标识，永不复用 |
| `tenant_id` / `policy_domain` | 已认证 `TenantId` + 已注册 `PolicyDomainId` | 强租户隔离；绑定 `PermissionEpoch` 与撤销流 |
| `principal` | 已认证人类/管理员 `PrincipalRef` | 请求者身份；不得（MUST NOT）用于常规自动化或服务 |
| `operation` / `resource` / `audience` / `scope_set` | 精确单一动作、目标资源、目标服务；`scope_set` 为与该动作/资源完全匹配的显式单元素集合 | 防止越权扩张、横向移动与令牌混淆 |
| `permission_epoch` / `revocation_handle` | 签发权威 `PermissionEpoch` + `RevocationHandle`（`target_type=break_glass_grant`、`target_id=grant_ref`、`issuer`、`policy_domain`、`permission_epoch`、`seq`） | 将授权锚定至单调代际并支持窗口内即时撤销 |
| `nonce` | `SingleUseNonce`（`>= 128` bit 熵，绑定 `(tenant_id, policy_domain, grant_ref, operation, resource)`） | 单次消费与防重放 |
| `reason` | 类型化 `BreakGlassReason` 对象，包含必需的 `incident_ref: IncidentRef`、`reason_code: BreakGlassReasonCode` 与 `explanation`（`>= 16` 个非空白字符） | 强制类型化事件可追溯性；`incident_ref` 属于已签名授权字段 |
| `approvers` | `Vec<PrincipalRef>`（`len >= 2`，按规范身份三元组 `(issuer_id, security_domain, principal_id)` 严格互异且均不等于 `principal` 的规范身份三元组；元数据相同或不同的重复三元组均须在排序与法定人数计数前 fail-closed 拒绝） | 双人控制与职责分离；防止单一审批人重复计入法定人数 |
| `approver_attestations` | 与 `approvers` 严格 1 对 1 绑定（`approver_id`、`approver_key_id`、`algorithm_version`、`role_claim_ref`、`signed_at_secs`、签名） | 杜绝伪造 `PrincipalRef` 与元数据篡改；对齐[Principal、ActorRef 与授权契约](principal-actor-and-authorization-contract.md) |
| `issued_at_secs` / `expires_at_secs` | `u64` 时间戳（`0 < expires_at_secs - issued_at_secs <= 900`） | 15 分钟硬上限（`MAX_BREAK_GLASS_LIFETIME_SECS = 900`） |
| `obligations` | 非空集合，包含 `Audit`、`NotifySecurity`、`Review`、`RevokeAfterUse` | 执行前审计存证、通知、复核与用后即销 |

- **紧急激活前置谓词（fail-closed）：** 仅当存在已声明且仍活动的重大事件，且该事件由必需的类型化 `reason.incident_ref: IncidentRef` 标识，对机密性/完整性/可用性存在可信且迫近的重大损害，并有记录证明常规授权路径不可用或无法满足遏制时限时，方可激活授权；动作必须必要、合比例且为最窄安全选项。批准门限为同一 `(tenant_id, policy_domain)` 内至少两名互异、已认证的人类 Break-Glass Approver，均不得为请求者，且每位列明审批人都必须提供有效签名证明（禁止单人例外）；激活与使用必须受单次绑定及 `<= 900` 秒 TTL 限制。常规、计划内、便利性、测试或非紧急工作必须走常规授权，严禁激活 Break-Glass。类型化事件证据、`reason.incident_ref`、法定人数、角色、签名证明或 TTL 缺失/不确定时必须拒绝激活。
- **审计义务 Fail-Closed：** 任何受保护动作或披露之前，必须（MUST）先不可变地写入并确认持久化审计记录；记录须绑定完整结构化 `reason`（包括类型化 `reason.incident_ref`、`reason.reason_code` 与 `reason.explanation`）、授权摘要、请求者、精确操作/资源/范围、全部审批人身份及签名证明、`PermissionEpoch`、`ForgetFence` 校验上下文、Nonce 与过期时间。`reason.incident_ref` 必须绑定进该不可变执行前审计记录。审计不可用、写入失败、持久化结果不确定或无法证明不可变性时必须拒绝执行；异步、尽力而为、易失或事后审计均不可替代。最终 CAS 后续拒绝时可保留该不可变拒绝尝试记录，但不得产生任何受保护效果。
- **最小权限 / 禁止通配符范围边界：** `scope_set` 必须（MUST）是有限、非空、显式枚举且唯一的精确 `(resource, operation)` 对，并与授权中的 `resource`、`operation` 完全一致；禁止 `*`、`**`、glob/前缀模式、`all`、隐式默认值以及任何通配符或间接扩张。该授权仅允许该精确操作对执行一次、消费一个 Nonce，且不得委派；更广泛工作必须走常规授权或另行审批的授权。

- **第一层授权摘要（`BreakGlassGrantSigningPayloadV1`）：** 使用 **RFC 8785 JCS（UTF-8）** 序列化全部授权边界字段（`schema_version="BreakGlassGrantSigningPayloadV1"`、`grant_ref`、`tenant_id`、`policy_domain`、`principal`、`operation`、`resource`、`audience`、排序去重后的 `scope_set`、`permission_epoch`、`revocation_handle`、`nonce`、完整结构化 `reason` 对象（包括必需的类型化 `reason.incident_ref`、`reason.reason_code` 与 `reason.explanation`）、`approvers`（须在按 `(issuer_id, security_domain, principal_id)` 排序前显式拒绝任何重复的 `(issuer_id, security_domain, principal_id)` 三元组，即便附加/描述性元数据不同亦须 fail-closed 拒绝，严禁静默去重或将单一审批人重复计入法定人数）、`issued_at_secs`、`expires_at_secs`、排序去重后的 `obligations`；排除 `approver_attestations`），计算 `canonical_grant_digest = SHA-256("aimba.break_glass.grant.v1\x00" || JCS_UTF8(payload))`。`reason.incident_ref` 因而必须作为 `reason` 的组成部分进入序列化并由 `canonical_grant_digest` 作密码学绑定；缺失或多余字段必须（MUST）fail-closed。
- **第二层审批证明摘要（`ApproverAttestationSigningPayloadV1`）：** 每位审批人必须（MUST）使用已注册未撤销密钥对 `SHA-256("aimba.break_glass.attestation.v1\x00" || JCS_UTF8(payload))` 签名，载荷包含 `schema_version="ApproverAttestationSigningPayloadV1"`、`canonical_grant_digest`、`approver_id`、`approver_key_id`、`algorithm_version`、`role_claim_ref` 与 `signed_at_secs`（排除签名本身）。每个 `approver_id` 必须（MUST）无歧义解析为其规范 `(issuer_id, security_domain, principal_id)` 三元组；核验必须（MUST）基于该规范三元组强制执行 `approvers` <-> `approver_attestations` 严格 1 对 1 绑定，重复、未列明审批人或密钥/元数据篡改必须（MUST）以 `SIGNATURE_INVALID`（`BREAK_GLASS_APPROVER_UNVERIFIED`）fail-closed。

## 3. 确定性 10 步 Fail-Closed 校验顺序与原子 CAS 线性化


每次受保护 Break-Glass 操作必须（MUST）按严格顺序执行全部 10 项校验，并作为单一原子提交/披露线性化操作的输入；首个失败项必须（MUST）fail-closed 中止：

1. **系统状态优先级：** 若类型化系统状态为 `RESTORE_FENCED` 或 `QUARANTINED` 则拒绝（`STALE_FENCE` / `BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`、`BREAK_GLASS_BLOCKED_BY_QUARANTINE`）。
2. **ForgetFence 不可绕过：** 若目标资源或其任一受覆盖血缘处于 Owner D 活跃 `ForgetFence` 保护下则拒绝（`FORGOTTEN_TOMBSTONE` / `BREAK_GLASS_FORGET_FENCE_DENIED`）；该项必须严格先于 Authority/HWM 校验。
3. **授权机构与 HWM 连续性：** 若策略授权机构不可用、HWM 断序/`uncertain` 或无法核验其权威连续性令牌则拒绝（`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_AUTHORITY_UNCERTAIN`）。
4. **租户与策略域隔离：** 要求 `tenant_id` 与 `policy_domain` 精确匹配（`SCOPE_DENIED` / `BREAK_GLASS_TENANT_MISMATCH`、`BREAK_GLASS_DOMAIN_MISMATCH`）。
5. **生命周期与新鲜度：** 要求 `0 < expires_at_secs - issued_at_secs <= 900`、`issued_at_secs <= now_secs < expires_at_secs` 且时钟偏差在界内（`GRANT_INVALID` / `BREAK_GLASS_INVALID_LIFETIME`、`BREAK_GLASS_NOT_YET_VALID`、`BREAK_GLASS_EXPIRED`）。
6. **原因与强制义务：** 要求关联事件的原因说明至少含 16 个非空白字符，并具备全部四项强制义务（包括执行前 `Audit`）（`GRANT_INVALID` / `BREAK_GLASS_INVALID_REASON`、`BREAK_GLASS_MISSING_OBLIGATION`）。
7. **审批人法定人数、角色与证明：** 在排序或法定人数计数之前，显式拒绝 `approvers` 中任何重复的规范 `(issuer_id, security_domain, principal_id)` 三元组（即便附加/描述性元数据不同亦然），防止单一审批人重复计入法定人数（`GRANT_INVALID` / `BREAK_GLASS_APPROVER_QUORUM_FAILED`）。核验至少两名按 `(issuer_id, security_domain, principal_id)` 互异且非 `principal` 的活跃人类审批人在 `(tenant_id, policy_domain)` 持有 Break-Glass Approver 角色且两层 JCS 签名有效（`SIGNATURE_INVALID` / `BREAK_GLASS_APPROVER_UNVERIFIED`；`AUTH_FAILED` / `BREAK_GLASS_APPROVER_ROLE_DENIED`；`GRANT_INVALID` / `BREAK_GLASS_APPROVER_QUORUM_FAILED`）。
8. **Epoch、窗口内撤销与审批人级联：** 核验 `revocation_handle` 未撤销、当前 `permission_epoch` 有效且全部审批人持续适格（`GRANT_INVALID` / `BREAK_GLASS_REVOKED`、`BREAK_GLASS_APPROVER_REVOKED`、`BREAK_GLASS_EPOCH_STALE`）。
9. **精确绑定与禁止委派：** 核验 `principal`、`operation`、`resource`、`audience` 与单元素 `scope_set` 精确一致；拒绝 `delegate`、通配符扩张及常规自动化（`SCOPE_DENIED` / `BREAK_GLASS_BINDING_MISMATCH`；`GRANT_INVALID` / `BREAK_GLASS_DELEGATION_FORBIDDEN`）。
10. **最终原子 CAS、Steps 1–9 重验、Nonce 消费与防 TOCTOU：** 在最终提交/外部披露线性化点，单一原子条件操作必须（MUST）针对已校验快照重新核验 Steps 1–9 的全部前置条件以防止 TOCTOU 竞态——显式涵盖类型化 `RESTORE_FENCED`/`QUARANTINED` 系统状态（Step 1）、Owner D `ForgetFence`（Step 2）、Authority/HWM 连续性（Step 3）、租户/策略域隔离与精确单动作绑定/禁止委派不变量（Steps 4 与 9）、可信当前时间 `issued_at_secs <= now_secs < expires_at_secs`（Step 5）、不可变执行前 `Audit` 持久化确认与强制义务（Step 6）、互异审批人法定人数与签名证明有效性（Step 7），以及未撤销的 `revocation_handle`、当前 `PermissionEpoch` 与全部审批人持续适格性（Step 8）。该线性化点必须原子要求可信且可确定的 `now_secs` 满足 `issued_at_secs <= now_secs < expires_at_secs`；若可信当前时间不可用或不确定，或 `now_secs >= expires_at_secs`，必须以 `GRANT_INVALID` / `BREAK_GLASS_EXPIRED` fail-closed 拒绝（若 `now_secs < issued_at_secs`，则以 `GRANT_INVALID` / `BREAK_GLASS_NOT_YET_VALID` 拒绝），产生零受保护变更/披露，且严禁消费 Nonce。仅当 Steps 1–9 的全部前置条件、状态、版本、Fence 与 TTL 比较均成功时，操作才可原子消费 `(tenant_id, policy_domain, grant_ref, nonce)` 并提交/披露唯一获准动作。任何其他 Steps 1–9 漂移、授权不可用或不确定、Fence 生效、撤销/审批人级联失效或比较失败，均同样必须拒绝，且不得产生受保护变更/披露或消费 Nonce。重复 Nonce 必须拒绝（`IDEMPOTENCY_CONFLICT` / `BREAK_GLASS_NONCE_REPLAYED`）；防重放状态不确定必须拒绝（`GRANT_REVOCATION_UNAVAILABLE` / `BREAK_GLASS_REPLAY_STATE_UNCERTAIN`）。

## 4. 状态机、审批人级联与优先级矩阵

- **不可逆终态：** `ISSUED` -> `ACTIVE` -> 终态 `{CONSUMED, REVOKED_MID_WINDOW, INVALIDATED_BY_APPROVER, EXPIRED}`。进入终态的授权绝不得（MUST NEVER）重新激活；后续紧急动作需重新签发新 `grant_ref`、双人证明与新 `nonce`。
- **审批人级联：** 任一审批人被撤销、停权或降级均推进 `PermissionEpoch`，并在 15 分钟窗口内即时将授权转为 `INVALIDATED_BY_APPROVER`。
- **严格优先级：** `RESTORE_FENCED` > `QUARANTINED` > Owner D `ForgetFence` > 授权机构/HWM 可用性 > 有效单次 Break-Glass 授权；ForgetFence 必须严格先于 Authority/HWM。

## 5. `#3116` 目标错误码对齐与负面测试向量（`BG-V01..BG-V18`）

**待决外部依赖（`#3116`）：** 开放 Issue `#3116`（`OPEN`，当前版本尚未合入 `01-system-architecture/system-architecture-specification.md`）负责目标 27 符号跨模块错误码表。因此，本契约**不**宣称已通过已合入 `#3116` 注册表的符合性验证；本契约不新增顶层错误码，仅给出 21 个域内 `BREAK_GLASS_*` 审计 `reason_code` 的暂定 1 对 1 目标映射，待 `#3116` 合入时最终对账：

| 向量编号 | 对抗 / 故障场景 | 预期 `#3116` `error_code`（`reason_code`） |
|---|---|---|
| `BG-V01` / `BG-V02` | 无有效签名的伪造 `PrincipalRef` / 审批人缺少活跃角色 | `SIGNATURE_INVALID`（`BREAK_GLASS_APPROVER_UNVERIFIED`） / `AUTH_FAILED`（`BREAK_GLASS_APPROVER_ROLE_DENIED`） |
| `BG-V03` / `BG-V04` | 窗口内授权被撤销 / 窗口内审批人被撤销或降级 | `GRANT_INVALID`（`BREAK_GLASS_REVOKED`） / `GRANT_INVALID`（`BREAK_GLASS_APPROVER_REVOKED`） |
| `BG-V05` / `BG-V06` | 单次 `nonce` 重放 / 防重放存储不可用或状态不确定 | `IDEMPOTENCY_CONFLICT`（`BREAK_GLASS_NONCE_REPLAYED`） / `GRANT_REVOCATION_UNAVAILABLE`（`BREAK_GLASS_REPLAY_STATE_UNCERTAIN`） |
| `BG-V07` / `BG-V08` | 存储处于 `RESTORE_FENCED` 或 `QUARANTINED` / 目标受 `ForgetFence` 覆盖 | `STALE_FENCE`（`BREAK_GLASS_BLOCKED_BY_RESTORE_FENCE`、`BREAK_GLASS_BLOCKED_BY_QUARANTINE`） / `FORGOTTEN_TOMBSTONE`（`BREAK_GLASS_FORGET_FENCE_DENIED`） |
| `BG-V09` / `BG-V10` | 租户不匹配、Epoch 过期或 HWM 不确定 / 缺失强制义务 | `SCOPE_DENIED`（`BREAK_GLASS_TENANT_MISMATCH`） / `GRANT_INVALID`（`BREAK_GLASS_EPOCH_STALE`、`BREAK_GLASS_MISSING_OBLIGATION`） / `GRANT_REVOCATION_UNAVAILABLE`（`BREAK_GLASS_AUTHORITY_UNCERTAIN`） |
| `BG-V11`–`BG-V14` | 签后字段篡改、跨租户或跨资源移植、1 对 1 审批人绑定破坏 | `SIGNATURE_INVALID`（`BREAK_GLASS_APPROVER_UNVERIFIED`） |
| `BG-V15`–`BG-V17` | 签后证明元数据篡改（`signed_at_secs`、`role_claim_ref` 或 `algorithm_version`） | `SIGNATURE_INVALID`（`BREAK_GLASS_APPROVER_UNVERIFIED`） |
| `BG-V18` | 最终提交/外部披露 CAS 前 Steps 1–9 任一前置条件（`RESTORE_FENCED`/`QUARANTINED`、`ForgetFence`、Authority/HWM、`PermissionEpoch`、窗口内撤销/审批人级联或 TTL）漂移 | `CAS_CONFLICT_ABORT`（或对应漂移的 Step 1–9 `#3116` 错误码：`STALE_FENCE` / `FORGOTTEN_TOMBSTONE` / `GRANT_REVOCATION_UNAVAILABLE` / `GRANT_INVALID`，并保留其域内 `BREAK_GLASS_*` `reason_code`）；原子比较失败且零受保护变更/披露、Nonce 不消费 |

## 6. LIFO 回滚与非目标

- **LIFO 回滚：** 仅限 `09-security-governance` 与 `docs/{en,zh-CN}/09-security-governance` 下的 3 份三语契约文件及 `14-ai-development/work-items/AID-2027-162/` 下的 3 份工作项文件（共 6 个文件）的纯架构文档增量；回滚即可无损恢复原状态，不影响实现或关键路径。
- **非目标：** 不修改 Rust 代码（`crates/**`）、不触碰 `scope-and-revocation-policy.md` §15、`principal-actor-and-authorization-contract.md` 或 `09-security-governance/README.md`（上述三份既有文档的挂载同步明确拆分为 `#3259` 合入后的下游独立 PR）、不触碰 `partial-scope-projection-addendum.md`（归入 `#3123` 独立拆包）、不触碰 `14-ai-development/work-items/INDEX.md`。
