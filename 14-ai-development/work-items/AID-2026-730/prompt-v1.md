你是本仓库（oahcom/AiMemoryBrainArchitecture）的 Work Item 载体作者。请只输出要求的三份文本，不要解释、不要复述背景。

## 背景事实（全部实测，逐字采信；不要改写数字）

1. 目标 delta：把 BMCP Unified 1.2.17 的 D-owner 高水位结构镜像进 Rust 模型，并加两条集合相等/往返一致性用例。
2. 本 delta 是**重建**：原工作树 `D:\code\_lcs\bmcp-fence` 已消失，原改动不可取回；本次在 `origin/main`（`de079d0a2ca528207205593ed91b1cab30374a32`）上按 schema 重新实现。
3. schema 源文件（仓库相对路径）：`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`。其中 `$defs.ownerSpecificHighWatersD` 的 `properties` 与 `required` 是同一 8 元集合，`additionalProperties: false`，顺序为：
   `producer_registration_high_water`、`work_item_high_water`、`attempt_high_water`、`barrier_generation`、`barrier_root`、`forget_fence_generation_high_water`、`dependency_closure_cursor`、`dependency_closure_root`。
4. 缺口证据：`origin/main` 的 `crates/bmcp-protocol` 全树 `git grep` 不到 `OwnerSpecificHighWaters` 与 `forget_fence`，即 Rust 侧缺该镜像结构。
5. 同族未合 PR #2124（head `12fa5e26e2`）实测：它新增 `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` 里的 `SCHEMA_JSON` 常量（整份 schema 内嵌，已含 `$defs.ownerSpecificHighWatersD` 全 8 字段）与 `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`；其生成器 `crates/bmcp-protocol/tools/gen_branch_specs.py` 只产出 message 分支表与内嵌 schema，不产出独立的 ObjectDef 类型。本次 delta 与 #2124 的文件交集为空。
6. 本次 delta 只动两个文件，不改 schema、不改生成器、不产出生成产物：
   - `crates/bmcp-protocol/src/unified_1_2_17.rs`：新增 `#[derive(Clone, Debug, Eq, PartialEq, Serialize, Deserialize)] #[serde(deny_unknown_fields)] pub struct OwnerSpecificHighWatersD`，8 个 `String` 字段按上面 schema 顺序逐字命名，`forget_fence_generation_high_water` 保持 snake_case。
   - `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs`：新增 `forget_fence_field_matches_schema_in_model_and_spec_table`（从 schema 解析 property 集合与 required 集合，与 Rust 序列化键集合三方相等，并断言 `additionalProperties == false`）与 `owner_specific_high_waters_d_round_trips_and_requires_forget_field`（round-trip 相等；删 `forget_fence_generation_high_water` 反序列化报错；加未知键报错）。schema 经既有 `schema_path()` helper 读仓库内相对路径，不联网、不引入外部 fixture。
7. 验收实测（`CARGO_TARGET_DIR=D:\code\_lcs\target-bmcp2`，`CC/CXX` 指向 WinLibs UCRT gcc）：
   - `cargo fmt --all -- --check` exit 0
   - `cargo test -p bmcp-protocol --test unified_1_2_17_conformance` exit 0，18 passed / 0 failed（新增两条均 ok）
   - `cargo clippy -p bmcp-protocol --all-targets -- -D warnings` exit 0
   - `cargo test -p bmcp-protocol` exit 0，各 target 分别 86 / 9 / 9 / 16 / 4 / 18 / 0 全 ok
8. 手写行数：`src` +21 行，`tests` +112 / -1 行（不含生成产物）。
9. 状态边界：分支 `feat/bmcp-1-2-17-forget-fence-mirror` 建在 `origin/main` 上，**尚未提交、尚未 push、尚未开 PR**；因 #2124 同族未合，是否开 PR 未决。不得声称任何 CI、review、Owner 验收已完成。

## 任务内容（本次只交付这三份）

### 1. `14-ai-development/work-items/AID-2026-730/session-evidence.md` 全文

结构照 `14-ai-development/work-items/AID-2026-564/session-evidence.md`：
- 开头 `document_metadata` front matter，字段：`domain: ai-development`、`role: work-record`、`lifecycle.approval.decision_status: Draft`、`lifecycle.evidence_verification.verification_status: Unverified`、`last_verified_date: "2026-12-02"`、`last_verification_note`（说明实现行为与本地测量为协调方报告，未经独立核验）、`usage_status: Active`、`modification_status: Modified`、`authority.canonical_status: Non-Canonical`、`authority.normative_status: Informative`、`authority.canonical_conflict_status: None`、`steward: "Architecture Governance"`。
- 正文分节：`## Session role / use case`、`## Actual AI input`、`## AI-visible output`、`## Local execution evidence`、`## Not verified`。
- **必须如实写「重建」**：明确写出原工作树 `D:\code\_lcs\bmcp-fence` 消失、原改动不可取回、本 delta 是在 `origin/main`（`de079d0a2c`）上按 schema 重新实现的，并**列出重建依据**：schema `$defs.ownerSpecificHighWatersD` 的那 8 个 required 字段名（逐个列出）。
- `## Not verified` 里逐条写明：未提交、未 push、未开 PR、无 exact-Head CI、无独立 review、无 Owner 验收；prompt 的 SHA-256 与 blob pin 由协调方回填。
- 语言：英文（与 564 一致）。

### 2. `14-ai-development/work-items/INDEX.md` 的追加行

表格行，列顺序与既有行一致：`| [AID-2026-730](AID-2026-730/manifest.yaml) | 标题 | sponsor | class / risk | 状态与实测摘要 | prompt pin 列 | scope 摘要 | review 列 | acceptance 列 |`。
- sponsor：`USER-PRINCIPAL-DELEGATED`；class / risk：`CODE/PROTOCOL / R1`；status：`IN_PROGRESS`。
- 状态摘要要写清：重建、两文件 delta、conformance 18 passed/0 failed、fmt/clippy/全 crate 测试全绿、未提交未开 PR、等待 #2124 归并判断。
- prompt pin 列写 `prompt-v1.md`（SHA-256 与 blob pin 由协调方回填，你写 `PENDING_COORDINATOR_PIN` 占位符即可）；provenance `NOT_VERIFIED`。
- review 列：`NOT_ASSIGNED - independent exact-Head review pending`；acceptance 列：`PENDING - no Owner acceptance asserted`。

### 3. `14-ai-development/work-items/AID-2026-730/prompt-v1.md` 说明段

只写一段（不超过 6 行）说明：该文件保存的是本次实际投递给 ChatGPT 会话的提示词原文快照，生成后不回写、不重算 pin，SHA-256 与 Git blob pin 由协调方在 `manifest.yaml` 中记录，provenance `NOT_VERIFIED`。

## 输出格式

三个代码块，顺序与上面一致，语言标记分别为 `markdown`、`markdown`、`markdown`。块内不要再嵌套围栏。不要输出表格以外的额外说明文字。
