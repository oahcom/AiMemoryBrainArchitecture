---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "8e09b7633e8b110073cbda8deeb1775ce75576520ef43f3e7e410c72eb683a02"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Owner F/R 设计阶段批准 2026-12-02（§3.1-§3.6 与 §4.1-§4.4 已批准；实现未验证）"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "架构规范已于 2026-12-09 按 Pure-Arch #3121 完成验证（Owner F/R 设计阶段批准已于 2026-12-02 完成；§1.4 确定性 Fence-Aware 收敛契约已绑定 #3116 32 码 SSOT）。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Informative"
    canonical_conflict_status: "None"
---

# Phase 3.8.1-R — BMCP 1.2.17 感知 Fence 的激活与检索收敛（05-memory-runtime）

> - 源文档：`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`
> - 源版本：360a8c92bdef83aad1a22271b04e6d02591d3f20

## 1. 文档身份与状态

### 1.1 身份

- **领域：** Memory Runtime（`05-memory-runtime`），Owner F。
- **文档角色：** 运行时侧规范性修订。
- **契约基线：** BMCP 1.2.17，具体涉及其第 5–7 节中的 Forget Fence Generation 和 `forgetFenceCurrentnessProof` 要求。
- **主要关注点：** 在激活、检索、调度、Working Set 和缓存操作中，对 D 权威 Forget Fence 状态的运行时消费与强制执行。
- **权限边界：** D 拥有并签发权威 Forget Fence 状态，并确定其当前性。F 消费该状态并强制执行抑制。本文件不授予 F 签发、推进、重建或独立认证 D Forget Fence 的权限。

当前目录根目录包含八个文件：

1. `README.md`
2. `activation-policy-engine.md`
3. `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`
4. `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md`
5. `retrieval-engine.md`
6. `runtime-overview.md`
7. `runtime-scheduling.md`
8. `working-set-and-cache.md`

该目录包含五份核心 Runtime 设计规范、一份导航索引，以及一组双语 Phase 3.8.1-R 修订文件。

五份核心设计规范的当前元数据记录为 `Under-Review / Unverified`（`decision_status: Under-Review`、`verification_status: Unverified`、`approval_applicability: Applicable-To-Current-Version`、`modification_status: Unchanged`；根文档 `canonical_status: Canonical`、镜像 `Non-Canonical`、`normative_status: Normative`），历史批准字段仅作溯源保留。本 Phase 3.8.1-R 修订的纯架构文档规范已于 2026-12-09 经 Architecture Governance 批准并完成 Pure-Arch #3121 架构核验（`Approved / Verified`，对应当前 `approved_version`；英文主文档为 `Canonical / Normative`，中文旁侧译本为 `Non-Canonical / Informative`；`evidence_reference` 同时保留 2026-12-02 Owner F/R 设计阶段批准记录）。下游代码实现与运行时测试验收仍未完成（见 §1.3、§5.1 与 §5.4）。

不得混淆以下元数据语义：

- 文档批准不等于实现验收。
- 文档的 Canonical 状态不授予其 Owner 对其他子系统的权威。
- 消费方规范性要求不证明生产方 schema 或权威已经实现。
- 双语文件存在不独立证明语义一致性。

目录索引的一致性修正（`05-memory-runtime/README.md` 及 `docs/en/`、`docs/zh-CN/` 镜像中的八文件目录清单、当前元数据对齐以及 10/15 `Non-Normative` 双语豁免登记表）已在本 Pure-Arch #3121 收敛 PR 中同步完成。本修订不将目录索引视为独立的子系统权威。

### 1.2 生命周期与规范性解释

作为纯架构文档规范，本修订已于 2026-12-09 经 Architecture Governance 批准并完成 #3121 架构核验（对应当前 `approved_version`；英文主文档为 **Approved / Verified / Canonical / Normative**，本中文旁侧译本为 **Approved / Verified / Non-Canonical / Informative**）。下游代码实现与运行时测试验收仍未完成（见 §1.3、§5.1 与 §5.4）。规范性要求仅约束 Memory Runtime 消费侧收敛契约，并不使本文件成为凌驾于 BMCP 或 D 所拥有状态之上的规范权威。

关键字 **MUST**、**MUST NOT**、**SHOULD**、**SHOULD NOT** 和 **MAY** 应解释为以下规范性要求级别：

- **MUST / MUST NOT** 定义符合要求的运行时行为必须无条件满足的要求或禁止事项。
- **SHOULD / SHOULD NOT** 定义强烈建议遵循的要求；只有在记录了理由且不违反任何 MUST 或 MUST NOT 要求时，才可以偏离。
- **MAY** 表示允许采用的选项。
- **NOT STATED** 表示所提供的权威基线或所引用的运行时源文件没有说明相关要求。这并不意味着可以推断、弱化或默默补全该要求。

元数据中记录的 Architecture Governance 批准（`2026-12-09`）与 Pure-Arch #3121 架构核验仅适用于当前 `approved_version` 对应的纯架构文档规范。未提供下游实现验证、schema 符合性或运行时测试验收。本文件 MUST NOT 被描述为已完成代码实现、已通过运行时认证或已获下游实现验收（见 §1.3、§5.1 与 §5.4）。

### 1.3 仓库落地的闭合条件

本 PR 是纯文档修订。通过本 PR 落地本修订，仅要求满足以下面向仓库文档与证据的条件；下游 schema 和运行时实现工件不是本 PR 的落地前提：

1. 英文文档及其中文镜像 MUST 在同一变更中同时存在；两者的章节结构、规范性要求、范围声明和闭合条件 MUST 保持语义一致。本节关于“纯文档落地”与“未来下游验收”的区分 MUST 与 §5 一致。
2. 适用于这两份变更文档的文档及双语验证门禁 MUST 通过。至少，`git diff --check` MUST 成功退出。适用于这些变更文档的任何仓库配置文档、双语一致性和格式门禁也 MUST 成功退出。Schema 验证套件和运行时一致性测试套件不是本纯文档修订的落地门禁。
3. 落地记录 MUST 标明经过测试的确切 commit 以及实际命令结果。缺失的工件、缺失的命令结果或未运行的检查 MUST 记录为 `NOT_SUPPLIED` 或 `NOT RUN`，不得将其表述为通过。
4. `05-memory-runtime/README.md` 及其 `docs/en/`、`docs/zh-CN/` 双语镜像的索引行、清单计数、描述性文本修正及 10/15 `Non-Normative` 双语豁免登记表 MUST 在本 Pure-Arch #3121 收敛 PR 内同步完成。

以下属于未来下游验收条件，而不是本纯文档 PR 的仓库落地前提。在声称任何下游实现、schema 符合性或运行时符合性已获验收之前，负责的 Owner MUST 完成并接受适用工作：

1. E/D/I Owners MUST 批准适用的权属、签发、绑定和当前性语义。尤其是，D MUST 确认权威 Forget Fence 签发/当前性契约；本修订本身不提供该项批准。
2. 适用的 BMCP schema 工件 MUST 包含 BMCP 1.2.17 的 `$defs/forgetFenceGeneration` 和 `$defs/forgetFenceCurrentnessProof` 定义，包括所要求的 proof 字段和约束。相关的 D-owner snapshot、membership-proof 和 Forget owner-evidence schema 变更 MUST 在各自适用的条件位置中体现。仅有 schema 原语定义 MUST NOT 被视为足以证明名义类型安全。
3. Schema 验证套件 MUST 包含以下具名检查：
   - `forget_fence_generation_decimal_format`；
   - `forget_fence_currentness_proof_required_fields`；
   - `forget_fence_currentness_proof_rejects_additional_properties`；
   - `d_owner_snapshot_requires_forget_fence_high_water`；
   - `non_d_owner_snapshot_does_not_require_d_forget_fields`；
   - `d_membership_proof_requires_forget_fence_bindings`；
   - `forget_evidence_requires_operation_target_and_namespace_bindings`。
4. 运行时一致性测试套件 MUST 包含以下具名检查：
   - `activation_rejects_fenced_candidate_before_relevance`；
   - `retrieval_suppresses_fenced_candidate_at_every_checkpoint`；
   - `late_retrieval_result_cannot_resurrect_fenced_memory`；
   - `working_set_fill_rejects_old_fence_generation`；
   - `cache_hit_revalidates_d_authoritative_currentness`；
   - `generation_change_invalidates_bound_cache_and_working_set_entries`；
   - `queued_request_revalidates_fence_before_execution`；
   - `coalescing_requires_identical_fence_binding`；
   - `prefetch_and_retry_revalidate_current_fence`；
   - `unknown_currentness_fails_closed`；
   - `numeric_generation_order_does_not_establish_currentness`；
   - `restore_reconciles_fence_before_working_set_repopulation`。

上述未来条件对于各自对应的下游验收声明仍然是强制要求，但其尚未完成不阻止本纯文档 PR 的仓库落地。本节不声称任何下游工件、Owner 批准、测试或验收结果目前已经存在。

<!-- BEGIN:3121_FENCE_AWARE_CONTRACT -->
### 1.4 确定性 Fence-Aware 激活与检索收敛契约（#3121 定稿）

#### 1.4.1 六态与有界重试状态机

1. **规范状态序列**：`REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`。
2. **有界重试与单调性**：当 `FENCE_VERIFIED` 校验失败或翻页期间检测到 `fence_epoch` 推进时，必须执行有界重试（受显式 `max_retries` 上限约束）；每次重试必须保持 `(fence_epoch, watermark)` 严格单调不回退。
3. **Fail-Closed 终止**：重试预算耗尽或任意阶段缺失有效 `watermark` 时，MUST 返回显式错误码 `STALE_FENCE` 或 `WATERMARK_UNAVAILABLE`，MUST NOT 静默降级或返回空列表 `[]`。

| 当前状态 | 触发事件 | 守卫条件 | 下一状态 | 重试行为 | 终止结果 / 错误码 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REQUEST_ACCEPTED` | 鉴权并解析当前围栏 | 主体/作用域合法且已获取权威 `fence_epoch` | `FENCE_RESOLVED` | `retry_count = 0`（无重试） | 非终止态 |
| `REQUEST_ACCEPTED` | 鉴权失败或凭证无效 | 主体/凭证缺失、过期或已撤销 | `TERMINATED` | 无（立即 Fail-Closed） | `AUTH_FAILED` |
| `FENCE_RESOLVED` | 绑定索引/规范水位 | 单调 `(fence_epoch, watermark)` 可用（`watermark >= prev_watermark`） | `WATERMARK_BOUND` | 保留 `retry_count` | 非终止态 |
| `FENCE_RESOLVED` | 水位缺失或不可用 | 上游/索引水位缺失、断层或非单调 | `TERMINATED` | 无（立即 Fail-Closed） | `WATERMARK_UNAVAILABLE` |
| `WATERMARK_BOUND` | 执行候选拉取 / 缓存读 | 拉取候选且满足 `entry.fence_epoch >= resolved_fence_epoch` | `CANDIDATES_FETCHED` | 保留 `retry_count` | 非终止态 |
| `WATERMARK_BOUND` | 目标越权 / 被遗忘 / 物理不存在 | 全部请求目标被拒绝、Forget 遮蔽或不存在 | `TERMINATED` | 无（立即 Fail-Closed） | `NOT_FOUND_OR_DENIED` |
| `CANDIDATES_FETCHED` | 拉取后围栏与纪元复验 | 权威 `fence_epoch` 未推进且全部候选复验通过 | `FENCE_VERIFIED` | 保留 `retry_count` | 非终止态 |
| `CANDIDATES_FETCHED` | 围栏推进或复验过期 | `retry_count < max_retries` 且新 `(fence_epoch, watermark)` 严格单调 | `FENCE_RESOLVED` | `retry_count += 1`；丢弃陈旧候选，MUST NOT 回填缓存 | 非终止态（有界重试） |
| `CANDIDATES_FETCHED` | 围栏推进或复验过期 | `retry_count >= max_retries` | `TERMINATED` | 重试耗尽；MUST NOT 回填缓存 | `STALE_FENCE` |
| `FENCE_VERIFIED` | 最终确定性排序并输出 | 按 `(score_desc, memory_id_asc, version_seq_desc)` 排序且最终围栏有效 | `WORKING_SET_RETURNED` | 无 | 成功（返回已授权工作集） |
| `FENCE_VERIFIED` | 交接前发生迟到围栏推进 | `retry_count < max_retries` | `FENCE_RESOLVED` | `retry_count += 1`；抑制未通过复验的响应 | 非终止态（有界重试） |
| `FENCE_VERIFIED` | 交接前发生迟到围栏推进 | `retry_count >= max_retries` | `TERMINATED` | 重试耗尽；抑制响应且 MUST NOT 回填缓存 | `STALE_FENCE` |
| `WORKING_SET_RETURNED` | 后续翻页或刷新 | 任意新请求或翻页启动新生命周期 | `REQUEST_ACCEPTED` | 新 `retry_count = 0`；携带单调 `(fence_epoch, watermark)` | 当前请求终止态 |

#### 1.4.2 Cache Read-Path 与 Backfill 防复活不变量

1. **读路径校验**：工作集缓存命中必须满足 `entry.fence_epoch >= resolved_fence_epoch`；任何过期条目视作缓存未命中（cache miss）并立即原地驱逐。
2. **回填禁令**：携带更低 `fence_epoch` 的上游或异步响应严禁写入、回填或刷新本地 working-set cache，阻断已遗忘或已撤销数据复活。

#### 1.4.3 `WORKING_SET_RETURNED` 确定性全序

返回工作集必须按不可变全序键排序：`(score_desc, memory_id_asc, version_seq_desc)`。

#### 1.4.4 负向 Fail-Closed 验收向量表（绑定 `#3116` 32 码 SSOT）

| 用例编号 | 触发条件 | 预期确定性错误码 | 附加约束 |
| :--- | :--- | :--- | :--- |
| RT-01 | 未认证请求或凭证在 `FENCE_RESOLVED` 前失效 | `AUTH_FAILED` | 立即终止，不进入水位绑定与缓存读 |
| RT-02 | 请求缺失水位或上游返回不可用 `watermark` | `WATERMARK_UNAVAILABLE` | 严禁返回 `[]` 或旧缓存 |
| RT-03 | `FENCE_VERIFIED` 失败或翻页 Fence 推进耗尽 `max_retries` | `STALE_FENCE` | 严禁回填本地缓存 |
| RT-04 | 目标记录越权、被 Forget 遮蔽或物理不存在 | `NOT_FOUND_OR_DENIED` | 对齐 `#3123` 同构非披露语义 |
<!-- END:3121_FENCE_AWARE_CONTRACT -->

## 2. 范围

### 2.1 继承的 BMCP 1.2.17 义务与当前运行时载体

下表将每项继承自 BMCP 1.2.17 的义务映射到所提供的运行时文档。只有在引用行实际陈述了相关内容时，才将其识别为载体。部分载体会明确标记为部分载体，MUST NOT 被解释为已经满足完整的 BMCP 义务。`NOT STATED` 表示没有任何所提供的运行时行承载该义务的任何部分。

| ID | BMCP 条款 | 继承的义务 | 当前运行时载体 |
|---|---|---|---|
| O-05-01 | 5.1 | `ForgetFenceGeneration` MUST 是由 D-owner 签发的单调值，位于 ForgetFence namespace 中，并且 MUST 绑定到一个 ForgetOperation 及其不可变 target-set digest，且独立于 ProducerRegistrationHighWater。 | **部分：** `05-memory-runtime/runtime-overview.md:181` — `Owner D owns Canonical Memory commit-position semantics, aut…`。该行指出 D 拥有 `ForgetFenceGeneration`，但没有说明 namespace、operation 绑定、target-set digest、单调性或与 ProducerRegistrationHighWater 的分离。 |
| O-05-02 | 5.2 | schema MUST 在指定的 owner-snapshot 和 proof 位置承载所要求的 Forget Fence high-water 和类型化 membership-proof 字段，同时不得强制其他 Owner 提供仅适用于 D 的字段。 | NOT STATED |
| O-05-03 | 5.3 | `forgetFenceGeneration` MUST 使用规范十进制字符串格式 `^(0\|[1-9][0-9]*)$`，其名义含义 MUST 由字段位置以及 owner/namespace/operation 绑定确立，而不能仅依赖原始类型。 | **部分：** `05-memory-runtime/runtime-overview.md:195` — ``The following are distinct strong types: `CanonicalCommitCur…``；`05-memory-runtime/runtime-overview.md:197` — `Implicit conversion, integer coercion, equality comparison, …`。这些行确立了不同的强类型，并禁止在这些类型之间进行强制转换、比较、排序和替代。但它们没有说明所要求的规范十进制字符串格式，也没有说明完整的字段位置、Owner、namespace 和 operation 绑定要求。 |
| O-05-04 | 5.4 | `forgetFenceCurrentnessProof` MUST 是一个封闭对象，包含所有必需的 proof、D-owner、operation、target、namespace、generation、high-water、snapshot、anti-rollback、status 和 signature 字段，同时在 D 确认签发和语义之前，仍保持为 H 侧提案。 | NOT STATED |
| O-05-05 | 5.5 | D owner snapshots MUST 携带 ForgetFence namespace、generation high-water 以及 proof reference/digest 字段；非 D snapshot MUST NOT 被强制提供仅适用于 D 的字段。 | NOT STATED |
| O-05-06 | 5.6 | D membership proofs MUST 有条件地携带所要求的 ForgetFence namespace、generation high-water 以及 proof reference/digest 绑定；非 D Owners MUST NOT 使用这些字段来确立 D Fence 当前性。 | NOT STATED |
| O-05-07 | 5.7 | D Forget owner-evidence 分支 MUST 绑定 ForgetOperation、fence generation、target-set digest 和 ForgetFence namespace，并满足针对 LINEAGE 和 BARRIER_MEMBERSHIP evidence 的指定条件要求。 | NOT STATED |
| O-05-08 | 5.8 | 运行时验证 MUST 将 `target_set_digest` 与 `lineage_manifest_digest` 区分开来，并且只有在权威 D manifest 明确声明该绑定时，才 MUST 接受二者之间的绑定。 | NOT STATED |
| O-05-09 | 5.9 | 运行时验证 MUST 仅强制执行指定的 evidence-to-proof 相等关系，以及 proof generation 相对于其对应 ForgetFence namespace high-water 的上界。 | **部分：** `05-memory-runtime/retrieval-engine.md:181` — ``- D's `ProducerRegistrationSequence/HighWater` is a further di…``。该行承载了不得将 Forget Fence high-water 来源于或视为 ProducerWork Registration Ledger 状态的禁止要求：它将 ProducerRegistrationSequence/HighWater 标识为不同的 ledger 位置，并说明它不是 Forget generation。但它没有说明指定的 evidence-to-proof 相等关系，也没有说明 proof generation 相对于对应 ForgetFence namespace high-water 的上界。 |
| O-06-01 | 6.1 | 运行时验证 MUST 按 BMCP 指定的顺序执行 D identity、operation、target、namespace、decimal-format、equality、high-water、snapshot、anti-rollback、signature 和 D-currentness 判断。 | NOT STATED |
| O-06-02 | 6.2 | 运行时验证 MUST 保留 BMCP 的三值结果：失败或过期的 proof 为 INVALID，不可用或不确定的 proof 为 UNKNOWN，只有完全通过的 CURRENT proof 才为 VALID。 | NOT STATED |
| O-06-03 | 6.3 | 运行时 MUST NOT 根据某个 generation 在数值上低于 high-water 推断其当前性；只有 D 权威当前性判定才能确立某个 Fence 是最新适用的 Fence。 | **部分：** `05-memory-runtime/retrieval-engine.md:156` — `F never casts, increments, numerically compares or substitut…`。该行禁止对不同的 owner-issued cursor 类型进行数值比较。但它没有明确规定 proof/high-water 规则，也没有要求进行 D 权威当前性判定。 |
| O-07-01 | 7.1 | schema 和运行时契约 MUST 在指定位置包含完整的 BMCP Forget Fence generation、currentness-proof、owner-snapshot、membership-proof 和 Forget owner-evidence 增补内容。 | NOT STATED |
| O-07-02 | 7.2 | 运行时 MUST 通过字段位置、Owner、namespace、operation 绑定、snapshot equality、权威 proof、decimal format 和 currentness 强制执行名义 Forget Fence 类型，而不能仅依赖 JSON 原语。 | **部分：** `05-memory-runtime/retrieval-engine.md:154` — `F consumes and stores these as distinct owner-issued types: …`。该行确立了以不同的 owner-issued 类型进行消费和存储。但它没有说明完整的字段位置、Owner、namespace、operation、snapshot、proof、decimal-format 和 currentness 要求。 |
| O-07-03 | 7.3 | schema 和运行时变更 MUST 在拟议的共享契约版本下共同进行版本管理，任何 schema identifier/filename 迁移 MUST 明确说明，不得隐藏在未变更的版本号之后。 | NOT STATED |

该表是载体审计，而不是声明现有运行时文本已经符合要求。现有文档包含有用的抑制、类型化 cursor、授权、取消和缓存失效原则，但所提供的文本没有承载 BMCP 1.2.17 中大多数具体 proof/schema 义务。本修订增加了运行时消费要求，但不声称 D 所拥有的 schema 或签发义务已经实现。

### 2.2 涵盖的运行时职责

本修订规范 F 在以下场景中对 D 权威 Forget Fence 状态的消费：

- 激活候选资格与推荐新鲜度；
- 检索候选生成、索引查找、规范化重新验证、融合、重排序、物化、最终返回以及向 G 移交；
- 调度准入、队列条目、合并、进行中的工作、取消、预取、重试和后台刷新；
- Working Set 和缓存的 key 绑定、填充准入、缓存命中验证、失效、驱逐、重新连接和恢复。

无论运行时路径是同步、异步、缓存、重放、合并、重试、预取、恢复，还是以其他方式在延迟后继续执行，这些要求均适用。

### 2.3 核心安全不变量

**Fence 抑制不变量。** 被适用的 D Forget Fence 覆盖的条目 MUST NOT 被重新激活、重新加载到 Working Set、从缓存返回、通过检索披露，或作为符合资格的候选项移交给 G。延迟填充、重放、索引投影、预取、重试、预热、重新连接或恢复 MUST NOT 使该条目复活。

**Generation 变更失效不变量。** 当适用的 D Forget Fence generation 发生变化时，所有绑定到旧 generation 的缓存条目和 Working Set 条目 MUST 立即变为不可用。它们 MUST 被失效、拒绝、驱逐或隔离。仅允许条目随时间自然过期是不充分的。TTL MUST NOT 替代基于 generation 绑定的失效或当前性重新验证。

**D 权威当前性不变量。** proof generation 与 high-water 值之间的数值关系本身并不能证明该 generation 是最新适用的 Fence。F MUST NOT 通过本地比较计数器来推断当前性。只有成功的 D 权威当前性判定，且该判定由通过必要绑定和验证检查的有效 proof 表示，才能确立当前性。

**三值结果不变量。** 运行时当前性评估 MUST 恰好产生 `VALID`、`INVALID` 或 `UNKNOWN` 三种结果之一。运行时代码 MUST NOT 增加第四种结果，也 MUST NOT 将 `UNKNOWN` 重新解释为成功、过期但仍可使用或尽力而为的授权状态。

### 2.4 F 子能力归属与状态隔离

Memory Runtime 包含三个不同的逻辑子能力：Runtime Lifecycle、Retrieval 和 Activation。

这些是架构职责边界，不代表独立进程、服务、crate 或独立部署组件。

#### Runtime Lifecycle

F 拥有：

- Runtime Session 身份绑定与会话本地执行生命周期；
- 请求准入、执行状态、取消和终止；
- 有界的请求本地协调状态；
- 可丢弃 Working Set 的生命周期及 F 本地失效 generation；
- 执行截止时间、配额和资源释放。

F 不拥有：

- Canonical Memory、Claim、Entity 或 Relation 的身份；
- Canonical Memory Version 或生命周期迁移；
- ForgetOperation、ForgetFence namespace 或权威 Forget generation；
- CanonicalCommitCursor 或 D 签发的生命周期权威；
- Event acceptance、Event payload custody 或 compile-outbox 终态；
- 全局保留策略、授权策略或安全审计权威。

Runtime Session 终止不等于 Canonical Memory 删除、Forget 完成、Event 拒绝或编译完成。

#### Retrieval

F Retrieval 拥有：

- Recall 请求解释与执行计划；
- 受 Scope 约束的检索通道路由；
- 已授权候选生成；
- 精确版本的规范状态重新验证；
- 候选融合、去重和排序；
- 按通道报告完整性和新鲜度；
- 不可变 RetrievalResult 构建。

Retrieval 消费 D 所有的规范身份和生命周期状态、E 所有的索引发布与 watermark 信息，以及 I 所有的授权决策。

Retrieval MUST NOT 创建或修改 Canonical Memory、推进 D cursor、发布索引、签发权限证据或修改 G ContextVersion。

#### Activation

F Activation 拥有：

- 对已经授权且通过规范状态验证的候选项进行资格评估；
- 相关性、效用、时间适用性和风险评估；
- 推荐优先级、延迟/排除决策及 reason codes；
- 有界的推荐和成本估计；
- 推荐新鲜度及重新验证。

Activation MUST NOT 确立规范真值、覆盖 Permission 或 Forget 门禁、裁决 Claim 冲突或提交 Context 变更。

ActivationRecommendation 是提供给 G 的建议输出，不是 Canonical Memory 状态迁移、ContextEntry、ChangeSet、ContextVersion、delivery receipt 或 Applied acknowledgement。

#### 允许的数据流

允许的逻辑流如下：

1. Runtime Lifecycle 建立经过身份验证和授权的请求上下文。
2. Retrieval 获取并验证符合资格的候选引用。
3. Activation 仅评估已授权且通过规范验证的 Retrieval 候选项。
4. F 返回不可变结果和推荐。
5. G 独立重新验证，并决定是否接受任何提案。

Activation MUST NOT 发起无界的递归 Retrieval 操作。

Retrieval MUST NOT 将 ActivationRecommendation 当作规范资格证明。

任何一个能力都不得通过修改 Runtime Lifecycle 状态来替代自身的完成结果或授权结果。

#### 状态隔离

三个能力 MUST NOT 建立隐藏的共享可变权威。

它们的内部执行状态可以通过 request ID、不可变精确版本引用、类型化授权证据、policy epoch 和 D 签发的 fence 引用进行关联。

这些引用不转移权威归属。

特别是：

- F 本地 invalidation generation 不等于 D ForgetFenceGeneration。
- Retrieval completeness 不等于索引发布权威。
- Activation eligibility 不等于 I authorization。
- Runtime Session 状态不等于 Canonical Memory lifecycle。
- Recommendation 状态不等于 G Context 状态。

未知或冲突的权威状态 MUST NOT 通过本地默认值、计数器比较或推断归属来解决。

### 2.5 Event 授权与 Compile-Outbox 权威边界

Event Store 是 E 所有的持久化 ingress 和处理边界。F 不拥有 Event acceptance、Event payload custody、compile-outbox 持久化、编译执行状态或终态化权威。

#### Event Acceptance 授权

Event 成为持久化 accepted Event 之前，ingress 边界 MUST 要求 I 签发或经 I 验证的授权决策。

该决策至少 MUST 绑定：

- 已认证的 Principal 或 workload identity；
- 已认证的 producer 和 Actor/source identity；
- 精确的 producer class 和允许的 operation；
- 权威 Scope 集合；
- 适用的 I policy domain 和 PermissionEpoch；
- 精确的 EventEnvelope identity 和 digest；
- acceptance decision reference。

调用者提供的 ScopeRefs 和 producer attribution 字段不是授权证据。

授权在持久化 acceptance 边界 MUST 保持有效。Ingress MUST 防止授权 receipt 被替换用于其他 Event、producer、operation 或 Scope 集合。

如果授权被拒绝、缺失、过期、不匹配或不可用：

- Event MUST NOT 被持久化接受；
- 其 payload MUST NOT 通过 accepted-event 路径变为持久可用；
- 不得创建符合资格的 compile-outbox intent；
- 调用方获得 fail-closed denial 或 unavailable 结果，且不得泄露受保护信息。

Event、payload、初始 accepted-processing state 和 compile intent MUST 共享经过授权的持久化 acceptance 边界。它们的原子性与恢复 MUST 遵循适用的 E/Storage 事务契约。

#### Event 状态和 Payload 读取

Event status、有序 Event 读取、payload 读取、pending-intent 读取和 replay 都是独立受保护的操作。

每次生产读取 MUST 要求经 I 验证的授权决策，并绑定：

- 已认证 Principal/workload；
- 精确 read operation；
- 精确 Event ID 或 cursor/range；
- 权威 Scope；
- 适用的 PermissionEpoch；
- 请求的 metadata 或 payload access。

Payload access MUST NOT 仅因为 metadata access 已成功就获得授权。

调用者 MUST NOT 仅通过提供匹配的 ScopeRef 获取 Event metadata 或 payload。

基于原始 Scope 的 EventStore 接口 MUST NOT 作为生产信任边界暴露。

披露受保护内容之前，必须重新验证当前 I authorization 和适用的 D Forget suppression。I/D 权威不可用时 MUST fail closed。

#### Compile-Outbox 归属

E 拥有持久化 compile-outbox 状态机及其处理操作。

F MUST NOT：

- claim 或 lease compile-outbox work；
- 推进 Event processing state；
- 将 Event 标记为 Compiled、Suppressed 或 DeadLetter；
- 重放 dead-lettered compile intent；
- 从 pending row 缺失推断编译成功；
- 将 Runtime Session 终止视为编译完成。

Compile-outbox 是 E 所有的持久化工作状态，不是 F Working Set 状态。

#### 拟议状态模型——CANDIDATE，尚未获得 Owner 批准

现有需求识别了以下状态：

- `Pending`
- `Processing`
- `Compiled`
- `Suppressed`
- `DeadLetter`

以下迁移模型是提交 E/D/I 审查的候选方案，不代表当前 V3 契约已经批准所有迁移：

| 迁移 | 触发者 | 必需门禁 |
|---|---|---|
| Pending -> Processing | E 原子 claim | 当前 I 授权、D Forget eligibility、唯一 attempt 和 lease |
| Processing -> Processing | E lease renewal | 相同的有效 lease identity 和 attempt |
| Processing -> Pending | 可重试失败或过期 lease 恢复 | 通过条件迁移阻止 stale worker |
| Processing -> Compiled | 持久化发布成功 | 精确 Event/WorkItem 绑定和持久化 publication evidence |
| Pending -> Suppressed | 适用的 D Forget Fence | D 权威 fence 验证 |
| Processing -> Suppressed | Forget 与处理中工作竞争 | Fence 验证以及拒绝延迟发布 |
| Processing -> RejectedSchemaInvalid / RejectedAuthzRevoked | 永久验证或授权失败（`ERR_SCHEMA_INVALID`、`ERR_AUTHZ_REVOKED`；`ERR_FORGET_FENCE_SUPERSEDED` 直接迁移至 `Suppressed` / `SupersededByForget`） | 持久化永久失败分类；MUST NOT 重试且 MUST NOT 进入 `DeadLetter`（`DEAD_LETTERED`） |
| Processing -> DeadLetter | 仅可重试的瞬时锁冲突 / IO / 下游故障达到重试策略上限（非永久验证失败） | 持久化失败分类、重试耗尽证据和 attempt evidence |
| DeadLetter -> 新 Pending attempt | 显式授权重放 | 新 attempt identity、当前 I 授权和 D Forget 重新验证 |

对应 accepted intent 的 `Compiled`（`PUBLISHED`）、`Suppressed`（`SupersededByForget`）、`RejectedSchemaInvalid` 和 `RejectedAuthzRevoked` MUST 是不可逆终态。

`DeadLetter` MUST 从普通 pending work 中排除。任何获准重放 MUST 创建独立可识别的 attempt，并且 MUST 保留先前 attempt 的失败证据。

任何 retry、replay 或 recovery 操作都不得逆转 Forget suppression 或绕过 canonical publication idempotency。

#### 必需的持久化与恢复属性

E 的最终契约 MUST 确立：

1. 稳定的 Event、compile-intent、WorkItem、attempt 和 lease identity。
2. 原子 claim 和 lease acquisition。
3. 能够拒绝 stale worker 的条件迁移。
4. 绑定到精确 Event 和 publication result 的幂等完成。
5. Canonical publication evidence 与 Compiled 之间原子或可证明可恢复的关系。
6. 适用 D Forget 状态下的持久化 suppression。
7. 明确的可重试和永久失败分类。
8. 从持久状态恢复，而不是依赖进程本地内存。
9. 保留历史 attempt 记录的 DLQ replay。
10. 普通 eligible-work 查询排除全部不可逆终态（`Compiled`/`PUBLISHED`、`Suppressed`/`SupersededByForget`、`RejectedSchemaInvalid`、`RejectedAuthzRevoked`）以及 `DeadLetter`（`DEAD_LETTERED`）。

当这些记录参与 Phase 1 同一持久化事务时，必须遵守 V3 单一 SQLite 文件及共享 SqliteUnitOfWork 约束。禁止独立事务协调器及虚假的原子性声明。

#### 跨引用 E/D/I 契约收口（Issue #3406 / SEC14-03）

此前在此标记为 `UNRESOLVED` 的全部 7 项 compile-outbox E/D/I 架构决策，均已在 Stage 1 架构契约层由 `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`（中文镜像：`docs/zh-CN/03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`；追踪 Issue `#3406`、`SEC14-03`；不变量 `I-16`、`I-20`、`I-23`、`I-24`；状态名映射 `Pending`=`PENDING`、`Processing`=`IN_FLIGHT`、`Compiled`=`PUBLISHED`、`Suppressed`=`SupersededByForget`、`DeadLetter`=`DEAD_LETTERED`，并新增永久拒绝终态 `RejectedSchemaInvalid` 与 `RejectedAuthzRevoked`）收口：

- **租约过期、围栏与续租策略（§2、§4 第 1 步）：** 每次认领或抢占严格单调递增 `lease_fence_token: u64`，权威提交门禁强制校验 1:1 `compile_intent_id` / `outbox_id` / `payload_digest` / `lease_epoch` 绑定（陈旧持有者 fail-closed 拒绝并返回 `LEASE_EPOCH_STALE`），有界租约上限为 `lease_ttl_ms = 30_000`、`max_renewals = 3`、`max_total_lease_duration_ms = 120_000`。
- **可重试与永久错误分类（§3）：** 2xN 错误分类矩阵中，`ERR_FORGET_FENCE_SUPERSEDED` 直接迁移至 `SupersededByForget`，`ERR_SCHEMA_INVALID` / `ERR_AUTHZ_REVOKED` 直接迁移至 `RejectedSchemaInvalid` / `RejectedAuthzRevoked`（均为永久终态：MUST NOT 重试且 MUST NOT 进入 `DEAD_LETTERED`）；仅可重试的瞬时锁冲突 / IO / 下游故障可重试，并在耗尽后进入 `DEAD_LETTERED`。
- **最大重试次数与退避策略（§3）：** 采用单层 Full Jitter 退避（`base = 1s`、`cap = 60s`、`max_attempts = 5`）配合 10% 重试令牌桶预算；仅耗尽全部 5 次尝试后进入 `DEAD_LETTERED`。
- **权威 DLQ 重放角色与授权操作（§5）：** `CompileOutboxReplayOperator` 仅可（MAY）对 `DEAD_LETTERED` 条目发起重放，签发全新 UUIDv7 `AttemptId` 并保留 `origin_attempt_id` 与先前尝试失败证据；重入队前须在 Rank 0 锁外同步通过 Owner I 实时授权校验与 Owner D 实时 `ForgetFence` 复核（任一失败即终态化为 `RejectedAuthzRevoked` 或 `SupersededByForget`，严禁盲目红驱）。
- **发布完成证据 Schema（§4 第 4 步）：** `PublicationCompletionEvidence` 须通过 JSON Schema Draft 2020-12 校验（`$schema: https://json-schema.org/draft/2020-12/schema`、`additionalProperties: false`，必填字段：`event_id`、`compile_intent_id`、`work_item_id`、`attempt_id`、`lease_fence_token`、`published_version_id`、`forget_fence_epoch`、`canonical_commit_cursor`、`committed_at_utc`），并与 `PublicationGateCommitProof` 一同原子提交。
- **发布与发件箱终态化崩溃窗口证明（§4）：** Phase 1 Mode A 单库 `AtomicWriteUnitOfWork` 短 `BEGIN IMMEDIATE` 排他写事务（`max_write_txn_ms = 50 ms`，严格遵守 Rank 0 锁外 I/O 铁律、零持锁外部 RPC）原子执行 5 步提交，覆盖全部 5 个崩溃窗口（`$C_1..C_5$`：围栏检查前、围栏读取后、派生写入前、派生写入后/发件箱写入前、提交持久化落盘前），并基于 WAL 日志幂等恢复。
- **D Forget 推进与 E 处理之间的序列化契约（§4、§6）：** Owner D 的 `InstallForgetFence` 与 `AtomicWriteUnitOfWork` 最终发布事务（`PublishDerivedIfFenceCurrent`）在共享 `brain.sqlite` `BEGIN IMMEDIATE` 线性化边界上建立双边 `$T_{forget}/T_{pub}$` 全序串行屏障，结合 `authz_revocation_fence` 原子 CAS 闭合 Rank 0 至 Txn 2 的 TOCTOU 窗口，并由红队门禁 `GATE-SEC-OBX-01..06` 验证。

权威与生命周期边界保持不变：`03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md` 仍为待 Owner D/E/I 裁决与运行时核验的 Stage 1 `CANDIDATE` 架构契约，F 仍为非拥有者消费者。这些细节 MUST NOT 被静默提升为 `Approved`，也不得从本架构修订推断已有实现或运行时符合性（见 §1.3 与 §5 第 15 项）。

## 3. 规范性要求

### 3.1 类型化输入与权限边界

**R-05-01 — 将 D 所有的 Fence 状态作为独立类型化输入进行消费。**  
输入：涉及 Memory 候选项、版本、lineage、缓存条目、Working Set 条目或 Forget 相关状态的运行时操作。判定条件：该操作适用的 Forget Fence 值以 D 所有的 `ForgetFenceGeneration`/`ForgetFenceCursor` 提供，并保留其 D namespace 以及 operation/target 绑定。结果：F MUST 将该值作为不透明的 owner-issued 类型进行消费，MUST NOT 签发、递增、规范化为无类型的本地计数器，或用其他 cursor 替代它。失败处理：如果缺少所需的 D 所有类型化值或绑定，或者其格式错误、不可用，F MUST 抑制受影响内容并以 fail-closed 方式处理。

**R-05-02 — 保留 operation 与 target-set 绑定。**  
输入：Forget Fence generation 及其关联的 ForgetOperation 和 target-set identity。判定条件：operation reference、不可变 target-set digest 和 ForgetFence namespace 均存在，并且均指向同一个 D 权威 Fence 上下文。结果：F MUST 将完整绑定作为一个整体保留并验证；MUST NOT 将单独的 generation 值视为 Fence 的身份标识。失败处理：任何缺失或不匹配的绑定，在已确认存在矛盾时 MUST 得出 `INVALID`，在无法获取所需权威事实时 MUST 得出 `UNKNOWN`；无论哪种结果，都 MUST 抑制受影响内容。

**R-05-03 — 保持 cursor namespace 相互独立。**  
输入：`ForgetFenceGeneration`、`ProducerRegistrationHighWater`、`IndexWatermark`、`CanonicalCommitCursor`、`AggregateRevision`、`LifecycleEventCursor`、`PermissionEpoch` 和 `ContextVersion`（如存在）。判定条件：每个值仅在其自身 Owner、namespace 和语义范围内解释。结果：F MUST NOT 比较、合并、强制转换、相互替代这些值，或推断 `ForgetFenceGeneration` 与其他所列 cursor 或 epoch 类型之间存在相等或顺序关系。F MUST NOT 将 ProducerRegistrationHighWater 用作 ForgetFence high-water。失败处理：如果某项操作依赖的 namespace 绑定不可用或存在歧义，则 MUST fail-closed，而不是根据数值巧合选择某个 cursor。

**R-05-04 — 强制执行规范十进制表示。**  
输入：用于运行时验证的 Forget Fence generation 或 generation high-water 序列化值。判定条件：该值是匹配 `^(0|[1-9][0-9]*)$` 的字符串。结果：F MUST 拒绝非十进制表示、正负号、除数值 `0` 以外的前导零、空白字符、小数形式以及数值型 JSON 值。失败处理：格式违规 MUST 产生 `INVALID` 并抑制受影响内容；缺失值 MUST 产生 `UNKNOWN` 并抑制受影响内容。

**R-05-05 — 将 proof schema 视为拟议的输入契约，而非 D 已签发 proof 的证明。**  
输入：作为 `forgetFenceCurrentnessProof` 提交的值。判定条件：该 proof 具有 BMCP 定义的封闭对象结构和必需字段，包括 proof reference/digest、`owner_kind` D、ForgetOperation reference、target-set digest、ForgetFence namespace reference、generation、对应的 generation high-water、ProducerRegistrationHighWater、owner snapshot reference/digest、owner gate generation、anti-rollback anchor reference、currentness status 和 signature reference。结果：F MUST 在使用 proof 之前验证其必需结构和绑定。F MUST NOT 仅因为某个对象符合拟议的 H 侧结构，就推断该对象已由 D 签发或签名。失败处理：缺少必需字段或字段格式错误时，在已确认存在矛盾或缺失的情况下 MUST 分别产生 `INVALID` 或 `UNKNOWN`；不得披露任何受影响内容。

**R-05-06 — 保持 target-set digest 与 lineage digest 在语义上的独立性。**  
输入：`target_set_digest`、`lineage_manifest_digest`，以及二者之间任何由 D 权威 manifest 声明的绑定。判定条件：只有在权威 D manifest 明确声明该绑定，并且适用的 digest 域/规范化规则已经确立时，才声明 digest 相等或等价。结果：F MUST NOT 假定 `target_set_digest == lineage_manifest_digest`，不得从一个 digest 推导另一个，也不得用一个替代另一个。失败处理：未声明或无法验证的绑定 MUST 被视为 `UNKNOWN`；明确的矛盾 MUST 为 `INVALID`；两者均抑制受影响内容。

### 3.2 激活

**R-05-07 — 将 Forget 抑制作为激活硬门禁执行。**  
输入：一个激活候选项，以及适用于该候选项 target 和 lineage 的当前 D 权威 Forget Fence 状态。判定条件：该候选项未被适用的 Fence 覆盖，且所需的当前性结果为 `VALID`。结果：F MUST 在评估 relevance、utility、priority、impact、trust weighting、cost 或 activation budget 之前确立该判定条件。被覆盖的候选项 MUST 从激活资格中排除。失败处理：`INVALID` 或 `UNKNOWN` MUST 阻止激活；任何 relevance score、priority class、budget reservation 或调用方紧急程度均不得覆盖该门禁。

**R-05-08 — 在移交前重新验证推荐的新鲜度。**  
输入：一个 ActivationRecommendation，以及其绑定的 Memory 版本、授权上下文和 Forget Fence 绑定。判定条件：在移交检查点，候选项的确切版本及适用的 D Fence 仍保持当前，并且 proof 结果仍为 `VALID`。结果：如果 Fence generation、operation、target 绑定、namespace 或当前性结果自推荐构建以来发生变化，F MUST 将该推荐标记为过期，并重新评估或抑制它。失败处理：如果无法确立当前性，F MUST NOT 将受影响候选项作为符合资格的候选项移交给 G。

**R-05-09 — 绝不重新激活已被 Fence 覆盖的条目。**  
输入：任何先前被 D Forget Fence 覆盖的候选项或推荐，包括从过期索引、事件重放、旧推荐或本地运行时状态中恢复的条目。判定条件：适用的 D 权威 Fence 仍覆盖该 target 或 lineage。结果：F MUST 持续抑制该条目，MUST NOT 因为新的 relevance score、新查询、旧版本引用或本地缓存/Working Set 命中而重新激活它。失败处理：如果覆盖状态或当前性未知，F MUST 在等待权威解析期间继续抑制该条目。

### 3.3 检索

**R-05-10 — 在候选项发出之前门控候选项生成。**  
输入：经过认证的检索请求、可信 Scope/Permission 上下文以及 D 权威 Forget Fence 状态。判定条件：每个后端查询在候选项发出前均绑定可信 scope predicate，并且每个候选项的 target/lineage 均未被适用的 Fence 覆盖，且当前性为 `VALID`。结果：只有符合资格的候选项可以跨越后端适配器边界进入运行时候选缓冲区。失败处理：如果 Fence 状态或执行顺序不可用，则 MUST 阻止发出受影响候选项；F MUST NOT 以先执行全局 top-K、再进行事后过滤的方式替代该要求。

**R-05-11 — 在索引查找后重新验证确切引用。**  
输入：索引命中、确切的 Memory/version 引用、索引分区元数据以及当前 D Fence proof。判定条件：每个命中项在进入后续阶段之前，均须针对规范版本、生命周期、source lineage、适用的 Forget operation、target-set digest、namespace 和 D 权威当前性重新验证。结果：索引元数据和 watermarks MAY 描述投影新鲜度，但 MUST NOT 确立 Forget 抑制状态或 Fence 当前性。失败处理：过期、不匹配、被 Fence 覆盖或无法验证的命中项 MUST 被丢弃或隔离；MUST NOT 进入融合、计数、重排序或结果物化阶段。

**R-05-12 — 门控融合与重排序。**  
输入：来自检索通道的候选项流和 evidence 引用。判定条件：每个候选项均已通过 scope/permission 检查、规范版本/生命周期检查以及 `VALID` 的 D Forget 当前性检查。结果：只有此类候选项和经过独立授权的 evidence 才可以进入融合、去重、排序或重排序阶段。根据检索语义的要求，不同版本和冲突备选项 MUST 保持相互独立。失败处理：任何当前性变为 `INVALID` 或 `UNKNOWN` 的候选项 MUST 从受影响的工作结果中移除；如果无法安全确立剩余结果，F MUST 返回真实、准确的部分结果、降级结果或不可用结果，不得披露受影响内容。

**R-05-13 — 在物化和最终披露前重新检查。**  
输入：被选中用于结果物化、序列化或移交给 G 的候选项。判定条件：在读取受保护字段或 evidence 之前，以及在最终返回/移交之前，适用的 D Fence 当前性 proof 仍为 `VALID`。结果：即使早期阶段已经通过检查并且已收到取消通知，F 仍 MUST 执行这两次检查。失败处理：如果 Fence 已推进、proof 已失效或执行顺序未知，F MUST 丢弃受影响的物化结果，并抑制受影响结果或 fail-closed。

**R-05-14 — 防止延迟及重放的检索结果复活。**  
输入：延迟的通道结果、异步检索完成事件、重放的索引事件、重建输出，或其他在较早 Fence 绑定下生成的结果。判定条件：结果绑定的 Fence 上下文不是当前适用的 D 权威上下文，或者无法确立其当前性。结果：F MUST 拒绝该延迟/重放结果，MUST NOT 将其发布到响应、缓存、Working Set 或 G 移交中。失败处理：丢弃或隔离该结果；不得将其降级为缓存未命中，也不得仅因为其任务先前已获准而接受它。

### 3.4 调度与异步工作

**R-05-15 — 将调度准入和队列条目绑定到 Fence 上下文。**  
输入：提交准入的请求或放入调度器队列的请求。判定条件：请求携带其经过认证的 principal、规范化 scopes、permission context、适用的 Forget Fence reference/generation 及其绑定、所需的 consistency fence，以及 request identity。结果：F MUST 将请求及每个队列条目绑定到其获准时所依据的确切 Fence 上下文。失败处理：如果缺少所需绑定或无法确立该绑定，则 MUST 拒绝或延迟该请求，不得执行受保护操作。

**R-05-16 — 在出队和执行开始时重新验证。**  
输入：已准入的队列条目或已调度的子任务。判定条件：当条目出队以及受保护工作开始之前，绑定的 Fence 上下文仍保持当前且有效。结果：F MUST 在执行前重新验证 D 权威 proof；仅在准入时验证是不充分的。失败处理：`INVALID` MUST 取消/拒绝该工作；`UNKNOWN` MUST 延迟执行或以 fail-closed 方式处理，不得执行受保护工作。

**R-05-17 — 将合并限制为 Fence 绑定完全相同的请求。**  
输入：两个或更多拟议共享进行中执行或刷新合并的请求。判定条件：它们的 principal、scopes、environment、permission context、Forget Fence reference/generation、operation/target/namespace 绑定、query fingerprint、configuration 和 consistency requirements 均兼容，并且在安全共享所要求的所有维度上完全相同。结果：只有在完整授权和新鲜度绑定匹配时，F MAY 进行合并。失败处理：任何不匹配或未知维度 MUST 阻止共享，并要求隔离执行或拒绝请求。

**R-05-18 — 重新验证预取、预热和重试。**  
输入：预取、后台预热、刷新或重试任务，包括延迟或失败后恢复的任务。判定条件：任务的原始 Fence 绑定仍与 D 权威当前上下文匹配，并且其 proof 结果为 `VALID`。结果：F MUST 在任务读取受保护内容之前，以及再次在其发布任何结果或填充之前进行重新验证。失败处理：被 Fence 覆盖、过期或无法验证的任务 MUST 被取消或拒绝；重试 MUST NOT 恢复先前的授权或 Fence 状态。

**R-05-19 — 使取消从属于最终 Fence 检查。**  
输入：受 Forget 通知、撤销、取消、替代或 Fence-generation 变更影响的进行中工作。判定条件：无论是否观察到取消或取消是否已完成，该工作生成的任何结果或填充都仍须接受当前 D Fence 验证。结果：取消 MUST 传播到受影响的工作，但 MUST NOT 仅将取消本身视为安全性证明。失败处理：延迟完成结果 MUST 被丢弃，并且最终返回/填充发布 MUST 独立抑制任何受影响内容。

### 3.5 Working Set 与缓存

**R-05-20 — 将受保护 key 和 Working Set namespace 绑定到完整 Fence identity。**  
输入：受保护的缓存 key、Working Set namespace 或 Working Set 条目。判定条件：适用的 key/namespace 除其他必需的授权、会话、确切版本和查询维度外，还将 D ForgetFence reference 和 generation 与相关的 operation/target/namespace 覆盖范围绑定在一起。结果：F MUST 将 Fence 绑定保留为完整 key 和条目 identity 的组成部分。key 本身 MUST NOT 被视为授权。失败处理：如果缺少必需绑定、绑定不完整或无法验证，F MUST NOT 准入或提供该受保护条目。

**R-05-21 — 在缓存填充或 Working Set 准入前要求当前性有效。**  
输入：拟议的缓存填充或 Working Set 插入操作。判定条件：候选项已通过规范化和独立授权检查，未被当前 D Fence 覆盖，并且在填充准入时具有 `VALID` 的当前性结果。结果：F MUST 仅准入符合资格的内容，并且 MUST 记录准入获准时所依据的确切 Fence 绑定。失败处理：`INVALID` 或 `UNKNOWN` MUST 阻止插入；Fence 发生变化后，任何延迟填充都 MUST NOT 发布内容。

**R-05-22 — 重新验证每次缓存命中和 Working Set 复用。**  
输入：缓存命中、Working Set 引用、物化片段或其他被复用的运行时本地条目。判定条件：在访问 payload 之前以及返回之前，当前 I authorization、规范版本/生命周期、适用的 D Fence 覆盖状态和 D 权威当前性均通过检查。结果：F MUST 仅将缓存 key 视为分区辅助工具，并且 MUST 重新验证每次读取。失败处理：过期或无法验证的条目 MUST 被丢弃或隔离，绝不得仅附带警告后提供；D/I 权威不可用 MUST NOT 将过期命中转换成缓存未命中后，再从同一份过期数据中提供内容。

**R-05-23 — 在 generation 变更时使所有旧 generation 条目失效。**  
输入：针对某个 namespace/operation/target 上下文发生的权威 D Fence generation 变更。判定条件：某个缓存或 Working Set 条目绑定到旧 generation，或者绑定到受影响的 target/lineage。结果：F MUST 立即使每个受影响条目变得不可读取且不可使用，方式包括失效、拒绝、驱逐或隔离。该规则适用于热内存、entity、query、索引派生缓存、Working Set 引用/片段以及进行中的填充。失败处理：如果失效操作不完整、不充分或未经确认，则所有受影响 namespace MUST 保持 fail-closed 并处于隔离状态，直至完成协调。TTL 或最终驱逐 MUST NOT 被用作替代措施。

**R-05-24 — 禁止先恢复、后验证的行为。**  
输入：重新连接、会话恢复、进程重启、缓存恢复或 Working Set 恢复。判定条件：尚未获取当前 I authorization 和 D Fence 状态，也尚未将它们与存储的条目完成协调。结果：F MUST 先完成认证，获取当前 I PermissionEpoch 和 D Forget Fence 状态，协调相关 target/delivery 状态，使旧条目失效，然后才可以恢复经过独立重新授权且未被 Fence 覆盖的确切版本。失败处理：如果无法进行协调或无法确立当前性，F MUST NOT 恢复受保护条目；禁止先恢复、后清理的行为。

### 3.6 当前性结果与合法判定条件

**R-05-25 — 恰好产生三种运行时当前性结果。**  
输入：完整 proof 以及所有 BMCP 要求的验证结果。判定条件：有序检查确立以下三种情况之一：完全通过的 CURRENT proof、明确的矛盾/失败，或不可用/不确定的条件。结果：F MUST 将结果映射为以下三种状态之一，且只能是其中一种：

- `VALID`：所有必需绑定和验证均成功，并且 D 权威当前性判定返回 CURRENT；
- `INVALID`：某项必需绑定或检查明确失败，包括明确的 STALE、签名拒绝、generation 超过其对应的 high-water，或已证实的不匹配；
- `UNKNOWN`：proof 缺失、authority 查询不可用、status 为 UNKNOWN、无法验证 anti-rollback，或其他必需事实无法确立。

失败处理：`INVALID` 和 `UNKNOWN` 均 MUST 抑制受影响内容。MUST NOT 通过重试耗尽、本地数值比较、过期缓存数据或尽力而为的回退方式将 `UNKNOWN` 转换为 `VALID`。运行时代码 MUST NOT 增加第四种状态。

**R-05-26 — 仅强制执行 BMCP 定义的相等判定条件。**  
输入：Forget owner-evidence 字段及其关联的 `forgetFenceCurrentnessProof`。判定条件：严格按照定义检查以下相等关系：

- `evidence["fence_generation"] == currentness_proof["forget_fence_generation"]`；
- `evidence["forget_operation_ref"] == currentness_proof["forget_operation_ref"]`；
- `evidence["target_set_digest"] == currentness_proof["target_set_digest"]`；
- `evidence["forget_fence_namespace_ref"] == currentness_proof["forget_fence_namespace_ref"]`。

结果：F MUST 将这些绑定作为相等判定条件强制执行，并且 MUST NOT 使用不同字段或 cursor 替代任何操作数。失败处理：已确认的不相等 MUST 得出 `INVALID`；缺失或不可用的操作数 MUST 得出 `UNKNOWN`；两种情况均抑制受影响内容。

**R-05-27 — 仅在自身 namespace 内应用 high-water 上界。**  
输入：proof `forget_fence_generation` 及其对应的 `forget_fence_generation_high_water`。判定条件：两个值均具有所要求的十进制格式，并且属于同一个 ForgetFence namespace 和 D 权威 proof 上下文；generation 不超过其对应的 high-water。结果：大于其对应 high-water 的 generation MUST 为 `INVALID`。小于或等于该 high-water 的 generation 仅通过结构性上界检查，MUST NOT 因此确立当前性或 `VALID`。失败处理：缺少或存在歧义的 namespace/high-water 数据 MUST 得出 `UNKNOWN`；已证实的跨 namespace 或数值不匹配 MUST 得出 `INVALID`。

**R-05-28 — 要求 D 权威当前性才能得出肯定结果。**  
输入：结构有效且已通过绑定、snapshot、anti-rollback 和签名检查的 proof。判定条件：D 的权威当前性操作确认该 Fence 是针对绑定的 ForgetOperation、target set 和 namespace 的最新适用 Fence，并且 proof status 为 CURRENT。结果：只有这一 D 权威结果才可以将运行时结果提升为 `VALID`。失败处理：明确的 STALE 或被拒绝的 proof MUST 为 `INVALID`；权威不可用、查询语义不可用或 UNKNOWN status MUST 为 `UNKNOWN`；两种结果均不允许返回受影响内容。

## 4. 判定顺序与失败处理

### 4.1 强制判定顺序

F MUST 按以下顺序评估拟议的 `forgetFenceCurrentnessProof`。不得使用后续判定绕过或修复较早阶段失败的绑定。

1. **D Owner identity。** 确立 proof 绑定到 Owner D。不同或未经验证的 Owner 无法确立 D Forget Fence 当前性。
2. **ForgetOperation reference。** 验证 ForgetOperation reference 及其与 evidence 和 proof 的绑定。
3. **Target-set digest。** 验证不可变 target-set digest 及其与适用 operation 的绑定。
4. **ForgetFence namespace reference。** 验证 namespace reference，并确保 generation 和 high-water 在该 namespace 内解释。
5. **Decimal formats。** 验证 generation 和 generation high-water 的规范十进制字符串表示。
6. **Evidence/proof generation equality。** 要求 evidence `fence_generation` 等于 proof `forget_fence_generation`。
7. **Namespace high-water bound。** 拒绝 generation 大于对应 ForgetFence namespace high-water 的 proof。通过此检查 MUST NOT 被解释为当前性的证明。
8. **Owner snapshot reference and digest。** 验证 snapshot reference 和 digest，以及 snapshot 与 proof 之间所要求的绑定。
9. **Anti-rollback anchor。** 验证 anti-rollback anchor 及其与权威 proof 上下文之间所要求的关系。
10. **Proof signature。** 验证 proof signature，并拒绝无效或不可信的签名。
11. **D Owner ledger currentness。** 查询或消费针对绑定的 operation、target set 和 namespace 的 D 权威当前性判定。F MUST NOT 使用本地计数器比较替代此步骤。
12. **Currentness status。** 将最终的权威 status 和所有前序检查映射为且仅映射为 `VALID`、`INVALID` 或 `UNKNOWN`。

### 4.2 顺序不可互换的原因

这些检查具有严格顺序，因为每项检查都建立了下一项检查具有意义所需的上下文：

- **Identity 和 binding 必须先于数值验证。** 如果没有 Owner、namespace、operation 和 target-set 绑定，generation 值就没有可用的含义。在该 namespace 之外比较 generation 毫无意义。
- **Equality 检查必须先于 high-water 解释。** 必须首先证明 evidence generation 与 proof 指向同一个 generation。对无关值应用 high-water 上界无法验证 evidence。
- **Snapshot 和 anti-rollback 检查必须先于将签名接受为肯定依据。** proof 必须标识其声称代表的权威 snapshot 和 anti-rollback 上下文。签名无法使语义不匹配的 snapshot 或 namespace 绑定变为有效。
- **Signature 验证必须先于肯定披露。** 未被接受签名的 proof 不能授权肯定的当前性结果。
- **D 当前性检查必须最后执行。** 前面的检查确立了被评估 proof 的完整性和身份。只有 D 的权威当前性判定才能确立该 proof 是否代表最新适用的 Fence。任何本地 F 比较都不能将原本为 UNKNOWN 的结果提升为肯定结果。

F MUST NOT 以允许在相关 identity、binding、equality、snapshot、anti-rollback 和 signature 检查成功之前作出肯定披露决定的方式重新排列这些检查。

### 4.3 失败映射

| 条件 | 运行时结果 | 必需的运行时行为 |
|---|---|---|
| Proof 缺失 | `UNKNOWN` | 抑制受影响内容；不得使用旧缓存或 Working Set 条目作为回退。 |
| D 当前性查询不可用 | `UNKNOWN` | 对受影响内容 fail-closed，或返回不披露任何受影响内容的不可用结果。 |
| 当前性 status 明确为 UNKNOWN | `UNKNOWN` | 抑制；不得根据 generation 顺序推断当前性。 |
| 无法验证 anti-rollback | `UNKNOWN` | 隔离受影响条目并抑制披露。 |
| 明确的 STALE status | `INVALID` | 拒绝 proof 并抑制受影响内容。 |
| 签名被拒绝 | `INVALID` | 拒绝 proof 并抑制受影响内容。 |
| D Owner、operation、target、namespace 或 equality 不匹配 | `INVALID` | 拒绝 proof 并抑制受影响内容。 |
| Proof generation 大于其对应的 namespace high-water | `INVALID` | 拒绝 proof 并抑制受影响内容。 |
| Generation 在数值上小于或等于 high-water，但没有 D 当前性结果 | `UNKNOWN` | 不得将该上界视为最新适用性的证明。 |
| 缓存/Working Set 仅部分失效 | 受影响 namespace 在完成协调前为 `UNKNOWN` | 隔离整个受影响 namespace，或以其他方式拒绝所有受影响条目，直至确认失效完整性。 |
| 在命中、填充、恢复或最终返回期间无法访问权威机构 | `UNKNOWN` | 不得提供、发布或恢复受影响内容。 |
| Fence 变更后才完成的延迟任务 | 根据已确立的证据为 `INVALID` 或 `UNKNOWN` | 丢弃完成结果；绝不得发布过期结果。 |

### 4.4 Fail-closed 要求

对于每一个 `INVALID` 或 `UNKNOWN` 结果，F MUST：

1. 抑制受影响的候选项、payload、evidence、缓存条目、Working Set 条目或队列结果；
2. 阻止受影响内容进入融合、重排序、激活、物化、序列化或 G 移交；
3. 在适用情况下取消或隔离受影响的进行中工作和填充；
4. 避免将受影响结果报告为完整或当前；
5. 避免通过错误、遗漏、trace 或 metrics 披露受保护的标识符、计数、分数、存在性或内容；
6. 保留足够的、符合策略安全要求的运行信息，以便诊断失败的检查，但不得将本地诊断状态视为权威 Fence 证据。

可以使用有界重试来获取缺失的权威状态，前提是该重试为只读/幂等操作，遵守请求截止时间和资源限制，并且在当前性仍为 UNKNOWN 时不暴露或复用受影响内容。重试成功 MUST 基于新的权威结果，而不能基于早期 Fence generation 的缓存肯定结果。

## 5. 范围外事项与非声明

本修订仅限于 F 对 Forget Fence 状态的运行时消费与强制执行。本修订不作出以下任何声明：

1. **不声明已实现。** 本修订不声称 BMCP 1.2.17、本修订或任何所列运行时行为已在任何仓库、分支、二进制文件、服务或部署中实现。
2. **不声明下游跨 Owner 实现验收。** 尽管本纯架构文档规范已于 2026-12-09 经 Architecture Governance 批准并完成 #3121 架构核验（对应当前 `approved_version`；英文主文档为 `Canonical / Normative`，中文旁侧译本为 `Non-Canonical / Informative`），本修订不声称已获得 Owner D、Owner E、Owner H 或 Owner I 对下游代码、schema 或运行时符合性的实现验收（见 §1.3、§5.1 与 §5.4）。
3. **不替代规范权威。** 本修订不取代、修订或替换 `08-bmcp-protocol/` 中的规范权威。当运行时消费者行为依赖 D 所有的语义时，适用的 BMCP 和 D-owner 契约仍具有权威性。
4. **不声明测试符合性。** 本修订不声称运行时测试、schema 测试、集成测试或仓库门禁已覆盖或通过本文件中的要求。
5. **不声明 D 已签发。** 本修订不声称 D 已签发 `forgetFenceCurrentnessProof`、接受拟议的 proof 结构、确认其签名语义，或提供所需的当前性查询。
6. **不声明存在 Storage 证据。** 本修订不声称 storage、索引、投影、副本、缓存或物理清理能够提供 Forget 完成或全局擦除的证据。
7. **不声明 proof 真实性。** 本修订不声称某个 proof reference、digest、字段集合、snapshot 或 signature 仅仅因为运行时能够解析它，或因为它符合拟议的 schema，就具有真实性。
8. **不声明物理擦除。** 运行时抑制、失效、拒绝（包括 Event 读取拒绝）、隔离或驱逐并不能证明已完成物理删除或全局 Forget。
9. **不声明 schema 完整性。** 此处的运行时要求不能证明 BMCP schema 增补、D owner-snapshot schema、membership-proof schema 或 Forget evidence schema 已经落地。
10. **不假设 digest 域相同。** 本修订不定义缺失的规范化或 digest 域规则，也不假定 `target_set_digest` 和 `lineage_manifest_digest` 可以互换。
11. **不赋予本地当前性权威。** F 不拥有 ForgetFence namespace、其 high-water、最新适用 Fence 的判定，或权威当前性 proof 的签发和签名权限。
12. **不声明仅凭存在即可获得批准。** 本文件的存在、README 索引条目或将其纳入某个仓库 commit，本身均不能确立 Owner 接受或实现符合性。

13. **不转移 EventStore 权威。** 本文件不将 E 的 Event ingress、持久化 Event 存储、compile-outbox 处理或终态化权威转移给 F。

14. **不允许 I 授权替代。** Producer identity、ScopeRef、Event ID、cursor、本地 Runtime Session 或 cache key 均不是 I authorization decision。

15. **不声明 Outbox 迁移已经实现。** §2.5 的候选状态模型不能证明 durable claim/lease、终态化、重启恢复或 DLQ replay 符合性。


适用权威未提供的任何必需事实均保持为 `NOT_SUPPLIED`。任何未实际执行的验证均保持为 `NOT RUN`。

## 6. 变更日志

| 日期 | 来源 | 变更 |
|---|---|---|
| 2026-12-01 | BMCP 1.2.17 | 初始 Phase 3.8.1-R 运行时侧修订，定义 F 在激活、检索、调度、Working Set 和缓存路径中，对 D 权威 `ForgetFenceGeneration` 和 `forgetFenceCurrentnessProof` 的规范性消费与强制执行（Owner F/R 设计阶段批准 2026-12-02）。 |
| 2026-12-09 | Pure-Arch #3121 | 纯架构文档规范已于 2026-12-09 经 Architecture Governance 批准并完成 #3121 架构核验（对应当前 `approved_version`；英文主文档为 `Canonical / Normative`，中文旁侧译本为 `Non-Canonical / Informative`），新增绑定 #3116 32 码 SSOT 的 §1.4 确定性 Fence-Aware 收敛契约。下游代码实现与运行时测试验收仍未完成（见 §1.3、§5.1 与 §5.4）。 |
| 2026-12-20 | Issue #3406（SEC14-03） | 通过跨引用已落地的 Stage 1 `CANDIDATE` 契约 `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`（`lease_fence_token`、`ERR_FORGET_FENCE_SUPERSEDED`、5 崩溃窗口 `$C_1..C_5$`、`$T_{forget}/T_{pub}$` 序列化、`PublicationCompletionEvidence` 及 `CompileOutboxReplayOperator` 权威 DLQ 重放），收口 §2.5 compile-outbox `UNRESOLVED——需要 E/D/I Owner 决策` 条目；不改变 F 非拥有者边界，亦不声称已获 Owner 批准或实现符合性。 |
