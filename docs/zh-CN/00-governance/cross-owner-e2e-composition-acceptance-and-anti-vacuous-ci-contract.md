---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3633 (PG6-05)：跨 Owner E2E 组合验收包、防 CI 空过证明与分阶段晋升状态机契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3633（PG6-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "三方签收与 SHA 绑定的 CrossOwnerAcceptanceBundleV1、含金丝雀缺陷注入的防 CI 空过证明与飘移自动失效分阶段晋升状态机"
    canonical_scope_id: "security-governance/cross-owner-e2e-acceptance-anti-vacuous-ci"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "anti-vacuous-ci"
      - "staged-graduation"
      - "pg6-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    en: "docs/en/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    zh-CN: null
  steward: "Owner A（主责：发布治理）、Owner B–I"
---

- 源规范：[根级完整规范文档](../../../00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- 源文件版本：7266069b58c3d882f55a6e6937fc29ece6edb2f5
- 英文对应：[Cross-Owner E2E Composition Acceptance Bundle, Anti-Vacuous CI Proof, and Staged Graduation Contract](../../en/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3633` / `PG6-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 0. 范围、非目标与委托边界

### 0.1 三类结构性痛点

本契约针对三类可独立证伪的治理缺陷：

1. **仅凭规范晋升与单边签收。** `DEC-01..09`、`HC-01..08`、`E2E-COMP-01..09` 不得仅因规范存在或单方签字而成为 `VERIFIED`。验收必须绑定精确提交、受影响规范 blob、证据、生产方、消费方及独立治理仲裁方。
2. **CI 空过。** 若测试未执行、路径过滤绕过必需任务、缓存结果回放、缺少负向/崩溃向量，或门禁未能检出刻意注入的金丝雀缺陷，则绿色状态不构成证据。
3. **提交飘移后的陈旧证据。** 当目标提交、tree digest、受影响规范 blob 或证据时效窗口变化时，签名与证据不再证明当前状态。既有验收状态必须失效，不得静默沿用。

### 0.2 两阶段文档边界

- **Stage 1（本次变更；仅三个独立文件）：** 本根规范及其 1:1 英文和简体中文镜像。Stage 1 定义架构、Schema、状态转换、错误及可证伪门禁，不实现运行时行为。
- **Stage 2（重叠工作合入后再添加最小反向链接）：**
  - `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md`
  - `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`
  - `00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md`
  Stage 2 仅增加最小且不冲突的反向链接，不属于本次 Stage-1 文件集。

### 0.3 明确排除项与委托边界

- 审批过期及 DM-14 委托 `PG4-01`；Layer-12 ADR 闭环委托 `PG4-05`；校准审批委托 `PG5-05`。本契约不复制或覆盖这些权威范围。
- 本规范不授权修改 `crates/**`、运行时实现、CI workflow 实现、数据库变更或发布列车干预。
- 保留 DEC-12 Gate A / Gate B 分离。Gate A 决策成功不代表 Gate B 证据已验收；两者均不能替代本契约要求的生产方、消费方及仲裁方独立检查。
- 保留六条正交状态轴；不得把审批、证据验证、使用、修改、替代及归档状态合并为单一状态。本契约的晋升状态是额外决策轴，不替代原有六轴。
- 仅绑定 `I-05`、`I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。`I-22` 管理显式 `[TO_VALIDATE]` 阈值登记；`I-23`、`I-24` 管理双语一致性。**严禁引入、推断或将 `I-25` 作为别名。**

### 0.4 规范用语与 Fail-Closed 原则

`MUST`、`MUST NOT`、`SHALL` 均为规范性要求。未知字段、身份格式错误、证据缺失或陈旧、Owner 归属不明确、证明无法验证及签收不完整均必须 Fail-Closed。解析器或消费者不得把缺失/未知数据转换为成功、零风险或默认同意。`[TO_VALIDATE]` 表示尚未校准批准的候选阈值；在 `I-22` 完成批准前不具权威效力。

## 1. `CrossOwnerAcceptanceBundleV1`

### 1.1 用途与字段级 Schema

该 Bundle 是跨 Owner 验收的不可变、提交固定（commit-pinned）封套。哈希前必须规范化序列化；重复键、重复 ID、未知 Owner token 或角色分配歧义均无效。

| 字段 | 类型 / 约束 | 规范含义 |
|---|---|---|
| `bundle_version` | 字符串；必须为 `CrossOwnerAcceptanceBundleV1` | Schema 版本标识；不支持的版本 Fail-Closed。 |
| `bundle_id` | 非空稳定标识符 | Bundle 唯一身份；仅同一逻辑验收重试时复用。 |
| `decision_ids` | 非空、无重复字符串数组 | 覆盖适用的 `DEC-01..09`、`HC-01..08`、`E2E-COMP-01..09`；不得遗漏必需项或包含未知项。 |
| `target_commit_sha` | `^[0-9a-f]{40}$` | 精确 40 位小写十六进制 Git commit SHA；缩写、大写、tag、branch 或可移动引用均无效。 |
| `git_tree_digest_sha256` | `^[0-9a-f]{64}$` | 目标提交对应规范 Git tree 身份的 SHA-256 摘要；必须重新计算并匹配。 |
| `affected_spec_blobs` | 非空 `{path, blob_sha}` 数组 | 每份受影响规范均绑定精确 Git blob SHA；重复路径或非 40 位 blob ID 无效。 |
| `invariant_bindings` | 无重复不变量 ID 数组 | 允许集合仅为 `I-05`、`I-10`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`；`I-25` 及未知 ID 均失败。 |
| `ci_proof` | `AntiVacuousCiProofPredicateV1` 对象 | 必须满足第 2 节所有谓词，并绑定相同目标提交。 |
| `signoffs` | 含 `producer_owners`、`consumer_owners`、`governance_arbiter` 的对象 | 三种独立验收职能；见第 1.2 节。 |
| `issue_close_guard` | `{issue, all_linked_items_verified, stale_evidence_count}` 对象 | 对 `#1212`，仅当所有关联条目均为 `VERIFIED` 且陈旧证据数严格为零时允许关闭。 |

### 1.2 三方签收记录 Schema（`SignoffRecordV1`）与身份规则

- `signoffs.producer_owners` 与 `signoffs.consumer_owners` 必须为非空 `SignoffRecordV1` 对象数组；`signoffs.governance_arbiter` 必须为单个 `SignoffRecordV1` 对象，且其 `owner_role` 为 `Owner A`、`signoff_role` 为 `governance_arbiter`。
- **严格三方两两互斥**：每个 `owner_role` 仅允许 `Owner A` 至 `Owner I`（禁止别名、自由文本姓名、未知 Owner 和 `ABSTAIN`）。三种职能必须两两互斥：`producer_owners ∩ consumer_owners = ∅`、`Owner A ∉ producer_owners` 且 `Owner A ∉ consumer_owners`。任何角色重叠（含 `Owner A` 兼任生产方或消费方）均以 `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` 失败关闭。
- **可机器验证的 `SignoffRecordV1` Schema**：

| 字段 | 类型 / 约束 | 规范含义 |
|---|---|---|
| `owner_role` | 枚举 `Owner A`..`Owner I` | 规范责任 Owner；`governance_arbiter` 必须为 `Owner A` 且严禁出现在生产/消费集合中。 |
| `signoff_role` | 枚举 `producer \| consumer \| governance_arbiter` | 必须与 `signoffs` 中的所属槽位一致。 |
| `decision` | 枚举 `ACCEPT \| REJECT` | 严禁 `ABSTAIN`（`ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT`）；`REJECT` 触发 `BLOCKED`。 |
| `signed_at_utc` | RFC 3339 UTC 时间戳 | 签收方声明时间；不得单独作为时序依据，且必须在允许时钟偏差内与 `timestamp_attestation` 一致。 |
| `timestamp_attestation` | RFC 3161 TSA 令牌或签名透明日志包含证明（外层旁挂字段，不纳入 `jcs_bytes`） | 签名后针对 `SHA-256(base64_decode(signature_value))` 生成并锚定于 `trust_root_id` 的独立可验证时间戳，用于无循环依赖地确立权威签收时序并防止倒签。 |
| `target_commit_sha` | `^[0-9a-f]{40}$` | 必须与 Bundle 的 `target_commit_sha` 精确一致。 |
| `git_tree_digest_sha256` | `^[0-9a-f]{64}$` | 必须与 Bundle 的 `git_tree_digest_sha256` 精确一致。 |
| `affected_spec_blobs_digest_sha256` | `^[0-9a-f]{64}$` | 对按路径规范排序后的 `affected_spec_blobs` 计算的 SHA-256；不可跨修改转用。 |
| `ci_proof_digest_sha256` | `^[0-9a-f]{64}$` | 对 `ci_proof` 按 RFC 8785（JCS）规范序列化计算的 SHA-256；防止签收后替换证明对象。 |
| `bundle_content_digest_sha256` | `^[0-9a-f]{64}$` | 对剔除 `signoffs` 后的完整 `CrossOwnerAcceptanceBundleV1` 按 RFC 8785（JCS）规范序列化计算的 SHA-256（绑定 `bundle_version`、`bundle_id`、`decision_ids`、`target_commit_sha`、`git_tree_digest_sha256`、`affected_spec_blobs`、`invariant_bindings`、`ci_proof` 与 `issue_close_guard`）。 |
| `signer_identity` | 非空主体/密钥 URI | 在治理信任根中绑定至对应 `owner_role` 的可信密码学密钥或已验证身份。 |
| `trust_root_id` / `trust_root_digest_sha256` | 非空版本化 URI + `^[0-9a-f]{64}$` | 固定版本的治理信任根标识与 SHA-256 摘要，定义权威 `owner_role -> signer_identity` 密钥映射、受信任 RFC 3161 TSA 证书链/公钥、受信任透明日志 `{log_id, log_public_key, checkpoint_policy}`，以及用于认证吊销快照（`revocation_epoch`、`issued_at_utc`、`next_update_utc`）的信任根签名密钥。 |
| `envelope_format` | 枚举 `DSSE-v1` | 强制使用 Dead Simple Signing Envelope v1 封套（`payloadType = "application/vnd.amba.pg6-05.signoff+json"`）。 |
| `signature_alg` | 枚举 `Ed25519 \| ECDSA-P256-SHA256` | 已批准的非对称密码学签名算法（RFC 8032 纯 Ed25519 配 SHA-512，或 P-256 上 ECDSA 配 SHA-256）；`none` 或未签名记录失败关闭。 |
| `signature_value` | 非空规范标准 Base64（RFC 4648 §4，严格填充，禁止空白与非规范尾位）DSSE-v1 签名 | 对 DSSE-v1 预认证编码 `PAE("application/vnd.amba.pg6-05.signoff+json", jcs_bytes)` 计算签名，其中 `jcs_bytes` 为 `{domain_context: "amba.pg6-05.signoff.v1", bundle_id, owner_role, signoff_role, decision, signed_at_utc, target_commit_sha, git_tree_digest_sha256, affected_spec_blobs_digest_sha256, ci_proof_digest_sha256, bundle_content_digest_sha256, trust_root_id, trust_root_digest_sha256}` 的 RFC 8785（JCS）UTF-8 序列化字节。 |

- **签名验真与信任根生命周期（Fail-Closed）**：验证器必须解析 `trust_root_id` 并校验其摘要匹配 `trust_root_digest_sha256`，依据 `trust_root_id` 中固定的 TSA/透明日志信任锚校验绑定于 `signature_value` 的 `timestamp_attestation` 以确立权威签收时间（对 RFC 3161 TSA 令牌：校验 CMS 签名、含 `id-kp-timeStamping` EKU 的固定 TSA X.509 证书链、TSA 未吊销状态及 `TSTInfo.messageImprint == SHA-256(base64_decode(signature_value))`；对透明日志证明：依据固定 `log_id`/`log_public_key` 校验签名 checkpoint、针对 `SHA-256(base64_decode(signature_value))` 的 Merkle 包含证明及只增不减的 checkpoint 一致性；严禁仅凭签收方自报的 `signed_at_utc` 判定时序）；获取并验证由信任根签名的当前吊销快照，校验其签名、新鲜度（`now_utc <= next_update_utc`）与依持久化防回滚单信任根高水位线 `min_revocation_epoch` 强制校验的严格单调 `revocation_epoch`（自固定信任根基线轮次初始化，每次接受更高轮次时原子持久化，多副本验证器通过权威单调存储或多数派同步，重启后状态缺失、损坏或不可读均失败关闭，且信任根轮换必须以显式签名链式衔接继任基线轮次、禁止静默清零；未签名、过期或回滚快照均失败关闭）：晋升前发生的任何密钥泄露或即时吊销均追溯失效该签收；计划内密钥轮换或到期仅在独立验证的 `timestamp_attestation` 早于轮换截止时间且密钥未被标记泄露时允许历史签收；确认 `signer_identity` 绑定至 `owner_role`，依 RFC 8785（JCS）重算 `ci_proof_digest_sha256` 与 `bundle_content_digest_sha256`，并将 `signature_value` 按标准 Base64（RFC 4648 §4）解码后，依 `signature_alg` 对精确 DSSE-v1 `PAE(...)` 字节校验签名。不可信、已轮换出或已吊销密钥、无效签名或任一 commit/tree/blob/proof/bundle 摘要失配均失败关闭（`ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` / `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`）。
- 缺失、重复、冲突、撤销、过期或未签名的签收均阻断晋升。不得把法定人数、沉默、`ABSTAIN` 或生产方单方声明解释为验收。

### 1.3 Issue 关闭守卫

`issue_close_guard.issue` 必须指向 `#1212`。只有当每个关联决策、硬约束及 E2E 组合条目均针对相同且当前的固定值处于 `VERIFIED`，`all_linked_items_verified` 才能为 true；`stale_evidence_count` 必须严格等于零。任何关联项未验证、证据陈旧或固定值不一致时，关闭请求必须触发 `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE`。

## 2. `AntiVacuousCiProofPredicateV1`

### 2.1 证明封套与字段级 Schema

证明必须封装在带签名的 DSSE-v1 + in-toto Attestation Statement v1（`_type = "https://in-toto.io/Statement/v1"`、`predicateType = "https://slsa.dev/verification_summary/v1"`）中，并承载符合规范的 SLSA Verification Summary Attestation（VSA）v1 `predicate`（`verifier.id`、`timeVerified`、`resourceUri`、`policy{uri, digest}`、`verificationResult`、`verifiedLevels` 及 URI 限定扩展字段 `"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"`）。截图、裸 Job URL、workflow 结论字符串、测试计划或仅有规范文件均不满足要求。所有布尔字段必须绑定可信独立验证者签名的真实执行与金丝雀证据摘要。

| 字段 | 类型 / 约束 | 规范含义 |
|---|---|---|
| `proof_version` | 字符串；必须为 `AntiVacuousCiProofPredicateV1` | Predicate Schema 标识。 |
| `attestation_format` | SLSA VSA v1 + in-toto Statement v1 | 可机器验证的 Statement 与 Predicate 来源。 |
| `subject_commit_sha` | `^[0-9a-f]{40}$` | 必须等于 Bundle 的 `target_commit_sha`；不匹配即陈旧。 |
| `ci_run_id` / `ci_run_attempt` | 非空运行 ID + 整数 `>= 1` | 绑定至 `subject_commit_sha` 的不可变 CI 运行身份与尝试次序。 |
| `verifier_id` | 非空可信验证者 URI | 消费方策略信任的独立 VSA 验证者身份；不可信或自声明验证者失败关闭。 |
| `verifier_trust_root_id` / `verifier_trust_root_digest_sha256` | 非空版本化 URI + `^[0-9a-f]{64}$` | 固定版本的独立验证者信任根标识与 SHA-256 摘要，定义权威 `verifier_id -> verifier_signer_identity` 密钥/证书链映射、受信任 RFC 3161 TSA 证书链/公钥、受信任透明日志 `{log_id, log_public_key, checkpoint_policy}`，以及用于认证吊销快照（`revocation_epoch`、`issued_at_utc`、`next_update_utc`）的信任根签名密钥（严格独立于 Owner 签收信任根）。 |
| `verifier_signer_identity` | 非空密钥 ID / 工作负载 URI | 在验证者信任根中绑定至 `verifier_id` 的可信密码学密钥标识或已验证工作负载证书链。 |
| `envelope_format` | 枚举 `DSSE-v1` | 强制使用 Dead Simple Signing Envelope v1 封套（`payloadType = "application/vnd.in-toto+json"`）封装 UTF-8 in-toto Statement v1 载荷。 |
| `signature_alg` | 枚举 `Ed25519 \| ECDSA-P256-SHA256` | 已批准的非对称密码学签名算法（RFC 8032 纯 Ed25519 配 SHA-512，或 P-256 上 ECDSA 配 SHA-256）；`none` 或未签名 Statement 失败关闭。 |
| `signature_value` | 非空规范标准 Base64（RFC 4648 §4，严格填充，禁止空白与非规范尾位）DSSE-v1 签名 | 对 DSSE-v1 预认证编码 `PAE("application/vnd.in-toto+json", statement_bytes)` 计算签名，其中 `statement_bytes` 为精确 UTF-8 in-toto Statement v1 JSON，绑定 `subject`（`subject_commit_sha`）、`predicateType` 与 `predicate`（严格排除外层 DSSE 封套/旁挂字段 `envelope_format`、`signature_alg`、`signature_value` 与 `proof_timestamp_attestation`，并包含 `policy_digest_sha256`、`test_execution_log_digest_sha256`、`canary_defect_patch_digest_sha256` 与 `canary_detection_log_digest_sha256`）。 |
| `policy_uri` / `policy_digest_sha256` | URI + `^[0-9a-f]{64}$` | 用于求值 `verificationResult = "PASSED"` 的固定验证策略 URI 与 SHA-256 摘要。 |
| `test_execution_log_digest_sha256` | `^[0-9a-f]{64}$` | 支撑 `executed_test_count`、`skipped_test_count` 及向量配额的原始测试日志 SHA-256 摘要。 |
| `fresh_execution_attestation` | 布尔值；必须为 `true` | 证明针对该 subject 的新执行，而非复制报告。 |
| `cache_replay_detected` | 布尔值；必须为 `false` | 任何作为唯一证明的回放均使本次运行无效。 |
| `path_filter_bypass_detected` | 布尔值；必须为 `false` | 必需测试套件不得被路径或条件过滤跳过。 |
| `executed_test_count` | 整数；`>= 1` | 本次证明运行中实际执行的测试数。 |
| `skipped_test_count` | 整数；`== 0` `[TO_VALIDATE]` | 候选零跳过阈值；未校准前，非零值不得视为通过。 |
| `negative_vector_count` | 整数；`>= min_negative_vector_quota` | 已执行负向/对抗向量数。 |
| `min_negative_vector_quota` | 整数；`3` `[TO_VALIDATE]` | 候选负向向量下限；必须依 `I-22` 校准。 |
| `crash_vector_count` | 整数；`>= min_crash_vector_quota` | 已执行崩溃/故障向量数。 |
| `min_crash_vector_quota` | 整数；`2` `[TO_VALIDATE]` | 候选崩溃向量下限；必须依 `I-22` 校准。 |
| `canary_defect_injected` | 布尔值；必须为 `true` | 在验证路径中刻意注入已知且受控的缺陷。 |
| `canary_detected` | 布尔值；必须为 `true` | 必需门禁实际检测并拒绝注入缺陷。 |
| `canary_defect_id` / `canary_defect_patch_digest_sha256` | 非空 ID + `^[0-9a-f]{64}$` | 被注入金丝雀缺陷的唯一标识与补丁 SHA-256，防止未经验证的布尔自声明。 |
| `canary_run_id` / `canary_detection_log_digest_sha256` | 非空运行 ID + `^[0-9a-f]{64}$` | 隔离金丝雀 CI 运行身份与检出失败日志 SHA-256，证明门禁实际捕获并拒绝该缺陷。 |
| `evidence_generated_at_utc` | RFC 3339 UTC 时间戳 | 验证者声明生成时间；必须与 `proof_timestamp_attestation` 一致，且不得单独确立时序。 |
| `proof_timestamp_attestation` | RFC 3161 TSA 令牌或签名透明日志包含证明（外层旁挂字段，不纳入 `statement_bytes`） | 在阶段 A 完成 DSSE 签名后于阶段 B 针对 `SHA-256(base64_decode(signature_value))` 生成并锚定于 `verifier_trust_root_id` 的独立可验证时间戳；严格排除在 `statement_bytes` 之外以消除循环签名依赖。 |
| `max_evidence_age_hours` | 整数；`72` `[TO_VALIDATE]` | 候选证据最大时效，以验证时刻计算。 |

- **规范 DSSE-v1 / in-toto Statement v1 / SLSA VSA v1 线缆格式与 Schema 一致性（Fail-Closed）**：外层证明包、`dsse_envelope` 及 URI 限定 AMBA 证明扩展对象（`"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"`）必须严格遵守封闭 Schema（`additionalProperties: false`；任何未知、缺失、重复或类型不匹配的字段均以 `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE` 失败关闭）；in-toto Statement v1 外壳与 SLSA VSA v1 `predicate` 对象均遵循各自上游规范的前向兼容解析规则（严格校验全部必填标准字段及 URI 限定 AMBA 扩展字段，忽略未识别的可选/未来扩展字段，不以未知字段拒绝）：
  - **外层证明包与 DSSE-v1 封套**：`{ "envelope_format": "DSSE-v1", "signature_alg": "Ed25519" | "ECDSA-P256-SHA256", "dsse_envelope": { "payloadType": "application/vnd.in-toto+json", "payload": "<statement_bytes 的规范 RFC 4648 §4 Base64>", "signatures": [{ "keyid": "<verifier_signer_identity>", "sig": "<signature_value>" }] }, "proof_timestamp_attestation": <外层旁挂字段> }`。`dsse_envelope.signatures` 必须恰好包含 1 条记录（`keyid == verifier_signer_identity`、`sig == signature_value`），`signature_alg` 必须与信任根中该 `keyid` 绑定的密钥算法一致，且 `base64_decode(dsse_envelope.payload)` 必须等于 `statement_bytes`。
  - **in-toto Statement v1（`statement_bytes`，UTF-8 JSON）**：`{ "_type": "https://in-toto.io/Statement/v1", "subject": [{ "name": "git+https://github.com/oahcom/AiMemoryBrainArchitecture@<subject_commit_sha>", "digest": { "gitCommit": "<subject_commit_sha>" } }], "predicateType": "https://slsa.dev/verification_summary/v1", "predicate": { ... } }`。`subject` 必须恰好包含 1 条记录，其 `name` 后缀与 `digest.gitCommit` 均等于 40 位十六进制 `subject_commit_sha`（`== target_commit_sha`）。
  - **SLSA VSA v1 `predicate` 与字段映射**：必须包含 VSA v1 必填字段 `verifier: { "id": "<verifier_id>" }`、`timeVerified: "<evidence_generated_at_utc>"`（RFC 3339 UTC）、`resourceUri: "git+https://github.com/oahcom/AiMemoryBrainArchitecture"`、`policy: { "uri": "<policy_uri>", "digest": { "sha256": "<policy_digest_sha256>" } }`、`verificationResult: "PASSED" | "FAILED"`（验收要求严格为 `"PASSED"`）、`verifiedLevels`（非空字符串数组，必须包含 `"AMBA_ANTI_VACUOUS_CI_V1"`，缺失必需等级失败关闭）以及 URI 限定生产者扩展字段 `"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"`（严格封闭对象，`additionalProperties: false`，承载其余全部 `AntiVacuousCiProofPredicateV1` 字段：`proof_version`、`attestation_format`、`subject_commit_sha`、`ci_run_id`、`ci_run_attempt`、`verifier_trust_root_id`、`verifier_trust_root_digest_sha256`、`test_execution_log_digest_sha256`、`fresh_execution_attestation`、`cache_replay_detected`、`path_filter_bypass_detected`、`executed_test_count`、`skipped_test_count`、`negative_vector_count`、`min_negative_vector_quota`、`crash_vector_count`、`min_crash_vector_quota`、`canary_defect_injected`、`canary_detected`、`canary_defect_id`、`canary_defect_patch_digest_sha256`、`canary_run_id`、`canary_detection_log_digest_sha256`、`max_evidence_age_hours`）。
- **证明验真与验证者信任根生命周期（Fail-Closed）**：验证器必须独立于 Owner 签收解析 `verifier_trust_root_id` 并校验其 SHA-256 摘要匹配 `verifier_trust_root_digest_sha256`；依据 `verifier_trust_root_id` 中固定的 TSA/透明日志信任锚校验绑定于 `signature_value` 的 `proof_timestamp_attestation` 以确立权威签名时间（校验 RFC 3161 CMS 签名、含 `id-kp-timeStamping` EKU 的固定 TSA X.509 证书链、TSA 未吊销状态及 `TSTInfo.messageImprint == SHA-256(base64_decode(signature_value))`；或校验固定 `log_id`/`log_public_key` 签名 checkpoint、针对 `SHA-256(base64_decode(signature_value))` 的 Merkle 包含证明及只增不减的 checkpoint 一致性；严禁仅凭 `evidence_generated_at_utc` 判定时序）；获取并验证由验证者信任根签名的当前吊销快照（校验签名、`now_utc <= next_update_utc` 新鲜度及依持久化防回滚单信任根高水位线 `min_revocation_epoch` 强制校验的严格单调 `revocation_epoch`（自固定验证者信任根基线初始化，跨重启原子持久化并跨多副本验证器同步，状态缺失或损坏即失败关闭，且信任根轮换必须以显式签名链式衔接继任基线轮次、禁止静默清零））并在验证时刻据此认证 `verifier_id` 与 `verifier_signer_identity`（含任何 X.509 证书链）：晋升前发生的任何泄露或即时吊销均追溯失效该证明；计划内轮换或到期仅在 `proof_timestamp_attestation` 早于截止时间且密钥未泄露时允许历史证明；将 `signature_value` 按标准 Base64（RFC 4648 §4）解码并依 `signature_alg` 对精确 `PAE("application/vnd.in-toto+json", statement_bytes)` 字节验签；同时确认 `statement_bytes` 解析为有效 in-toto Statement v1，其 `subject` 匹配 `subject_commit_sha` 且 `predicate` 匹配全部待签名 `AntiVacuousCiProofPredicateV1` 谓词字段（排除外层封套/旁挂字段 `envelope_format`、`signature_alg`、`signature_value` 与 `proof_timestamp_attestation`）与证据摘要（`policy_digest_sha256`、`test_execution_log_digest_sha256`、`canary_defect_patch_digest_sha256`、`canary_detection_log_digest_sha256`）。不可信、已轮换出或已吊销的验证者密钥/证书、无效 DSSE 签名或任一 subject/predicate/证据摘要失配均失败关闭（`ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE` / `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`）。

### 2.2 谓词求值

仅当证明可验证、subject 等于 Bundle 目标提交、执行为新鲜执行、缓存回放和路径过滤绕过均为 false、至少执行一个测试、跳过数满足当前经 `I-22` 批准的阈值、负向及崩溃数达到登记配额、两个 canary 布尔值均为 true，且证据年龄未超过批准上限时，谓词才为 true。字段缺失、矛盾或来源不可信一律为 false。workflow 显示成功本身绝不足以证明通过。

### 2.3 新鲜度与回放抵抗

验证器必须依据待验收仓库状态重新计算 commit/tree/spec 固定值。subject 为父提交、兄弟提交、缩写 SHA 或与 Bundle 不同的提交时必须拒绝。重用制品可保留审计，但不得计为新鲜执行。证据年龄依据可信 UTC 时间计算；时钟歧义或时间戳缺失属于失败，不构成豁免。

## 3. `StagedDecisionGraduationStateMachineV1`

### 3.1 状态与允许转换

正常路径严格线性：`OPEN -> SPEC_READY -> EVIDENCE_SUBMITTED -> PRODUCER_SIGNED -> CONSUMER_SIGNED -> VERIFIED`。异常状态为 `BLOCKED` 与 `INVALIDATED_ON_DRIFT`。

| 起始状态 | 目标状态 | 必需守卫 |
|---|---|---|
| `OPEN` | `SPEC_READY` | 必需规范集存在且可解析；所有受影响 blob 路径和 SHA 均已登记。 |
| `SPEC_READY` | `EVIDENCE_SUBMITTED` | 附加完整、新鲜的 `AntiVacuousCiProofPredicateV1`，并固定到目标 commit/tree。 |
| `EVIDENCE_SUBMITTED` | `PRODUCER_SIGNED` | 每位生产方 Owner 对精确证据及固定值签名；不得兼任消费方自签。 |
| `PRODUCER_SIGNED` | `CONSUMER_SIGNED` | 互斥的消费方 Owner 独立验证所有谓词，并对相同固定值签名。 |
| `CONSUMER_SIGNED` | `VERIFIED` | Owner A（与 `producer_owners`、`consumer_owners` 均严格互斥）仲裁三方角色分离、密码学签收、不变量闭环、Issue 关闭守卫、新鲜度及 commit/tree/blob 未变化。 |
| 任意非终态 | `BLOCKED` | 必需制品缺失、谓词失败、Owner 冲突或存在明确审查挂起。 |
| `SPEC_READY`、`EVIDENCE_SUBMITTED`、`PRODUCER_SIGNED`、`CONSUMER_SIGNED` 或 `VERIFIED` | `INVALIDATED_ON_DRIFT` | Commit SHA、tree digest、任一受影响规范 blob 或证据时效发生变化/过期。 |
| `BLOCKED` | 先前有效阶段 | 仅在阻断原因修复且重新执行重入阶段的全部守卫后允许。 |
| `INVALIDATED_ON_DRIFT` | `SPEC_READY` | 重新计算所有固定值并重启证据/签名流程；旧签名不可复用。 |

### 3.2 禁止转换与回退语义

禁止 `SPEC_READY -> VERIFIED`。任何转换不得跳过证据提交、生产方签收、消费方签收或 Owner A 仲裁。生产方不能推进消费方阶段；消费方不能豁免仲裁方；仲裁方不能伪造缺失的生产/消费证据。CI 绿色或 Issue 已关闭均不产生隐式状态转换。

`target_commit_sha`、`git_tree_digest_sha256`、任一 `affected_spec_blobs` 条目变化，或证据超过批准时效上限时，必须自动使当前验收失效。状态变为 `INVALIDATED_ON_DRIFT`；所有派生签收及 Issue 关闭资格均撤销。只有重新计算完整受影响规范集合及固定值后，才可从 `SPEC_READY` 重入，随后重新生成证据并取得三种职能的全新签名。历史证明仅供审计，永远不能作为当前证明。

## 4. 标准 Fail-Closed 错误码

| 错误码 | 触发条件 | 必需行为 |
|---|---|---|
| `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE` | 仅提交规范，未提供有效防空过 CI 证明。 | 拒绝晋升；不得进入 `VERIFIED`。 |
| `ERR_ACCEPT_E2E_VACUOUS_ZERO_TESTS` | `executed_test_count == 0` 或无法验证任何测试执行。 | 拒绝证明并标记门禁失败。 |
| `ERR_ACCEPT_E2E_STALE_COMMIT_SHA` | Subject SHA、tree/blob 固定值或证据时效与当前目标不符。 | 使所有受影响签收状态失效。 |
| `ERR_ACCEPT_E2E_CACHE_REPLAY_FORBIDDEN` | 检测到缓存回放或路径过滤绕过，或无法排除。 | 拒绝证明；要求重新完整执行。 |
| `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` | 生产/消费/仲裁角色缺失、重叠或未独立签名。 | 阻断转换；不得推定法定人数。 |
| `ERR_ACCEPT_E2E_MISSING_NEGATIVE_QUOTA` | 负向或崩溃向量数低于登记配额。 | 拒绝证明并要求执行缺失向量。 |
| `ERR_ACCEPT_E2E_CANARY_UNCAUGHT` | 未注入金丝雀缺陷，或门禁未能检出。 | 拒绝证明；门禁有效性尚未得到证明。 |
| `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT` | 未知 Owner、`ABSTAIN`、禁用的 `I-25` 或未知不变量绑定。 | 拒绝 Bundle 并保持 Fail-Closed。 |
| `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE` | 关联项未验证或证据陈旧时请求关闭 `#1212`。 | 拒绝关闭，直至所有关联项当前且为 `VERIFIED`。 |

## 5. 可证伪验收门禁与阈值登记

| 门禁 | 对抗输入 / 证伪方式 | 必需可观察结果 |
|---|---|---|
| `GATE-PG6-05-01` | 仅使用规范文档、不提供有效证明对象却尝试晋升 `VERIFIED`。 | 返回 `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE`；状态不得成为 `VERIFIED`。 |
| `GATE-PG6-05-02` | 注入零执行测试、缓存回放或路径过滤绕过。 | 零测试触发 `ERR_ACCEPT_E2E_VACUOUS_ZERO_TESTS`；回放/绕过触发 `ERR_ACCEPT_E2E_CACHE_REPLAY_FORBIDDEN`；不得绿色验收。 |
| `GATE-PG6-05-03` | 负向/崩溃计数低于配额，或注入的 canary 缺陷未被门禁检出。 | 触发 `ERR_ACCEPT_E2E_MISSING_NEGATIVE_QUOTA` 和/或 `ERR_ACCEPT_E2E_CANARY_UNCAUGHT`；拒绝证明。 |
| `GATE-PG6-05-04` | 缺少消费方或仲裁方签收、生产/消费角色重叠、将 `Owner A` 置于 `producer_owners` 或 `consumer_owners` 中、提供无效/不可信的 `SignoffRecordV1` 签名、或使用 `ABSTAIN`、未知 Owner 或 `I-25`。 | 触发 `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` 和/或 `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT`；禁止晋升。 |
| `GATE-PG6-05-05` | 签收后修改 commit/tree/blob、证据过期，或关联项未验证即关闭 `#1212`。 | 触发 `INVALIDATED_ON_DRIFT` 与 `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`；提前关闭触发 `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE`。 |
| `GATE-PG6-05-06` | 破坏 EN/zh-CN 对齐、遗漏必需不变量或校准前删除 `[TO_VALIDATE]`。 | 双语/Owner/不变量检查失败；所有未校准阈值必须依 `I-22` 显式登记。 |

### 5.1 `[TO_VALIDATE]` 阈值登记表（`I-22`）

| 阈值 | 候选值 | 校准义务 | 批准前处理 |
|---|---:|---|---|
| `skipped_test_count` | `0` | 验证所有必需套件均可执行且跳过计数来自本次证明运行。 | 非零或未知均 Fail-Closed；不得静默豁免。 |
| `min_negative_vector_quota` | `3` | 按适用威胁模型校准，并证明计数对应已执行且互不重复的向量。 | 3 为临时下限；既有更严格规则优先。 |
| `min_crash_vector_quota` | `2` | 校准崩溃/故障类别，确保每个向量均实际执行且有观察结果。 | 2 为临时下限；既有更严格规则优先。 |
| `max_evidence_age_hours` | `72` | 结合发布节奏、证据生成与可信 UTC 时钟校准新鲜度窗口。 | 72 小时为临时上限；既有更短规则优先。 |

只有在 `I-22` 下明确记录校准/批准后，阈值才具权威性；修改数字或删除 `[TO_VALIDATE]` 不等于批准。验证器必须采用已批准策略与候选值中更严格者。缺少校准证据时，必须显式保留未校准状态，不得声称阈值已完全验证。

## 6. 一手外部标准参考

- [SLSA Verification Summary Attestation (VSA) v1](https://slsa.dev/verification_summary/v1)（与 SLSA v1.1/v1.2 验证流程配合使用的稳定 VSA predicate URI）
- [SLSA v1.2 Source Requirements](https://slsa.dev/spec/v1.2/source-requirements)
- [in-toto Specification](https://github.com/in-toto/docs/blob/master/in-toto-spec.md)
- [in-toto Attestation Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md)
- [NIST SP 800-53 Rev. 5 (Update 1)](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
- [Google Testing Blog — Mutation Testing](https://testing.googleblog.com/2021/04/mutation-testing.html)
