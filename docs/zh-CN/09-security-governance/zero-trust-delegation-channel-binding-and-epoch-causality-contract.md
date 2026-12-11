---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: Architecture Governance（候选安全契约；待 Owner I/H/F/B 裁决；不声称运行时实现）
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
        - 'Issue #3332 (SEC12-04)；仅为候选架构契约，不声明已获规范批准'
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: 仅为候选架构契约；Owner 裁决与运行时红队执行均为 NOT RUN / RUNTIME_UNVERIFIED。
    usage_status: Active
    modification_status: Modified
    supersession:
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: zero-trust-delegation-channel-binding-and-epoch-causality-contract
    canonical_scope_id: security-governance/zero-trust-delegation-channel-binding-and-epoch-causality-contract
    canonical_scope_keywords:
      - zero-trust
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: 09-security-governance/zero-trust-delegation-channel-binding-and-epoch-causality-contract.md
---
源版本：`2c3195e5023c9a15314821dd0a85286dfedd45d4`
# 零信任委派、通道绑定、因果权限纪元与部分作用域不可区分契约（SEC12-04）
**状态**：`Draft` / `Non-Canonical` 候选规范（`Issue #3332` / `SEC12-04`）。 **Pure-Arch 边界**：纯架构规范契约。零运行时代码路径或构建产物修改，严格维持 24 条规范架构不变量（`I-01`–`I-24`）。
## 1. 目标、权威对齐与零碰撞范围
本契约旨在解决 Wave `SEC12-04`（`#3332`）识别的零信任身份委派、租户派生、传输通道绑定、防重放窗口不等式、权限纪元有界失步与部分作用域投影侧信道防御等规范层缺口： 1. **不变量与决策锚定**：锚定规范不变量 `I-13`（*独立作用域与多租户权限隔离*）、Fail-Closed 授权、`I-23`/`I-24`（双语一致）、`B-DEC-012`（解除零信任通道绑定写入举证阻塞）、`INT-P0-02`、`INT-P1-03`/`04` 与 `#1191`。严格保持 `I-01`–`I-24`。 ; 2. **密码学签名根对齐**：所有签名权威信封复用 `AIMBA-TRUST-CHAIN`（RFC 8785 JCS 规范化 + `Ed25519 | EcdsaP256Fixed`），与 `#3326` 及 `SEC12-05` 保持单一签名根统一。 ; 3. **零碰撞交付**：本独立附录严禁（MUST NOT）被解释为修改在途 PR 锁定的上游文件（`09-security-governance/security-and-identity-overview.md`、`09-security-governance/principal-actor-and-authorization-contract.md`、`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/partial-scope-projection-addendum.md`、`13-engineering-decisions/decision-register.md`）。上游双语修复与原地合入将在相关在途 PR（`#3054`、`#3123`、`#3251`、`#3352`、`#3360`）解锁后推进。 ; 4. **一手外部标准与论文依据**： ; NIST SP 800-207（*Zero Trust Architecture*）。 ; Google Zanzibar（*Google's Consistent, Global Authorization System*，USENIX ATC 2019：以 Zookie 因果一致性消除新敌人问题）。 ; SPIFFE ID 与 X.509-SVID 规范。 ; IETF RFC 8693（*OAuth 2.0 Token Exchange*）、IETF RFC 9396（*OAuth 2.0 Rich Authorization Requests / RAR*）与 IETF RFC 9449（*OAuth 2.0 Demonstrating Proof-of-Possession / DPoP*）。 ; OpenID Continuous Access Evaluation Profile（CAEP 1.0）。
## 2. 冻结 `PrincipalKind`、`ActorRef` 委派隔离与 `tenant_id` 双源解析
### 2.1 冻结 `PrincipalKind` 与 `ActorRef.authority_mode`
为消除因混淆委派（Delegation）与冒充（Impersonation）导致的 Confused Deputy 漏洞： 1. **冻结 `PrincipalKind` 枚举**：每个已认证 `Principal` 必须（MUST）携带限定于 `{HUMAN_USER, SERVICE_WORKLOAD, AGENT_INSTANCE, SYSTEM_GOVERNANCE}` 的 `PrincipalKind`。未识别取值必须（MUST）Fail-Closed 并返回 `IDENTITY_MISMATCH`。 ; 2. **`ActorRef` 授权模式**：每个 `ActorRef` 必须（MUST）显式声明 `authority_mode`： ; `DIRECT`：执行主体仅以其自身权限操作（`acting_for_ref == null` 或 `acting_for_ref == principal_ref`）。 ; `DELEGATED`：执行主体代表另一授权人操作，必须（MUST）同时满足： ; `acting_for_ref != principal_ref`； ; `delegation_chain_ref != null`，指向可密码学验证的 RFC 8693 / `AIMBA-TRUST-CHAIN` 委派授权链； ; 有效权限严格按三方交集计算：`EffectivePerms = Grantor ∩ Delegate ∩ DelegationGrant`。 ; `BREAK_GLASS_IMPERSONATION`：紧急冒充必须（MUST）具备双人独立审批（`approver_principal_ref != operator_principal_ref`）、有界过期时间及先审计后使用联动记录。 ; 3. **禁止隐式冒充**：任何声明 `acting_for_ref != principal_ref` 但未携带合法 `authority_mode == DELEGATED`（含有效 `delegation_chain_ref`）或已验证 `BREAK_GLASS_IMPERSONATION` 的请求，必须（MUST）以 `IDENTITY_MISMATCH` 拒绝。
### 2.2 消除 `tenant_id` 派生死锁
为解除非环境操作（租户策略更新、跨环境偏好、审计查询）因缺乏 `environment` 维度而陷入的派生死锁： 1. **权威主体租户绑定**：`tenant_id` 必须（MUST）直接派生自已认证 `Principal` 的权威租户绑定（`authenticated_principal.tenant_id`），绝不采信未认证请求载荷字符串。 ; 2. **环境维度双源交叉校验**：只要请求或目标资源声明了 `environment` 作用域维度，授权门禁必须（MUST）强制校验 `environment_scope.tenant_id == authenticated_principal.tenant_id`。 ; 3. **跨租户 Fail-Closed**：凡 `environment_scope.tenant_id` 与 `authenticated_principal.tenant_id` 不一致者，必须（MUST）Fail-Closed 并返回 `SCOPE_MISMATCH`，除非携带经双边租户策略验证的显式有界签名 `CrossTenantGrant`。
## 3. 零信任通道绑定（`cnf`）与防重放窗口不等式（解除 `B-DEC-012` 阻塞）
### 3.1 JCS 通道绑定来源签名（`cnf` + `target_op`）
所有携带 `AIMBA-TRUST-CHAIN` JCS 签名信封的写入或特权治理请求，必须（MUST）将签名绑定至活跃传输通道与目标操作： 1. **确认声明（`cnf`）**：JCS 受保护载荷必须（MUST）包含 `cnf`，取以下二者之一： ; `x5t#S256`：活跃 mTLS / X.509-SVID 客户端证书的 SHA-256 指纹；**或** ; `jkt`：活跃 RFC 9449 DPoP 证明密钥的 RFC 7638 JWK 指纹。 ; 2. **操作绑定（`target_op`）**：签名载荷必须（MUST）包含标识精确方法/端点的规范 `target_op`。 ; 3. **Fail-Closed 验签**：若提交的 `cnf` 指纹与当前传输凭证不匹配，或 `target_op` 与实际调用操作不匹配，门禁必须（MUST）Fail-Closed 并返回 `CHANNEL_BINDING_MISMATCH`。
### 3.2 `request_nonce` 与 `idempotency_key` 解耦及防重放不等式
1. **严格语义分离**： ; `request_nonce`：单次传输防重放令牌。每次网络传输尝试（含重试）必须（MUST）重新生成，若在重放保留窗口内重复出现则必须拒绝。 ; `idempotency_key`：业务层操作幂等去重键。同一逻辑操作的重试可以（MAY）复用该键，但每次网络重试均须携带全新 `request_nonce` 与全新通道绑定签名。 ; 2. **启动期强制防重放不等式**： ; 每个入口门禁在配置加载与运行时初始化阶段必须（MUST）校验： `replay_record_retention >= max_evidence_age + 2 * max_clock_skew` ; 任何违反该不等式的配置必须（MUST）在启动期 Fail-Closed（严禁（MUST NOT）在重放缓存窗口不足的状态下接收流量）。
## 4. 有界失步心跳与因果最小 `PermissionEpoch`（Zookie）
为消除静默分区下的无界盲窗与 Zanzibar“新敌人问题”，并统一 Phase 1 无状态门禁口径： 1. **签名纪元心跳（`epoch_heartbeat_expires_at`）**： ; 每个授权消费者必须（MUST）维护由权限权威刷新并签名的 `epoch_heartbeat_expires_at` 时间戳/租约。 ; 若心跳超期未续期（例如静默网络分区），消费者必须（MUST）立即转为 `uncertain` 状态，并 Fail-Closed 阻断所有受保护读写操作，直至验证到新的签名心跳。 ; 2. **因果最小纪元（`min_required_permission_epoch` / Zookie）**： ; 每个受保护 `MemoryVersion` 必须（MUST）持久化提交时刻生效的 `min_required_permission_epoch`。 ; 每个读取边界必须（MUST）强制校验： `consumer_applied_epoch >= object.min_required_permission_epoch` ; 持有旧 `PermissionEpoch` 的消费者严禁（MUST NOT）读取在更高纪元提交的对象（阻断撤权后的“新敌人”读取）。 ; 3. **Phase 1 无状态门禁统一**： ; Phase 1 必须（MUST）禁用跨请求授权决策缓存与未经在线复验的受保护检索缓存，消除租约缓存与 Phase 1 无状态授权门禁之间的口径冲突。高扇出推送撤权 SLA 保留为 Phase 2 能力。
## 5. `Partial-Scope Projection` 不可区分与域分离摘要契约
为封堵部分作用域投影上的存在性预言机与跨租户统计侧信道： 1. **空可见集合不可区分性（`|V| = 0`）**： ; 当调用方有效作用域对已存在的 `MemoryVersion` 产生零条可见 Claim（`|V| = 0`）时，系统必须（MUST）返回 `RESOURCE_NOT_FOUND`，且错误码、响应结构与字节级形态与查询不存在的 `MemoryVersion` ID 完全不可区分。 ; 2. **域分离 `projection_digest`**： ; 对非空可见 Claim 投影（`|V| > 0`），摘要必须（MUST）采用显式域分离与规范排序计算，以抵御集合差分与跨纪元碰撞： `projection_digest = H("AIMBA-PARTIAL-PROJECTION-V1" || 0x00 || scope_binding_fingerprint || permission_epoch || JCS(sorted(visible_claim_revision_refs)))` ; 3. **多租户统计与分页侧信道隔离**： ; 词法语料统计（`BM25`/`IDF`）必须（MUST）按 `tenant_id` 隔离。 ; 受作用域过滤的集合严禁（MUST NOT）暴露全局 `total_count` 与原始数值 `offset` 分页；分页必须（MUST）使用密码学绑定至 `(principal_ref, scope_binding_fingerprint, permission_epoch)` 的加密不透明游标。
## 6. 可证伪红队与 CI 验收门禁（`SEC12-04-G1`..`04`）
**验证状态**：`NOT RUN / RUNTIME_UNVERIFIED`（Pure-Arch 规范交付物；运行时测试执行归属 Phase 1 实现工作项）。 - (门禁 ID: `SEC12-04-G1` | 目标攻击 / 属性: 双语与审批真值治理 | 可证伪通过/失败断言: Root EN、`docs/en/` 与 `docs/zh-CN/` 镜像标题树 100% 同构、零重复节号、零双语双份拼接、零无审批依据的 `Approved` 声明或未来票据占位符。) ; (门禁 ID: `SEC12-04-G2` | 目标攻击 / 属性: Confused Deputy 与租户隔离 | 可证伪通过/失败断言: (a) 缺少 `delegation_chain_ref` 的 `DELEGATED` 请求 -> 拒绝（`IDENTITY_MISMATCH`）；(b) 省略 `environment` 但携带合法 `authenticated_principal.tenant_id` 的非环境操作 -> 通过；(c) 无 `CrossTenantGrant` 的跨租户 `environment_scope.tenant_id` 错配 -> 拒绝（`SCOPE_MISMATCH`）。) ; (门禁 ID: `SEC12-04-G3` | 目标攻击 / 属性: 通道绑定与重放窗口 | 可证伪通过/失败断言: (a) 将合法 Origin Signature 更换 mTLS/DPoP 通道或 `target_op` 转发 -> 拒绝（`CHANNEL_BINDING_MISMATCH`）；(b) 配置 `replay_record_retention < max_evidence_age + 2 * max_clock_skew` -> 启动期即 Fail-Closed。) ; (门禁 ID: `SEC12-04-G4` | 目标攻击 / 属性: 静默分区、新敌人与存在性预言机 | 可证伪通过/失败断言: (a) 停止 Epoch 心跳超过 `epoch_heartbeat_expires_at` -> 消费者转入 `uncertain` 并阻断受保护操作；(b) `consumer_applied_epoch < object.min_required_permission_epoch` 读取 -> 拒绝；(c) ` | C4: V | C5: = 0` 与不存在 ID 的响应在字节结构、Schema 与错误码上零差异（`RESOURCE_NOT_FOUND`）。)
