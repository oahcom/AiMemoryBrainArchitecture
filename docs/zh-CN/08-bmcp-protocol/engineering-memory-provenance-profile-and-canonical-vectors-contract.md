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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    source: "08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md"
    en: "docs/en/08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md"
    zh-CN: null
---
- 源规范：[`08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md`](../../../08-bmcp-protocol/engineering-memory-provenance-profile-and-canonical-vectors-contract.md)
- 源版本：1c4796e465e04681ff45dab5eeea94986baf20a0

# 工程记忆溯源配置文件与规范向量契约（PG5-05）

## 1. 范围、收口与权威边界
- **收口范围**：作为独立零碰撞契约收口 `08-bmcp-protocol/engineering-memory-data-contract.md`（§2–§3.3）中的溯源配置文件、时间/冲突/遗忘谱系及跨语言规范化缺口（`#3479`）。
- **责任人**：**Owner H**（主责）、**Owner B**（工程记忆模式与溯源）、**Owner D**（ForgetFence 谱系与擦除主导权）。
- **不变量**：`I-04`（确定性规范化）、`I-05`（非空溯源与理由互斥）、`I-14`（无环冲突消解）、`I-15`（正交时间轴）、`I-20`（ForgetFence 祖先主导）、`I-23`（受治理审计失败封闭）、`I-24`（协议纯粹性；零物理代码绑定）。

## 2. 封闭根模式与保留 `metadata["aimba.provenance.v1"]` 模式
- **封闭 9 字段 MA 根**：9 字段 MA 根模式保持不变；任何第 10 个根键 MUST 以 `ERR_ROOT_UNKNOWN_FIELD` 失败。全部溯源字段严格位于 `metadata["aimba.provenance.v1"]` 内；任何未知子字段 MUST 以 `ERR_PROV_UNKNOWN_FIELD` 失败。
- **必填头字段与封闭枚举**：`schema_version: "aimba.provenance.v1"`、`canon_profile: "aimba-eng-mem-canon-v1"`、`scope_governance_tier ∈ { governed, ungoverned_ephemeral }`、`derivation_kind ∈ { direct_capture, extraction, normalization, summarization, consolidation, inference, human_correction, migration }`（严格对齐权威 `02-domain-model/core-entities.md` §9；非权威 `relationships-and-provenance.md` §5 中的 `verification` 属于 `change_reason`/证明行为并已从 `derivation_kind` 排除）。任何未列举枚举值 MUST 失败封闭并返回 `ERR_PROV_INVALID_ENUM`。
- **`I-05` 严格互斥溯源**：仅允许二选一（违例以 `ERR_PROV_I05_XOR_VIOLATION` 失败封闭）：
  1. `source_evidence_refs`（`1..64` 项；禁止 `[]`），每项 `{ ref_id, ref_kind ∈ { event_record, commit_artifact, issue_or_pr, document_span, tool_output, test_artifact, attestation_record }, content_digest_sha256, ref_canon_profile, captured_at }`；**互斥（XOR）**
  2. `provenance_unavailable_reason`：`{ reason_code ∈ { legacy_pre_provenance_migration, external_source_expired, redacted_by_policy, ephemeral_ungoverned_capture, upstream_locator_unavailable }, justification_note（经 Unicode 12.1.0 25 码位 White_Space 裁剪后非空） }`。
- **`I-15` 正交 `temporal`**：`{ event_time, event_time_status ∈ { exact, bounded_estimate, unknown }, recording_time, validity_window: { valid_from, valid_to } }`。`event_time` 仅当 `event_time_status == "unknown"` 时 MAY 为 `null` 且 MUST NOT 复制 `created_at`；`recording_time` 非空且 MUST NOT 别名为 `last_accessed`；`valid_from` MUST 为非空 RFC 3339 UTC 时间戳；当 `valid_to != null` 时 `valid_from <= valid_to` MUST 成立，而 `valid_to == null` 表示合法的开放式窗口 `[valid_from, +infinity)`（缺失 `valid_from`、倒置或畸形区间 MUST 失败封闭并返回 `ERR_PROV_I15_TEMPORAL_INVALID`）。
- **`I-14` `conflict_resolution_ref`**：`{ conflict_set_id, supersedes_id, superseded_digest_sha256, resolution_state ∈ { ACCEPTED, REJECTED, SUPERSEDED, UNRESOLVED, DISPUTED }, audit_log_ref }`；`supersedes_id == root.id` MUST 以 `ERR_PROV_I14_SELF_SUPERSEDE` 失败。跨记录多节点环（如沿 `supersedes_id`/`conflict_set_id` 出现 `A -> B -> A`）MUST 以 `ERR_PROV_I14_CYCLE_DETECTED` 失败，且不可验证链、`UNRESOLVED`/`DISPUTED` 状态或 `superseded_digest_sha256` 不匹配 MUST 失败封闭（`ERR_PROV_I14_UNVERIFIABLE_CHAIN`）。
- **`I-20` `forget_fence_lineage_tag`**：`{ authoritative_forget_fence_generation, source_tombstone_checked_at, derived_forget_status ∈ { active, tombstoned_by_ancestor, re_derived_post_fence }, ancestor_fence_digests[], retention_policy_id, retention_basis }`。祖先遗忘状态 MUST 针对权威 Owner D `ForgetFence` 代际与祖先谱系（`ancestor_fence_digests[]`）独立验证；仅信任自声明 `derived_forget_status`、Owner D `ForgetFence` 权威处于 `UNKNOWN`/`UNAVAILABLE`，或 `re_derived_post_fence` 未满足 `authoritative_forget_fence_generation` 严格大于祖先栅栏代际 MUST 失败封闭（`ERR_PROV_I20_UNVERIFIED_LINEAGE`）。当 `derived_forget_status == "tombstoned_by_ancestor"` 时，`retention_basis` MUST 为 `post_forget_redacted_stub` 或 `compliance_audit_hold`，且 MUST NOT 为 `active_engineering_context`（`ERR_PROV_I20_RETENTION_MISMATCH`）。
- **受治理审计失败封闭**：任何缺失 `metadata["aimba.provenance.v1"]` 的 `governed` 记录 MUST 以 `ERR_AUDIT_MISSING_PROVENANCE` 失败。

## 3. `aimba-eng-mem-canon-v1` 与 RFC 8785 偏差矩阵及向量（`CV-01..CV-16`）
| 维度 | `aimba-eng-mem-canon-v1` 规范规则（对比 RFC 8785） | 覆盖向量 |
| :--- | :--- | :--- |
| 浮点数格式 | 对齐 `engineering-memory-data-contract.md` §3.3（对 RFC 8785 的刻意带符号零与定点偏差）：`binary32` 定点指数范围 `[-6..12]`（`1e-6`/`1e-7`/`1e12`/`1e13`）；`binary64` 范围 `[-5..15]`（`1e-5`/`1e-6`/`1e15`/`1e16`）；`+0.0` MUST 序列化为 `0.0` 且 `-0.0` MUST 序列化为 `-0.0`；拒绝 `NaN`/`Inf`。 | `CV-01..CV-04` |
| 整数边界 | 完整 `i64::MIN..=u64::MAX` 精确序列化；拒绝 `u64::MAX + 1`；`access_count` 严格为 `i32`。 | `CV-05..CV-07` |
| 键序与重复键 | UTF-8 字节序（刻意偏离 RFC 8785 UTF-16 码元排序：UTF-8 中 `U+E000` < `U+10000`）；嵌套或转义重复键失败封闭拒绝。 | `CV-08..CV-10` |
| 空白与裁剪 | 严格 Unicode 12.1.0 25 码位 `White_Space` 裁剪；零宽 `U+200B` 与 BOM `U+FEFF` 不属于空白且 MUST NOT 被剥离。 | `CV-11..CV-12` |
| 根模式与不变量合规 | 封闭 9 字段 MA 根（`ERR_ROOT_UNKNOWN_FIELD`）、`I-05` 互斥、`I-15` 时间正交、`I-14` 自环/多节点环与不可验证链校验，以及 `I-20` 独立祖先 `ForgetFence` 验证。 | `CV-13..CV-16` |

### 3.1 可执行黄金测试向量（`CV-01..CV-16`）
| 编号 | 输入 | 规范化 UTF-8 字节 | 预期 SHA-256 / 精确错误码 |
| :--- | :--- | :--- | :--- |
| `CV-01` | `{"v":+0.0}`（binary64） | `{"v":0.0}` | `00cf0771ebfa14f2e5e9387f1f2d1fdf8fbfcc042830ae95519088ef8c2a8946` |
| `CV-02` | `{"v":-0.0}`（binary64） | `{"v":-0.0}` | `3804efdcecdab4b071c214185d5593cb6c3f0d386b6dd057bacd0e3740459dff` |
| `CV-03` | `{"f32_hi":1e13,"f32_lo":1e-6,"f64_hi":1e16,"f64_lo":1e-5}` | `{"f32_hi":1e+13,"f32_lo":0.000001,"f64_hi":1e+16,"f64_lo":0.00001}` | `4e19d3439f397cabcda053c481dacd990e4ab7e61b74a1d29eee6e2384732319` |
| `CV-04` | `{"v":NaN}` 或 `{"v":Infinity}` | `（拒绝）` | `ERR_CANON_NON_FINITE` |
| `CV-05` | `{"max":18446744073709551615,"min":-9223372036854775808}` | `{"max":18446744073709551615,"min":-9223372036854775808}` | `cfe0eb53032eebf76ab409341ba8a6c618e9db2280a04e5ebdcbecdee12ef837` |
| `CV-06` | `{"n":18446744073709551616}`（`u64::MAX+1`） | `（拒绝）` | `ERR_CANON_INT_OVERFLOW` |
| `CV-07` | `{"access_count":2147483648}`（`i32::MAX+1`） | `（拒绝）` | `ERR_FIELD_RANGE` |
| `CV-08` | `{"\u{10000}":1,"\uE000":2}`（UTF-8 字节序） | `EF 80 80` 先于 `F0 90 80 80`（`{"\uE000":2,"\u{10000}":1}`） | `daec79d8b6582badd3b46bd783a72379bc0b5ae29f5d59f6133025aad69bc8d4` |
| `CV-09` | `{"a":{"k":1,"k":2}}`（嵌套重复键） | `（拒绝）` | `ERR_JSON_DUPLICATE_KEY` |
| `CV-10` | `{"a":1,"\u0061":2}`（转义重复键） | `（拒绝）` | `ERR_JSON_DUPLICATE_KEY` |
| `CV-11` | `{"justification_note":"\u0009\u00A0\u2003ok\u3000 "}` | `{"justification_note":"ok"}` | `5c998d05d21659898aee1bebe8b8c0d466e913152c26756fbe0eb775b237ed75` |
| `CV-12` | `{"justification_note":"\u200B\uFEFFok"}` | 保留 `E2 80 8B EF BB BF`（`{"justification_note":"\u200B\uFEFFok"}`） | `4c1600a9766ac924cef4a45cbe69068266820b0bebcfc2b9416d9161b11ab55c` |
| `CV-13` | 9 字段 MA 根 + `"extra_root_key":1` | `（拒绝）` | `ERR_ROOT_UNKNOWN_FIELD` |
| `CV-14` | `source_evidence_refs:[]` 或互斥字段同时出现 | `（拒绝）` | `ERR_PROV_I05_XOR_VIOLATION` |
| `CV-15` | `A.supersedes_id=B`、`B.supersedes_id=A`（自环：`A->A`） | `（拒绝）` | `ERR_PROV_I14_CYCLE_DETECTED`（`ERR_PROV_I14_SELF_SUPERSEDE`） |
| `CV-16` | `tombstoned_by_ancestor` + `active_engineering_context`（或 `UNKNOWN` D 栅栏） | `（拒绝）` | `ERR_PROV_I20_RETENTION_MISMATCH`（`ERR_PROV_I20_UNVERIFIED_LINEAGE`） |

## 4. 可证伪校验门禁
| 门禁编号 | 可证伪验收判据 |
| :--- | :--- |
| `GATE-PG5-05-01` | 第 10 个根字段返回 `ERR_ROOT_UNKNOWN_FIELD`；`metadata["aimba.provenance.v1"]` 中的未知键返回 `ERR_PROV_UNKNOWN_FIELD`。 |
| `GATE-PG5-05-02` | `I-05` 互斥拒绝同时存在、同时缺失、`source_evidence_refs: []`、`>64` 条引用或仅含 25 码位空白的 `justification_note`。 |
| `GATE-PG5-05-03` | `I-15` 拒绝非 `event_time_status == "unknown"` 时的 `event_time: null`，拒绝 `created_at`/`last_accessed` 别名复用，强制非空 `valid_from`、`valid_to != null` 时 `valid_from <= valid_to` 及 `valid_to == null` 开放式窗口 `[valid_from, +infinity)`（`ERR_PROV_I15_TEMPORAL_INVALID`）。 |
| `GATE-PG5-05-04` | `I-14` 拒绝 `supersedes_id == root.id`（`ERR_PROV_I14_SELF_SUPERSEDE`）、`A->B->A` 环（`ERR_PROV_I14_CYCLE_DETECTED`）及不可验证/不匹配链（`ERR_PROV_I14_UNVERIFIABLE_CHAIN`）；`I-20` 要求含 `UNKNOWN` 权威失败封闭的独立 `ForgetFence`/谱系验证（`ERR_PROV_I20_UNVERIFIED_LINEAGE`），并拒绝 `tombstoned_by_ancestor` + `active_engineering_context`（`ERR_PROV_I20_RETENTION_MISMATCH`）。 |
| `GATE-PG5-05-05` | 缺失 `metadata["aimba.provenance.v1"]` 的 `governed` 记录以 `ERR_AUDIT_MISSING_PROVENANCE` 失败封闭。 |
| `GATE-PG5-05-06` | 全部 16 个跨语言规范向量（`CV-01..CV-16`）在各运行时产生逐位一致摘要与精确错误码。 |
