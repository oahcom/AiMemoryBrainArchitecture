---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: normative-standard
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3424"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3424（PR #3607）中文镜像；已锁定 Root blob 2683b681bbeb72fac661d3ca0286806027bcaee8。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md"
    en: "docs/en/08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md"
    zh-CN: null
---
- Source: [规范源文档](../../../08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md)
- Source revision: c1150235419141b5327d2ccb57e132f3deea797b
# 幂等键配置档、冲突脱敏与待决对账契约（PG4-02）
## 1. 范围、收口目标与归属
- **收口目标**：面向 Issue `#3424`，补齐 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`（L115、L131、L144–L161）及 `07-agent-integration/delivery-replay-and-currentness.md`（L59–L73）中的规范空白，零碰撞不改写在途热点文件。; **责任归属**：**Owner H**（主责；BMCP 协议准入边界、元组身份与回执投影）、**Owner G**（权威存储提交账本与写入栅栏裁决）、**Owner D**（`ForgetFence` 与擦除墓碑）、**Owner C**（客户端重试退避与 currentness 校验）。; **锚定不变量**：`I-13`（故障闭锁作用域隔离与零泄露冲突证明）、`I-16`（确定性状态转移与严格单一副作用幂等）、`I-20`（`ForgetFence` 对回执载荷绝对优先）、`I-23`（同变更集双语同步）、`I-24`（双语对等与纯协议层规范，零物理代码绑定）。
## 2. 权威六字段 `HIdempotencyIdentity` 与元组编码
- **权威六字段 `HIdempotencyIdentity`**：所有写操作 BMCP 请求必须（MUST）由 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`（§3.1 与 §3.5）规范定义的完整六字段 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` 唯一标识，绝不可仅凭原始键标识：
  - `tenant_id`：由已认证 `tenant_or_scope`（`tenant_ref`）解析得到的规范不可变租户 ID。
  - `owner_id`：通过权威 owner 注册表由 `(tenant_id, authority_ref, principal_ref)` 单射解析得到的稳定 owner ID。
  - `namespace`：通过权威 namespace 注册表由 `(authority_ref, tool_ref, scope_ref)` 解析得到的稳定命名空间 ID。
  - `operation_type`：已解析命名空间内注册的稳定操作类型标识（`operation_kind`）。
  - `idempotency_key`：调用方生成并按声明 `key_profile`（`uuidv4_122b` 或 `opaque_csprng_128b_base64url`）校验的不透明键。
  - `schema_major`：请求/回执契约的正整数主版本号。
  - `protocol_domain`（`"bmcp/write/v1"`）与 `key_profile` 作为固定编码/校验元数据，不是额外元组字段。传输层 `attempt_id`、可变 `session_id` 及未映射 `agent_id` 绝不得（MUST NOT）纳入去重维度。; **版本化无歧义元组编码与 `idempotency_tuple_hash`**： — 严禁使用易产生歧义的定界符拼接（如 `a:b:c`）。 — 各分量必须（MUST）采用版本化 UTF-8 字节长度前缀编码：
    `lp(s) = uint32_be(len_utf8(s)) || utf8(s)`     `canonical_tuple_bytes = "bmcp-idem-tuple/v1\0" || lp(protocol_domain) || lp(tenant_id) || lp(owner_id) || lp(namespace) || lp(operation_type) || lp(idempotency_key) || lp(schema_major)`   - `idempotency_tuple_hash = "sha256:" + hex_lower(SHA-256(canonical_tuple_bytes))`   - 相同原始 `key` 落入不同 `tenant_id`、`owner_id`、`namespace`、`operation_type` 或 `schema_major` 时，必须（MUST）生成不同的 `idempotency_tuple_hash` 并保持完全隔离。
## 3. 冻结的 `key_profile` 准入规则与可证伪熵/PII 边界
所有写操作 BMCP 请求必须（MUST）声明冻结的 2 值 `key_profile` 枚举之一：
| `key_profile` | 客户端 CSPRNG 熵下限 | 服务端确定性语法规则 |
| :--- | :--- | :--- |
| `uuidv4_122b` | `>= 122 bits` | RFC 9562 小写 36 字符 UUIDv4，匹配 `^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`。必须（MUST）拒收 Nil（`00000000-0000-0000-0000-000000000000`）、Max（`ffffffff-ffff-ffff-ffff-ffffffffffff`）、大写及非 v4 UUID。 |
| `opaque_csprng_128b_base64url` | `>= 128 bits` | 无填充 ASCII URL 安全 Base64，匹配 `^[A-Za-z0-9_-]{22,128}$`（拒收 `<22` 字符、`>128` 字符、`=` 填充及非 ASCII/非法字符）。 |
- **客户端生成责任与服务端可证伪核验分离**： — **客户端生成责任**：调用方必须（MUST）在首次发送前使用满足配置档熵下限的 CSPRNG 生成幂等键并在重试期间保持不变；调用方绝不得（MUST NOT）由可变 `session_id`、时间戳、自增计数器、载荷摘要或用户/租户标识派生幂等键。由于服务端无法仅凭单个合规输出字符串反向数学证明其底层 RNG 过程，服务端不宣称不可证伪的在线 RNG 证明。 — **服务端确定性账本前置闭锁门禁（`0` 写入）**：在任何账本预留或状态写入之前，凡命中以下任一确定性规则，服务端必须（MUST）故障闭锁返回 `INVALID_IDEMPOTENCY_KEY`：
    1. **违反所声明 `key_profile` 的语法、长度、版本/变体位或 Nil/Max 规则**。     2. **可检测退化模式（精确算法）**：将 UUIDv4 解析为 16 字节，或将 Base64URL 严格解码为字节；拒绝全零字节序列、所有字节均相同的序列，或任意满足长度 `n >= 4p` 且对某个周期 `p ∈ {1,2,3,4}`，所有索引 `i >= p` 的字节均等于索引 `i mod p` 字节的序列。还须拒绝完整原始 Key 恰好为 RFC 3339 UTC 时间戳（`YYYY-MM-DDTHH:mm:ss[.1..9 fractional digits]Z`），或包含至少 12 个连续 ASCII base-36 字符且其值按模 36 严格递增或递减的片段（`0123456789abcdefghijklmnopqrstuvwxyz`，不区分大小写）；该片段可位于前缀或后缀。这些字节与字符串谓词完全确定，不估算或证明熵值。     3. **确定性显式 PII 检查（仅整值）**：对原始 Key，或仅在 Base64URL 解码字节为有效 UTF-8 时，对其解码值执行整值检查；若完整值匹配邮箱模式 `^[A-Za-z0-9.!#$%&'*+/=?^_{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$`，则拒绝；若完整电话号码仅移除空格、`.`、`-`、`(`、`)` 后为可选前导 `+` 加 7..15 位数字，则拒绝；或若完整值与已认证请求上下文中的规范 `tenant_or_scope`、已认证主体/用户 ID 或长度至少 4 字符的规范化调用方标识不区分大小写地完全相等，则拒绝。子串命中、模糊名称、任意二进制扫描及外部目录猜测 MUST NOT 导致拒绝。不要求无依据的词典猜测。
## 4. 规范声明摘要、持久化回执 Schema 与重放/冲突处置
- **规范声明输入边界与摘要公式**： — `canonical_declaration` MUST 是带操作 Schema 版本且采用白名单的 JSON 对象，包含所有可能改变业务效果的字段：`protocol_domain`、`authority`、`tenant_or_scope`、`operation_kind`、目标/资源身份、语义参数与载荷、变更值、前置条件/预期版本或 CAS 谓词，以及改变效果的选项/策略标志。操作 Schema MUST 定义必填字段、可选字段默认值，以及缺省是否不同于显式 `null`；数组保留声明顺序。`HIdempotencyIdentity` 六个规范字段由 `idempotency_tuple_hash` 单独绑定，MUST NOT 替代任何独立决定业务效果的声明字段。 — 输入边界是认证与 Schema 校验完成后、H 账本持久预留前的语义请求。`canonical_declaration` MUST 排除易变传输/重试元数据（`attempt_id`、传输时间戳、`request_id`/`trace_id`、连接/会话 ID、重试计数、`Retry-After`、凭证、签名及易变遥测），以确保同一逻辑操作的重试生成完全一致的摘要。 — RFC 8785 JCS MUST 作用于有效 UTF-8/I-JSON 输入；重复对象成员名、无效 Unicode、非有限数、超出受支持互操作 JSON 数值域的值，以及未知/未列入白名单字段 MUST 被拒绝。对象键顺序遵循 JCS；字符串按精确且已验证的 Unicode 值参与摘要；不得静默丢弃或规范化任何决定效果的字段。 — `canonical_declaration_digest = "sha256:" + hex_lower(SHA-256(RFC8785_JCS(canonical_declaration)))` — **零明文落盘**：幂等回执账本必须（MUST）仅持久化 `canonical_declaration_digest` 与回执元数据，严禁存储原始声明明文。; **持久化回执 Schema 与 Owner 字段权威边界**： — `receipt_state ∈ { PENDING_RECONCILIATION, SUCCEEDED, FAILED_TERMINAL, FORGET_TOMBSTONED }` — `reconciliation_status ∈ { NONE, IN_PROGRESS, RESOLVED, DEGRADED_UNRESOLVED }` — 必需持久化回执字段：
| 字段 | 可变性 | Owner 权威 | 规范定义 |
| :--- | :--- | :--- | :--- |
| `idempotency_tuple_hash` | 不可变 | Owner H | 版本化六字段 `HIdempotencyIdentity` 元组编码的 `sha256:<64-lower-hex>`。 |
| `key_profile` | 不可变 | Owner H | 冻结枚举（`uuidv4_122b` 或 `opaque_csprng_128b_base64url`）。 |
| `canonical_declaration_digest` | 不可变 | Owner H | `RFC8785_JCS(canonical_declaration)` 的 `sha256:<64-lower-hex>`。 |
| `receipt_state` | 单调演进 | Owner H（受 G/D 裁决） | 生命周期状态；终态间绝不得（MUST NOT）在 `SUCCEEDED` 与 `FAILED_TERMINAL` 之间改写；仅 `I-20` 遗忘可将任意状态转入 `FORGET_TOMBSTONED`。 |
| `reconciliation_status` | 待决期可变 | Owner H | `NONE`、`IN_PROGRESS`、`RESOLVED` 或 `DEGRADED_UNRESOLVED`。 |
| `pending_since` | 不可变 | Owner H | 创建持久准入预留时的 RFC 3339 UTC 时间戳。 |
| `reconciliation_deadline_ms` | 不可变 | Owner H | 有界对账窗口（毫秒）；默认 `30_000`，硬上限 `<= 300_000`。 |
| `finalized_at` | 仅写一次 | Owner H | 进入终态时的 RFC 3339 UTC 时间戳；处于 `PENDING_RECONCILIATION` 时为 `null`。 |
| `expires_at` | 策略绑定 | Owner H / 策略 | 显式 RFC 3339 UTC 回执载荷过期时间戳（与墓碑保留地平线分离）。 |
| `storage_commit_ref` | 仅写一次 | Owner G | 存储提交时的权威提交引用；否则为 `null`。 |
| `forget_fence_epoch` | 单调演进 | Owner D | 被遗忘覆盖时的权威 `ForgetFence` 纪元/水位；否则为 `null`。 |
- **完整重放与冲突处置矩阵**：
| 既有 `receipt_state` | 摘要比对 | 权威处置与规范行为 |
| :--- | :--- | :--- |
| 任意状态（`PENDING_RECONCILIATION`、`SUCCEEDED`、`FAILED_TERMINAL`、`FORGET_TOMBSTONED`） | **不同** | 必须（MUST）返回 `IDEMPOTENCY_CONFLICT`（`disposition: CONFLICT`），且响应体**仅允许**包含 5 个脱敏字段 `{ error_code: "IDEMPOTENCY_CONFLICT", conflict_reason: "DECLARATION_DIGEST_MISMATCH", key_profile, incoming_digest, receipt_state_class }`。绝不得（MUST NOT）泄露已存明文、字段级 diff 或 `stored_digest`；绝不得（MUST NOT）修改既有回执或执行第二次操作。 |
| `SUCCEEDED` | **相同** | 必须（MUST）返回 `disposition: DUPLICATE` 及确定性终态回执（受当前 Owner I 授权与 Owner D `ForgetFence` 复检约束），零额外副作用。 |
| `FAILED_TERMINAL` | **相同** | 必须（MUST）返回 `disposition: DUPLICATE` 及已封口终态失败回执，零额外副作用；新的语义尝试须换新键。 |
| `FORGET_TOMBSTONED` | **相同** | 必须（MUST）返回 `disposition: DUPLICATE` 且携带 `redacted_by_forget: true`，仅返回最小存根，零载荷复活（`I-20`）。 |
| `PENDING_RECONCILIATION` | **相同** | 绝不得（MUST NOT）执行第二次副作用；执行有界对账（§5），返回新收敛的终态 `DUPLICATE`/失败回执或 `PENDING_RECONCILIATION` + `Retry-After`（附带 `reconciliation_status`）。 |
## 5. 有界待决对账与退避机制
当同元组同摘要的重复请求命中 `PENDING_RECONCILIATION`（或后台对账触发）时：
- **有界窗口**：`reconciliation_deadline_ms` 必填，默认 `30_000 ms`，绝不得（MUST NOT）超过 `300_000 ms`。严禁无界 `PENDING`。; **权威裁决分支（Owner G 存储账本 + Owner D `ForgetFence`）**：
  1. **已被 `ForgetFence` / 擦除覆盖（`I-20` 下最高优先级）**：转移至 `FORGET_TOMBSTONED`（即使存储曾提交），记录 `forget_fence_epoch` 与 `finalized_at`，置 `reconciliation_status: RESOLVED`，清除回执载荷仅留最小存根，返回 `DUPLICATE` 且携带 `redacted_by_forget: true`。   2. **存储账本已提交（且未被 `ForgetFence` 覆盖）**：前滚至 `SUCCEEDED`，记录 `storage_commit_ref` 与 `finalized_at`，置 `reconciliation_status: RESOLVED`，返回确定性重放回执（`DUPLICATE`）。   3. **未超时（`now < pending_since + reconciliation_deadline_ms`）且确认未提交**：保持 `PENDING_RECONCILIATION`（`reconciliation_status: IN_PROGRESS`），返回 `PENDING_RECONCILIATION` + `Retry-After`。   4. **已超时（`now >= pending_since + reconciliation_deadline_ms`）且经写入栅栏确认未提交**：封口为 `FAILED_TERMINAL`，记录 `finalized_at`，置 `reconciliation_status: RESOLVED`，返回终态失败（旧键永久封口，调用方须签新键发起新尝试）。
  5. **存储账本或 `ForgetFence` 不可达（超时前或超时后）**：`receipt_state` 必须（MUST）保持 `PENDING_RECONCILIATION` 并记录 `reconciliation_status: DEGRADED_UNRESOLVED`（`I-13` / `I-16`）；返回 `PENDING_RECONCILIATION`、`reconciliation_status: DEGRADED_UNRESOLVED` 与 `Retry-After`。严禁**乐观回滚**或投机重执行。
- **客户端退避策略**：客户端轮询 `PENDING_RECONCILIATION`（含 `reconciliation_status: DEGRADED_UNRESOLVED`）必须（MUST）采用截断式 Full Jitter 指数退避，等待时长严格 `>= Retry-After`，且在收敛前绝不得（MUST NOT）擅自换键重试。
## 6. 回执保留 TTL、墓碑地平线与遗忘交互
- **载荷保留下限与推荐值**： — 同步/交互式写命令必须（MUST）强制 `receipt_retention_ttl_s >= 86_400 s`（最少 24 小时）并持久化显式 UTC `expires_at`。 — 异步多代理工作流推荐（SHOULD）采用 `receipt_retention_ttl_s >= 604_800 s`（依据 Issue `#3424` §4.4 为 7 天推荐值，除非经批准的归属策略提升，否则不作为无条件协议 `MUST` 下限）。; **回执载荷 TTL 与防重放墓碑保留期分离**： — 回执载荷过期（`expires_at`）仅控制响应载荷的保留时长，绝不得（MUST NOT）提前允许幂等键复用。 — 紧凑型防重放墓碑必须（MUST）至少保留至归属策略声明的最大 retry/recovery/replay 地平线（`h-idempotency-namespace-and-replay-boundary-contract.md` §4）。 — 超过 `expires_at` / 退役水位线后复用曾退役幂等键必须（MUST）故障闭锁返回 `EXPIRED_KEY_REUSE`，要求先做 currentness 读校验再签新键。; **遗忘优先（`I-20`）**：当 Owner D 跨越 `ForgetFence` 遗忘底层记忆实体时，必须（MUST）清除回执响应体、实体摘要与可逆元数据，仅保留不可逆最小防重放存根至 `expires_at` / 墓碑地平线；后续同摘要重放必须（MUST）返回 `DUPLICATE` 且携带 `redacted_by_forget: true`，零载荷复活。
## 7. 可证伪验证门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-BMCP-IDEM-01` | 可重复测试向量核验 UUID/Base64URL 语法、长度、版本/变体位、Nil/Max、全零/同字节值、`p=1..4` 且 `n>=4p` 的字节周期、精确 RFC 3339 UTC 时间戳拒绝、长度 `>=12` 的 base-36 单调序列、整值邮箱/电话模式及整值身份标识相等。仅子串命中身份标识 MUST NOT 导致拒绝。每个拒绝向量均在预留前返回 `INVALID_IDEMPOTENCY_KEY`，账本/状态写入为零；本门禁不声称可从输出 Key 证明客户端 CSPRNG 使用或熵值。 |
| `GATE-BMCP-IDEM-02` | 键序重排（排除易变传输字段）的等价 JSON 声明生成一致的 `canonical_declaration_digest`（`sha256:<64-hex>`）；回执存储零明文声明体；不同六字段 `HIdempotencyIdentity` 元组使用相同原始键生成相互隔离的 `idempotency_tuple_hash`。 |
| `GATE-BMCP-IDEM-03` | 同六字段 `HIdempotencyIdentity` 元组不同摘要在全部既有状态（`PENDING_RECONCILIATION`、`SUCCEEDED`、`FAILED_TERMINAL`、`FORGET_TOMBSTONED`）下均返回 `IDEMPOTENCY_CONFLICT` 且严格仅含 5 字段脱敏载荷（`DECLARATION_DIGEST_MISMATCH`），零副作用，零 `stored_digest`/diff/明文泄露。 |
| `GATE-BMCP-IDEM-04` | 同六字段 `HIdempotencyIdentity` 元组同摘要并发/顺序重放 `N` 次时业务副作用严格等于 `1`：进行中命中返回 `PENDING_RECONCILIATION` + `Retry-After`（未超时未提交保持 Pending；存储/`ForgetFence` 不可达保持 `PENDING_RECONCILIATION` 并记录 `reconciliation_status: DEGRADED_UNRESOLVED` 且零乐观回滚；`reconciliation_deadline_ms` 默认 `30_000 ms`、上限 `<= 300_000 ms`；客户端重试满足 Full Jitter `>= Retry-After`），终态后全部重放返回 `DUPLICATE`。 |
| `GATE-BMCP-IDEM-05` | 同步回执强制 `receipt_retention_ttl_s >= 86_400 s` 并记录显式 UTC `expires_at`；异步 7 天（`604_800 s`）作为 `SHOULD` 推荐策略校验（非归属策略强制时不作为硬性失败条件）；回执载荷 TTL 过期与防重放墓碑保留期分离，过期复用故障闭锁返回 `EXPIRED_KEY_REUSE`。 |
| `GATE-BMCP-IDEM-06` | 遗忘后的投递转移/返回 `FORGET_TOMBSTONED` / `DUPLICATE`（`redacted_by_forget: true`），回执载荷清除率 100% 且零载荷复活（`I-20`）；规范源文档与 EN/zh-CN 镜像在同变更集 1:1 对齐（`I-23`/`I-24`）。 |
