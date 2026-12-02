---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: "ai-development"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "4716c9e1a092cb30354367dda0c0088a3361dba2e5ee0ef09f5ef2be22f4d462"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.md"
        - "14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.en.md"
        - "Owner B/D/H joint design-stage ADR approval 2026-12-02 (contract design frozen; implementation unauthorized & unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "B/D/H 联合设计阶段 ADR 已于 2026-12-02 批准（契约设计冻结）；实现修改仍未授权且为 Unverified。"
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
    canonical_status: "Candidate"
    canonical_scope: "Proposed TypedEngineeringMemory data contract for AIMB and its adapter interoperability boundary."
    canonical_scope_id: "ai-development/typed-engineering-memory-contract"
    canonical_scope_keywords:
      - "TypedEngineeringMemory"
      - "typed-engineering-memory"
      - "engineering-memory"
      - "ADR-RUN-004"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
---

# ADR-RUN-004：新增 TypedEngineeringMemory 类型化工程记忆契约

- **Status:** APPROVED — 2026-12-02，Owner B/D/H 联合设计阶段批准（USER-PRINCIPAL-DELEGATED）；仅冻结规范性契约设计，实现仍未获授权且状态为 Unverified。
- **Date:** 2026-11-30
- **Work Item:** AID-2026-555
- **Risk:** R2 — 仅规范性数据契约设计；不含实现、存储迁移、运行时集成或 CI 变更。
- **Decision authority:** USER-PRINCIPAL-DELEGATED；记录 Owner B/D/H 于 2026-12-02 给出的有界联合设计阶段 ADR 批准，仅授权冻结规范性契约设计；不授权任何实现、存储迁移、运行时集成或 CI 变更，所有实现仍为 Unverified。
- **Target repository:** `oahcom/AiMemoryBrainArchitecture`
- **Target crate:** `bmcp-protocol`
- **Related:** AID-2026-517；PR #1854；adapter `docs/architecture/engineering-memory-model.md`；adapter 契约变更 #121。
- **Related adapter design:** `oahcom/ai-memory-adapter`, `docs/architecture/engineering-memory-model.md` v1.0; commit `5b49ff5`

---

## 1. Context

PR #1854 已在 2026-11-30 合入 main，新增 `bmcp_protocol::engineering_memory`，提供纯数据契约 `EngineeringMemory`。

当前契约包含：

- `id: String`
- `session_id: String`
- `work_item_id: Option<String>`
- `content: String`
- `embedding: Option<Vec<f32>>`
- `metadata: serde_json::Value`
- `created_at: String`
- `access_count: i32`
- `last_accessed: String`

其严格解析拒绝重复 JSON key、未知根字段和非法字段值；`work_item_id` 缺失时兼容解释为 `None`。摘要通过 `serde_json::to_vec` 对结构体序列化后计算 SHA-256。

该结构适合表达通用、兼容性的扁平工程记忆，但没有明确区分冻结约束、可演化工作记录和精确工程事实锚点，也没有类型化身份键、替代关系或类型专属约束。

Adapter 的工程记忆模型已定义六类记录，但尚未形成 Rust 类型实现。AIMB 必须建立与该模型兼容的类型化数据契约，同时不得破坏 #1854 已合入的兼容接口。

本 ADR 冻结类型化契约的结构、语义、身份和摘要规则。它不授权本轮修改实现代码。

## 2. Decision

### 2.1 决策摘要

**保留 `EngineeringMemory` 作为既有扁平兼容契约，新增独立的 `TypedEngineeringMemory` tagged union 表达六类有明确身份、权限、生命周期和证据语义的工程记录；两者共存，不把旧结构改造成包含大量可选字段的类型化大对象，也不把 `metadata` 升格为第二套 schema。**

### 2.2 类型集合与 tag

新增公开类型：

- `TypedEngineeringMemory`
- `TypedMemoryEnvelope`
- `TypedMemoryPayload`
- 六个类型专属 payload 类型
- 类型专属状态枚举和错误类型

类型化记录使用明确的 `record_type` 字符串 tag：

| JSON tag | Rust 变体 | Rust payload 类型 | 语义 |
|---|---|---|---|
| `invariant` | `Invariant` | `InvariantPayload` | 持续有效的工程不变量 |
| `ruling` | `Ruling` | `RulingPayload` | 经授权批准的工程裁决 |
| `open_finding` | `OpenFinding` | `OpenFindingPayload` | 当前问题、风险或阻塞项 |
| `attempt_record` | `AttemptRecord` | `AttemptRecordPayload` | 一次具体、可追溯的执行尝试 |
| `anti_pattern` | `AntiPattern` | `AntiPatternPayload` | 从可追溯失败中提取的稳定失败模式 |
| `exact_anchor` | `ExactAnchor` | `ExactAnchorPayload` | 与仓库、PR、base/head SHA 和 CI 状态绑定的事实快照 |

Rust 逻辑结构：

- `TypedEngineeringMemory` 是统一记录对象。
- `TypedMemoryEnvelope` 表示所有类型共享的 envelope。
- `TypedMemoryPayload` 是六个 payload 的 tagged union。
- 每条记录必须且只能包含一个类型 payload。
- JSON 根对象必须明确包含 `record_type` 和 `payload`。
- `record_type` 与 payload 变体必须一致，不允许二者互相矛盾。

统一 JSON 结构：

```json
{
  "record_id": "550e8400-e29b-41d4-a716-446655440000",
  "schema_version": 1,
  "work_item_id": "AID-2026-517",
  "repo": "oahcom/AiMemoryBrainArchitecture",
  "created_at": "2026-11-30T20:00:00Z",
  "created_by_role": "Coordinator",
  "source_event_id": "evt-001",
  "source_sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "payload_hash": "64-character-lowercase-sha256",
  "lifecycle_state": "active",
  "supersedes_record_id": null,
  "record_type": "invariant",
  "payload": {
    "invariant_key": "reviewer-isolation",
    "statement": "Reviewer must not read Implementer private session narratives.",
    "scope": "repository",
    "authority": "Owner",
    "effective_from": "2026-11-30T20:00:00Z",
    "severity": "critical"
  }
}
```

上述示例定义结构形状，不构成对具体工程不变量的新增授权。

### 2.3 Common envelope

所有六类记录共享以下字段：

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `record_id` | `String` | 是 | UUID 字符串；必须为合法 UUID，规范输出使用小写、连字符格式 |
| `schema_version` | `u32` | 是 | 当前为 `1`；不接受未知版本 |
| `work_item_id` | `String` | 是 | 非空白；不得缺失、为 null 或使用空字符串 |
| `repo` | `String` | 是 | `owner/repository` 格式；两个部分均非空 |
| `created_at` | `String` | 是 | 非空；生产者必须输出 RFC3339 UTC 时间 |
| `created_by_role` | `String` | 是 | 非空；使用已定义角色标识 |
| `source_event_id` | `String` | 是 | 非空、可追溯的来源事件标识 |
| `source_sha` | `String` | 是 | Git object SHA；支持 40 位或 64 位十六进制形式 |
| `payload_hash` | `String` | 是 | 64 位小写十六进制 SHA-256，计算对象为 payload 的 canonical JSON 字节 |
| `lifecycle_state` | `LifecycleState` | 是 | 见下方生命周期定义 |
| `supersedes_record_id` | `Option<String>` | 否 | UUID；仅在授权替代既有记录时填写 |

`LifecycleState` 取值：

- `active`
- `superseded`
- `revoked`
- `closed`

规则：

1. `Invariant` 和 `Ruling` 的有效性由 `active`、`superseded`、`revoked` 决定；不得通过普通执行写入将其改写为新内容。
2. `OpenFinding` 使用 payload 内的 finding 状态表达处理进度；envelope 的 `closed` 仅表示该记录生命周期终结，不代表删除。
3. `AttemptRecord` 和 `ExactAnchor` 是历史事实记录，创建后不得覆盖或修改；如需纠错，追加新记录并保留原记录。
4. `AntiPattern` 可以被新记录替代，但不得删除来源记录。
5. `supersedes_record_id` 必须指向同一 repo、同一 work item 范围内存在的旧记录；替代关系必须由授权来源确认。
6. 没有有效替代关系时，冲突记录必须同时保留，不得使用 last-write-wins 消解冲突。
7. `source_sha` 表示该记录的来源工程版本，不等于当前仓库 head，也不代表当前 CI 状态。

角色标识的初始允许值：

- `Coordinator`
- `Implementer`
- `Reviewer`
- `Owner`
- `System`

授权矩阵由上层权限系统执行；数据 crate 只负责验证字段形状和枚举值，不自行授予权限。

### 2.4 六类 payload 精确定义

#### 2.4.1 Invariant

tag：`invariant`  
Rust 变体：`Invariant`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `invariant_key` | `String` | 是 | 非空；同一 repo、work item、authority 范围内稳定唯一 |
| `statement` | `String` | 是 | 非空；描述持续有效的约束 |
| `scope` | `String` | 是 | 非空；明确适用范围 |
| `authority` | `String` | 是 | 非空；记录批准来源 |
| `effective_from` | `String` | 是 | 非空；生产者输出 RFC3339 UTC |
| `severity` | `Severity` | 是 | `info`、`warning`、`blocking`、`critical` |

Identity key：

`(repo, work_item_id, invariant_key, authority)`

Invariant 不因测试通过、普通实现变更或 Implementer 写入而自动失效。修改必须新增记录，并通过 `supersedes_record_id` 建立授权替代关系。

#### 2.4.2 Ruling

tag：`ruling`  
Rust 变体：`Ruling`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `ruling_key` | `String` | 是 | 非空；同一 repo、work item、authority 范围内稳定唯一 |
| `decision` | `String` | 是 | 非空；明确已批准的决定 |
| `rationale` | `String` | 是 | 非空；说明裁决依据 |
| `scope` | `String` | 是 | 非空；明确适用范围 |
| `authority` | `String` | 是 | 非空；批准主体或授权来源 |
| `effective_from` | `String` | 是 | 非空；生产者输出 RFC3339 UTC |

Identity key：

`(repo, work_item_id, ruling_key, authority)`

Ruling 只能被新的授权 Ruling 替代。普通执行结果、Finding、Attempt 或模型叙述不得隐式修改它。

#### 2.4.3 OpenFinding

tag：`open_finding`  
Rust 变体：`OpenFinding`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `finding_id` | `String` | 是 | 非空；全局稳定标识 |
| `severity` | `Severity` | 是 | `info`、`warning`、`blocking`、`critical` |
| `category` | `String` | 是 | 非空；如 `bug`、`security`、`protocol`、`blocker` |
| `statement` | `String` | 是 | 非空；描述发现内容 |
| `first_seen_sha` | `String` | 是 | 40 或 64 位十六进制 Git SHA |
| `first_seen_at` | `String` | 是 | 非空；生产者输出 RFC3339 UTC |
| `status` | `FindingStatus` | 是 | `open`、`acknowledged`、`resolved`、`rejected`、`superseded` |
| `close_verified_sha` | `Option<String>` | 否 | 40 或 64 位十六进制 Git SHA |
| `close_verified_at` | `Option<String>` | 否 | 非空时为 RFC3339 UTC |
| `verification_evidence_ref` | `Option<String>` | 否 | 非空的证据引用 |

Identity key：

`(repo, work_item_id, finding_id)`

状态规则：

- `open`：已发现，尚未确认处理。
- `acknowledged`：责任方已确认，但未证明解决。
- `resolved`：必须同时提供 `close_verified_sha`、`close_verified_at` 和 `verification_evidence_ref`。
- `rejected`：必须有可追溯的拒绝依据；拒绝不是删除。
- `superseded`：必须由新记录替代，并保留替代关系。

`resolved` 不得只凭 Implementer 自述或一次未锚定的测试结果成立。

对 `blocking` 或 `critical` Finding，关闭必须由独立验证证据支持。若当前 PR head 与 `close_verified_sha` 不一致，则该关闭状态不得被解释为当前 head 已验证通过。

**Blocker 归并规则：**不新增独立 `Blocker` 变体。Blocker 是 `OpenFinding` 的一种类别，使用 `category = "blocker"`，并通常使用 `severity = "blocking"`。理由是 Blocker 与 Finding 共享发现、证据、状态流转和关闭语义；独立类型会造成重复状态机及重复身份规则。

#### 2.4.4 AttemptRecord

tag：`attempt_record`  
Rust 变体：`AttemptRecord`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `attempt_id` | `String` | 是 | 非空；全局稳定标识 |
| `role` | `String` | 是 | 非空；执行角色 |
| `action` | `String` | 是 | 非空；执行动作 |
| `input_anchor` | `String` | 是 | 非空；输入版本或事实锚点引用 |
| `result` | `AttemptResult` | 是 | `succeeded`、`failed`、`incomplete`、`cancelled` |
| `error_fingerprint` | `Option<String>` | 否 | 非空时为稳定错误指纹 |
| `started_at` | `String` | 是 | 非空；生产者输出 RFC3339 UTC |
| `ended_at` | `String` | 是 | 非空；生产者输出 RFC3339 UTC，不能早于开始时间 |
| `artifact_refs` | `Vec<String>` | 是 | 可为空；每项必须非空 |
| `related_finding_ids` | `Vec<String>` | 是 | 可为空；每项必须非空 |

Identity key：

`(repo, work_item_id, attempt_id)`

AttemptRecord 是一次历史执行事实，不是当前源码状态或当前 PR 状态。后续成功尝试不能抹除此前失败尝试。

#### 2.4.5 AntiPattern

tag：`anti_pattern`  
Rust 变体：`AntiPattern`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `pattern_id` | `String` | 是 | 非空；稳定标识 |
| `error_fingerprint` | `String` | 是 | 非空；规范化失败指纹 |
| `symptom` | `String` | 是 | 非空；可观察症状 |
| `known_cause` | `String` | 是 | 非空；已知原因或明确标记尚未确定 |
| `avoidance_rule` | `String` | 是 | 非空；可执行的规避规则 |
| `source_attempt_ids` | `Vec<String>` | 是 | 至少一个有效 AttemptRecord ID |
| `confidence` | `Confidence` | 是 | `low`、`medium`、`high` |
| `status` | `AntiPatternStatus` | 是 | `active`、`superseded`、`rejected` |

Identity key：

`(repo, error_fingerprint)`

同一 repo 下相同 error fingerprint 不得产生多个互相竞争的 active AntiPattern。冲突时保留记录并要求显式裁决，不采用最后写入优先。

AntiPattern 必须有可追溯 AttemptRecord 来源。没有来源尝试的模型推测不得被提升为 AntiPattern。

#### 2.4.6 ExactAnchor

tag：`exact_anchor`  
Rust 变体：`ExactAnchor`

| 字段 | 类型 | 必填 | 约束 |
|---|---|---:|---|
| `pr_number` | `u64` | 是 | 大于 0 |
| `base_sha` | `String` | 是 | 40 或 64 位十六进制 Git SHA |
| `head_sha` | `String` | 是 | 40 或 64 位十六进制 Git SHA |
| `ci_state` | `CiState` | 是 | `pending`、`pass`、`fail`、`incomplete`、`cancelled` |
| `observed_at` | `String` | 是 | 非空；生产者输出 RFC3339 UTC |
| `checks_digest` | `String` | 是 | 64 位小写十六进制 SHA-256 |
| `merge_state` | `Option<String>` | 否 | 非空时记录观测到的 merge 状态 |
| `merge_commit_sha` | `Option<String>` | 否 | 40 或 64 位十六进制 Git SHA |

仓库身份使用 envelope 的 `repo`，Work Item 身份使用 envelope 的 `work_item_id`，不在 payload 中重复存储。

Identity key：

`(repo, pr_number, base_sha, head_sha)`

**Anchor 映射规则：**adapter 模型中的 `anchor` 对应 AIMB 的 `ExactAnchor`；不新增第二个 `Anchor` 类型或 `anchor` tag。采用 `exact_anchor` 命名是为了强调它不是泛化的引用或叙述，而是与精确工程对象版本绑定的事实快照。

ExactAnchor 是不可变观察记录，不是实时状态服务。数据库中存在 `ci_state = pass` 的记录，不代表当前 PR 仍然通过 CI。当前状态必须重新读取权威 GitHub 对象并验证 SHA。

### 2.5 类型身份与唯一性

所有身份键均在 repo 和 work item 作用域内解释，除非表中明确规定为 repo 级。

身份键是逻辑唯一约束，不取代 `record_id`：

- `record_id` 标识一条具体、不可变的记录。
- Identity key 标识同一逻辑工程对象。
- 新版本记录可以有新的 `record_id`，但必须通过身份键和 supersedes 关系保留逻辑连续性。
- 对同一 identity key 的冲突写入不得静默覆盖。
- 唯一性冲突必须返回明确错误，或要求显式替代关系。

### 2.6 Canonical JSON 与 digest

**不直接复用 #1854 的 `EngineeringMemory::digest()` 作为 TypedEngineeringMemory 的摘要实现。**

复用的是 SHA-256 算法及固定结构序列化原则；不复用旧结构的哈希输入对象，因为两种契约的字段、身份和语义不同。

TypedEngineeringMemory 使用以下规则：

1. JSON 根对象字段由 schema 固定；未知字段一律拒绝。
2. `record_type` 和 `payload` 必须参与 canonical serialization。
3. 对象键按 Unicode 字符串字典序排序。
4. 数组保留原顺序；不得在摘要前自行重排。
5. 字符串使用 UTF-8 JSON 编码；不得在哈希前 trim、大小写折叠或进行隐式 Unicode 规范化。
6. 数值使用确定的 JSON 数值表示；不允许 NaN 或 Infinity。
7. `Option::None` 在 canonical envelope 中统一序列化为 `null`，不得在不同实现中交替采用字段缺失与 null。
8. canonical JSON 不包含格式化空白。
9. `payload_hash = SHA-256(canonical_json(payload))`。
10. `TypedEngineeringMemory` 的 record digest 为 `SHA-256(canonical_json(完整记录))`，包含 envelope、`record_type`、payload 和 `payload_hash`。
11. record digest 不作为自身字段存入被哈希对象，避免递归。
12. digest 输出为 64 位小写十六进制字符串。

#1854 的 `EngineeringMemory` digest 保持原样。其稳定性依赖当前 serde/serde_json 配置和结构字段顺序；Typed 契约不得假设两者具有相同 digest。

### 2.7 `metadata` 处置

`EngineeringMemory.metadata` 保留原样，作为 legacy 扁平记录的兼容字段。

对 TypedEngineeringMemory：

- 不允许在 envelope 或 payload 中使用自由形态 `metadata` 字段。
- 不允许把类型专属字段塞入 legacy `metadata` 再由调用方自行解释。
- 不允许通过 `metadata` 增加未登记的 tag、状态、身份键或权限字段。
- Typed 记录的所有语义字段必须在对应 payload schema 中显式定义。
- 从 Typed 投影为 legacy 时，只能将可安全表示的文本和来源信息写入 `content`；不得把完整 typed payload 编码进 `metadata` 以假装无损转换。
- 迁移期间，legacy `metadata` 只能被旧契约原样读取、摘要和保存；新 typed 写入路径不得依赖它表达权威工程语义。

因此，`metadata` 不是“冻结为永久通用扩展 schema”，而是**保留在 legacy 边界、对 typed 路径禁用**。

### 2.8 与扁平 EngineeringMemory 的互操作

#### 投影方向

允许：

`TypedEngineeringMemory → EngineeringMemory`

但该操作是有损投影，仅用于兼容旧消费者。

投影规则：

- `id` 使用可追溯的记录 ID。
- `work_item_id` 使用 typed envelope 的必填值。
- `session_id` 使用已知来源 session；若不存在，不得伪造 session 身份。投影器必须返回缺少必需来源信息的明确结果，或由调用方提供真实来源。
- `content` 使用类型标识、简明陈述和必要引用生成，不承担完整 payload 编码。
- `metadata` 只允许写入 legacy 消费者明确认识的兼容字段；不允许塞入完整 typed schema。
- `embedding` 设为 `None`，除非确有与该投影内容对应的有效 embedding。
- `created_at` 来自 typed envelope 的 `created_at`。
- `access_count` 设为 `0`，`last_accessed` 使用真实观测值；没有真实访问记录时不得伪造历史访问时间。

#### 反向转换

禁止：

`EngineeringMemory → TypedEngineeringMemory` 的自动、无损或权威转换。

旧扁平记录即使 metadata 中出现 `invariant`、`finding`、`anchor` 等字样，也不得据此自动认定为 typed record。

允许创建显式的 legacy import wrapper，但必须保留来源事实：

- `record_type` 使用专门的 `legacy_import` 类型；该类型不属于本 ADR 的六个正式 typed 业务变体，不得被角色编译器当作 Invariant、Ruling、Finding、Attempt、AntiPattern 或 ExactAnchor。
- 或者在独立迁移 sidecar 中记录 `legacy_record_id`、来源摘要、导入时间和导入操作者。
- legacy import 不能自动取得冻结约束的权威等级。
- 只有经过授权分类、字段验证和来源核验后，才能另行创建六类正式 typed record。

本 ADR 不把 `legacy_import` 增加为第七个正式业务类型。它是迁移边界记录，必须与六类正式 payload 区分。

#### 是否需要版本化 envelope 或 sidecar

Typed 契约必须有独立的 `schema_version` envelope。

旧扁平结构不增加必填字段，不修改其序列化形状。迁移关系通过 sidecar 或独立迁移记录表达，不通过修改旧结构实现。

### 2.9 Fail-closed 边界

| 输入问题 | 确定行为 |
|---|---|
| 未知 `record_type` | 拒绝解析，返回 `UnknownRecordType` |
| 缺少必填 envelope 字段 | 拒绝解析，返回字段错误 |
| 缺少必填 payload 字段 | 拒绝解析，返回字段错误 |
| 未知 envelope 或 payload 字段 | 拒绝解析 |
| tag 与 payload 变体不一致 | 拒绝解析 |
| 字段类型错误 | 拒绝解析，不进行字符串/数字隐式转换 |
| 重复 JSON key（包括嵌套 payload） | 拒绝解析 |
| `schema_version` 未知 | 拒绝解析，不自动按旧版本猜测 |
| `work_item_id` 缺失、null 或空白 | 拒绝解析；不得退化为 legacy |
| `record_id` 非法 UUID | 拒绝解析 |
| SHA 格式非法 | 拒绝解析 |
| `payload_hash` 与 canonical payload 不一致 | 拒绝记录；不得继续使用该 payload |
| 时间字符串为空 | 拒绝解析 |
| 需要时间顺序语义但无法在当前层确认 | 由上层返回验证失败；不得自行猜测 |
| Finding 标记 resolved 但缺少关闭证据 | 拒绝验证 |
| AntiPattern 缺少来源 AttemptRecord | 拒绝验证 |
| supersedes 指向不存在或不匹配的记录 | 拒绝替代关系 |
| identity key 冲突且没有授权替代关系 | 拒绝提升为新的有效记录 |
| CI 为 incomplete/pending | 不得解释为 PASS |
| ExactAnchor SHA 与当前 PR head 不一致 | 该 Anchor 不得作为当前 head 的通过证明 |

严格解析、结构校验和摘要验证由 `bmcp-protocol` 负责。权限授权、来源真实性、GitHub 对象读取、记录生命周期提交和唯一性事务由上层服务负责。

### 2.10 权威与冲突规则

Typed 记录不改变既定权威边界：

- 当前 Owner 指令和授权边界优先决定工程权限。
- 当前 Git、PR、CI 权威对象决定对应的实时工程事实。
- 经验证 ExactAnchor 只证明其观察时间和 SHA 对应的历史快照。
- Invariant 和 Ruling 在批准范围内约束工程行为，但不能改写 Git 或 CI 事实。
- Finding 描述问题及证据，不得覆盖 Invariant。
- AttemptRecord 和 AntiPattern 记录历史，不得声明当前工程状态。
- Conversation 和 Narrative 不得覆盖 Git SHA、CI、PR 或授权记录。

发生冲突时保留双方记录，标记冲突并触发重新验证或 Owner 裁决；不得使用 last-write-wins。

## 3. Consequences

### Positive

1. 保留 #1854 对既有扁平 MemoryEntry 的兼容能力。
2. 为六类工程记忆提供明确的字段、tag、身份键和生命周期。
3. 将冻结约束与可演化执行记录分离，降低普通实现写入污染权威约束的风险。
4. ExactAnchor 将 PR、base/head SHA 和 CI 观察结果绑定，避免历史状态冒充当前状态。
5. Typed 记录可以作为角色上下文编译器的结构化输入，并实施来源和权限 allowlist。
6. 摘要与身份规则可跨语言实现，不依赖 serde 内部实现细节。

### Costs and limitations

1. Typed 契约比 legacy 结构复杂，需要独立 schema、解析器和测试。
2. 旧记录迁移不能自动完成语义分类；必须经过显式来源核验。
3. Identity key 的唯一性、生命周期和授权关系需要上层持久化服务维护。
4. ExactAnchor 不是实时状态；调用方仍须重新验证当前 PR/CI。
5. RFC3339 时间语义和 GitHub 状态真实性不能由纯数据 crate 单独保证。
6. Adapter 与 AIMB 必须对 canonical JSON、身份键和枚举语义保持一致。

## 4. Compatibility

### 4.1 #1854 公开 API 冻结

不得破坏以下四个公开符号：

- `EngineeringMemory`
- `EngineeringMemoryError`
- `parse_engineering_memory(&[u8])`
- `engineering_memory_digest(&EngineeringMemory)`

不得破坏现有方法：

- `EngineeringMemory::parse_strict`
- `EngineeringMemory::validate`
- `EngineeringMemory::digest`

不得改变：

- legacy JSON 字段名称和类型；
- 缺少 `work_item_id` 时解释为 `None` 的兼容行为；
- legacy metadata 的现有解析行为；
- 既有 SHA-256 digest 计算输入和语义。

#1854 的 14 个现有测试必须全部继续通过。新增 typed 测试不得通过修改或删除旧测试来取得绿色。

### 4.2 必须新增独立模块

新增独立模块：

`crates/bmcp-protocol/src/typed_engineering_memory.rs`

在 `lib.rs` 中新增公开模块声明，但不得将 typed 实现塞入既有 `engineering_memory.rs` 并改变其旧契约语义。

新增公开解析与摘要 API 必须使用独立命名空间，例如：

- `parse_typed_engineering_memory`
- `typed_engineering_memory_digest`

不得重载或改变 legacy API 的参数与返回值。

### 4.3 Schema 演进

`schema_version = 1` 的字段和 tag 一经发布即视为协议契约。

未来新增字段、枚举值或语义变更必须明确处理兼容性：

- 可选字段的新增也必须经过版本兼容审查。
- 新业务类型不得被旧版本解析器静默接受。
- 破坏性变更必须增加 schema version，并提供显式迁移路径。
- 未知版本和未知 tag 必须 fail-closed。

### 4.4 Adapter 对齐

Adapter `engineering-memory-model.md` v1.0 和 commit `5b49ff5` 是本 ADR 的对齐对象。

Adapter 与 AIMB 必须统一：

- 六类类型语义与 tag；
- common envelope；
- 每类 identity key；
- payload canonical JSON 和 SHA-256 preimage；
- Finding 关闭规则；
- ExactAnchor 的身份与历史快照语义；
- legacy 与 typed 的边界。

Adapter 文档中 `blocker`、`finding`、`attempt`、`anchor` 等概念按本 ADR 的映射规则归并，不得在两个仓库中发展出互不兼容的同名类型。

在实施前，必须对 adapter #121 中实际定义的 `content_hash` preimage、ExactAnchor identity 和 typed-record identity keys 做逐项对照；若名称或表达形式不同，以本 ADR 明确的语义和表达式为目标，提交差异记录，不得声称未经核验的字节级兼容。

## 5. Non-Goals

以下内容不得进入 `bmcp-protocol`：

1. SQLite、PostgreSQL 或其他存储实现。
2. 数据库 schema、migration、事务和唯一性索引实现。
3. 网络请求、HTTP client、GitHub API 或 MCP server。
4. 记忆检索、全文搜索、向量搜索、embedding 生成或相似度排序。
5. 角色上下文编译、权限授予、角色隔离策略执行。
6. 自动读取 Git 仓库、PR、CI 或分支状态。
7. 自动判断 ExactAnchor 是否仍然有效。
8. 工作流调度、job lifecycle、watcher、reconciler 或 wake mechanism。
9. 时间服务、时区转换、时钟读取和通用时间解析服务。
10. 自动执行 supersede、release、abandon 或 claim binding。
11. 将 `metadata` 转化为任意类型化扩展机制。
12. 通过 Conversation 或模型输出自动创建权威 Invariant/Ruling。

`bmcp-protocol` 只负责纯数据类型、严格解析、确定性序列化、字段验证和摘要计算。

## 6. Implementation Acceptance Criteria

实现 PR 必须满足：

1. legacy #1854 API 与 14 个原测试保持兼容。
2. 六个 tag 均能正确解析为唯一 Rust 变体。
3. 未知 tag、未知字段、重复键和非法字段均 fail-closed。
4. 六类 identity key 均有独立测试。
5. payload hash 和 record digest 对固定 fixture 可重复。
6. metadata key 输入顺序变化不影响 typed canonical digest。
7. payload 内容变化必然改变 payload hash。
8. 记录类型或身份字段变化按定义改变 record digest。
9. legacy 缺少 work_item_id 的记录仍可解析为 `None`，但不能自动转换为 typed。
10. typed 缺少 work_item_id 必须拒绝。
11. Blocker 必须通过 OpenFinding 表达。
12. adapter `anchor` 必须映射为 `ExactAnchor`。
13. ExactAnchor 不得被解释为实时 CI 服务。
14. Finding resolved 必须有 SHA、时间和证据引用。
15. AntiPattern 必须引用至少一条来源 AttemptRecord。
16. supersedes 关系不得绕过授权和身份范围校验。
17. `bmcp-protocol` 不增加存储、网络、时间服务或检索依赖。

---

## 7. Decision

本 ADR 批准以下唯一方向：

**Legacy `EngineeringMemory` 保持原样；Typed `TypedEngineeringMemory` 作为独立、版本化、严格解析的六类 tagged union 新增。**

本 ADR 不授权在本轮直接实现，不改变当前合并状态，也不改变既有公开 API。

任何偏离六类类型、身份键、canonical digest、legacy 边界或 fail-closed 规则的实现，必须先提交新的 ADR 或明确的 ADR 修订记录。
