---
language: zh-CN
source_revision: 02728aa402d5c189494c320c181c14acd7ef9e44
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-467/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3770 (SEC20-03) 阶段一候选架构契约；待 Owner 裁定与运行时验证。"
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
    canonical_scope: "scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_keywords:
      - "sec20-03"
      - "scope-dag"
      - "ancestor-deny"
      - "ttl-ratification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
---

# Scope DAG 穷举祖先拒绝上限、发射前过滤与 D/I 联合 TTL 批准契约

- 责任人：Owner I（主责，安全/鉴权/隔离）；Owner B/D/F（跨域联合评审）
- 状态：**CANDIDATE（阶段一架构契约）** — 追踪 Issue `#3770`（`SEC20-03`）；不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/forget-anti-rollback-recovery-addendum.md`、`09-security-governance/principal-actor-and-authorization-contract.md`。

## 1. 范围、非重叠边界与基线锚点

本阶段一纯架构契约在基线 `origin/release/2026-12-11 @ 88ec0983d`（源自 `origin/release/2026-12-10 @ acf223d17`，含 `3f63f546a` / `#3463`；不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`）上补齐 Issue `#3770` 的 `SEC20-03` 规范缺口。契约严格维持 24 条规范不变量（`I-01`–`I-24`，禁止新增 `I-25`），不修改运行时代码（`rust-impl-out-of-scope`）或与并发打开 PR 冲突的上游文件（向 `scope-and-revocation-policy.md` 与 `forget-anti-rollback-recovery-addendum.md` 回链的阶段二集成待并发 PR 收敛后执行）。

- **非重叠边界**：不重复 SEC12-02（全局遗忘派生清单与 `GlobalCompletionEnvelope_v2`）。本契约仅聚焦 Scope DAG 穷举祖先拒绝闭包求值、防存在性与防时序侧信道泄露的发射前/排序前图鉴权过滤，以及防数据复活的墓碑与备份 TTL 不等式密码学认证 D/I 联合批准。

### 1.1 精确基线缺口锚点

- `09-security-governance/scope-and-revocation-policy.md`（L90–96）：确立 §2.1 发射前过滤（含禁止通过计数、排序效应、错误细节与时序侧信道推断不可访问端点）与 §2.2 `DAG-TT-07` 祖先 `Deny` 上限（单路径与多父菱形 DAG 统一返回 `SCOPE_DENIED`），但缺少完整求值算法语义、环路/深度错误码及防存在性/时序侧信道契约。
- `09-security-governance/forget-anti-rollback-recovery-addendum.md`（L158–175）：`tombstone_retention_ttl > max_backup_retention_ttl` 仍处于 `Pending Joint D/I Ratification`，缺少可密码学验证的双签批准收据模式与恢复期违规阻断语义。
- `09-security-governance/principal-actor-and-authorization-contract.md`（`#security-trust-chain-verification-contract` 与 `#canonical-signed-payload-and-signature-envelope`）：定义阶段一七要素安全信任链验证矩阵（要素 1–7，含防重放保护）与 RFC 8785 JCS 规范签名载荷/签名信封契约（`protected`、`payload`、`signature`），D/I 批准信封 MUST 完整满足上述要求。

## 2. 防止的生产失效模式

1. **FM-01（菱形 DAG 在 `Allow` 处短路）**：求值器在某条父路径允许时即提前返回 `Allow`，绕过另一条祖先路径上的显式 `Deny`（违反 `DAG-TT-07`/`I-13`）。
2. **FM-02（环路或无界 DAG 遍历 DoS）**：循环作用域继承导致无限递归或无界栈/CPU 耗尽而未失败关闭。
3. **FM-03（排序后过滤、`filtered_count` 或时序侧信道）**：未授权节点影响排序得分，或通过 `filtered_count`、差异错误码或可观测求值时序差异泄露存在性（违反 `I-13` 与 `scope-and-revocation-policy.md` §2.1）。
4. **FM-04（备份恢复复活过期墓碑或未认证/重放 TTL 批准）**：在缺乏 D/I 联合 TTL 批准或接受未签名、非规范、重放或未验证的 D/I 批准信封的情况下恢复早于 `tombstone_retention_ttl` 的备份，导致已遗忘数据复活（违反 `I-20`）。

## 3. 规范级字段契约

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

求值器 MUST 强制执行 `EXHAUSTIVE_ANCESTOR_CLOSURE` 与 `short_circuit_on_allow: false`：即使菱形或多父 DAG 中某一条祖先路径返回 `Allow`，也 MUST 遍历全部祖先闭包，任意祖先 `Deny` MUST 裁定全局 `Deny`（对齐 AWS SCP / Cedar forbid-overrides）。

求值器 MUST 执行三色环检测（`WHITE`/`GRAY`/`BLACK`）与有界遍历（`max_dag_depth [TO_VALIDATE]`、`max_ancestor_nodes [TO_VALIDATE]`，遵循 `I-22`）；任何环路或超限均 MUST 失败关闭并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `evaluation_mode` | `EXHAUSTIVE_ANCESTOR_CLOSURE` | 固定值；求值器 MUST 遍历 `target_scope_id` 的完整祖先闭包。 |
| `short_circuit_on_allow` | `false` | 固定值；求值器 MUST NOT 在命中 `Allow` 路径时提前终止。 |
| `cycle_detection` | `THREE_COLOR_DFS` (`WHITE`/`GRAY`/`BLACK`) | 命中 `GRAY` 祖先边时 MUST 立即中止并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `max_dag_depth` | `u32 [TO_VALIDATE]` | 深度严格超限时 MUST 失败关闭并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `max_ancestor_nodes` | `u32 [TO_VALIDATE]` | 已访问祖先节点数严格超限时 MUST 失败关闭并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `internal_reason_code` | `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` / `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | 仅限内部审计原因码；直接点查询将祖先拒绝映射为 `SCOPE_DENIED`（`DAG-TT-07`），图发射前过滤按 §3.2 静默剔除。 |

### 3.2 `PreEmissionGraphAuthFilterContractV1`

过滤器 MUST 强制执行 `PRE_EXPANSION_AND_PRE_RANKING`：作用域过滤 MUST 在图邻接扩展、打分排序与上下文组装之前执行，并独立鉴权边、端点对象、展开的证据/溯源引用及派生聚合结果。

调用方 MUST NOT 能够通过 `filtered_count`、被拒节点 ID、排序偏移、差异错误码或可观测时序侧信道推断不可访问图节点或边的存在（`I-13`，严格继承 `scope-and-revocation-policy.md` §2.1）。对不存在目标与祖先被拒目标的求值延迟 MUST 在有界定常工作量或响应时序下界（`timing_normalization_budget_ms [TO_VALIDATE]`）内归一化。内部诊断计数仅 MAY 记录于调用方不可见的特权审计遥测中。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `filter_stage` | `PRE_EXPANSION_AND_PRE_RANKING` | 固定值；未授权节点与边 MUST 在扩展、排序或上下文组装前剔除。 |
| `expose_filtered_count` | `false` | 固定值；调用方响应与调用方可见日志 MUST NOT 包含 `filtered_count`。 |
| `expose_denied_ids` | `false` | 固定值；调用方响应 MUST NOT 包含被拒节点/边 ID 或祖先拒绝诊断信息。 |
| `caller_error_uniformity` | `OPAQUE_NOT_FOUND_OR_EMPTY` | 固定值；不存在目标与未授权目标 MUST 产生不可区分的调用方响应。 |
| `timing_side_channel_mitigation` | `BOUNDED_CONSTANT_WORK_OR_NORMALIZED_FLOOR` (`timing_normalization_budget_ms [TO_VALIDATE]`) | 固定值；图过滤 MUST NOT 通过提前退出或错误路径时序差异泄露不可访问端点的存在性。 |

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

防复活不等式 MUST 采用带溢出检查的 `u64` 运算（`checked_add`）成立：`tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`，其中 `clock_skew_margin_sec > 0 [TO_VALIDATE]` 且 `gc_batch_margin_sec > 0 [TO_VALIDATE]`（遵循 `I-22`），从而严格保证 `tombstone_retention_ttl_sec > max_backup_retention_ttl_sec`（`forget-anti-rollback-recovery-addendum.md` L162）。余量求和发生算术溢出或任何非正/无界 TTL 均 MUST 失败关闭并返回 `ERR_TTL_INEQUALITY_VIOLATION`。

双密码学认证批准信封（`owner_d_ratification_envelope` 与 `owner_i_ratification_envelope`，绑定当前生效的 `effective_version` 与规范 `policy_digest_sha256`）MUST 严格遵循 RFC 8785 JCS 规范签名载荷与签名信封契约（`principal-actor-and-authorization-contract.md` `#canonical-signed-payload-and-signature-envelope`）：每个信封 MUST 仅包含 `protected`、`payload` 与 `signature` 三个无填充规范 base64url 字符串（拒绝重复/未知字段及非规范编码）；`protected` MUST 为 JCS 规范化 JSON 且仅包含 `alg`、`kid`、`typ: "AIMBA-TRUST-CHAIN"` 与 `v: 1`；签名输入 MUST 为 `ASCII "AIMBA-SIGNED-PAYLOAD" || 0x00 || u32_be(len(protected_jcs)) || protected_jcs || u64_be(len(payload_jcs)) || payload_jcs`，并采用 `alg` 对应的唯一已注册规范签名输出编码。

两个信封均 MUST 通过 `#security-trust-chain-verification-contract` 的全部七要素验证（要素 1–7）：（1）终止于生效信任锚的信任根验证，（2）身份-授权绑定（`signer_principal_id` 绑定互异的 `Owner D` / `Owner I` 角色、`issuer_id`、`audience`、`action`、`scope_ref`），（3）密钥版本与算法版本控制（处于有效期或有界宽限期内的 `kid`/`key_version`、白名单 `alg`、禁止降级），（4）吊销与旧密钥处理（在当前吊销状态与 `PermissionEpoch` 下未吊销；吊销立即覆盖宽限期），（5）证据时效窗口（`signed_at_utc`、`not_before_utc`、`expires_at_utc` 相对可信时间处于配置的最大龄期与未来偏移界限内），（6）防重放保护（两阶段生命周期：每个信封绑定 `issuer_id`/`signer_principal_id`/`audience`/`action`/`effective_version` 的唯一 `ratification_nonce`，MUST 在联合批准收据准入并持久化至权威持久化批准注册表时原子校验并仅消费一次，拒绝重复或并发重放注册以及防重放状态不可用；后续恢复或快照导入尝试——包括重复恢复与中断恢复后的重试——MUST NOT 再次消费注册 `ratification_nonce`，而 MUST 在恢复线性化点失败关闭地重新校验已注册收据的生效 `effective_version`、信任锚/密钥/吊销状态、有效期与 TTL 不等式），以及（7）验证服务可用性与失败关闭门禁（信任/密钥/吊销/防重放服务超时、不可达、过期或不确定 MUST 拒绝）。仅数学签名有效 MUST NOT 视为充分条件；缺失、单方或 `effective_version` 不匹配的收据 MUST 返回 `ERR_TTL_RATIFICATION_PENDING`，而任何规范化、签名、信任链、时效性、防重放或验证可用性失败均 MUST 失败关闭并返回 `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`（`I-20`）。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `ratification_id` | `string`（不可变 UUID/ID） | D/I 联合批准收据的唯一标识。 |
| `effective_version` | `string` | 双信封绑定的当前生效策略版本；不匹配 MUST 返回 `ERR_TTL_RATIFICATION_PENDING`。 |
| `tombstone_retention_ttl_sec` | `u64`（`> 0`） | 有限正值墓碑保留期；零值/缺失/无界 MUST 返回 `ERR_TTL_INEQUALITY_VIOLATION`。 |
| `max_backup_retention_ttl_sec` | `u64`（`> 0`） | 有限正值备份保留上限；零值/缺失/无界 MUST 返回 `ERR_TTL_INEQUALITY_VIOLATION`。 |
| `clock_skew_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | 正值时钟偏移安全余量（`I-22`）；采用 `checked_add` 求和。 |
| `gc_batch_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | 正值墓碑 GC/压缩批次余量（`I-22`）；采用 `checked_add` 求和。 |
| `policy_digest_sha256` | `hex64` | RFC 8785 JCS 规范 TTL 策略载荷（含 `ratification_id`、`effective_version`、TTL 字段与域/租户范围）的 SHA-256 摘要。 |
| `owner_d_ratification_envelope` | `CanonicalTrustChainEnvelopeV1`（`{protected, payload, signature}`） | 强制 `Owner D` JCS 签名信封（`protected`：`alg`、`kid`、`typ: "AIMBA-TRUST-CHAIN"`、`v: 1`；`payload`：`signer_principal_id`、`owner_role: "OWNER_D"`、`issuer_id`、`trust_anchor_version`、`key_version`、`audience`、`action`、`scope_ref`、`policy_digest_sha256`、`effective_version`、`ratification_nonce`、`signed_at_utc`、`not_before_utc`、`expires_at_utc`）；缺失 MUST 返回 `ERR_TTL_RATIFICATION_PENDING`，任何要素 1–7 或规范信封失败 MUST 返回 `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`。 |
| `owner_i_ratification_envelope` | `CanonicalTrustChainEnvelopeV1`（`{protected, payload, signature}`） | 强制 `Owner I` JCS 签名信封（`owner_role: "OWNER_I"`，与 `Owner D` 互异的 `signer_principal_id` 及互异 `ratification_nonce`，采用相同规范信封与要素 1–7 模式）；缺失 MUST 返回 `ERR_TTL_RATIFICATION_PENDING`，任何要素 1–7 或规范信封失败 MUST 返回 `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`。 |

## 4. 失败关闭错误码与可证伪验收门禁

| 错误码 | 边界 | 触发条件 |
| --- | --- | --- |
| `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | 求值器 / 直接与图查询 | 检测到环路（`GRAY` 边）或超出 `max_dag_depth` / `max_ancestor_nodes`。 |
| `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` | 内部求值审计 | Scope DAG 任意祖先路径存在显式 `Deny`；对外映射为 `SCOPE_DENIED`（`DAG-TT-07`）或静默过滤（§3.2）。 |
| `ERR_TTL_INEQUALITY_VIOLATION` | 恢复 / 快照导入 | TTL 非正/无界、`u64` 余量求和溢出，或 `tombstone_retention_ttl_sec < max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`。 |
| `ERR_TTL_RATIFICATION_PENDING` | 恢复 / 快照导入 | 缺失、单方或 `effective_version` 不匹配的 `Owner D` / `Owner I` 联合批准收据。 |
| `ERR_TTL_RATIFICATION_SIGNATURE_INVALID` | 批准注册与恢复 / 快照导入 | RFC 8785 JCS 规范信封校验失败或要素 1–7 任一信任链检查失败：注册阶段包含不受信任锚点、Owner 角色不匹配、未知/已吊销/过期密钥、禁用或非规范算法编码、载荷摘要不匹配、过期/未来时间戳、`ratification_nonce` 重复或并发重放注册及信任/密钥/吊销/防重放服务不可用；恢复/快照导入阶段包含针对已注册收据的实时信任锚/密钥/吊销/过期校验失败或验证服务不可用（合法重复恢复不重复消费注册 nonce）。 |

1. **`GATE-SEC20-03-01`**：在一条父路径 `Allow` 且另一条祖先路径 `Deny` 的菱形 DAG 中，求值器 100% 裁定 `Deny`（验证 `short_circuit_on_allow: false` 与 `DAG-TT-07`）。
2. **`GATE-SEC20-03-02`**：注入含环或超深/超节点数 DAG 时，100% 失败关闭并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。
3. **`GATE-SEC20-03-03`**：未授权节点在图扩展与排序前被剔除，调用方响应及调用方可见日志零 `filtered_count`、零被拒 ID 且零差异错误码泄露；在相同调用方权限的隔离热缓存与冷缓存夹具下，针对不存在端点与祖先被拒端点的双样本分布检验（Mann-Whitney U / Kolmogorov-Smirnov，显著性水平 `alpha [TO_VALIDATE]`，样本量 `N >= timing_min_samples [TO_VALIDATE]`）MUST 在 `timing_normalization_budget_ms [TO_VALIDATE]` 内通过且中位数与 p95 延迟差 `<= timing_max_delta_ms [TO_VALIDATE]`。
4. **`GATE-SEC20-03-04`**：防复活不等式边界向量 100% 生效：`tombstone = backup + clock_margin + gc_margin - 1` 拒绝并返回 `ERR_TTL_INEQUALITY_VIOLATION`；精确边界（`==`）与边界加一（`+ 1`）仅在全部 D/I 批准与签名校验通过时放行；余量求和 `u64` 溢出或非正/无界 TTL 失败关闭并返回 `ERR_TTL_INEQUALITY_VIOLATION`。
5. **`GATE-SEC20-03-05`**：缺失/单方/版本不匹配的 D/I 批准返回 `ERR_TTL_RATIFICATION_PENDING`；非规范 JCS/base64url 信封、未知/重复信封字段、非法 `typ`/`v`、非注册签名编码、不受信任锚点、错误/相同 Owner 主体、已吊销/过期密钥、禁用算法、摘要不匹配、过期/未来时间戳、`ratification_nonce` 重复或并发重放注册或信任/密钥/吊销/防重放服务不可用 100% 失败关闭并返回 `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`；首次注册原子持久化收据，后续重复恢复或中断/失败恢复后的重试基于已注册生效收据放行而不重复消费注册 nonce，同时在实时吊销、过期、版本或 TTL 不等式检查失败时仍失败关闭。
6. **`GATE-SEC20-03-06`**：Root、EN、ZH-CN 规范、RFC 2119 动词、错误码与 `[TO_VALIDATE]` 标记达成 100% 对齐（`I-23`/`I-24`）。

## 5. 外部权威参考

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
