---
document_metadata:
  steward: "H Owner / Architecture Governance (delegated authoring)"
  domain: protocol
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-07"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2912: Bug-06 lifecycle-state-machine acceptance requirements"
        - "Issue #3122: 6x6 version lifecycle alignment under L48 gate, bmcp:// & MCP transport SSOT"
        - "Issue #3323: BMCP protocol version state machine, immutable SHA-256 schema digests, and canonical validator convergence"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative design recorded; conformance and downstream implementation are not claimed by this document."
    usage_status: Active
    modification_status: Modified
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/version-lifecycle-state-machine.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/version-lifecycle-state-machine.md"
  authority:
    canonical_status: Canonical
    canonical_scope: "BMCP protocol-version lifecycle and request disposition"
    canonical_scope_id: "protocol/bmcp-version-lifecycle"
    canonical_scope_keywords:
      - bmcp-version-lifecycle
      - protocol-version-state-machine
      - request-disposition
    canonical_conflict_status: None
    normative_status: Normative
---

# BMCP 协议版本生命周期状态机与请求处置规范

## 1. 权威、范围与机器校验边界

本规范与 `08-bmcp-protocol/version-release-policy.yaml` 共同构成 BMCP 版本生命周期的唯一权威：本文件定义六态语义、迁移和请求处置；YAML 文件继续作为 artifact 注册、Phase 1 基线、Canonical Current 声明、Owner 裁决引用和 supersession 证据的机器可读登记簿。发生冲突时，禁止推断并按 Default-Deny 拒绝，必须先修复权威记录。

本规范只约束 BMCP 协议版本，不约束 ContextVersion；不修改协议 wire/schema 编解码、不改变 ForgetFence 或密码学签名闭环。

**Conformance schema 机器校验边界（v1.1.0，Issue #3323）：** `08-bmcp-protocol/version-release-policy.yaml` 已升级至 `policy_version: "1.1.0"`，由 `08-bmcp-protocol/scripts/check_version_release_policy.py` 执行封闭结构与强完整性机检：在保留 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`）与 O-16 槽位分离（`phase1_baseline_declaration` 固定 `bmcp.coc-jf10-unified-1.2.17` / `DECIDED`，`canonical_current_declaration` 保持 `UNASSIGNED`）的前提下，新增 `allowed_lifecycle_states` 与逐制品 `artifact_path`、`lifecycle_state`、`sha256`、`frozen_at_utc` 强校验；任何对冻结态（`ACTIVE`/`DEPRECATED`/`SUPERSEDED`/`ARCHIVED`）磁盘 Schema 的 1 字节篡改均以 `FROZEN_ARTIFACT_SHA256_MISMATCH` Fail-closed 拒绝；每条 `supersession_records` 必须同时具备 `compatibility_diff_ref`、`migration_guide_ref` 与 `conformance_vector_ref` 三元替代证据；历史 `1.2.0–1.2.16` 保持 `CANDIDATE`（严禁自动推断废止）。

## 2. 六个独立生命周期状态

1. **Candidate（候选态）**：处于草拟、评审或待裁决阶段；不得承载生产新请求，不得作为 Phase 1 Baseline 或 Canonical Current。
2. **Phase 1 Baseline（第一阶段基线态）**：由 Owner H 与 Owner A 正式冻结的 Phase 1 唯一受支持协议基线。当前为 `bmcp.coc-jf10-unified-1.2.17`。它是阶段范围状态，不自动成为全局 Canonical Current。
3. **Canonical Current（全局规范当前态）**：全局唯一默认推荐版本。合法状态包括 `NOT_DECLARED`；若已声明，任一时刻最多一个。可与 Phase 1 Baseline 长期并存，二者是不同语义槽位。
4. **Deprecated（已弃用态）**：停止无条件接纳新接入，但仍处于显式兼容窗口；当前尚无获批的 `legacy_compat_grant` schema 与独立 validator，因此所有 Deprecated 新请求必须 Fail-closed（拒绝）；仅当 §5.1 定义的独立 grant schema、validator 与 runtime enforcement 均获正式批准并启用，且授权通过全部校验后，方可在受控兼容窗口内按授权受限放行；既有在途请求可完成或受控排空。
5. **Superseded（已明确替代态）**：已有正式替代记录及后继版本；兼容窗口已关闭，旧版本新请求和在途执行均禁止；只保留替代指向与历史审计只读映射。
6. **Archived（历史归档只读终态）**：完全退出运行态，仅允许离线审计、历史溯源和恢复判定所需只读访问；不得回退或重新激活。

六态是生命周期语义，不是 YAML 当前四值 artifact registry enum 的别名。对 1.2.17，注册簿的 `DECIDED`、`phase1_baseline_declaration` 与 `canonical_current_declaration` 分别表达签署决策、Phase 1 基线和全局当前槽位。

### 2.1 六态至四态 YAML 注册状态投影表（Informative，Issue #3145 / #3122）

本小节明确标记为 **`Informative`**，仅用于将本规范的六态生命周期语义投影至现有 `08-bmcp-protocol/version-release-policy.yaml` 四值注册枚举（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`），不修改 YAML 文件结构或 `08-bmcp-protocol/scripts/check_version_release_policy.py`；双版本轴消歧规则以 `08-bmcp-protocol/protocol-index.md`（`### Two version axes (measured)`）为唯一权威源：

| 六态生命周期标签 | YAML `allowed_artifact_statuses` | `version-release-policy.yaml` 中的槽位消歧依据 | 运行态新请求默认处置 |
|---|---|---|---|
| `Candidate` | `CANDIDATE` | 已登记但未列入 `phase1_baseline_declaration` 或 `canonical_current_declaration` 的 artifact | Fail-closed 拒绝（`VERSION_DENIED`） |
| `Phase 1 Baseline` | `DECIDED` | 被 `phase1_baseline_declaration.artifact` 显式引用的 artifact（`canonical_current_declaration` 可为 `NOT_DECLARED`） | 校验通过后确定性放行 |
| `Canonical Current` | `DECIDED` | 被 `canonical_current_declaration.artifact` 显式引用的 artifact（当前为 `NOT_DECLARED`） | 校验通过后确定性放行 |
| `Deprecated` | `DECIDED` | 在替代前经 Owner H+A 弃用公告标记为已弃用的 artifact（不新增未知枚举键） | 当前一律 Fail-closed（`VERSION_DENIED`）；仅在 §5.1.1 独立 validator 获批启用后按有效 grant 放行 |
| `Superseded` | `SUPERSEDED` | 已在 `supersession_records` 中正式登记替代关系的 artifact | Fail-closed 拒绝（`VERSION_DENIED`；新请求与在途均禁止） |
| `Archived` | `ARCHIVED` | 已退出运行态、仅作只读历史审计保留的归档 artifact | Fail-closed 拒绝（`VERSION_DENIED`；仅离线只读审计） |

## 3. 6×6 状态迁移矩阵（36 格）

矩阵中的每格均为确定性规则；`禁止` 和任何未明确列出的迁移均 Default-Deny、Fail-closed。对角线均禁止（无自环）。

| 源\目标 | Candidate | Phase 1 Baseline | Canonical Current | Deprecated | Superseded | Archived |
|---|---|---|---|---|---|---|
| Candidate | 禁止 | 允许：Owner H+A 签署基线冻结决议 | 允许：Owner H+A 签署全局当前声明，且当前无冲突激活项 | 禁止 | 禁止 | 禁止 |
| Phase 1 Baseline | 禁止 | 禁止 | 允许：Owner H+A 签署正式晋升决议，且 Canonical Current 为 NOT_DECLARED 或旧当前版本已先迁出 | 允许：Owner H+A 签署弃用公告及兼容窗口截止条件 | 禁止 | 禁止 |
| Canonical Current | 禁止 | 禁止 | 禁止 | 允许：Owner H+A 签署弃用公告及兼容窗口截止条件 | 允许：Owner H+A 正式替代记录 + 准入关闭栅栏 + 栅栏后零在途证明 + 兼容窗口关闭证明 | 禁止 |
| Deprecated | 禁止 | 禁止 | 禁止 | 禁止 | 允许：先激活并保持 Admission Close Fence；正式关闭兼容窗口；在栅栏持续生效时证明在途请求全部完成/明确受控中止且计数为 0；写入正式替代记录 | 禁止 |
| Superseded | 禁止 | 禁止 | 禁止 | 禁止 | 禁止 | 允许：历史审计只读映射与离线归档完整性校验就绪 |
| Archived | 禁止 | 禁止 | 禁止 | 禁止 | 禁止 | 禁止 |

**八条允许迁移的唯一显式前置条件：**

1. Candidate → Phase 1 Baseline：Owner H 与 Owner A 共同签署明确指定 artifact 的 Phase 1 基线冻结决议。
2. Candidate → Canonical Current：Owner H 与 Owner A 共同签署明确指定 artifact 的全局 Canonical Current 声明，且激活时全局不存在另一个 Canonical Current。
3. Phase 1 Baseline → Canonical Current：Owner H 与 Owner A 共同签署晋升决议；全局槽位必须为 `NOT_DECLARED`，或原 Canonical Current 已先迁出至 Deprecated/Superseded；提交后全局至多一个。
4. Phase 1 Baseline → Deprecated：Owner H 与 Owner A 共同签署弃用公告，并明确兼容窗口起止/截止条件；该操作不自动创建 supersession 关系。
5. Canonical Current → Deprecated：Owner H 与 Owner A 共同签署弃用公告及兼容窗口截止条件；新请求按 Deprecated 授权规则处理，既有在途请求不得被静默中止。
6. Canonical Current → Superseded：仅紧急替代路径；Owner H+A 正式记录替代 artifact、理由与后继；先激活旧版本 Admission Close Fence，再在栅栏持续生效时证明在途数为 0，并提供兼容窗口关闭证明（未开启也须书面裁决“未开启且已关闭”；曾开启须有关闭决议和生效时间）。三项证明与正式 `supersession_records` 必须齐备且在提交时仍有效，否则拒绝；有在途请求必须先迁入 Deprecated 排空。
7. Deprecated → Superseded：先激活并保持 Admission Close Fence，正式关闭兼容窗口；在栅栏持续生效时证明所有在途请求均完成或明确受控中止、计数为 0；Owner H+A 将替代关系写入完整 `supersession_records`，含签署、证据、摘要及签名记录。
8. Superseded → Archived：历史审计只读映射、证据链可解析性及离线归档完整性校验全部就绪。

其余 28 格全部禁止。不得有隐式迁移、回退、自环、跨越 Deprecated 的普通替代捷径或 Archived 重新激活。并发版本变更必须由单一裁决锁序列化；准入栅栏与零在途证明必须处于同一可审计切换协议中，栅栏失效或出现并发新请求即使零在途证明失效，切换立即 Fail-closed。

## 4. 不可突破的全局不变量

- 全局 Canonical Current 最多一个；`NOT_DECLARED` 是合法值，不得用基线补位。
- `Phase 1 Baseline=1.2.17` 与 `Canonical Current=NOT_DECLARED` 合法并存。当前 policy 的 `phase1_baseline_declaration` 保持 `bmcp.coc-jf10-unified-1.2.17` / `DECIDED`；`canonical_current_declaration` 保持 `NOT_DECLARED`、`artifact: null`、`decision_reference: null`。
- 严禁将 Baseline 伪装、别名化或推断为 Canonical Current；Phase 1 基线不是“默认全局最新版本”。
- 严禁仅凭 SemVer 数值大小、文件名、发布时间、目录排序、schema 内容差异或新 artifact 存在推断 Superseded。
- `1.2.0–1.2.16` 目前不得被本规范自动判为 Deprecated/Superseded/Archived。其废止范围、逐 artifact successor 与生效时间必须由 Owner H 与 Owner A 正式联合裁决，并逐条写入 YAML `supersession_records`；在裁决和有效记录落盘前，不得宣称已废止，也不得伪造记录。
- `supersession_records` 是 Superseded 的必要证据，不是单凭版本高低可生成的记录。记录必须满足现有 checker 的字段、签署、证据引用、SHA-256、同 family 且 successor 数值更高等约束；受保护 family 另须 `equivalence_evidence_refs`。
- Superseded 与 Archived 独立：前者表示明确替代，后者表示退出运行态的归档终态；不是同义词，也不能互相推断。
- 不得将本规范的逻辑生命周期状态伪装成现有 registry `allowed_artifact_statuses` 的新增枚举；若未来需机器持久化 Deprecated/迁移状态，必须先经单独批准升级 checker/schema 与测试，保持 fail-closed。

## 5. 四类请求处置矩阵

| 请求类型 | 生命周期状态 / 条件 | 处置 | 必须记录 / 禁止事项 |
|---|---|---|---|
| 新请求 | Phase 1 Baseline | 通过格式与安全校验后确定性放行，包括 Canonical Current=NOT_DECLARED | 不得因 NOT_DECLARED 误拒；不得将 Baseline 冒充 Canonical Current |
| 新请求 | 已声明 Canonical Current | 通过格式与安全校验后确定性放行 | 全局仅一个声明 |
| 新请求 | Candidate / Superseded / Archived / Unknown | 默认拒绝（Default-Deny），忽略任何授权并返回 `VERSION_DENIED` | 任何非激活态与未知版本 MUST 忽略 `legacy_compat_grant` 并 Fail-closed 返回 `VERSION_DENIED`，不得进入运行态 |
| 新请求 | 被正式废止的 1.2.0–1.2.16 | Fail-closed 拒绝 | 只有 Owner H+A 正式裁决并登记后才构成“正式废止”；当前不得臆定废止 |
| 新请求 | Deprecated | 当前运行态一律 Fail-closed 拒绝（`VERSION_DENIED`）；未来仅在 §5.1 契约、独立 validator/schema 与 runtime enforcement 均获正式批准并启用后，窗口内有效授权方可放行并记录告警 | §5.1 定义字段、严格校验、撤销校验与错误码（`GRANT_INVALID` / `GRANT_REVOCATION_UNAVAILABLE`）；当前无独立 validator，任何 grant 均不得放行 |
| 新请求 | Deprecated，窗口内无有效授权，或窗口截止/截止决议生效 | Fail-closed 拒绝 | 窗口截止后零例外 |
| 在途请求 | Deprecated | 允许既有请求完成或受控排空 | 不得静默丢弃；窗口策略变化只影响生效后的新请求 |
| 在途请求 | Candidate / Superseded / Archived | Fail-closed；这些状态不得拥有运行态在途执行 | 不得新建或继续执行 |
| 在途请求 | Canonical Current 直转 Superseded | 只有栅栏生效、栅栏后零在途、正式替代记录和兼容窗口关闭证明同时有效时才允许提交 | 任一证据缺失、失效或并发竞态即拒绝；有在途必须先 Deprecated 排空 |
| 历史审计 | Deprecated / Superseded / Archived / 历史 1.2.0–1.2.16 | 只读解析和审计可读 | 保留原始版本、原始证据和替代映射；不得改写历史记录 |
| 恢复请求 | 绑定历史版本的恢复/回放 | 按原记录绑定的版本规则受控回放或显式拒绝 | 不得静默重写旧记录版本号；Superseded/Archived 不允许运行态执行 |

### 5.1 Deprecated 兼容授权（`legacy_compat_grant`）最小规范契约

本节定义未来兼容授权的最小规范契约，不表示当前 YAML 或 runtime 已实现该机制。任何实现启用前，必须先单独批准 schema、独立 validator、运行时执行路径及相应测试；不得向现有 `version-release-policy.yaml` 添加未经批准的字段，也不得将本节视为当前可放行依据。

每份授权必须是结构化、不可变且可独立验证的记录，并至少包含以下字段：

| 字段 | 最小约束 |
|---|---|
| `grant_id` | 非空、全局唯一且不可变的授权标识；重复、缺失或格式无效即拒绝。 |
| `bound_version` | 精确绑定一个规范 BMCP 版本标识；必须与请求版本完全相等，不允许前缀、范围或通配符匹配。 |
| `target_scope` | 非空的显式范围引用，至少绑定请求方/消费者身份及获准的请求类别或操作；仅允许精确匹配，不允许通配或运行时扩大范围。 |
| `window_start_utc` | 授权签发/窗口起始时间，必须是带 `Z` 的 RFC 3339 UTC 时间戳，且满足 `window_start_utc <= now_utc`（未来签发时间 MUST 拒绝）。 |
| `window_expiry_utc` | 授权窗口到期时间，必须是带 `Z` 的 RFC 3339 UTC 时间戳，严格晚于 `window_start_utc` 且受最大 TTL 上限约束（`window_expiry_utc - window_start_utc <= policy_max_ttl`，其中 `policy_max_ttl <= 2592000` 秒 / 30 天）。有效区间为 `window_start_utc <= now_utc < window_expiry_utc`。 |
| `revocation_epoch` | 单调递增的无符号整数（`u64`），按 #2915 与 #3117 信任链与权威当前 `current_epoch` 校验：必须满足 `grant.revocation_epoch == current_epoch` 且 `grant_id` 未列入权威撤销列表；`revocation_epoch < current_epoch`、`revocation_epoch > current_epoch` 或已撤销 `grant_id` 均 MUST 返回 `GRANT_INVALID`。 |
| `dual_owner_approval` | 按 #2915 与 #3117 信任链可核验的 Owner H 与 Owner A 双签批准引用（含注册信任根密钥 ID、允许列表签名算法及共同决议引用）；两位签署者必须不同，签名覆盖全部授权字段；未知密钥、算法降级或验签失败 MUST 拒绝。 |
| `audit_warning_code` | 固定规范代码 `BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED`；不得由请求方自选或覆盖，并须随每次成功放行写入审计事件。 |

独立 validator（未来获批并启用后）MUST 拒绝缺失或未知字段、重复 `grant_id`、版本或范围不精确匹配、时间戳格式/顺序错误、未来 `window_start_utc`、超过 `policy_max_ttl`、窗口外请求、双 Owner 批准缺失/签名无效/未知密钥/批准内容不一致、授权已撤销或 `revocation_epoch` 不匹配，以及告警代码不匹配的记录，并确定性返回 `GRANT_INVALID`。当权威撤销列表不可达/过期陈旧、或签名信任根状态无法解析时，validator MUST Fail-closed 返回 `GRANT_REVOCATION_UNAVAILABLE`。验证必须在新请求准入的线性化决策点使用可信 UTC 时钟执行；不得仅凭请求携带的 grant 声明、历史审计记录或缓存的过期验证结果放行。

| 判定情形 | 规范判定（仅在未来独立 validator 与 runtime enforcement 均获批准并启用后） |
|---|---|
| 窗口内，授权存在且所有字段、签名、版本、范围及撤销状态均验证有效 | 放行该精确范围内的新请求，并在同一准入决策中记录 `audit_warning_code`、`grant_id`、请求标识、版本、范围及决策时间。 |
| 窗口内，无授权或授权任一字段/TTL/版本/范围/签名/撤销纪元校验失败 | Fail-closed 返回 `GRANT_INVALID`；不得降级为普通 Deprecated 准入。 |
| 权威撤销列表不可达/陈旧或信任根密钥状态不可解析 | Fail-closed 返回 `GRANT_REVOCATION_UNAVAILABLE`；不得使用过期缓存放行。 |
| 窗口外（早于 `window_start_utc` 或达到/晚于 `window_expiry_utc`） | Fail-closed 返回 `GRANT_INVALID`；无宽限期、自动续期或事后补签放行。 |
| 当前运行态（独立 validator/schema/runtime enforcement 尚未获批或未启用） | 无论请求是否携带看似有效的 grant，所有 Deprecated 新请求一律 Fail-closed 返回 `VERSION_DENIED`。 |

因此，当前 policy YAML/checker 不定义或验证 `legacy_compat_grant`，当前也没有独立 validator 或对应 runtime enforcement；当前运行态必须一律 Fail-closed。上表前三种未来判定不构成当前能力声明，也不允许仅凭文档字段创建授权。

#### 5.1.1 `legacy_compat_grant` 封闭 Schema 契约（JSON Schema Draft 2020-12，Issue #3145 / #3122）

未来独立 validator MUST 启用 `format-assertion` 按以下 Draft 2020-12 封闭 Schema 校验，并对 `window_start_utc` / `window_expiry_utc` 执行严格 RFC3339 UTC 时间解析、对 `signed_on` 执行严格 `YYYY-MM-DD` 日历日期解析（格式非法或非 UTC 一律 Fail-closed），另须 Fail-closed 校验 `window_start_utc <= now_utc`、`window_expiry_utc > window_start_utc`、`window_expiry_utc - window_start_utc <= policy_max_ttl`（`policy_max_ttl <= 2592000` 秒 / 30 天）、`revocation_epoch == current_epoch` 与两位签署者 `identity` 严格不同，且 MUST NOT 向 `version-release-policy.yaml` 添加未批准顶层键；在独立 validator 与 runtime enforcement 获批启用前，Deprecated 新请求一律保持 Fail-closed（`VERSION_DENIED`）：

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://aimba.local/schemas/bmcp.legacy-compat-grant-1.0.0.schema.json",
  "type": "object",
  "additionalProperties": false,
  "required": ["grant_id", "bound_version", "target_scope", "window_start_utc", "window_expiry_utc", "revocation_epoch", "dual_owner_approval", "audit_warning_code"],
  "properties": {
    "grant_id": { "type": "string", "minLength": 1 },
    "bound_version": { "type": "string", "pattern": "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$" },
    "target_scope": {
      "type": "object", "additionalProperties": false, "required": ["consumer_identity", "allowed_operations"],
      "properties": { "consumer_identity": { "type": "string", "minLength": 1 }, "allowed_operations": { "type": "array", "minItems": 1, "uniqueItems": true, "items": { "type": "string", "minLength": 1 } } }
    },
    "window_start_utc": { "type": "string", "format": "date-time", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$" },
    "window_expiry_utc": { "type": "string", "format": "date-time", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$" },
    "revocation_epoch": { "type": "integer", "minimum": 0 },
    "dual_owner_approval": {
      "type": "object", "additionalProperties": false, "required": ["decision_reference", "signers"],
      "properties": {
        "decision_reference": { "type": "string", "minLength": 1 },
        "signers": {
          "type": "array", "minItems": 2, "maxItems": 2,
          "allOf": [{ "contains": { "required": ["role"], "properties": { "role": { "const": "H_OWNER" } } } }, { "contains": { "required": ["role"], "properties": { "role": { "const": "ARCHITECTURE_OWNER" } } } }],
          "items": { "type": "object", "additionalProperties": false, "required": ["role", "identity", "signed_on", "signature_ref"], "properties": { "role": { "enum": ["H_OWNER", "ARCHITECTURE_OWNER"] }, "identity": { "type": "string", "minLength": 1 }, "signed_on": { "type": "string", "format": "date", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$" }, "signature_ref": { "type": "string", "minLength": 1 } } }
        }
      }
    },
    "audit_warning_code": { "const": "BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED" }
  }
}
```

### 5.2 确定性负向 Fail-Closed 测试向量

| 向量 ID | 目标版本状态 | 输入条件 | 预期确定性错误码 |
|---|---|---|---|
| `V-VL-01` | `Candidate` | 新请求，无 grant 或携带任意格式合法 grant | `VERSION_DENIED` |
| `V-VL-02` | `Superseded` | 新请求，无 grant 或携带任意格式合法 grant | `VERSION_DENIED` |
| `V-VL-03` | `Archived` | 新请求，无 grant 或携带任意格式合法 grant | `VERSION_DENIED` |
| `V-VL-04` | `Unknown` | 未登记协议版本，无 grant 或携带任意 grant | `VERSION_DENIED` |
| `V-VL-05` | `Deprecated` | 缺失必需字段、`bound_version`/`target_scope` 不匹配、`window_start_utc > now_utc`、`window_expiry_utc <= now_utc` 或 TTL 超过 `policy_max_ttl` | `GRANT_INVALID` |
| `V-VL-06` | `Deprecated` | `revocation_epoch != current_epoch`、`grant_id` 已在撤销列表中，或 `dual_owner_approval` 验签失败/未知密钥 | `GRANT_INVALID` |
| `V-VL-07` | `Deprecated` | 权威撤销列表不可达或已过期陈旧（超过新鲜度窗口） | `GRANT_REVOCATION_UNAVAILABLE` |
| `V-VL-08` | `Deprecated` | 签名信任根/密钥状态服务不可达或状态不可判定 | `GRANT_REVOCATION_UNAVAILABLE` |

## 6. 下游 04/05/06 最小兼容义务

| 下游域 | 既有相关载体（基线实查） | 必须对齐的最小义务 | 明确不承担 |
|---|---|---|---|
| 04 Memory Compiler | `phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md`（BMCP 1.2.17 生产者侧契约） | 生产/发布前读取权威注册与生命周期裁决；仅发送 Baseline 或已声明 Canonical Current 的新请求；Deprecated 新请求当前一律 Fail-closed；未来仅在 §5.1 validator/schema/runtime enforcement 均获正式批准并启用后按有效 grant 受限发送；Candidate/Superseded/Archived 和正式废止旧版本 fail-closed；不得由版本号推断替代 | 不定义 wire 编解码、不裁决 Canonical Current、不签署历史废止 |
| 05 Memory Runtime | `runtime-overview.md` §决策状态；`phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | 接纳/激活/检索时区分 Baseline 与 Canonical Current；NOT_DECLARED 时仍接受合法 Baseline；对 Deprecated grant、窗口截止、Superseded/Archived 禁止运行态执行作一致裁决 | 不把 Baseline 升格为全局当前；不扩展 ForgetFence 语义 |
| 06 Memory Context | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` 及 `context-version-contract-convergence.md` | 消费 BMCP 消息时保留协议版本身份；历史审计/恢复保留原始版本绑定；不得把 BMCP 生命周期与 ContextVersion 混为一谈；运行态只接受 Baseline/已声明 Canonical Current及合法 Deprecated 授权请求 | 不改 ContextVersion 规则，不处理 ForgetFence Bug-07 |

上述是下游消费者的最小兼容义务，不代表相关代码或运行时行为已经实现。04/05/06 继续引用本文件与 `version-release-policy.yaml`，不得复制第二套状态机或自行推断版本状态。Owner E/F/G 分别承接其域内消费义务；Owner H 维护协议权威，Owner A 联合签署需双签的正式裁决。

## 7. Phase 1 验收 A6-1 至 A6-4

| 验收项 | 落盘定义 / 通过条件 | Fail-closed 条件 |
|---|---|---|
| A6-1 六态独立定义 | §2 六个独立定义，尤其 Superseded 与 Archived 分离 | 合并两态或混淆 Baseline/Canonical Current |
| A6-2 36 格迁移矩阵 | §3 完整 6×6 表，8 允许迁移逐条列出唯一前置条件，28 禁止格明确，Default-Deny | 未定性格、无条件允许、绕过 Deprecated、缺任一栅栏/零在途/替代记录/窗口关闭证明、双 Canonical Current、版本号自动废止、Archived 回退 |
| A6-3 NOT_DECLARED 与并存 | §4 明确 Baseline=1.2.17 与 Canonical Current=NOT_DECLARED 合法并存，且不得冒充 | 误拒 Baseline 或隐式声明 Canonical Current |
| A6-4 四类请求与竞态 | §5 覆盖新请求、在途、历史审计、恢复；§5.1 定义 grant_id/version/scope/UTC 窗口/Owner H+A 双签/告警代码及窗口内有效放行并告警、窗口内无授权拒绝、窗口外拒绝；当前 validator/runtime 未启用时一律拒绝 | 缺字段或签名、版本/范围不匹配、撤销、时间无效/窗口外、无授权、validator 未启用时仍放行，或漏记告警 |

## 8. 验证与非目标

本次规范与策略收敛（Issue #3323）不修改 `crates/**` 或 Rust 协议编解码。实际 workflow 为 `.github/workflows/bmcp-conformance.yml`，依次执行 `check_version_release_policy.py`（含 `0` 处 `NOT_DECLARED`/`NOT_IMPLEMENTED` 门禁与冻结 Schema 字节级 SHA-256 校验）、`08-bmcp-protocol/validators/canonical_validator.py --verify-coverage`（22/22 消息类型正反向向量覆盖），以及 `08-bmcp-protocol/scripts/run_conformance_strict.py --fail-on-skip`（封堵空过与跳过漏洞）。完整 suite 是否通过以 CI 实际结果为准。

非目标：不声明 Canonical Current；不裁决 `1.2.0–1.2.16` 的具体废止关系；不触碰 ForgetFence Bug-07、密码学签名闭环 Bug-09 或 ContextVersion Bug-05；不声称生产实现、宿主机实战或密码学验证已完成。
