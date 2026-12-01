---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
    source: null
    en: null
    zh-CN: null
---
# 任务：Pillar A 契约冻结裁定（Architecture-First 冻结窗口，只读裁定，不写代码）

你是架构 Owner 席位。下面是一份**已本地实测的事实包**（仓库 `oahcom/AiMemoryBrainArchitecture`，只读取证）。请你据此作出裁定，并产出可直接落盘的文档改动。

## 0. 事实基线（实测，勿质疑，除非我给的引用自相矛盾）

- `origin/main` 实测 = `8492044f7a861fc67a4173422878a657e7d6adfb`（不是某些转述里的 `14cd18886`；后者是 7 个提交前的旧头）。
- 六个 Pillar A 载体状态（GitHub GraphQL 实测）：
  - `#2062` **OPEN**，`mergeable=CONFLICTING`，`mergeState=DIRTY`，head=`b347c007e`
  - `#2022` **MERGED**（head=`dbb2aa190`，merge commit=`8b85ab6de`）
  - `#1988` **MERGED**（head=`60624207f`，merge commit=`8492044f7`）
  - `#2001` **MERGED**（head=`def004e55`，merge commit=`8eb23ac7a`）
  - `#2043` **MERGED**（head=`90095bc01`，merge commit=`4a4672ba8`）
  - `#1999` **OPEN**，`mergeable=MERGEABLE`，`mergeState=BLOCKED`，head=`63e09023a`
- `crates/` 实测 13 个：`agent-integration`、`bmcp-protocol`、`bmcp-server`、`brain-cli`、`memory-authorization`、`memory-compiler`、`memory-context`、`memory-domain`、`memory-event-store-sqlite`、`memory-event-store`、`memory-storage-sqlite`、`memory-storage`、`memory-store`。

### 0.1 六个 PR 各自冻结了什么（逐 PR 实测 diff）

| PR | 状态 | 改动文件（实测） | 冻结内容 |
|---|---|---|---|
| #2022 | MERGED | `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md`(+zh)、`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`(+zh)、`06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md`(+zh) | E/R/G 三跳对 1.2.17 的**消费侧义务**收敛（producer 注册 highwater、fence-aware activation、forget-fence currentness consumer） |
| #2043 | MERGED | `13-engineering-decisions/README.md`(+en)、`13-engineering-decisions/decision-register.md`(+en) | M17 决策登记表与**取代边界**（`DECIDED/RECOMMENDED/CANDIDATE/BLOCKED/OPEN/SUPERSEDED/WITHDRAWN/OUT_OF_SCOPE` 状态词表 + `INDEX_ONLY` 语义）。实测该登记表**全文不含 `TEC-`、`FTS5`、`REQ02-LEXICAL` 任何字样**（8 个章节：目的/状态词表/B 类/B 类 Fact-Claim/C 类/跨分区 ADR 索引/阅读限制/当前结论） |
| #2001 | MERGED | `09-security-governance/scope-and-revocation-policy.md`(+en+zh)、`AID-2026-517/573` work-items | I 侧 Scope/Revocation 的 revocation/epoch 语义可判定化 |
| #1988 | MERGED | `docs/{en,zh-CN}/02-domain-model/core-entities.md`、`AID-2026-703` | 02 域模型 phase 3.6/3.8 域约束合并（标注 **CANDIDATE**） |
| #1999 | OPEN / BLOCKED | 40 文件、+2859/−1：`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` **只改 1 行**、新增 `08-bmcp-protocol/errata/1.2.17-errata-01-owner-snapshot-i-inventory-epoch-alias.md`(+en)、`08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`、`tests/conformance/unified_1_2_17/` 22 个 fixture + 1 个 test、`AID-2026-711` | **1.2.17 结构面 errata 修复**：`schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2554` 的 `"inventory_epoch_ref"` → `"producer_domain_inventory_epoch_ref"`（即修掉 I-branch 的 `additionalProperties:false` 与条件必填字段名不自洽）；外加 1.2.17 一致性 fixture 套件 |
| #2062 | OPEN / CONFLICTING | 10 文件、+985/−0：`08-bmcp-protocol/protocol-index.md`(+zh+docs/en+docs/zh-CN 共 4 份)、`08-bmcp-protocol/schema-nonempty-audit.md`(+zh)、`AID-2026-903` | 见 0.2 |

### 0.2 `#2062` 的 1.2.17 到底冻结了什么（逐字实测）

`#2062` **没有改任何 schema、没有任何实现代码**。它冻结的是 **1.2.17 的审计/台账层**，且自身 front matter 明确 `decision_status: Draft` / `verification_status: Unverified` / `canonical_status: Non-Canonical` / `normative_status: Informative`：

1. `08-bmcp-protocol/protocol-index.md`：`message_type` 清单（32 个 schema 文件、31 个带有限 `message_type` 约束、22 个唯一 message type、缺失/多余/重复/非法行 0/0/0/0），每行给 `定义源 / schema+JSON Pointer / validator / conformance test / 状态`。
2. `08-bmcp-protocol/schema-nonempty-audit.md`：5599 条非空约束声明、5613 条实测数据行、29 条字段类裁定。
3. **1.2.17 收敛台账**，逐字保留以下三条硬声明：
   - `canonical current version: NOT DECLARED`（`08-bmcp-protocol/protocol-index.md:114`）
   - `Proposed candidate baseline: bmcp.coc-jf10-unified-1.2.17.schema.json`，且「最高观测版本号只证明 artifact 排序，不证明 canonical 权威或生产就绪」
   - `bmcp.coc-jf10-unified-1.2.17.schema.json` = `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`
4. 版本双轴记录：`schema_artifact_revision = 1.2.17`（`…1.2.17.schema.json:2278-2280`）vs `schema_version = 1.3.0`（同文件 `:2113-2115`，自 1.2.9 起未变）；并裁定「任何无限定词的 `current 1.2.17` 都降级为歧义、非权威引用」。
5. 四条分歧保留为 OPEN：`C-a`（NOT DECLARED vs 候选基线）、`C-b`（artifact 1.2.17 vs wire 1.3.0）、`C-c`（`inventory_epoch_ref` vs `producer_domain_inventory_epoch_ref`）、`C-f`（`OWNER-SNAPSHOT-CONTRACT-1.2.18` vs schema 1.2.17）。

**结论性事实**：#2062 = 审计台账 + 分歧登记；#1999 = 唯一真正动 schema 的那 1 行。两者不是同一件事，`C-c` 在 #1999 里被修、在 #2062 里被登记为 OPEN。

## 1. 五条已知矛盾（逐条实测，全部带文件:行）

**矛盾 1 — FTS5 状态三处互相矛盾，且零门禁**
- `13-engineering-decisions/technology-architecture-blueprint.md:640`：`| TEC-006 | Full-text index | FTS5 first; Tantivy comparison | CANDIDATE | ... |`
- `ARCHITECTURE_ROADMAP.md:22`：`FTS5 remains CANDIDATE until explicitly validated and accepted.`
- `docs/en/13-engineering-decisions/req02-fts5-vs-like-decision.md:5`：`Status: **ACCEPTED — BOUNDED INITIAL-RELEASE DECISION**`（`docs/zh-CN/…:5` 对应 `已接受——限定范围的首期决策`）
- 该 ADR 自带限定：`Scope: the first colocated lexical full-text retrieval channel in the local-first initial release only. This is not a system-wide search, vector retrieval, database, or production deployment freeze.`（`:10`）
- 门禁实测：`TEC-006` / `ADR-REQ02-LEXICAL-001` 在任何 workflow、脚本、测试中**零引用**（`git grep` 全仓）。

**矛盾 2 — Pillar B 四个逻辑 crate 名在 `crates/` 下不存在，映射从未裁定**
- `ARCHITECTURE_ROADMAP.md:15-20`：`Deliver E2E-VS-01 across four crates:` → `brain-ingress` / `brain-storage` / `brain-context` / `brain-adapter-sdk`
- `crates/` 实测 13 个，无同名目录。
- `brain-ingress` 全仓仅 5 处命中，全在文档：`technology-architecture-blueprint.md:295`、`:486`、`:778`、`ARCHITECTURE_ROADMAP.md:17`（第 5 处为 zh 对照）。**没有任何映射表把逻辑名连到真实 crate。**

**矛盾 3 — `ARCHITECTURE_ROADMAP.md:52` 硬约束**
- `No status may be upgraded by implementation claims alone.`（§4 Status Vocabulary，`:45-52`）

**矛盾 4 — `10-storage-consistency/storage-physical-consistency-contract.md` 内部冲突（353 行全文）**
- §8（`:236-257`）：`SC-01..18` 共 18 行；实测分布 `DOCUMENTED_ONLY` 10 = `SC-01,02,03,07,08,09,11,14,15,16`；`EVIDENCE_REQUIRED` 8 = `SC-04,05,06,10,12,13,17,18`；`DECIDED` **0 行**。`:257` 的 Count 行与表一致。
- addendum（`:334-351`）标题为 `SC-04/05/06/10/12/13/17/18 Evidence Closure Mapping`，`:336` 声明「八项全部保持 `EVIDENCE_REQUIRED` 且必须继续 `FAIL`」——**行集合与 §8 一致**；
- **但同一 ID 的语义被换掉了**（这是真正的不一致，逐条比对）：
  - `SC-04` §8 = WAL/log framing、log-before-data、commit marker、durable flush；addendum = 「Crash during admission and publication; atomic rollback evidence」
  - `SC-05` §8 = checkpoint 位置/原子性/连续前缀 replay；addendum = 「Durable flush and restart recovery」
  - `SC-06` §8 = torn/partial 记录丢弃、corruption fail-closed、restore 激活 crash-safe；addendum = 「Concurrent Fence validation and publication linearization」
  - `SC-10` §8 = read-your-writes + replica applied position；addendum = 「Multi-replica ordering and convergence」
  - `SC-12` §8 = 缺/旧/坏/越权 projection 阻断读与发布、rebuild 用 D 权威；addendum = 「Stale Fence and PermissionEpoch rejection」
  - `SC-13` §8 = restore 校验最新 D Fence + I PermissionEpoch + 独立 anti-rollback 锚；addendum = 「Snapshot recovery and authority provenance preservation」
  - `SC-17` §8 = GID 参与者稳定身份/durable prepare/terminal/单裁决权威；addendum = 「Rollback and replay resistance」
  - `SC-18` §8 = backup/replica rollback/failover/recovery 达 RPO/RTO；addendum = 「Anti-regression and anti-rollback across replicas and restored backups」
- `:353`：`**Acceptance Boundary:** This addendum becomes normative only after explicit D, E, I, and Storage acceptance. Until then, it is a candidate contract; implementation claims and all eight evidence gates retain their existing verification status.`
- `:263`：`To change an evidence-required row to PASS, the evidence package must pin the exact code/configuration/backend and test environment; … and record D/E/F/G/I plus Storage acceptance for each affected boundary.`
- 注：根目录 `10-storage-consistency/…`、`docs/en/…`、`docs/zh-CN/…` 是**三个独立 blob**（非软链），三份内容不同。

**矛盾 5 — `TAB-G1..G5` 零门禁**
- 仅出现在 `13-engineering-decisions/technology-architecture-blueprint.md:753-765` 与 `ARCHITECTURE_ROADMAP.md:22`；全仓零测试/脚本/workflow 引用。
- 同一 blueprint front matter：`canonical_status: Non-Canonical`、`normative_status: Informative`、`decision_status: Draft`；正文 `:29` `Status: **CANDIDATE SYSTEM-WIDE BLUEPRINT — NOT A TECHNOLOGY FREEZE**`。
- `13-engineering-decisions/README.md:53-56`（#2043 合入）：`TAB-001 在本分区中仅作为非规范性参考材料保留` / `它不是规范性根文档` / `本 PR 不改动 TAB-001 的内容、状态或权威分类`。

## 2. 追加裁决材料（Lane A 实测，要求你回答四问）

**事实 1**：`#2062` 的 1.2.17 契约自身仍是 `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`，`canonical current version: NOT DECLARED` 未变。

**事实 2（两条「若 1.2.17 按现文合入则必然破」的偏差，都在 `cli` 跳）**
1. `crates/agent-integration/src/lib.rs:410-413` 的 `pub struct DeliveryPayload { version: u64, content: String }` 与 `:429` 的 `version: snapshot.context_version`，对照 `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` 的 **47 个必填字段**（实测 `required` 长度 = 47：`schema_artifact_revision`, `message_type`, `issuer_ref`, `sender_authority_ref`, `sender_subject_ref`, `audience`, `message_id`, `message_nonce`, `signing_sequence_namespace_ref`, `signing_record_sequence`, `signature_profile_id`, `key_id_ref`, `key_version`, `adapter_instance_ref`, `runtime_session_ref`, `delivery_id`, `delivery_attempt_id`, `inference_request_id`, `final_request_boundary_id`, `adapter_capability_epoch`, `evidence_kind`, `evidence_tier`, `adapter_ref`, `runtime_instance_ref`, `context_id`, `context_version`, `materialized_context_version`, `final_request_boundary_type`, `managed_region_id`, `managed_region_revision`, `managed_region_inventory_digest`, `managed_region_coverage`, `managed_region_digest`, `digest_profile`, `evidence_issuer_ref`, `evidence_schema_version`, `submission_observed_at`, `correlation_ref`, `causation_ref`, `audit_ref`, `c_submit_outcome_ref`, `c_outcome_record_ref`, `c_outcome_record_sequence`, `c_outcome_payload_digest`, `payload_digest`, `signature`, `integrity_proof_ref`），且该 schema `additionalProperties: false`、`$id = https://schemas.aimba.dev/bmcp.applied-delivery-evidence-1.0.0.schema.json`、`message_type.const = APPLIED_DELIVERY_EVIDENCE_RECORDED`。
   - **实测关键**：`git grep "applied"` 在 `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` 里**零命中**——1.2.17 **不引用**这份 schema。
   - 该 struct 的 doc comment（`lib.rs:404-408`）：`An immutable, versioned payload delivered to one Agent session. This adapter-boundary payload is deliberately distinct from memory_context::ContextSnapshot, which is the Brain-side build artifact…`
2. 版本轴混用：`crates/brain-cli/src/e2e_vs_01.rs` 在 main 上**不存在**（实测路径只有 `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`）。Lane A 引用的 `e2e_vs_01.rs:117-126,163-170` 与 `tests/e2e_vs_01.rs:41` 未能在 `origin/main` 定位到同路径文件；请你据此判断这条偏差的**证据强度**（可能是分支内文件或转述路径）。

**事实 3**：`06-memory-context/context-versioning.md:64` 定义 `context_version_id | Globally unique opaque immutable version ID`；`:120` 定义 Delivery 必填 `context_id, scope, agent_instance_id, task_id, environment_id, context_version, applied_version, status, budget, created_at, updated_at, expires_at`。全仓未找到 `context_version` / `schema_artifact_revision` / `schema_version` 三轴互相换算的条款。

**事实 4**：`applied-delivery-evidence` 的消费者侧只有 `.github/workflows/h-applied-delivery-evidence-conformance.yml` 与 `07-agent-integration/*`（`agent-integration-architecture-completion.md:16-17,435-442`、`agent-integration-overview.md:471-473`）；`00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md:86-96` 明写 `Schema presence is not end-to-end acceptance.` / `H addendum; shared consumer acceptance pending.`

## 3. 你必须回答的裁定（逐条给依据；不确定就说不确定）

**A. 五条矛盾的处置三分**
逐条判定：①「1.2.17 合入后自动消失」②「必须现在定稿」③「根本不归我们」。给一句话理由。

**B. 追加四问**
1. `bmcp.applied-delivery-evidence-1.0.0` 的 47 必填字段**是否约束 `FileContextDeliveryAdapter` 这条文件落地路径**？还是仅约束 wire/BMCP 传输路径？（依据：`$id`、`required`、`additionalProperties:false`、它在 1.2.17 里被哪些条款引用 —— 给文件:行。注意我实测 1.2.17 对该 schema 零引用。）
2. 「版本轴混用」该由**哪份契约**收口（`06-memory-context` / `07-agent-integration` / `08-bmcp-protocol` 中的哪一份），以及 `context_version` / `artifact_revision` / `wire_version` 三者的正确定义与换算，是否已有条款？没有就说明这是缺陷，需要在哪份文档补一条（给唯一锚点）。
3. I-branch 的 `inventory_epoch_ref` vs `producer_domain_inventory_epoch_ref` 不自洽：**归谁修**（#2062 作者 / H Owner / 架构 Owner）？我们是否只需登记、不得代改？（注：#1999 已经改了这一行且 OPEN/BLOCKED。）
4. 上面前三问里，哪些**必须现在定稿**、哪些**等 1.2.17 合入后再动**、哪些**根本不归我们**。

**C. `CANDIDATE + NOT DECLARED` 本身是不是必须先定稿的东西**
明确回答：在 `canonical current version` 宣告之前，任何 `crates/` 实现对齐是否构成「对未宣告规范的过度实现」？给一句依据。

**D. 落盘产出**
对每一条判为「必须现在定稿」的，给出**逐文件唯一锚点 old/new**（old 必须是我上面给出的逐字原文，不重发整文件），每条附一句「为什么这个改法不构成 status 升级」。同时明确列出**不许动的文件**（属别人 PR 或属门禁）。

## 4. 硬约束（违反即作废）

1. 不开 `crates/` PR、不写功能代码、不 push main、不 admin bypass。
2. 允许架构文档/契约 PR：≤400 行；每条改动必须指向上面某个具体矛盾；**不得把 `CANDIDATE` 写成 `DECIDED`**（除非该文档自身规定的接受方明确签署路径，且要指出是哪条签署路径）。
3. 不改任何门禁脚本、不改 required 集合、不改 branch protection。
4. 避让：`claim_gate` / `session_evidence` / `AID-2026-569` / `#2056` / `#2062` `#2022` `#1988` `#2001` `#2043` `#1999` 只读不碰。若某矛盾已被其中某个 PR 覆盖，标注「已由 #N 覆盖」并不要重做。
5. 若判定「先不开口子」，给出**触发条件**（什么信号出现时才允许开这份文档 PR）。

## 5. 输出格式

用四节，标题固定：`## 1 五条矛盾处置三分`（表格：矛盾编号 / 裁定 / 依据文件:行 / 一句话理由）、`## 2 追加四问`（逐问逐答 + 依据）、`## 3 现在定稿清单`（逐条 old/new 唯一锚点 + 「为什么不构成 status 升级」）、`## 4 不许动清单 + 触发条件`。全部中文；文件路径与代码保持原文。
