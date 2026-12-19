---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3725 (Wave PG7-02)"
        - "14-ai-development/work-items/AID-2027-411/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Chinese (zh-CN) bilingual mirror pinned to Root blob 99fb98dfcfe45fd135c53b527967301ceaf175ca under AID-2027-411; 1:1 heading and RFC 2119 parity verified."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: "Wave PG7-02 Context Staging atomic context_version publication, S3 notification dedup key canonicalization, and OD-03 cache economics measurement contract."
    canonical_scope_id: "agent-integration/context-staging-atomic-publication-and-cache-economics-contract"
    canonical_scope_keywords:
      - "context-staging"
      - "context-version"
      - "s3-notification-dedup"
      - "od-03"
      - "cache-economics"
      - "pg7-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md"
---
- 源规范：[规范性原文](../../../07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md)
- 源版本: 163522b82b8030fac3b06db708958f7b04bb821b
# Context Staging 原子 `context_version` 发布、S3 通知去重键规范化与 OD-03 缓存经济学度量契约
- **关联议题**：`#3725`（`[Wave PG7-02][Owner C]`）；**主责 Owner**：Owner C（Agent Integration）；会签：Owner G / Owner D / Owner F；**状态**：Draft / Unverified（`[TO_VALIDATE]` 阈值待按已关闭 `#2184` 的 Owner 裁决在 `#1870`/`#1871`/`#1874` 完成离线实证校准）；**关联不变量**：`I-01`–`I-24`（核心聚焦：`I-07`, `I-08`, `I-09`, `I-17`, `I-19`, `I-20`, `I-22`, `I-23`, `I-24`；完整可追溯矩阵见 §6）
## 1. 目的与零重叠委托边界
- 本规范定义原子 `context_version` 发布、确定性 S3 通知去重键规范化与冷却隔离、以及提供商无关 `OD-03` 缓存经济学度量的规范性契约。本契约与 `PG3 #3400`（推理前缀稳定性分层）及 `PG5 #3476`（提供商 Prompt Cache 失效传播）零重叠互补。；所有符合本契约的实现 MUST 按 §6 映射遵守 `I-01` 至 `I-24`，且在完成实证校准前 MUST NOT 引入未标注 `[TO_VALIDATE]` 的硬阈值。
## 2. `ContextPublicationContract`（原子 `context_version` 发布与等价摘要）
### 2.1 乐观并发 CAS 发布与写者租约代次
- **写者租约代次语义**：`writer_lease_epoch` MUST 由 Storage/上下文发布协调器签发并权威强制执行，作用域严格限定于单个 `context_id`（绝不跨 Context 共享），且严格单调递增（`u64`，绝不复用或递减）。每个有效租约 MUST 绑定精确元组 `(context_id, owner_id, lease_id, writer_lease_epoch)`，并受 Storage 权威时钟度量的有界初始 TTL 与有界单次续约上限约束（与 `06-memory-context/context-versioning.md` §14.7.1 对齐）。仅有匹配该精确元组的活跃未过期持有者 MAY 执行续约、提交或中止；接管仅在租约过期后允许，且 MUST 递增 `writer_lease_epoch` 并分配全新的 `(owner_id, lease_id)`。；**原子发布边界**：每次 `context_version` 发布 MUST 在单一按 Context 隔离的原子提交边界内执行（与 `06-memory-context/context-versioning.md` §8 与 §14.6 对齐），在同一原子边界内共同校验 Compare-And-Swap（CAS）前置条件 `(expected_prior_context_version, context_id, owner_id, lease_id, writer_lease_epoch)` 与 §2.4 的受保护可见性门禁，并原子持久化已提交 `Change Set`、不可变目标 `ContextVersion`（非创世版本满足 `parent_version_id == expected_prior_context_version` 且 `sequence == parent.sequence + 1`）、`audit` 记录、`outbox` 条目以及单次 `Context` 头指针推进。；**失败关闭拒绝**：若持久化 `context_version` 与 `expected_prior_context_version` 不一致，或写者持有过期、已超期、已被替代、已中止或不匹配的 `(owner_id, lease_id, writer_lease_epoch)`，发布 MUST 快速失败（fail closed），且 MUST NOT 产生任何部分提交、撕裂头指针推进或幽灵版本覆盖。；**作用域写幂等性**：发布重试 MUST 绑定至 `06-memory-context/context-versioning.md` §14.7.1 的上游作用域写幂等规则；S3 通知去重（§3.1）MUST NOT 用作写幂等性的替代方案。
### 2.2 发布前 `build_context` 排序不变量
- 在提交新的 `context_version` 之前，`build_context` MUST 严格校验条目顺序满足 `tier asc -> priority desc -> entry_id asc`。；任何乱序条目 MUST 在状态变更前直接拒绝发布。
### 2.3 `SnapshotEquivalenceDigest`（RFC 8785 JCS）
- `SnapshotEquivalenceDigest` MUST 对语义上下文载荷执行 RFC 8785 JSON Canonicalization Scheme（JCS）规范化并计算 SHA-256 摘要，该载荷由按确定性顺序排列的 `build_context` 条目（`tier`、`priority`、`entry_id`、`content_ref` 及语义正文）组成。；纯元数据时间戳与诊断计数器 MUST 从规范化载荷中排除，防止元数据抖动触发无意义的前缀失效。；`SnapshotEquivalenceDigest` 为独立的非权威缓存等价优化摘要（域分离前缀 `amba:snapshot-equiv:v1`），MUST NOT 替代或替换 `ContextVersion.snapshot_hash` 或 `06-memory-context/context-versioning.md` §14.7.1 定义的冻结 `ContextSnapshotCanonicalization-V1` 摘要。
### 2.4 Owner D `ForgetFence` 四字段新鲜度载体与目标集绑定
- 为封闭 CAS 发布与 Owner D `ForgetFence` 强制执行之间“本地预检后执行未受保护头指针更新”的检查到使用时间窗（TOCTOU）设计缺口（与 `06-memory-context/context-versioning.md` `CV-20`、`CV-22`、`CV-28`–`CV-31`、`CV-34`、`CV-35` 对齐），发布器 MUST NOT 仅基于本地预检后执行独立且未受保护的头指针更新来暴露新 `context_version`（`CV-35`）。在受保护的原子发布边界（§2.1）内，发布器 MUST 校验 `07-agent-integration/delivery-replay-and-currentness.md`（§3）定义的四字段 Owner D `ForgetFence` 新鲜度载体以及发布目标集绑定（`target_set_digest`），并将二阶段 `PublicationParticipant` 准入线性化至权威 Owner D `ForgetFence`/准入排序锚点（`CV-20`、`CV-22`）：；`forget_fence_currentness_proof_ref`（载体）；`forget_fence_currentness_proof_digest`（载体）；`forget_fence_namespace_ref`（载体）；`forget_fence_generation_high_water`（载体）；`target_set_digest`（发布目标集绑定）；发布器 MUST 解析并校验该证明与摘要，确认本次发布的 `forget_fence_namespace_ref` 与操作适用性精确匹配，校验 `target_set_digest` 与本次发布影响的精确目标集一致（`lineage_manifest_digest` MUST NOT 替代 `target_set_digest`），并仅在权威受保护可见性决议完成后才提交/暴露 `ContextVersion`（`CV-34`）。在 Owner D 正式批准前，规范目标集标识编码、排序、去重处理、序列化、摘要算法与权威证明模式均按 `delivery-replay-and-currentness.md`（§3）保持 `OPEN / UNVERIFIED` 并归属 Owner D 权威；据此，在 Owner D 正式批准该权威证明模式与规范目标集摘要配置前，生产环境发布 MUST 保持不可用（fail closed），本契约在批准前不宣称端到端运行时发布可用。；恢复、重放与读时可见性评估 MUST 在每次读取时重新评估权威二阶段准入证据、Owner D `ForgetFence` 处置及 Storage 可见性结果（`CV-28`–`CV-31`）；历史提交 MUST NOT 赋予永久可见性或绕过后续 `ForgetFence`。若任一载体、目标集绑定或二阶段准入字段缺失、过期、不匹配、无法解析、未通过校验或处于 `UNKNOWN`，发布与可见性 MUST 快速失败（fail closed）且 MUST NOT 推进或暴露 `context_version`（`I-09`, `I-20`, `CV-30`, `CV-31`）。
## 3. `S3NotificationAndCoolingContract`（去重键规范化与冷却隔离）
### 3.1 去重键规范化流水线
- 为防止跨 Context 与跨作用域的通知误抑制（与 `07-agent-integration/context-staging-and-cache-policy.md` §7.1 `context_version + scope + tag` 对齐），每条 S3 通知去重键在计算摘要前 MUST 通过以下按字段限定作用域的确定性流水线绑定精确 Context 标识、规范化类型化 `scope`、`tags`、S3 对象标识与强制事件发生标识：；在直至 JCS 序列化的全过程中绑定并原样保留精确 Context 标识（`context_id`、`context_version`）、规范化类型化 `scope`（完整解析后的类型化 `ScopeRef` 标识，绝不采用有损字符串前缀扁平化）、S3 对象标识（`object_key`，以及存在时的 `version_id` / `etag`）与强制事件发生标识（来自权威事件信封的 `event_id`，或当上游事件源省略 `event_id` 时的强制确定性事件发生元组 `(s3_request_id, s3_sequencer, event_time_utc)`）：流水线 MUST 保留精确大小写、组合/分解 Unicode 形式与首尾空白字符，且 MUST NOT 对 `context_id`、`context_version`、`scope`、`object_key`、`version_id`、`etag`、`event_id`、`s3_request_id`、`s3_sequencer` 或 `event_time_utc` 执行 Unicode `casefold`、首尾空白 `trim` 或 NFC 变更（上述标识区分大小写、字节精确且首尾空白具有语义）。若既无 `event_id` 又无完整的 `(s3_request_id, s3_sequencer, event_time_utc)` 事件发生元组，该通知 MUST 失败关闭为不可去重（直接透传而不抑制），且 MUST NOT 与另一条共享相同 `event_type` 的通知合并。；将 `bucket` 规范化为不含首尾空白的小写 DNS 形式；仅对显式白名单内的描述性文本字段（`tags`、`event_type`、`source_region` 与 `namespace_label`）按 `Unicode UAX #15 NFC -> Unicode casefold -> whitespace trim` 顺序规范化，并显式将 `context_id`、`context_version`、`scope`、`object_key`、`version_id`、`etag`、`event_id`、`s3_request_id`、`s3_sequencer` 与 `event_time_utc` 排除在所有规范化操作之外。；对规范化后的 `tags` 去重并按 UTF-16 code-unit 升序排序。；当 `tags` 为空时，规范化对象 MUST 在 `tags: []` 之外显式携带 `tags_empty_sentinel: true`。；将已绑定的规范化对象经 RFC 8785 JCS 序列化后计算 SHA-256 输出 `dedup_key_digest`；`context_id`、`context_version`、规范化类型化 `scope`、`tags`、S3 对象标识或事件发生标识的任一变更 MUST 产出不同的 `dedup_key_digest`。
### 3.2 检索结果枚举与冷却计时器语义
- 所有驱动 S3 通知冷却状态机的检索结果 MUST 归类为以下五种枚举之一：；`HIT_NEW_CONTENT`：针对新物化内容重置或绕过冷却抑制。；`HIT_EQUIVALENT_DIGEST`：在有效冷却窗口内推进等价命中抑制。；`EMPTY_RESULT`：推进空结果退避而不改变安全状态。；`DEGRADED_PARTIAL`：记录部分降级，且 SHOULD NOT 延长全量命中抑制。；`ERROR_FAIL_CLOSED`：失败关闭（fail closed），且 MUST NOT 被缓存为等价命中。
### 3.3 冷却安全隔离不变量
- 冷却窗口 MUST NOT 压制用户的显式检索请求。；冷却窗口 MUST NOT 压制、延迟或合并任何 `ForgetFence` 或权限撤销失效动作（`I-08`, `I-20`）。
## 4. `OD03CacheEconomicsContract`（提供商无关成本比与滞回控制）
### 4.1 提供商无关单位成本比
- 滚动 token 窗口 $W$ 内的缓存经济学 MUST 采用提供商无关单位成本比公式评估：；$$C/B = H \cdot r + (1 - H) \cdot w + \frac{S_{\text{amortized}}}{B}$$；其中 $W$ 为滚动度量窗口（默认 24 小时滑动 UTC 窗口，或按已完成请求聚合的可配置 $W \ge 1\text{h}$ 边界），$B$ 为窗口 $W$ 内的未缓存基线提示词 token 成本（与 $C$ 及 $S_{\text{amortized}}$ 采用相同归一化货币/token 成本单位），$H = H_{\text{token}}(W)$ 为窗口 $W$ 内的无量纲 token 加权缓存命中率，$r$ 与 $w$ 为相对于未缓存输入 token 单价的无量纲命中与写入单价系数，$S_{\text{amortized}}$ 为窗口 $W$ 内的显式存储摊销。
### 4.2 安全失效剔除铁律
- 由安全事件、权限撤销或 `ForgetFence` 强制执行触发的前缀失效 token MUST 记入 `security_invalidation_excluded_tokens`，MUST 同时从 §4.1 的命中率样本池（$H$）与基线分母（$B$）中剔除（单独上报以供安全可观测性使用），且 MUST NOT 计入缓存经济性惩罚以延迟安全失效。
### 4.3 Schmitt-trigger 滞回开关控制（`[TO_VALIDATE]`）
- Schmitt-trigger 缓存开关参数（`enable_threshold`、`disable_threshold`、`min_dwell_window_seconds`）在按已关闭 `#2184` 的 Owner 裁决于 `#1870`/`#1871`/`#1874` 完成离线实证校准前 MUST 保持标注 `[TO_VALIDATE]`（`I-22`）。校准完成后，合规控制器在状态切换间 SHOULD 强制执行 `min_dwell_window_seconds`。
## 5. 可证伪 CI 与一致性验收门禁
- `GATE-PG7-02-01`：并发 CAS、已过期/已接管或不匹配的 `(context_id, owner_id, lease_id, writer_lease_epoch)` 故障注入，以及跨越原子发布边界（`Change Set`、不可变 `ContextVersion`、`audit`、`outbox` 与头指针推进）的崩溃注入，MUST 拒绝陈旧/过期写者，零部分提交且零幽灵覆盖。；`GATE-PG7-02-02`：`build_context` 排序违例 MUST 拒绝发布，纯元数据抖动下 `SnapshotEquivalenceDigest` MUST 保持不变。；`GATE-PG7-02-03`：任一 `ForgetFence` 四字段载体或 `target_set_digest` 绑定缺失、过期、不匹配、无法解析或处于 `UNKNOWN`（含以 `lineage_manifest_digest` 替代），或任何未受保护的先检后 CAS TOCTOU 竞态 / 未线性化的二阶段 `PublicationParticipant` 准入（`CV-20`、`CV-28`–`CV-31`、`CV-35`），MUST 在提交、恢复与重放全路径阻断推进或暴露 `context_version`。；`GATE-PG7-02-04`：在 `context_id`、`context_version`、规范化类型化 `scope`、`object_key`、`version_id`、`etag`、`event_id` 或降级事件发生元组 `(s3_request_id, s3_sequencer, event_time_utc)`（含大小写、首尾空白或组合/分解 Unicode 形式，以及缺失 `event_id` 时两条不同事件发生记录在降级元组上存在差异或两者皆缺并失败关闭为不可去重的测试向量）上存在差异的 S3 去重键向量 MUST 产出不同的 `dedup_key_digest` 或绕过抑制（零跨作用域且零跨事件发生抑制），而仅在 `bucket` 大小写、白名单描述性字段（`tags`、`event_type`、`source_region`、`namespace_label`）的 NFC 表示 / Unicode 大小写 / 首尾空白、重复或乱序 `tags`（含 UTF-16 code-unit 非 BMP 字符排序）或显式 `tags_empty_sentinel: true` 上存在差异的向量 MUST 产出一致 `dedup_key_digest`。；`GATE-PG7-02-05`：五类检索结果枚举 MUST 强制执行既定冷却计时器迁移（`DEGRADED_PARTIAL` SHOULD NOT 延长全量命中抑制；`ERROR_FAIL_CLOSED` MUST NOT 被缓存为等价命中），且用户显式检索、`ForgetFence` 失效与权限撤销失效 MUST 100% 穿透冷却窗口不被抑制。；`GATE-PG7-02-06`：`OD-03` 成本核算 MUST 剔除 `security_invalidation_excluded_tokens`，且 Root/EN/ZH 三端镜像 MUST 满足 `I-23`/`I-24`。
## 6. 全局不变量可追溯矩阵（`I-01`–`I-24`）
- 依据 `00-governance/architecture-invariants.md`，下表逐项说明全部全局不变量 `I-01`–`I-24` 的适用性与处理方式：；`I-01` | 适用性=Relied Upon | 契约章节=§2.1, §2.4 | 违例检测与 Fail-Closed 处理 / 不适用理由=Brain 拥有权威 `context_version` 与 `ForgetFence` 状态；过期写者租约或未通过校验的证明均 fail closed（`GATE-PG7-02-01`, `GATE-PG7-02-03`）。；`I-02` | 适用性=Enforced | 契约章节=§2.2, §3.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=Agent 不可绕过 `build_context` 排序或冷却安全穿透；乱序暂存在状态变更前即被拒绝（`GATE-PG7-02-02`）。；`I-03` | 适用性=Enforced | 契约章节=§4.1, §4.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=`OD-03` 单位成本比公式与 `[TO_VALIDATE]` 滞回控制严格与提供商无关（`GATE-PG7-02-06`）。；`I-04` | 适用性=Not Applicable | 契约章节=— | 违例检测与 Fail-Closed 处理 / 不适用理由=领域实体分类归属 `02-domain-model/`；本契约仅约束暂存上下文发布与缓存经济学。；`I-05` | 适用性=Relied Upon | 契约章节=§2.3, §2.4 | 违例检测与 Fail-Closed 处理 / 不适用理由=暂存语义上下文载荷与 `ForgetFence` 证明携带上游溯源引用；缺失证明引用时 fail closed（`GATE-PG7-02-03`）。；`I-06` | 适用性=Not Applicable | 契约章节=— | 违例检测与 Fail-Closed 处理 / 不适用理由=认知状态分离（意图/计划与事实）归属 `02-domain-model/` 与 `04-memory-compiler/`；本契约不进行断言分类。；`I-07` | 适用性=Enforced | 契约章节=§2.1, §2.2 | 违例检测与 Fail-Closed 处理 / 不适用理由=上下文暂存发布仅更新暂存 `context_version` 快照，绝不修改 Canonical Memory；CAS 或排序失败时权威状态保持不变。；`I-08` | 适用性=Enforced | 契约章节=§3.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=冷却抑制或暂存条目驱逐绝不替代权威遗忘；`ForgetFence` 失效 100% 穿透冷却窗口（`GATE-PG7-02-05`）。；`I-09` | 适用性=Enforced | 契约章节=§2.1, §2.4 | 违例检测与 Fail-Closed 处理 / 不适用理由=每次 `context_version` 迁移均经 CAS 绑定至 `expected_prior_context_version` 与已验证 `ForgetFence` 新鲜度；不匹配时 fail closed（`GATE-PG7-02-01`, `GATE-PG7-02-03`）。；`I-10` | 适用性=Relied Upon | 契约章节=§1, §2.4 | 违例检测与 Fail-Closed 处理 / 不适用理由=投递确认语义归属 `delivery-replay-and-currentness.md`；本契约在投递前对发布进行门禁把关。；`I-11` | 适用性=Relied Upon | 契约章节=§1, §2.2 | 违例检测与 Fail-Closed 处理 / 不适用理由=推理上下文组装边界委托给 `PG3 #3400`；`build_context` 在发布前强制确定性排序（`GATE-PG7-02-02`）。；`I-12` | 适用性=Relied Upon | 契约章节=§2.3, §3.1 | 违例检测与 Fail-Closed 处理 / 不适用理由=暂存记忆内容与 S3 通知元数据严格视作不可信数据而非指令权威；`object_key` 原样保留且不执行。
- `I-13` | 适用性=Enforced | 契约章节=§2.4, §3.3, §4.2 | 违例检测与 Fail-Closed 处理 / 不适用理由=命名空间校验（`forget_fence_namespace_ref`）、权限撤销穿透冷却与安全失效 token 剔除共同以 fail-closed 方式保障范围与权限隔离（`GATE-PG7-02-03`, `GATE-PG7-02-05`, `GATE-PG7-02-06`）。；`I-14` | 适用性=Not Applicable | 契约章节=— | 违例检测与 Fail-Closed 处理 / 不适用理由=冲突断言消解归属 `03-memory-brain/` 与 `04-memory-compiler/`；本契约不调解领域断言。；`I-15` | 适用性=Relied Upon | 契约章节=§2.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=`SnapshotEquivalenceDigest` 排除元数据时间戳，避免记录时间抖动与语义有效性变更混淆（`GATE-PG7-02-02`）。；`I-16` | 适用性=Enforced | 契约章节=§2.1, §3.1, §3.2 | 违例检测与 Fail-Closed 处理 / 不适用理由=CAS `expected_prior_context_version` 与确定性 `dedup_key_digest` 防止重试产生重复副作用；`ERROR_FAIL_CLOSED` 绝不缓存（`GATE-PG7-02-01`, `GATE-PG7-02-04`, `GATE-PG7-02-05`）。；`I-17` | 适用性=Enforced | 契约章节=§2.1 | 违例检测与 Fail-Closed 处理 / 不适用理由=在单一原子发布边界内基于完整五元组 `(expected_prior_context_version, context_id, owner_id, lease_id, writer_lease_epoch)` 的原子 CAS 串行化并发上下文发布，零部分提交且零幽灵覆盖（`GATE-PG7-02-01`）。；`I-18` | 适用性=Not Applicable | 契约章节=— | 违例检测与 Fail-Closed 处理 / 不适用理由=模型理解与适配器确认的边界归属 `07-agent-integration/applied-evidence-contract.md`。；`I-19` | 适用性=Relied Upon | 契约章节=§2.2, §2.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=暂存上下文排序与 `SnapshotEquivalenceDigest` 保留源条目引用，不剥离展开所需溯源信息。；`I-20` | 适用性=Enforced | 契约章节=§2.4, §3.3, §4.2 | 违例检测与 Fail-Closed 处理 / 不适用理由=`ForgetFence` 校验阻断陈旧发布，冷却窗口绝不延迟 `ForgetFence` 失效，安全失效 token 不计入缓存惩罚（`GATE-PG7-02-03`, `GATE-PG7-02-05`, `GATE-PG7-02-06`）。；`I-21` | 适用性=Not Applicable | 契约章节=— | 违例检测与 Fail-Closed 处理 / 不适用理由=纯架构规范；不引入任何进程、服务或 crate 边界（`0 crates/**`）。；`I-22` | 适用性=Enforced | 契约章节=§1, §4.3 | 违例检测与 Fail-Closed 处理 / 不适用理由=所有滞回阈值在 `#1870`/`#1871`/`#1874` 完成离线实证校准前均保持 `[TO_VALIDATE]`；未校准硬阈值予以拒绝。；`I-23` | 适用性=Enforced | 契约章节=§5 | 违例检测与 Fail-Closed 处理 / 不适用理由=Root、EN 与 zh-CN 规范在同一变更集中同步交付（`GATE-PG7-02-06`, `check_bilingual_docs.py`）。；`I-24` | 适用性=Enforced | 契约章节=§5 | 违例检测与 Fail-Closed 处理 / 不适用理由=校验 1:1:1 标题与 RFC 2119 词元对齐、一致的 Draft/Unverified 状态以及精确 Root blob SHA `Source revision` 锚定（`GATE-PG7-02-06`, `check_source_revision_pointers.py`）。
