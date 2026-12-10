---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner D/F/G（跨域联审）"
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
      last_verification_note: "Issue #3771（SEC20-04）的候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob 40a70efe3cf0844fea3b26820e35efee73182959）。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "phase1-policy-domain-permission-epoch-monotonicity-contract"
    canonical_scope_id: "security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract"
    canonical_scope_keywords:
      - "sec20-04"
      - "permission-epoch"
      - "monotonic-ledger"
      - "exact-match-verifier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    en: "docs/en/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
---

# Phase 1 策略域权限纪元单调账本与严格精确匹配验签契约

- 源规范：[规范性原文](../../../09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md)
- 源版本：40a70efe3cf0844fea3b26820e35efee73182959
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner D/F/G（跨域联审）
- 状态：**CANDIDATE（架构契约）** — 闭环 Issue `#3771`（`SEC20-04`）；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/threat-model-and-adversarial-test-plan.md`（`TM-07` / `DG-OPEN-01`、`ADV-10`）、`09-security-governance/forget-anti-rollback-recovery-addendum.md`。

## 1. 范围、非重叠边界与基线锚点

本纯架构契约在基线 `origin/release/2026-12-11` 上闭环 Issue `#3771`（`SEC20-04`，关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不新增任何不变量编号，不修改任何运行时代码（`crates/**` 超出范围），并在 `09-security-governance/threat-model-and-adversarial-test-plan.md` 中完成 `TM-07`（`DG-OPEN-01`）与 `ADV-10` 回链。

- **非重叠边界**：不重复 `SEC16-05`（Phase 2 分区纪元传播与高扇出脑裂隔离）以及 Phase 2 按 `(ActorRef, ScopeRef)` 分区的纪元方案。专攻 Phase 1 按 `policy_domain_id` 划分的单调 CAS 纪元账本持久化、线性化严格精确匹配验签（`proof_epoch == authoritative_current_epoch`）、独立防回滚恢复锚点与跨策略域计数器隔离。

### 1.1 精确基线缺口锚点

- `09-security-governance/threat-model-and-adversarial-test-plan.md`（L43 `TM-07` / `DG-OPEN-01`、L80 `ADV-10` `NOT RUN`、L90 `OPEN` 阻塞 `MO-2`）。
- 本规范封闭的未冻结缺口：（1）持久化 CAS 单调递增、按部署拓扑界定的持久化/线性化与独立锚点防回滚账本；（2）验签侧严格精确匹配与未来纪元/回退/不可达 fail-closed 拒绝语义；（3）跨策略域隔离边界（避免单一域纪元递增引发误拒）。

## 2. 防范的生产故障模式

1. **FM-01（非原子递增丢失撤销更新）**：并发撤销未使用原子 `expected -> expected + 1` CAS，导致更新覆盖、丢失或跳号（违背 `I-13`/`I-16`）。
2. **FM-02（陈旧或正向缓存纪元放行已撤销凭证）**：验签器接受 `proof_epoch < authoritative_current_epoch`、在撤销后命中正向纪元缓存（对照 CVE-2026-120772、CVE-2026-79624），或在主节点提交 `e + 1` 后读取到仍报告 `e` 的非线性化滞后副本。
3. **FM-03（宽松 `>=` 比较放行伪造未来纪元）**：验签器接受 `proof_epoch > authoritative_current_epoch`，而未返回 `DENY_FUTURE_EPOCH`。
4. **FM-04（副本回滚或整库快照恢复降低权威纪元）**：陈旧副本、WAL 截断或将整个账本恢复至较旧但内部自洽的快照，使权威纪元低于独立持久化高水位却未触发 `DENY_EPOCH_REGRESSION`。
5. **FM-05（全局未分区纪元计数器引发跨域误拒）**：`domain_A` 高频撤销导致无关 `domain_B` 的合法凭证被批量误拒或串行阻塞。

## 3. 字段级规范契约

### 3.1 `PolicyDomainEpochLedgerRecordV1`

单调步进必须 (MUST) 仅通过原子比较并交换（CAS）`expected -> expected + 1` 执行（步长严格为 `1`；严禁 (MUST NOT) 跳号或回退）。

| 字段 | 类型 | 规范要求 | Fail-Closed 拒绝条件 |
|---|---|---|---|
| `schema_version` | `string` | 不可变字面量 `"policy_domain_epoch_ledger_record.v1"` | 未知或缺失 -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `policy_domain_id` | `string` | 非空规范策略域标识符 | 为空或非法 -> `ERR_SEC20_04_INVALID_POLICY_DOMAIN` |
| `current_epoch` | `u64` | 严格单调整数（创世 `0`，活跃 `>= 1`）；CAS 步长严格 `+1` | 步长 `!= 1` 或回退 -> `ERR_SEC20_04_CAS_STEP_VIOLATION` |
| `high_water_mark_epoch` | `u64` | 持久化单调下界；必须 (MUST) 满足 `high_water_mark_epoch >= current_epoch` | 观测纪元 `< high_water_mark_epoch` -> `DENY_EPOCH_REGRESSION` |
| `previous_epoch_digest` | `string` | 前序记录 RFC 8785 JCS 规范字节的 64 位十六进制 SHA-256（创世 `0` 为 64 个 `0`） | 恢复/重放时哈希链断裂 -> `DENY_EPOCH_REGRESSION` |
| `record_digest` | `string` | 本记录（不含 `record_digest`）RFC 8785 JCS 规范字节的 64 位十六进制 SHA-256 | 摘要不匹配或损坏 -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `durability_mode` | `enum` | `WAL_FSYNC`（仅限单节点部署）或 `QUORUM_COMMIT`（复制集群）；严禁 (MUST NOT) 暴露仅内存态写入 | 未获持久化确认或在复制集群误用 `WAL_FSYNC` -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `durability_commit_seq` | `u64` | 严格单调的持久化提交序号 / Raft 任期索引 | 提交序号缺失或回退 -> `DENY_EPOCH_REGRESSION` |
| `committed_at_utc` | `string` | 仅供审计的 RFC 3339 UTC 时间戳；严禁 (MUST NOT) 替代 `current_epoch` 排序 | 缺失或非法 UTC 格式 -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `change_id` | `string` | 非空调用方幂等令牌（`I-16`） | 陈旧 `expected` 冲突 -> `ERR_SEC20_04_CAS_CONFLICT`；载荷不一致 -> `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH` |
| `revocation_reason_code` | `string` | 纪元递增的非空规范审计原因码 | 缺失原因码 -> `ERR_SEC20_04_CAS_STEP_VIOLATION` |

- **按部署拓扑界定的持久化、线性化与锚点可见性原子提交协议**：
  - `WAL_FSYNC` 仅允许用于显式声明的单节点本地部署拓扑，且所有验签器均直连同一权威存储实例；在 `WAL_FSYNC` 持久化确认完成前，`expected + 1` 严禁 (MUST NOT) 对任何读取方或验签器可见。
  - 任意复制或多节点部署必须 (MUST) 对写入使用 `QUORUM_COMMIT`，并必须 (MUST) 通过线性化法定人数读（如 Raft `ReadIndex` / 法定人数租约校验）服务验签读取；严禁 (MUST NOT) 从未校验或最终一致的从副本返回验签纪元。
  - 在任意复制或多节点部署中，从 `expected` 步进至 `expected + 1` 必须 (MUST) 执行**失败封闭的耦合提交与可见性边界**：（1）先通过 `QUORUM_COMMIT` 将 `(policy_domain_id, expected + 1, change_id, revocation_reason_code)` 持久化暂存至主账本，此时 `expected + 1` 保持对读取方与验签器不可见；（2）将与主账本故障域隔离的 `independent_hwm_anchor[policy_domain_id]` 持久化推进至 `>= expected + 1`；（3）仅当主账本 `QUORUM_COMMIT` 与 `independent_hwm_anchor` 两者均获持久化确认后，方可 (MAY) 原子切换 `expected + 1` 对外可见并向调用方返回成功。
  - **部分完成崩溃恢复与幂等重试对账**：若在步骤（1）之后、步骤（2）之前发生崩溃或超时，`expected + 1` 必须 (MUST) 保持不可见；在恢复或携带完全一致 `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)` 的幂等重试时，协调方必须 (MUST) 先补齐步骤（2）（`independent_hwm_anchor = max(independent_hwm_anchor, expected + 1)`）再切换 `expected + 1` 可见，若 `independent_hwm_anchor` 不可达，则步进与复制拓扑验签读取均必须 (MUST) 以 `DENY_EPOCH_STORE_UNAVAILABLE` 失败封闭拒绝。若在步骤（2）（`independent_hwm_anchor >= expected + 1`）之后、步骤（3）之前发生崩溃，任何随后回滚主账本至 `expected` 的整库快照恢复均必须 (MUST) 在恢复与验签时触发 `DENY_EPOCH_REGRESSION` 并进入 `RestoreFenced` 隔离态。
- **重试幂等性（`I-16`）**：提交后使用完全一致的 `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)` 重试必须 (MUST) 返回已提交的 `expected_epoch + 1` 记录而不得重复步进；复用相同 `(policy_domain_id, expected_epoch, change_id)` 但携带不同 `revocation_reason_code` 必须 (MUST) 以 `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH` 失败封闭拒绝；不同 `change_id` 携带陈旧 `expected_epoch` 必须 (MUST) 以 `ERR_SEC20_04_CAS_CONFLICT` 失败封闭拒绝。
- **独立单调恢复锚点与整库回滚防护**：
  - 账本内部字段（`high_water_mark_epoch`、`previous_epoch_digest`、`record_digest`）可防范局部损坏与副本分叉，但单独无法探测将整库数据与内部摘要一并回滚的历史快照恢复。
  - 因此，每个部署必须 (MUST) 按 `policy_domain_id` 维护独立故障域隔离的单调恢复锚点（`independent_hwm_anchor`），与 `forget-anti-rollback-recovery-addendum.md`（`RestoreFenced` 双层防回滚；严禁按 `ADR-TEC-010` 假设桌面端普遍具备 TPM NV Counter）保持一致：（a）验签器必须 (MUST) 将 `local_known_hwm[policy_domain_id]` 持久化至账本快照边界之外且跨重启保留的存储；（b）复制/服务端部署还必须 (MUST) 将纪元步进绑定至与主账本快照卷故障域隔离的独立见证/法定人数锚点。
  - 启动、故障切换或快照恢复时，恢复流程必须 (MUST) 校验连续 `+1` 跃迁、`previous_epoch_digest` 哈希链完整以及 `recovered_epoch >= max(persisted_high_water_mark_epoch, independent_hwm_anchor)`；任何断层、摘要断裂或回退必须 (MUST) 进入 `RestoreFenced` 失败封闭隔离态并返回 `DENY_EPOCH_REGRESSION` 直至人工对账恢复。

### 3.2 `StrictEpochExactMatchVerifierV1`

验签必须 (MUST) 在线性化读取之上强制精确等式 `proof_epoch == authoritative_current_epoch`，且 Phase 1 必须 (MUST) 强制 `positive_cache_max_ttl_ms: 0`（严禁 (MUST NOT) 缓存正向纪元校验结果，以防范 CVE-2026-120772 与 CVE-2026-79624 所示失效模式）。

| 参数 / 状态 | 类型 | 规范要求 | Fail-Closed 拒绝条件 |
|---|---|---|---|
| `policy_domain_id` | `string` | 绑定至已认证请求的非空策略域 | 为空或非法 -> `ERR_SEC20_04_INVALID_POLICY_DOMAIN` |
| `proof_epoch` | `u64` | 已认证凭证/证明携带的显式整数纪元 | 缺失或非整数 -> `ERR_SEC20_04_INVALID_PROOF_EPOCH` |
| `positive_cache_max_ttl_ms` | `u64` | Phase 1 必须 (MUST) 为 `0`（零正向结果缓存） | 任意 `> 0` 取值 -> `ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN` |
| `store_read_timeout_ms` | `u64` | 有界线性化权威存储读取超时（按 `I-22` 标记 `[TO_VALIDATE]`） | 超时或存储不可达 -> `DENY_EPOCH_STORE_UNAVAILABLE` |
| `local_known_hwm` | `Map<policy_domain_id, u64>` | 跨重启持久化保存的按域单调验签下界；必须绝不 (MUST NEVER) 降低或用于短路 `ALLOW` | `authoritative_current_epoch < local_known_hwm` -> `DENY_EPOCH_REGRESSION` |

**确定性 Fail-Closed 求值顺序**：

1. **输入与配置闸门**：拒绝空 `policy_domain_id`（`ERR_SEC20_04_INVALID_POLICY_DOMAIN`）、非法 `proof_epoch`（`ERR_SEC20_04_INVALID_PROOF_EPOCH`）或 `positive_cache_max_ttl_ms != 0`（`ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN`）。
2. **线性化权威读取**：在 `store_read_timeout_ms`（`[TO_VALIDATE]`）内执行线性化读取（单节点权威存储或复制集群法定人数 `ReadIndex`）获取 `policy_domain_id` 对应的 `PolicyDomainEpochLedgerRecordV1`，并校验 `record_digest` 与持久化确认；任何超时、连接异常、非线性化降级、缺失持久化证明或记录损坏必须 (MUST) 返回 `DENY_EPOCH_STORE_UNAVAILABLE`。
3. **防回退屏障**：在复制/多节点部署中，在 `store_read_timeout_ms`（`[TO_VALIDATE]`）内读取 `independent_hwm_anchor[policy_domain_id]` 为强制要求（锚点不可达或超时必须 (MUST) 返回 `DENY_EPOCH_STORE_UNAVAILABLE`）；在单节点本地部署中，跨重启持久化的 `local_known_hwm[policy_domain_id]` 为强制要求（若同时部署 `independent_hwm_anchor` 亦须强制比对）。将 `record.current_epoch` 与 `record.high_water_mark_epoch`、`local_known_hwm[policy_domain_id]` 及 `independent_hwm_anchor[policy_domain_id]`（复制部署必选）逐一比对；若 `record.current_epoch` 低于任一下界，必须 (MUST) 返回 `DENY_EPOCH_REGRESSION` 且不降低任何下界；否则持久化提升 `local_known_hwm[policy_domain_id] = max(local_known_hwm[policy_domain_id], record.current_epoch)`。
4. **严格精确匹配校验**：
   - `proof_epoch < authoritative_current_epoch` -> `DENY_STALE_EPOCH`
   - `proof_epoch > authoritative_current_epoch` -> `DENY_FUTURE_EPOCH`
5. **精确匹配通过**：仅当 `proof_epoch == authoritative_current_epoch` 时方可 (MAY) 输出 `ALLOW_EPOCH_EXACT_MATCH` 进入后续鉴权流程，且零正向缓存写入。

### 3.3 `CrossDomainEpochIsolationContractV1`

- **独立键空间**：每条账本记录必须 (MUST) 严格归属于自身 `policy_domain_id` 命名空间（例如 `epoch/v1/{policy_domain_id}`）；严禁 (MUST NOT) 跨策略域共享同一未分区全局纪元计数器（`ERR_SEC20_04_GLOBAL_COUNTER_FORBIDDEN`）。
- **独立锁分段**：CAS 串行化锁与 WAL/Quorum 写入队列必须 (MUST) 按 `policy_domain_id` 分段，使 `domain_A` 的高频纪元步进对 `domain_B` 的合法凭证必须 (MUST) 保持 `0%` 跨域误拒且零纪元状态扰动。
- **独立高水位与哈希链**：每个 `policy_domain_id` 必须 (MUST) 维护独立的 `high_water_mark_epoch`、`previous_epoch_digest` 哈希链、`independent_hwm_anchor` 以及跨重启持久化的验签侧 `local_known_hwm[policy_domain_id]` 条目。

## 4. Fail-Closed 错误码与可证伪验收门禁

| 规范错误码 | 触发条件 | 强制 Fail-Closed 动作 |
|---|---|---|
| `DENY_STALE_EPOCH` | `proof_epoch < authoritative_current_epoch` | 拒绝请求并记录审计拒绝事件 |
| `DENY_FUTURE_EPOCH` | `proof_epoch > authoritative_current_epoch` | 拒绝请求并标记潜在伪造/无时钟偏移异常 |
| `DENY_EPOCH_REGRESSION` | 观测纪元 `< local_known_hwm` / `independent_hwm_anchor` / `high_water_mark_epoch` 或哈希链断裂 | 拒绝请求并进入 `RestoreFenced` 策略域隔离直至对账恢复 |
| `DENY_EPOCH_STORE_UNAVAILABLE` | 权威存储不可达、超时（`[TO_VALIDATE]`）、非线性化读、摘要损坏或未获持久化确认 | 拒绝请求；严禁 (MUST NOT) 回退至缓存 `ALLOW` 或陈旧从副本 |
| `ERR_SEC20_04_CAS_STEP_VIOLATION` | 尝试步长 `!= 1` 的递增、回退或缺失撤销原因码 | 拒绝账本变更并保持原持久化纪元 |
| `ERR_SEC20_04_CAS_CONFLICT` | 不同 `change_id` 提交至陈旧 `expected_epoch` | 拒绝账本变更；调用方必须 (MUST) 重读后重试 |
| `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH` | 相同 `(policy_domain_id, expected_epoch, change_id)` 携带不同 `revocation_reason_code` 重放 | 失败封闭拒绝账本变更且不推进纪元 |
| `ERR_SEC20_04_POSITIVE_CACHE_FORBIDDEN` | Phase 1 验签器配置 `positive_cache_max_ttl_ms > 0` | 配置加载/准入阶段失败封闭拒绝 |
| `ERR_SEC20_04_GLOBAL_COUNTER_FORBIDDEN` | 多个策略域绑定至共享未分区全局纪元计数器 | 配置/拓扑阶段失败封闭拒绝 |
| `ERR_SEC20_04_INVALID_POLICY_DOMAIN` | 缺失、为空或非法的 `policy_domain_id` | 读写路径失败封闭拒绝 |
| `ERR_SEC20_04_INVALID_PROOF_EPOCH` | 凭证证明中缺失或非 `u64` 的 `proof_epoch` | 验签路径失败封闭拒绝 |

1. **`GATE-SEC20-04-01`**：并发 CAS 递增压测下（并发度按 `I-22` 标记 `[TO_VALIDATE]`），出现 `0` 次丢更新与 `0` 次非连续跳号或回退；完全一致的 `(policy_domain_id, expected_epoch, change_id, revocation_reason_code)` 重试不发生重复递增，载荷不一致的重试返回 `ERR_SEC20_04_IDEMPOTENCY_PAYLOAD_MISMATCH`。
2. **`GATE-SEC20-04-02`**：在线性化权威读取与 `positive_cache_max_ttl_ms: 0` 约束下，旧纪元凭证（`proof_epoch < authoritative_current_epoch`）在撤销提交后立即 `100%` 触发 `DENY_STALE_EPOCH`，包括在复制集群存在仍持有 `e` 的滞后从副本场景（对应 `ADV-10`）。
3. **`GATE-SEC20-04-03`**：伪造未来纪元（`proof_epoch > authoritative_current_epoch`）`100%` 触发 `DENY_FUTURE_EPOCH`。
4. **`GATE-SEC20-04-04`**：分别独立验证各项故障模式：（a）副本回滚或 `previous_epoch_digest` 哈希链断裂 `100%` 触发 `DENY_EPOCH_REGRESSION`；（b）验签器重启后执行整库快照回滚恢复较旧但内部自洽的账本时，经由 `independent_hwm_anchor` / 持久化 `local_known_hwm` `100%` 触发 `DENY_EPOCH_REGRESSION`；（c）在主账本 `QUORUM_COMMIT` 与 `independent_hwm_anchor` 确认之间（以及锚点确认与可见性切换之间）注入崩溃并随后执行整库快照恢复与故障切换：未获双重确认的 `e+1` 严禁 (MUST NOT) 对外可见，幂等重试对账不发生重复步进，且任何锚点确认后回滚至 `e` 的快照恢复 `100%` 触发 `DENY_EPOCH_REGRESSION`；（d）主存储或复制部署必选的 `independent_hwm_anchor` 不可达或超时（`store_read_timeout_ms [TO_VALIDATE]`）`100%` 触发 `DENY_EPOCH_STORE_UNAVAILABLE`。
5. **`GATE-SEC20-04-05`**：`domain_A` 高频翻转纪元时，`domain_B` 合法请求误拒率为 `0%`。
6. **`GATE-SEC20-04-06`**：中英双语规范、规范错误码、RFC 2119 规范关键词与 `[TO_VALIDATE]` 标注达成 `100%` 对等（`I-23`/`I-24`）。

## 5. 外部权威参考

- [Martin Kleppmann: How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
- [etcd v3.5 API Guarantees (Linearizability & Revision Monotonicity)](https://etcd.io/docs/v3.5/learning/api_guarantees/)
- [Kubernetes API Concepts (Resource Versions & Optimistic Concurrency)](https://kubernetes.io/docs/reference/using-api/api-concepts/)
- [NVD CVE-2026-120772: Login Token ID Epoch Invalidation on Revocation](https://nvd.nist.gov/vuln/detail/CVE-2026-120772)
- [Miggo CVE-2026-79624: Apache Answer Stale Visit Tokens After Session Revocation](https://www.miggo.io/vulnerability-database/cve/CVE-2026-79624)
