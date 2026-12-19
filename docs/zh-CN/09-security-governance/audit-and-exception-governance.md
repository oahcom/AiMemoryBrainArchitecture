---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/audit-and-exception-governance.md"
    en: "docs/en/09-security-governance/audit-and-exception-governance.md"
    zh-CN: null
---

# 审计与例外治理规范（Audit and Exception Governance）

- **范围与非声明**：针对 `#3146` 的候选架构规范（`PROPOSED` / `Draft`；父伞议题 `#1872`，交叉引用 `#2915`、`#3101`、`#3064`；由 `security-and-identity-overview.md` §8、`global-forget-target-inventory-and-completion-evidence.md` §11 与 `forget-retention-backup-and-erasure-policy.md` 引用）。规范防篡改审计证据、密钥生命周期与 `PolicyException` 风险接受；**不**声称已获 Owner 批准、规范化定稿或已在 `crates/**` 中实现强制执行。

## 1. 防篡改审计台账契约

所有安全关键决策——授权允许/拒绝、长期记忆特权写入（`TM-01`）、`PermissionEpoch` 演进（`DG-OPEN-01`）、静默恢复拒绝（`DG-OPEN-02`）、Forget 完成判定、密钥轮换/吊销及 `PolicyException` 生命周期事件——必须（MUST）产出仅追加的结构化审计记录：

| 字段 | 规范要求 |
|---|---|
| `event_id`、`recorded_at_utc` | 单调/唯一标识符与 UTC 时间戳 |
| `actor_ref`、`scope_ref` | 强类型 `ActorRef` / `ScopeRef`（禁止未校验原始字符串） |
| `permission_epoch` / `fence_generation` | 互不相交的强类型命名空间；不得（MUST NOT）跨域比较或混用 |
| `decision`、`reason_code` | 显式裁决（`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`）与机器可读原因码 |
| `canonical_digest`、`record_signature` | `canonical_digest = SHA-256(JCS(record_payload))`（基于 **RFC 8785 JCS UTF-16 码元排序**，输入为 §1 全部规范字段且排除 `canonical_digest` 与 `record_signature`）；`record_signature = Sign(signer_key, JCS({canonical_digest, sequence_number, previous_record_digest, signer_key_id, signer_key_version}))` |
| `sequence_number`、`previous_record_digest` | 严格连续的单台账序号与指向紧邻前序记录 `canonical_digest` 的 SHA-256 哈希链指针（序号 `0` 使用固定创世哨兵） |
| `signer_key_id`、`signer_key_version` | 签名时绑定至 Phase 1 `TrustedKey` 注册表中的 `ACTIVE` 密钥（见 `threat-model-and-adversarial-test-plan.md` §3）；历史审计验签仅依据 §1.1 接受正常 `RETIRED` 密钥 |
| `pii_redaction_invariant` | 严禁记录原始已遗忘记忆明文、凭据或未脱敏用户机密 |

### 1.1 台账完整性连续性与独立防回滚检查点

- **哈希链连续性与独立单调 Witness 检查点**：每条记录必须（MUST）绑定 `(sequence_number, previous_record_digest)` 构成连续哈希链（或等价 Merkle 仅追加日志）。签名检查点必须（MUST）以 RFC 8785 JCS 规范化 `checkpoint_payload = {checkpoint_seq, covered_ledger_sequence, ledger_root_digest, signed_at_utc, signer_key_id, signer_key_version}`（其中 `covered_ledger_sequence` 为 `ledger_root_digest` 覆盖的最高台账记录 `sequence_number`，随 `checkpoint_seq` 单调非递减）并附加 `checkpoint_signature = Sign(signer_key, JCS(checkpoint_payload))`（使用 `ACTIVE` Phase 1 `TrustedKey`，按 `threat-model-and-adversarial-test-plan.md` §3 校验 `algorithm_allowlist`、`key_version` 与 `revocation_status`），并同步锚定于主可变审计存储之外的独立 Witness（如 WORM/外部见证者），确保每个已提交台账头均已由 Witness 锚定（`covered_ledger_sequence >= sequence_number`）且无未锚定可变尾段。独立 Witness 必须（MUST）持久化严格单调递增的最高 `checkpoint_seq`，并拒绝任何非单调更新、`covered_ledger_sequence` 回退或同序号异根分叉（同一 `checkpoint_seq` 绑定不同 `ledger_root_digest` 或 `covered_ledger_sequence`）。
- **Fail-Closed 连续性与防回滚校验**：审计校验器必须（MUST）依据 Phase 1 `TrustedKey` 注册表（按 `threat-model-and-adversarial-test-plan.md` §3 校验 `algorithm_allowlist`、`key_version` 与 `revocation_status`）逐条校验每条记录的 `canonical_digest` 与 `record_signature`，并向独立 Witness 查询最新受信任检查点，同时严格区分正常轮换退役（`RETIRED`，未泄露）与安全吊销（`REVOKED`）：密钥退役必须（MUST）锚定经认证且防回滚的退役前 Witness 检查点（在 `retired_at <= not_after` 处同时记录 `retired_at_checkpoint_seq` 与 `retired_at_ledger_sequence = covered_ledger_sequence`），`RETIRED` 密钥仅对（a）`recorded_at_utc` 落于 `[not_before, retired_at)` 且 `sequence_number <= retired_at_ledger_sequence` 并可独立证明包含于该退役前 Witness 检查点（或 `checkpoint_seq <= retired_at_checkpoint_seq` 且在 `retired_at` 及更早的 Witness 检查点）的历史审计记录与（b）`signed_at_utc` 落于 `[not_before, retired_at)` 且 `checkpoint_seq <= retired_at_checkpoint_seq`（且 `covered_ledger_sequence <= retired_at_ledger_sequence`）的连续 Witness 链历史检查点保持验签有效，任何用于超切点记录（`sequence_number > retired_at_ledger_sequence`，含回填 `recorded_at_utc <= retired_at` 并插入后续检查点）、超切点检查点（`checkpoint_seq > retired_at_checkpoint_seq`，含回填 `signed_at_utc <= retired_at`）、超出 `[not_before, retired_at)` 或用于新签名的 `RETIRED` 密钥签名均必须（MUST）拒绝。校验器必须（MUST）对序号断层、记录删除、截断、重排、分叉/歧义、无效 `record_signature` 或 `checkpoint_signature`、未知/`REVOKED` 记录或检查点签名者、超窗或超切点 `RETIRED` 签名者、旧版有效签名检查点重放或根摘要不匹配 Fail-Closed 拒绝（`DENY_AUDIT_CONTINUITY_VIOLATION`）。

### 1.2 审计台账写入不可用（Fail-Closed 契约）

- **提交前落盘门禁（`AUDIT_UNAVAILABLE`）**：所有保护态 `ALLOW` 裁决、长期记忆特权写入（`TM-01`）、`PermissionEpoch` 演进（`DG-OPEN-01`）、正常密钥轮换（`ACTIVE`/`GRACE`/`RETIRED`）、Forget 完成声明以及 `PolicyException` 审批/激活，必须（MUST）在状态提交或返回成功前将经签名的审计记录持久化落盘至仅追加台账并同步推进独立 Witness 检查点（`covered_ledger_sequence >= sequence_number`）。若审计台账或独立 Witness 不可用、不可写或持久化校验失败，操作必须（MUST）以 `AUDIT_UNAVAILABLE` fail-closed 中止，不得（MUST NOT）提交未审计或未锚定状态，亦不得静默降级为尽力而为/纯内存日志。
- **严格保持 `DENY` 与紧急吊销不被阻塞**：审计台账写入不可用绝对不得（MUST NEVER）将 `DENY`（或 `UNKNOWN` / `Reopened`）裁决转为 `ALLOW`（或 `Confirmed` / `Completed`），且不得（MUST NOT）阻塞紧急安全吊销（`REVOKED`）。执行层必须（MUST）保持 `DENY` 拒绝结果不变；对于紧急 `REVOKED`，必须（MUST）立即在独立持久化 `TrustedKey` 安全控制权威中落盘单调吊销墓碑（在后续验签中立即执行 `DENY_KEY_REVOKED`，审计恢复后绝不恢复 `ACTIVE`）并将不可变签名吊销审计记录入队待对账，同时 fail-closed 上报 `AUDIT_UNAVAILABLE`。
- **有界重试与幂等边界**：瞬态审计写入失败可（MAY）在有界重试预算内按不可变 `(event_id, canonical_digest)` 键重试，确保幂等去重既不篡改签名载荷/时间戳，也不产生重复逻辑台账记录；一旦有界重试预算耗尽，调用方必须（MUST）以 `AUDIT_UNAVAILABLE` fail-closed 失败返回。

## 2. `PolicyException` 审计扩展与 Fail-Closed 生命周期

基线必填字段（精确操作/`TargetId`/`ScopeRef`/残留数据类别、未满足动作及技术不可行原因、原因码/法定依据与风险评估、类别审批矩阵、有效期/吊销条件、补偿控制及 `risk_owner`/`user_disclosure`）由 `global-forget-target-inventory-and-completion-evidence.md` §11 单源定义，本文原样继承不重复展开，仅补充审计台账密码学绑定与 fail-closed 生命周期约束：

- **审计台账扩展**：每条 `PolicyException` 绑定唯一不可变 `exception_id`、经密码学签名的审计记录及关联至仅追加审计台账（§1）的 RFC 8785 JCS `audit_evidence_digest`。禁止通配符目标；任一 §11 或审计字段缺失或格式非法均触发 fail-closed 失效并强制回退至 `Reopened`。
- **职责分离与有限边界**：`requester != independent_reviewer`；Owner I 单独不得（MUST NOT）接受法律/隐私风险。每条例外须具备 `effective_time`（`issued_at`）与有限 `hard_expiry`（`expires_at > issued_at`）；不得（MUST NOT）批准永久或无界例外。
- **最小状态机与到期/吊销原子重开（`I-FGT-10`）**：`Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`。一旦 `now_utc >= expires_at` 或记录 `Revoked`，`CompletedWithPolicyException` 必须（MUST）原子回退为 `Reopened`（`Pending` / `Unknown`），需重新获得技术确认或新审批并审计的例外。
- **严格不等价与互斥规则**：`PolicyException` 不得（MUST NOT）映射为技术 `Confirmed` 或 `PhysicallyErased`。`PhysicalErasureComplete` 与 `ApprovedRetentionException` 严格互斥（`XOR`）；后者仅可计入 `CompletedWithPolicyException`。不可变/WORM 备份在验证到期或加密擦除前维持 `BackupPending` 或已批 `PolicyException`；离线/`UNKNOWN`/`UNSUPPORTED` 的 H 适配器回执默认保持 `Unknown`，仅在独立审批并登记补偿控制后方可转入 `PolicyException`。

## 3. 密钥生命周期与 Break-Glass 治理

| 治理控制 | Phase 1 要求（`DECIDED` 边界） | Phase 2 边界（`CANDIDATE`） |
|---|---|---|
| 注册与算法固定 | 人工/配置管理 `TrustedKey` 注册表（`key_version`、`public_key_material`、`algorithm_allowlist`） | 自动化 KMS 与外部签发方联邦 |
| 轮换与宽限窗口 | 新签名与实时受保护请求授权使用 `ACTIVE` 密钥；未吊销旧密钥进入有限已注册 `GRACE`（按 `scope-and-revocation-policy.md` §16–§17、`principal-actor-and-authorization-contract.md` 要素 3–4 与 `#3220` A1 仅限离线历史归档/恢复回放验真——必须同时满足全部四项条件：（1）位于已注册轮换重叠宽限边界内、（2）具备经认证且完整性绑定的历史操作时间戳、（3）凭据签名的 `not_before`/`not_after` 区间覆盖该历史时间戳（且落于 `[not_before, grace_entered_at_utc)` 内）、（4）具备在进入 `GRACE` 时按 §1.1 锚定的独立见证 `pre-GRACE` 存在性证明（`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`，防止未吊销 `GRACE` 密钥倒签历史记录）——禁止用于新签名或实时受保护请求，且 `REVOKED` 严格优先于宽限），随后转为 `RETIRED`（在 `retired_at <= not_after` 处由经认证的退役前 Witness 检查点锚定，同时记录 `retired_at_checkpoint_seq` 与 `retired_at_ledger_sequence = covered_ledger_sequence`；仅限 §1.1 规定的 `sequence_number <= retired_at_ledger_sequence` 历史审计记录与 `checkpoint_seq <= retired_at_checkpoint_seq` 历史检查点在 `[not_before, retired_at)` 内验签，禁止新签名与实时凭据验签）；状态转换写入审计事件 | 多区域零停机自动轮换 |
| 密钥吊销 | 标记 `REVOKED`（泄露/紧急吊销，附 `revoked_at` 与原因）后立即失效（无视 `not_after`）并写入审计台账 | 实时联邦 CRL/OCSP 分发 |
| 紧急 Break-Glass | 有界 `expires_at`、双人审批、24 小时内事后审计；不得（MUST NOT）绕过 Forget 抑制或租户隔离 | 自动化 Break-Glass 工作流 |

## 4. 验收标准（`NOT RUN`）与责任 Owner

| 检查 ID | 验证目标 | 预期 Fail-Closed 结果 | 状态 |
|---|---|---|---|
| `AUD-EXC-01` | 提交缺失任一必填字段（`expires_at`、`risk_owner`、`compensating_controls`、`independent_reviewer`）的 `PolicyException` | Fail-closed 拒绝；操作保持 `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | 自批尝试（`requester == independent_reviewer`） | 拒绝（`DENY_SOD_VIOLATION`） | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` 到达 `expires_at`（`I-FGT-10`） | `CompletedWithPolicyException` 原子重开为 `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | 将 `ApprovedRetentionException` 目标标记为 `PhysicalErasureComplete` 或无条件 `Completed` | 拒绝（`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`） | `NOT RUN` |
| `AUD-EXC-05` | 适配器返回 `UNSUPPORTED` 或 `UNKNOWN` 且无有效 `PolicyException` | 目标保持 `Unknown`；阻断完成判定 | `NOT RUN` |
| `AUD-EXC-06` | 为 Forget / 吊销 / 拒绝产出审计记录 | 含 RFC 8785 JCS 摘要、`signer_key_id`、`key_version`，且零已遗忘明文/机密 | `NOT RUN` |
| `AUD-EXC-07` | 保护态 `ALLOW`、特权写入（`TM-01`）或 `PolicyException` 激活期间审计台账不可用 | 在状态提交前以 `AUDIT_UNAVAILABLE` fail-closed 中止；有界重试按不可变 `(event_id, canonical_digest)` 幂等去重 | `NOT RUN` |
| `AUD-EXC-08` | `DENY` 裁决期间或紧急密钥吊销（`REVOKED`）及随后验签期间审计台账不可用 | `DENY` 严格保持 `DENY`（不得（MUST NOT）转为 `ALLOW`）；紧急 `REVOKED` 在独立权威落盘单调墓碑并立即执行 `DENY_KEY_REVOKED`（恢复后绝不恢复 `ACTIVE`），将不可变签名吊销审计记录入队待对账，并 fail-closed 上报 `AUDIT_UNAVAILABLE` | `NOT RUN` |
| `AUD-EXC-09` | 正常轮换（`ACTIVE -> GRACE -> RETIRED`）后的历史审计验签对比篡改攻击（无效/未知/`REVOKED` 密钥签名、超切点 `RETIRED` 密钥伪造记录——即 `sequence_number > retired_at_ledger_sequence` 且回填 `recorded_at_utc <= retired_at`、或超切点 `RETIRED` 密钥伪造检查点——即 `checkpoint_seq > retired_at_checkpoint_seq` 且回填 `signed_at_utc <= retired_at`）、记录删除、已提交尾段/检查点后尾段截断、重排、分叉、旧版有效签名检查点重放或相同 `checkpoint_seq` 冲突根歧义 | 正常轮换 `RETIRED` 密钥签署的历史记录（`sequence_number <= retired_at_ledger_sequence`、`recorded_at_utc` 落于 `[not_before, retired_at)` 且证明包含于经认证退役前 Witness 检查点）与历史检查点（`checkpoint_seq <= retired_at_checkpoint_seq`、`covered_ledger_sequence <= retired_at_ledger_sequence`、`signed_at_utc` 落于 `[not_before, retired_at)`）通过校验；回填/超切点 `RETIRED` 密钥记录或检查点签名、`REVOKED`/未知/超窗或精确边界（`>= retired_at` 或 `>= not_after`）签名者、篡改、已提交尾段截断、哈希链/序号断裂、最新检查点防重放失败或根摘要不匹配均 Fail-Closed 拒绝（`DENY_AUDIT_CONTINUITY_VIOLATION`） | `NOT RUN` |

**责任 Owner**：审计与 `PolicyException` 策略 -> Owner I / Architecture Owner（`PROPOSED` / `Draft`）；审计签名与密钥吊销执行 -> `CRATES/memory-authorization`（`OPEN`，阻塞 `MO-2`）；法律保留/留存审批 -> Legal / Privacy Officer 与 Risk Owner。
