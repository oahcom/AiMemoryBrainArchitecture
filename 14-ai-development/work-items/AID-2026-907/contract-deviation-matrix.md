---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: review-report
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# BMCP 契约 ↔ 实现偏差矩阵（Pillar A / Lane D）

只读比对基线：

- `origin/main`：`113b3885ac`（`docs(governance): converge Pillar A architecture decisions (AID-2026-707)`，commit 时间 2026-12-01 23:52:14 +0800），采集于 2026-12-02
- 已被取代的基线：`c1cbdf813f`、`c75df57270`（见附录「采集记录」）
- 候选基线：`origin/docs/aid-1217-bmcp-baseline`：`16dfbc8460`
- 采集后漂移（如实登记，本轮未采）：`origin/main` 在本次采集之后继续推进到 `3ed0f068f4`（`docs(owner): land the 2026-12-01 architecture rulings ... (#2078)`），本报告全部引证仍钉在 `113b3885ac`。

本矩阵区分契约声明、实现行为与证据覆盖范围。「一致」仅表示 E01–E34 及本次补充核实证据覆盖范围内一致，不代表整体协议符合性。

# 第 1 节：偏差矩阵

| 契约条目 | 契约声明（文件:行） | 实现位置（文件:行） | 偏差类型 | 影响 | 建议 |
|---|---|---|---|---|---|
| 1. 消息类型覆盖 | `08-bmcp-protocol/protocol-index.md:45-50,60-81`：22 种 unique message types，索引 22 行 | `crates/bmcp-protocol/src/lib.rs:1830-1857,1899-1986`：UNIFIED 11 项、LEGACY 11 项、legacy match 11 臂 | 一致 | TAB-G3 | 保持一致性验证 |
| 2. RECOVERY_JOIN_PROOF 校验 | `08-bmcp-protocol/protocol-index.md:78`：Validator 指向 `validators/recovery_join_validator.py`，状态为 `IMPLEMENTED (artifact presence)` | `crates/bmcp-protocol/src/lib.rs:1721,1773,1853,1952-1957,1798`：仅包装为结构未验证消息，状态为 `RootDiscriminatorOnly` | 缺失 | TAB-G3 | 实现改：补足契约要求的结构校验 |
| 3. 1.2.17 结构约束覆盖 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2120-2125`（`message_id` 字符串长度约束：`:2122` `minLength: 1`、`:2123` `maxLength: 512`）；`:3292-3296`（`receipt_issue_high_water` 字符串长度约束：`:3294` `minLength: 1`、`:3295` `maxLength: 512`）；`:3297-3301`（`receipt_consume_high_water` 字符串长度约束：`:3299` `minLength: 1`、`:3300` `maxLength: 512`）；`:3302-3305`、`:3306-3309`（`registry_snapshot_digest`、`relevant_entry_set_root` 正则约束：`:3304`、`:3308`）；`:3310-3315`（`permission_epoch` 字符串长度约束：`:3312` `minLength: 1`、`:3313` `maxLength: 512`）；`:3316-3321`（`producer_domain_inventory_epoch_ref` 字符串长度约束：`:3318` `minLength: 1`、`:3319` `maxLength: 512`） | `crates/bmcp-protocol/src/unified_1_2_17.rs:129-181`（现有校验器仅执行 required、enum、根对象闭合及条件规则，未覆盖字符串长度与正则约束） | 缺失 | TAB-G3 | 实现改 |
| 4. 信封常量与枚举 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2110-2114,2278-2279`；`$defs/commonEnvelope.properties`：多个 const 和 `owner_authority` enum | `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`：没有对应的信封常量及枚举表项；`crates/bmcp-protocol/tools/gen_branch_specs.py:145-153` | 缺失 | TAB-G3 | 实现改：补足信封级约束生成与执行 |
| 5. `$defs` 嵌套条件 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2414,2539-2563,2615,2827,2845`：存在 5 个嵌套 `if`/`then`；`protocol-index.md:287` 亦记载 `the current Rust validator still accepts the legacy alias because nested field-name checks are not implemented.` | `crates/bmcp-protocol/tools/gen_branch_specs.py:40-45,156`：仅递归 `allOf`，只对 branch 调用；`unified_1_2_17_specs.rs` 无 `inventory_epoch_ref` | 缺失 | TAB-G3 | 实现改：补足 `$defs` 条件收集与执行 |
| 6. 嵌套对象闭合性 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:178,351,478,2103`：11 个分支具有 `unevaluatedProperties: false`；`:2538` `$defs/ownerSnapshot`、`:3290` `ownerSpecificHighWatersI` 具有 `additionalProperties: false` | `crates/bmcp-protocol/src/unified_1_2_17.rs:146-152`：只检查根对象 `declared` 白名单 | 缺失 | TAB-G3 | 实现改：补足嵌套对象闭合性检查 |
| 7. 1.2.17 规范状态与批准权限冲突 | `08-bmcp-protocol/protocol-index.md` front matter 将 `decision_status` 改为 `Approved`、`normative_status` 改为 `Normative`，新增 `approver: "Architecture Governance"`、`decision_date: "2026-12-01"`、`approved_version: {scheme: content-hash, value: "2e6cd3c29fc31a7f2887eea09f0db8a351a0ec8a10300b292a028934213204e4"}`、`approval_scope: {type: Full-document}`、`approval_applicability: Not-Applicable-To-Current-Version`，同时标记 `modification_status: Pending-Reapproval`，`canonical_status` 仍为 `Non-Canonical`；`:287` 将 #1999 (`7eba3c63e`) 合并后的 artifact-level mismatch 标为 `CLOSED (artifact-level)`，并明确实现侧嵌套字段名校验仍未完成；schema `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3430` 新增 `"x-normative-status": "NORMATIVE"`；同一文件 `:203`、`:209`、`:215` 出现 `DECIDED` 声称（`BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline`），`:205` 对本文件 front matter 的描述与实际值不符（2 错 1 对，逐字段对照、机器可读反证与来源链见第 5 节）；上述 `DECIDED` 声称按既定口径登记为「待撤回」，不作为已生效状态 | `08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md:8` 仍为 `decision_status: Draft`，`:24` 为 `canonical_status: Non-Canonical`，`:25` 为 `normative_status: Informative`；`ARCHITECTURE_ROADMAP.md:11` 仍将 1.2.17 称为 candidate baseline；`04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22` 仍记载 `Owner approval not obtained; implementation not verified.` | 命名 | TAB-G1、TAB-G3 | 需 Owner 裁定 |
| 8. I-branch 字段名审计记录与 schema 不一致 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557` 使用 `producer_domain_inventory_epoch_ref`；`08-bmcp-protocol/protocol-index.md:285`（现状陈述）、`:287`（`CLOSED (artifact-level)`）已同步收敛该 discrepancy | `08-bmcp-protocol/schema-nonempty-audit.md:5765` 仍称 conditional I-branch requirement names `inventory_epoch_ref`；`:5769` 仍将 discrepancy 登记为 unresolved schema defect，并要求单独 schema change 与 Owner adjudication | 语义 | TAB-G1、TAB-G3 | 契约改 |
| 9. Schema non-empty audit 基线与内部引用不一致 | `08-bmcp-protocol/protocol-index.md:34` 声明 audited base 为 `2f8c00d835b04c75e71f1a6ba33e1e465445dec0`；`08-bmcp-protocol/schema-nonempty-audit.md:20,25,35` 分别记录 audit baseline commit、声明计数口径与实测分段合计 5613。`protocol-index.md:309` 的 C-e 引用称 audit 含 `88bf4875` baseline section，并引用 `#500` 与 `f3ddeb76`，同时引用 `schema-nonempty-audit.md:53` 和 `protocol-index.md:23`；但 `schema-nonempty-audit.md:53` 是 A 节标题，基线事实位于 `:20`，`protocol-index.md:23` 是文档标题，audited base 位于 `:34` | `08-bmcp-protocol/protocol-index.md:34,309`；`08-bmcp-protocol/schema-nonempty-audit.md:20,25,35,53`：两份文档的基线声明与 C-e 自引行号，均指向上表实测位置 | 语义 | TAB-G1 | 契约改 |
| 10. 幂等身份命名空间 | `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md:99,108,188`：身份包含六个维度，默认范围不是 per-agent、per-session 或 per-attempt | `crates/memory-storage/src/lib.rs:24-30`；`crates/memory-storage-sqlite/src/lib.rs:103-108,504-525,727-736`：实际主键仅为 `idempotency_key`；`:517-518` 注释说明该 adapter 中幂等键全局唯一，重试仅可重放同一 memory 且 payload 完全相同的 receipt | 语义 | SC-08、TAB-G2、TAB-G3 | 实现改：核对并补足契约定义的身份命名空间 |
| 11. 幂等收据字段与状态 | `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md:144-170`：候选最小收据字段及 `PENDING\|SUCCEEDED\|FAILED`、`NEW\|DUPLICATE\|CONFLICT` | `crates/memory-storage/src/lib.rs:33-38`；`crates/memory-storage-sqlite/src/lib.rs:103-108`；`crates/**/*.rs` 零命中 `receipt_state` / `disposition`；这两个词仅出现在 `.md` 散文中 | 缺失 | SC-07、SC-08、TAB-G2 | 实现改：补足收据契约所需字段和状态表达 |
| 12. ADE 字段集与必填性 | `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:7-8,253`：48 个 properties、47 个 required | `crates/bmcp-protocol/src/lib.rs:47-97,598-646,648-697`：48 字段、47 个 required，唯一可选字段为 `submission_monotonic_sequence` | 一致 | TAB-G3 | 保持字段集与必填性一致 |
| 13. ADE 两项条件约束 | `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:302-337`：两条 `if`/`then` 规则 | `crates/bmcp-protocol/src/lib.rs:990-1006`：实现 TIER_1 条件及 `FinalRequestRequiresMonotonicSequence` | 一致 | TAB-G3 | 保持条件约束一致性验证 |
| 14. ADE 额外版本等式 | `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:304-320`：`"if": {"properties": {"evidence_tier": {"const": "TIER_1"}}, "required": ["evidence_tier"]}` → `"then": {"properties": {"managed_region_coverage": {"const": "COMPLETE"}}}`；`:322-337`：`"if": {"properties": {"evidence_kind": {"const": "FINAL_REQUEST_SUBMITTED"}}, "required": ["evidence_kind"]}` → `"then": {"required": ["submission_monotonic_sequence"]}` | `crates/bmcp-protocol/src/lib.rs:994-999`：`evidence_tier == TIER_1` 且 `materialized_context_version != context_version` 时返回 `Tier1RequiresMaterializedVersionMatch` | 多余 | TAB-G3 | 需 Owner 裁定：确认是否将该等式纳入契约 |
| 15. P0 摘要规范化 | `08-bmcp-protocol/validators/applied_delivery_evidence_validator.py:20,146-148,198-199` | `crates/bmcp-protocol/src/lib.rs:1534,1553-1562,1008-1014` | 一致 | TAB-G3 | 保持排除集、排序、紧凑编码和 UTF-8 规则一致 |
| 16. ADE 三态及 I/D 回调 | `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md:6,17-22`；`validators/applied_delivery_evidence_validator.py:194-267` | `crates/bmcp-protocol/src/lib.rs:1574-1579`；`crates/bmcp-server/src/lib.rs:392-398,414-428` | 缺失 | TAB-G3 | 实现改：按已批准契约补足三态和 I/D 回调能力 |
| 17. 深度重复键拒绝 | `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md:11` | `crates/bmcp-protocol/src/lib.rs:416-467,253,433-438`：递归对象解析时检测重复键 | 一致 | TAB-G3 | 保持重复键拒绝及执行顺序 |
| 18. 协议版本轴 | `08-bmcp-protocol/protocol-index.md:122`：`canonical current version: NOT DECLARED`（`:129` 禁止声明 current version）；`:237` 复述同一结论但把出处写成 `:114`；`:203`、`:209`、`:215` 的 `DECIDED` 声称与之冲突（按「待撤回」登记）；schema `:2113-2115,2278-2280` 分别给出 `1.3.0` 和 `1.2.17` | `crates/bmcp-protocol/src/unified_1_2_17.rs`、`Unified1217Error`、`UNIFIED_1_2_17_MESSAGE_TYPES`：实现命名采用 1.2.17 | 语义 | TAB-G1、TAB-G3 | 需 Owner 裁定：明确 wire version、artifact revision 与实现版本标识的关系 |
| 19. 1.2.17 wire fixtures 分布 | `origin/main`：`08-bmcp-protocol/tests/conformance/unified_1_2_17/test_unified_1_2_17_wire_fixtures.py`、`fixtures/valid/` 11 个、`fixtures/invalid/` 19 个、`fixtures/expected.json` | `origin/docs/aid-1217-bmcp-baseline`：上述文件不存在 | 缺失 | TAB-G3 | 需 Owner 裁定：明确候选基线与 main 的契约证据分布差异 |
| 20. 生成表与 schema 同源性 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:6,2106`：`oneOf` 起点及 `$defs`；11 个分支 | `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`；`tools/gen_branch_specs.py`：重生成 1606 tokens 完全一致 | 一致 | TAB-G3 | 保持生成表可复算验证；不得将表一致等同于校验器完整符合 |
| 21. Storage.PreparedParticipantReceipt 结构校验 | `08-bmcp-protocol/protocol-index.md:80`；`schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json`：`oneOf` 两个 `$ref`；`preparedReceiptMessage.required` 7 项、`signatureEnvelope.required` 17 项且 `additionalProperties: false`、`commonPayload.required` 21 项 | `crates/bmcp-protocol/src/lib.rs:1032-1040,1042-1060,1062-1087,1091-1116,1237-1463`：对应字段集及 required 检查，并执行闭合、const、长度、字符集、整数上下界和 LSN 正则校验 | 一致 | TAB-G3 | 保持逐字段结构校验与契约一致，作为其他消息结构校验的对照锚点 |

## 需裁定条目逐项展开

#### 第 7 条：I 分支规范状态与批准权限

**契约侧陈述：**

- `08-bmcp-protocol/protocol-index.md` front matter：`decision_status: Approved`（`:8`）、`normative_status: Normative`（`:23`）、`approved_version: {scheme: content-hash, value: "2e6cd3c29fc31a7f2887eea09f0db8a351a0ec8a10300b292a028934213204e4"}`（`:11-13`）、`modification_status: Pending-Reapproval`（`:20`）、`canonical_status: Non-Canonical`（`:22`）
- `08-bmcp-protocol/protocol-index.md:287`：`Disposition: **CLOSED (artifact-level)**. ... The former schema-structure mismatch was corrected by #1999 (`7eba3c63e`), merged into `main` at `21e71a403d`.`
- `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3430`：`"x-normative-status": "NORMATIVE"`
- `08-bmcp-protocol/protocol-index.md:203`、`:209`、`:215`：`Status: DECIDED.` / `DECIDED; sole authoritative Phase 1 BMCP protocol baseline`。按既定口径，本报告只把这三处 `DECIDED` 声称登记为**待撤回**表述，不作为已生效状态引用。

**同一文件内的相反陈述：**

- `08-bmcp-protocol/protocol-index.md:205`：该句描述本文件 front matter，其中 `decision_status: Draft` 与 `normative_status: Informative` 与实际 `:8 Approved` / `:23 Normative` 矛盾（`verification_status` 一项正确）；逐字段对照、机器可读反证与跨提交来源链见第 5 节。
- `08-bmcp-protocol/protocol-index.md:233`：`**Status: CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.**`
- `08-bmcp-protocol/protocol-index.md:227`：`No implementation, index entry, or test result independently converts a proposed status into a terminal lifecycle state.`

**仓库内其他相反陈述：**

- `08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md:8`：`decision_status: Draft`；`:24`：`canonical_status: Non-Canonical`；`:25`：`normative_status: Informative`
- `ARCHITECTURE_ROADMAP.md:11`：`... into the `1.2.17` candidate baseline. ...`
- `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`：`last_verification_note: "... Owner approval not obtained; implementation not verified."`

**为什么不能由本报告选边：** artifact-level 字段名冲突已由 index 声明关闭，但 `Approved`、`Normative`、`x-normative-status: NORMATIVE` 与同一文件 `:205`/`:233` 及上述三处仓库内陈述并存；`DECIDED` 声称本身也只在 `protocol-index.md` 内出现，未获 `:227` 所要求的双签记录。谁有权翻转规范状态不在本报告证据范围内，因此本报告只登记冲突，不追认批准权限或规范状态。

#### 第 14 条：ADE TIER_1 额外版本等式

- 契约侧原文（`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:304-320`）：

  `"if": {"properties": {"evidence_tier": {"const": "TIER_1"}}, "required": ["evidence_tier"]}`

  `"then": {"properties": {"managed_region_coverage": {"const": "COMPLETE"}}}`

- 契约侧原文（同一文件 `:322-337`）：

  `"if": {"properties": {"evidence_kind": {"const": "FINAL_REQUEST_SUBMITTED"}}, "required": ["evidence_kind"]}`

  `"then": {"required": ["submission_monotonic_sequence"]}`

- 另一侧原文（`crates/bmcp-protocol/src/lib.rs:994-999`）：

  `evidence_tier == TIER_1` 且 `materialized_context_version != context_version` 时返回 `Tier1RequiresMaterializedVersionMatch`。

- 为什么不能由本报告选边：实现确实执行了额外限制，但 schema 两条条件规则均未声明版本等式，现有证据也没有给出该等式的其他规范性出处，不能直接将实现规则提升为契约要求或认定其应当删除。

#### 第 18 条：协议版本轴及 canonical current version

- 契约侧原文（`08-bmcp-protocol/protocol-index.md:122`；`:237` 复述同一结论但把出处写成 `:114`）：

  `**Latest observed artifact:** bmcp.coc-jf10-unified-1.2.17.schema.json; **canonical current version: NOT DECLARED**.`

- 另一侧原文（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2114`）：

  `schema_version`：`const: "1.3.0"`

- 为什么不能由本报告选边：schema 同时声明 `schema_artifact_revision` 为 `1.2.17`（`:2279`），实现文件及类型也采用 `1.2.17` 命名；但 `:122` 明确 `NOT DECLARED`、`:129` 禁止自行声明，`:203`/`:209`/`:215` 的 `DECIDED` 声称又与之冲突且只按「待撤回」登记；索引本身要求 Owner H 与 Architecture Owner 双签确定 canonical current version，不能将文件命名或单个 schema 常量解释为已完成的版本轴裁定。

### 契约内部引用缺陷（不单列矩阵行）

`08-bmcp-protocol/protocol-index.md:309` 的 C-e 行原文：

`| C-e | The audit contains an \`88bf4875\` baseline section and references \`#500\` and \`f3ddeb76\`; the protocol index identifies \`2f8c00d8\` as its audited base (\`08-bmcp-protocol/schema-nonempty-audit.md:53\`; \`08-bmcp-protocol/protocol-index.md:23\`).`

实测行号表明，上述两个自引均与所指事实不符：

- `schema-nonempty-audit.md:53` 是 `## A. Original \`88bf4875\` inventory — 2 schemas, 93 constraints` 标题；审计基线实际位于 `schema-nonempty-audit.md:20`。
- `protocol-index.md:23` 是 `# BMCP Protocol Message Index` 标题；audited base 实际位于 `protocol-index.md:34`。

同类漂移还有两处，指向同一事实（`canonical current version: NOT DECLARED`）：

- `protocol-index.md:305`（C-a 行）把该声明记为 `08-bmcp-protocol/protocol-index.md:114` 的原文，但 `:114` 实为 `bmcp.recovery-cutoff-1.0.5.schema.json` 列表项；该声明实际位于 `:122`。
- `protocol-index.md:237` 同样写作 `(`08-bmcp-protocol/protocol-index.md:114`)`，实际位置同上为 `:122`。

本项判定仅限于：上述三处引用行号指向的内容与其所述事实不符，不推断形成原因或动机。

---

# 第 2 节：需裁定条目清单

### 1. I 分支规范状态与批准权限（第 7 条）

**契约侧陈述：**

- `08-bmcp-protocol/protocol-index.md` front matter：`decision_status: Approved`、`normative_status: Normative`、`approved_version: {scheme: content-hash, value: "2e6cd3c29fc31a7f2887eea09f0db8a351a0ec8a10300b292a028934213204e4"}`
- `08-bmcp-protocol/protocol-index.md:287`：`Disposition: **CLOSED (artifact-level)**. ... The former schema-structure mismatch was corrected by #1999 (`7eba3c63e`), merged into `main` at `21e71a403d`.`
- `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3430`：`"x-normative-status": "NORMATIVE"`
- `08-bmcp-protocol/protocol-index.md:203`、`:209`、`:215`：`DECIDED` 声称 —— 按既定口径登记为「待撤回」，不随写为已裁决。

**相反陈述：**

- 同一文件 `:205` 称 front matter 为 `Draft`/`Informative`，与 `:8`/`:23` 矛盾；`:233` 仍为 `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`；`:227` 规定双签前所有 disposition 仍为 proposal（详见第 5 节）。
- `08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.en.md:8`：`decision_status: Draft`；`:24`：`canonical_status: Non-Canonical`；`:25`：`normative_status: Informative`
- `ARCHITECTURE_ROADMAP.md:11`：`... into the `1.2.17` candidate baseline. ...`
- `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`：`last_verification_note: "... Owner approval not obtained; implementation not verified."`

**为什么不能由本报告选边：** artifact-level 字段名冲突已由 index 声明关闭，但 `Approved`、`Normative`、`x-normative-status: NORMATIVE`、`DECIDED` 声称与同一文件 `:205`/`:233` 及仓库内三处相反陈述并存；谁有权翻转规范状态不在本报告证据范围内，因此本报告只登记冲突，不追认批准权限或规范状态。

### 2. ADE TIER_1 额外版本等式（第 14 条）

- 契约侧原文（`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:304-320`）：`"if": {"properties": {"evidence_tier": {"const": "TIER_1"}}, "required": ["evidence_tier"]}` → `"then": {"properties": {"managed_region_coverage": {"const": "COMPLETE"}}}`
- 契约侧原文（同一文件 `:322-337`）：`"if": {"properties": {"evidence_kind": {"const": "FINAL_REQUEST_SUBMITTED"}}, "required": ["evidence_kind"]}` → `"then": {"required": ["submission_monotonic_sequence"]}`
- 另一侧原文（`crates/bmcp-protocol/src/lib.rs:994-999`）：TIER_1 下 `materialized_context_version != context_version` 返回 `Tier1RequiresMaterializedVersionMatch`。
- 为什么不能由本报告选边：实现增加了 schema 未声明的限制，现有证据不足以确定该限制是有意的业务规则还是实现超前。

### 3. 协议版本轴及 canonical current version（第 18 条）

- 契约侧原文（`08-bmcp-protocol/protocol-index.md:122`；`:237` 与 `:305` 把它误记为 `:114`）：`**Latest observed artifact:** bmcp.coc-jf10-unified-1.2.17.schema.json; **canonical current version: NOT DECLARED**.`
- 另一侧原文（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2114`）：`schema_version` 的值为 `1.3.0`。
- 为什么不能由本报告选边：wire version、artifact revision、实现命名与 canonical current version 是不同层次，现有契约明确要求双签裁定。

---

# 第 3 节：分类与数量分布

统计口径：以第 1 节 21 条矩阵记录为总分母，每条可分类记录只进入一个主要分类。第 7 条和第 19 条单独列示，不纳入四类分布。

### 1. 实现超前提早（架构/契约未定，代码先写）

共 **2 条**：

- 第 14 条：ADE TIER_1 额外版本等式，契约 schema 未声明对应的版本相等性要求。
- 第 18 条：实现以 `1.2.17` 命名，但 canonical current version 尚未声明。

占矩阵总行数 21 的 9.52%。

### 2. 契约落后于实现

共 **2 条**：

- 第 8 条：schema 已使用 `producer_domain_inventory_epoch_ref`，`protocol-index.md` 已同步将 artifact-level discrepancy 标记为关闭；但 `schema-nonempty-audit.md:5765,5769` 仍将 `inventory_epoch_ref` 登记为未解决的 schema defect，并要求单独 schema change 与 Owner adjudication。该条仅反映审计文档与当前 schema/index 口径不一致。
- 第 9 条：审计锚点及声明计数未反映当前只读基线与实测计数；此外，`protocol-index.md:309` 的 C-e 自引行号与实际事实位置不符，具体为 `schema-nonempty-audit.md:53` 应核对 `:20`，`protocol-index.md:23` 应核对 `:34`。

占矩阵总行数 21 的 9.52%。

### 3. 实现缺失/未跟上契约

共 **8 条**：

- 第 2 条：`RECOVERY_JOIN_PROOF` 只有根判别符级验证。
- 第 3 条：schema 的字符串、数值及其他结构约束没有完整执行。
- 第 4 条：信封级 const 和 enum 未进入生成表及执行路径。
- 第 5 条：`$defs` 内嵌套条件没有进入生成表。
- 第 6 条：嵌套对象闭合性没有执行。
- 第 10 条：幂等身份没有完整表达契约规定的命名空间。
- 第 11 条：幂等收据缺少候选最小字段和状态表达。
- 第 16 条：ADE 没有 `UNKNOWN` 状态及 I/D 回调 seam。

占矩阵总行数 21 的 38.10%。

### 4. 一致

共 **7 条**：

- 第 1 条：22 种消息类型的分派覆盖。
- 第 12 条：ADE 48 个字段、47 个必填字段。
- 第 13 条：ADE 两项 schema 条件规则。
- 第 15 条：P0 摘要排除集与规范化。
- 第 17 条：递归深度重复键拒绝。
- 第 20 条：生成表与 schema 的 token 级等价。
- 第 21 条：`Storage.PreparedParticipantReceipt` 的结构校验与契约逐字段一致，包括字段集、必填性、闭合性及具体值约束。

占矩阵总行数 21 的 33.33%。

### 5. 契约版本间差异（候选分支 vs main）

共 **1 条**，未计入四类：

- 第 19 条：`origin/main` 存在 `08-bmcp-protocol/tests/conformance/unified_1_2_17/`，包含 `test_unified_1_2_17_wire_fixtures.py`、`fixtures/valid/` 11 个、`fixtures/invalid/` 19 个及 `fixtures/expected.json`；`origin/docs/aid-1217-bmcp-baseline` 不存在上述文件。

该条反映两个契约版本之间的测试证据分布差异，不属于实现相对于契约的行为偏差，不纳入实现缺失统计。

### 6. 需裁定且不归入四类

共 **1 条**，未计入四类：

- 第 7 条：I 分支字段名冲突已由 index 声明 artifact-level 关闭；待裁定对象是 `protocol-index.md` 将 `decision_status` 升为 `Approved`、`normative_status` 升为 `Normative`，schema 新增 `x-normative-status: NORMATIVE` 的批准权限，以及同一文件 `:203`/`:209`/`:215` 的 `DECIDED` 声称（按「待撤回」登记，未计入任何分类）。

### 7. 总计与占比

| 分类 | 条数 | 占矩阵总行数比例 |
|---|---:|---:|
| 实现超前提早 | 2 | 9.52% |
| 契约落后于实现 | 2 | 9.52% |
| 实现缺失/未跟上契约 | 8 | 38.10% |
| 一致 | 7 | 33.33% |
| 需裁定且不归入四类（第 7 条） | 1 | 4.76% |
| 契约版本间差异（第 19 条） | 1 | 4.76% |
| **合计** | **21** | **100.00%** |

校验：

- 四类分布：`2 + 2 + 8 + 7 = 19`
- 未计入四类：`1 + 1 = 2`
- **合计 = 19 + 2 = 21**

---

# 第 4 节：综述

本轮偏差不是单一原因造成的，而是生成器覆盖边界、校验引擎执行面不足与契约自身不同步共同作用的结果。其中，最大风险是 `$defs` 盲区与校验器能力不足叠加：`gen_branch_specs.py` 仅从 branch 收集条件，没有递归进入 `$defs`（E11）；`unified_1_2_17.rs` 只执行 required、enum、根对象闭合及条件规则，没有字符串长度、正则、数值边界和嵌套对象遍历（E07、E13）。更值得警惕的是，这一风险被 15 项通过的测试和 1606 tokens 完全一致的重生成结果共同掩盖（E06、E33）：测试证明生成表与 schema 同源一致，不证明校验器执行了 schema 的全部约束。另一方面，I 分支字段改名及版本轴尚未形成权威闭环（E14–E16、E30–E31）；幂等收据与 ADE 三态也存在契约能力和实现能力之间的差距（E17–E20、E26–E27）。Architecture-First 窗口内，建议依次开展三项只读工作：第一，依据 schema 现有约束补齐正反例测试向量，尤其覆盖 `$defs` 条件、嵌套闭合性及信封常量；第二，修订索引、审计锚点和候选基线证据清单，明确 main 与候选分支的 fixture 差异；第三，将字段名、版本轴及 ADE 额外等式继续标记 OPEN，等待 Owner 裁定；`protocol-index.md` 正文与自身 front matter 互否（第 5 节）另属跨提交累积缺陷，处置同样为待裁定。所有结论限定于本次证据包，不据此提出 crates 代码修改、PR 或分支强推要求。

---

# 第 5 节：`protocol-index.md` 正文与自身 front matter 互否（跨提交累积缺陷）

采集基线 `113b3885ac` 内，`08-bmcp-protocol/protocol-index.md:205` 用陈述句描述**本文件自己的** front matter，但该描述与 front matter 实际值不符。本节不单列矩阵行（与「契约内部引用缺陷」同例），故 21 行分母与第 3 节四类分布均不受影响；分类记为**跨提交累积缺陷**，处置记为**待裁定**。

## 5.1 字段级对照

`:205` 原文（逐字）：The document frontmatter remains authoritative: "decision_status: Draft", "verification_status: Unverified", and "normative_status: Informative".

| 字段 | front matter 位置 | 实际值（`113b3885ac`） | `:205` 声称 | 判定 |
|---|---|---|---|---|
| `decision_status` | `:8` | `Approved` | `Draft` | 错 |
| `normative_status` | `:23` | `Normative` | `Informative` | 错 |
| `verification_status` | `:18` | `Unverified` | `Unverified` | 对 |
| `canonical_status` | `:22` | `Non-Canonical` | 未提 | 未提 |
| `approval_applicability` | `:16` | `Not-Applicable-To-Current-Version` | 未提 | 未提 |
| `modification_status` | `:20` | `Pending-Reapproval` | 未提 | 未提 |
| `approver` / `decision_date` / `approved_version` | `:9-13` | `"Architecture Governance"` / `"2026-12-01"` / `2e6cd3c29fc31a7f2887eea09f0db8a351a0ec8a10300b292a028934213204e4` | 未提 | 未提 |

该句点名的三个字段中 2 个错、1 个对；未提的三个字段里，`approval_applicability` 与 `modification_status` 恰好是能在机器层面否掉正文 `:203` 的两个（见 5.2）。

## 5.2 机器可读反证（不依赖任何外部裁决）

同一 front matter 内三条元数据：

- `:16` `approval_applicability: Not-Applicable-To-Current-Version` —— 所记录的批准**不适用于当前版本**；
- `:20` `modification_status: Pending-Reapproval` —— 文档处于**待重新批准**，不是在效批准；
- `:22` `canonical_status: Non-Canonical` —— 不具 canonical 权威。

对照正文：

- `:203`：`**Status: DECIDED.** BMCP 1.2.17 is the sole authoritative Phase 1 protocol baseline.`
- `:209`、`:215`：`DECIDED; sole authoritative Phase 1 BMCP protocol baseline`。
- `:227`：`Until both approvals are recorded, all dispositions remain proposals.`；`:233`：`**Status: CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.**`

推演：`approval_applicability` 声明批准不覆盖当前版本，则同一 approval 块里的 `Approved` 无法为当前版本的「sole authoritative」背书；`Pending-Reapproval` 又说明文件正在等待重新批准；`Non-Canonical` 再抽掉 canonical 权威。三条各自独立成立，任一即可否掉 `:203` 的表述，而**三条同时成立**。

这条反证的分量在于它不依赖 roadmap 措辞、不依赖任何 Owner 裁决文书，也不依赖本报告的解释：YAML 是机器可读的，`Not-Applicable-To-Current-Version` 与 `sole authoritative … baseline` 在同一文件里直接互否。

## 5.3 来源链（`git log -S` 实测）

| 提交 | 时间（+0800） | 对 `08-bmcp-protocol/protocol-index.md` 的动作 | 缺陷状态 |
|---|---|---|---|
| `25b95678c5`（#1880） | 2026-12-01 05:56:16 | 首次写入该句，位置 `:197`；当时 front matter 为 `Draft` / `Informative` | 一致，**非缺陷** |
| `a52f851605`（#2062） | 2026-12-01 22:41:12 | 插入 1.2.17 收敛台账（本文件 +104 行）；句子仍在 `:197`，front matter 仍 `Draft` / `Informative` | 一致，**非缺陷** |
| `6425a5f5e0`（#1993） | 2026-12-01 23:24:05 | front matter 改为 `Approved` + `approver` + `decision_date` + `approved_version` + `approval_scope` + `approval_applicability: Applicable-To-Current-Version`，`normative_status` 改为 `Normative`；句子未动，位置移至 `:205` | **缺陷产生**（首次互否） |
| `29d2438429`（#2083） | 2026-12-01 23:33:48 | `approval_applicability` 改为 `Not-Applicable-To-Current-Version`，`modification_status` 由 `Modified` 改为 `Pending-Reapproval`；同时关闭 Divergence 1 / C-c | **升级为机器可读** |
| `113b3885ac`（#2080） | 2026-12-01 23:52:14 | `:203` / `:207` / `:209` / `:215` 翻为 `DECIDED`；`:205` 原样保留 | **固化**（本次采集基线） |
| `3ed0f068f4`（#2078） | 2026-12-02 00:20:32 | 未改本文件；`13-engineering-decisions/decision-register{,.en}.md` 各 +24 行（`C-DEC-007`…`C-DEC-011`），`ARCHITECTURE_ROADMAP.md` +48 行 | 登记册侧落地，正文缺陷仍在（**超出采集基线**，仅登记） |

归属结论：不能记在 #2062 账上（当时 front matter 仍是 `Draft`/`Informative`，句子为真），也不能记在 #2080 账上（#2080 只翻正文、保留旧句）。账应记在 #1993（首次互否）、#2083（把适用范围改成 `Not-Applicable-To-Current-Version`，使矛盾机器可读）与 #2080（把 `DECIDED` 写进正文并保留旧句）三处叠加；`:205` 里 `Draft`/`Informative` 两个值自 #1993 起即已过期，此后 #2083、#2080、#2078 三个提交均未修正。`3ed0f068f4` 的 `C-DEC-008` 再次声称 1.2.17 为 `DECIDED` 基线，按既定口径同样只登记为「待撤回」，不据此翻转本节判定。

处置：**待裁定**。修正方向有二（改 front matter 或改 `:205` 正文），两者都属契约侧修改，需 Owner / Architecture 决定；本报告不选边，也不据此外推任何 `crates/` 行为。

---

## 分母声明（一行 = 契约条目 × 实现符号）

本报告 21 行**不是**全仓偏差总数。范围与去重规则如下（规则取自状态板 §5，覆盖清单为本轮实测）。

已覆盖：

- `crates/bmcp-protocol`：`src/lib.rs`、`src/unified_1_2_17.rs`、`src/unified_1_2_17_specs.rs`、`tools/gen_branch_specs.py`、`Cargo.toml`
- `crates/bmcp-server`：`src/lib.rs`
- `crates/memory-storage`：`src/lib.rs`
- `crates/memory-storage-sqlite`：`src/lib.rs`
- `08-bmcp-protocol`：`protocol-index.md`、`schema-nonempty-audit.md`、`schemas/*.json`、`validators/*.py`、`errata/*`、`h-idempotency-namespace-and-replay-boundary-contract.md`、`phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md`

已读取但未成行：

- `crates/memory-store`：只核对 `MemoryStoreError` 与 `RevisionWrite` 的幂等键透传，未产生独立矩阵行。

未覆盖（8 个 crate，本轮未读取）：

`agent-integration`、`brain-cli`、`memory-authorization`、`memory-compiler`、`memory-context`、`memory-domain`、`memory-event-store`、`memory-event-store-sqlite`。

计数：13 个 crate = 已覆盖 4 + 已读取未成行 1 + 未读取 8；21 行 = 按上述三条去重规则合并后的（契约条目 × 实现符号）对数实测值。

因此本报告与覆盖 `memory-compiler` / `memory-context` / `memory-event-store*` 的报告（如 Lane B 的 27 行）**分母不同**，合并前不得互相判为矛盾；需先并集 crate 清单，再按下列规则去重。

去重规则：

1. 同一契约条目在不同 crate 出现 → 各算一行（实现符号不同即不同行）。
2. 同一实现符号被多条契约引用 → 只算一行，归属其首要契约条目。
3. 同一契约条目的多个行号锚点 → 同一行内合并，不拆分。

## 附：工作项分配记录（非评审判定）

- 候选 AID 依 `git ls-remote --heads origin "refs/heads/aid-claims/*"` 取当时最大号 +1。首次读取时最大为 `AID-2026-904`，候选为 `AID-2026-905`；落盘前复查发现 `AID-2026-905` 与 `AID-2026-906` 已被他人认领（claim ref 存在），故顺延取 `AID-2026-907`（复查时该号无 claim ref、无工作项目录）。
- 本报告未认领 claim ref、未开 PR、未修改 `crates/` 任何文件。
- 采集记录（三轮，后者取代前者；结论与分类未随基线改写，仅行号与引证更新）：
  - **本轮**：`origin/main = 113b3885ac`（#2080），采集于 2026-12-02。
  - **上一轮**：`origin/main = c1cbdf813f`，采集于 2026-12-01，**已被取代**。
  - **首轮**：`origin/main = c75df57270`，采集于 2026-12-01，**已被取代**。
- 本报告**未引用** `D:\code\opencode-supervisor\OWNER_RULING_20261201.md` 或其标识符作为任何权威依据，也未把 BMCP 1.2.17 采认为已 `DECIDED`；本轮基线中 `protocol-index.md:203`/`:209`/`:215` 确已出现 `DECIDED` 字样，本报告只把它作为待撤回声称原文引用，不据此改变任何分类或结论。其余可核对的相反陈述为：`ARCHITECTURE_ROADMAP.md:11` 称 `1.2.17` 为 `candidate baseline`；`04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22` 的 `last_verification_note` 写 `Owner approval not obtained; implementation not verified.`。凡在其他材料中见到把 1.2.17 记为已裁决的表述，按「待撤回」登记，不随写。
