# Session role / use case

Independent cold-start architecture review and governance evidence for `oahcom/AiMemoryBrainArchitecture` PR #3188. This record contains retrieved prompt/output content from three source sessions and records a fourth session reference whose transcript could not be read. It does not reconstruct inaccessible messages.

implementing_ai_session: 6b18ca65-a410-83e8-86c9-a0b873b71c48

## Source conversation references

- `conversation:6b18ca65-a410-83e8-86c9-a0b873b71c48` — registry entry confirmed; user prompt and final assistant review output retrieved.
- `conversation:6b18d24b-a500-83ee-99eb-8de48b6b14e7` — registry entry confirmed; final assistant review output retrieved. The returned message page contained assistant messages only.
- `conversation:6b18da79-8dbc-83ec-9334-bdfae0b5fb54` — registry entry confirmed; user prompt and final assistant review output retrieved.
- `conversation:6b18f947-7610-83ee-a07c-e8ee3dadf77d` — registry entry confirmed; transcript read returned HTTP 429 and recorded an account cooldown. No prompt or output content is inferred for this session.

## Actual AI input

> 【重要工具提醒】请先检查你的 ALL_TOOLS，直接调用你可用的 GitHub MCP、`vm-43-ubuntu` RMC 及 Session Orchestration MCP (SO-MCP) 工具核验源码、PR、Git Diff、CI 真实状态与日志；切勿凭记忆猜测，也切勿轻信任何前序摘要。
>
> 你是独立冷启动架构终审审查员（Round 1 / R1），请对仓库 `oahcom/AiMemoryBrainArchitecture` 的纯架构 PR #3188（目标分支 `release/2026-12-09`，基线 `fe00937251679638cc58f5ce3978d5792715f40e`）在冻结 40 位 HEAD `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a` 上执行只读、冷启动六维全面审查。
>
> ## 审查范围与核验要求
> 1. **原始事实核验**：直接通过 GitHub MCP 或 `vm-43-ubuntu` RMC（`/var/tmp/amba-pr3188-v2` 已只读检出 `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a`）核查：
>    - PR #3188 当前 HEAD 确为 `9c8b95f95b9888e7ecb01fad22b73f79f1bd058a`，相对 `release/2026-12-09` 的 `behind_by == 0`。
>    - 仅包含 3 个文档文件（`0 crates/**`，单文件严格 `< 1,000` 行）：
>      - `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
>      - `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
>      - `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
>    - 核验 6/6 平台必选 CI（`app_id=15368`：`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`crate-layering`、`rt-gates`、`rust-workspace-test`）及 `Bilingual docs coverage (ratchet)` 的真实状态。
> 2. **六维全面架构审查**：
>    - 维度 1（主链路正确性与闭环）：深入审阅 `Canonical Write → Context Build → Forget → Old-Backup Restore` 完整链路，确认语义无自

## AI-visible output

The following are the actual final assistant messages returned by the session reader for the three retrievable sessions. Each line is quoted to preserve the report's internal Markdown headings as content.

### Session 6b18ca65-a410-83e8-86c9-a0b873b71c48

> ### 3. 六维架构审查
>
> <badge color="danger">发现 1 项 P1</badge>
>
> **维度 1：主链路正确性与闭环**
>
> 已逐段审阅：
>
> - Canonical Write 与权威 Fence 发行边界。
> - Context Build 与派生内容可见性。
> - 五域 Forget prepare / commit。
> - 旧备份 Restore 与 Authority Reconciliation。
> - COMMIT 后只允许向前恢复。
> - READY 持久化、Witness seal 和五域 Gate Release。
>
> 关键闭环已经明确：
>
> 1. Forget 使用同一权威 Fence 身份和五域参与者。
> 2. 参与者准备完成前不提交全局决策。
> 3. 未知 ACK 不得解释为成功或失败。
> 4. 恢复期间所有准备内容保持隐藏。
> 5. COMMIT 后禁止回滚到旧映像。
> 6. READY 必须持久化、读回并验证 Witness 后才允许释放 Gate。
>
> **维度 2：D1–D5 与 Fenced Witness 契约**
>
> 已核对：
>
> | 域 | 职责 | 审查结果 |
> |---|---|---|
> | D1 | Primary SQLite，包括 D1.b Context | 符合五域统一边界 |
> | D2 | FTS5 | 派生索引及重建受围栏约束 |
> | D3 | Vector Index | `begin_write`、`search` 均受门控 |
> | D4 | Event Store | 权威 Forget 投影与事件恢复受约束 |
> | D5 | External Carrier | 外部对象、引用、Manifest 均受围栏约束 |
>
> 五阶段状态机、12 个恢复崩溃向量、10 个域级负向向量及 11 个 Witness 负向向量均已检查。
>
> 发现以下 P1。
>
> **P1-01：Witness Fence Generation 的单调性命名空间与 D 权威命名空间不一致。**
>
> 位置：
>
> `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`
>
> - 第 73 行：`FenceEpoch` 定义为适用 tenant/target namespace 内单调。
> - 第 77 行：Witness tuple 定义为 `(tenant_scope, witness_epoch, fence_generation, state_digest)`。
> - 第 293–297 行：明确两个数值字段在 tenant namespace 内单调。
> - 第 299 行：虽然 proof 额外绑定 `namespace_or_partition_id`，但没有将其纳入 `fence_generation` 单调比较的命名空间。
> - 第 314 行：`seal` 仍然只声明在 tenant namespace 内执行单调性检查。
>
> 这与基线 #3178 的要求不一致。
>
> 基线文件 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`：
>
> - 第 63 行：Fence 必须按照精确 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 解析。
> - 第 81 行：不同目标 Scope 的 Fence 不得互相替代，也不得因为无关目标的高水位拒绝当前目标。
>
> **根因：** 将租户级 Witness 单调计数与 D 的目标命名空间 Fence 代次混为一个比较范围。
>
> 例如，同一租户两个独立目标命名空间：
>
> - Partition A 的合法 Fence Generation 为 20。
> - Partition B 的合法 Fence Generation 为 4。
>
> A 的 Witness seal 已记录 20 后，B 的合法代次 4 按当前契约会被解释为回退，拒绝正常操作。
>
> 这会造成跨命名空间的错误回滚判定和不必要的 fail-closed 停机。
>
> 最小修复方案：
>
> 1. 明确区分 Witness Epoch 和 D Fence Generation 的单调性范围。
> 2. 将 Fence Generation 的比较键明确绑定 `TenantId + PartitionId + ForgetTargetScopeDigest`。
> 3. 明确 Witness Epoch 自身的单调性范围，不与 D Fence Generation 混用。
> 4. 增加跨 Partition、跨 Target Scope 的乱序代次测试。
> 5. 确保 `seal`、`verify`、崩溃恢复使用完全一致的命名空间键。
>
> 该问题属于架构契约问题，不是实现阶段才能解决的细节。
>
> **维度 3：基线契约一致性**
>
> 已对照：
>
> - `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`
> - `10-storage-consistency/storage-physical-consistency-contract.md`
> - #3178 五域物理一致性规范。
>
> 核验结果：
>
> - D4 → D1 → D2 → D3 → D5 锁顺序一致。
> - D 保留逻辑 Forget Fence / Cursor 发行权。
> - I 保留 PermissionEpoch 和全局策略权威。
> - Storage 不得自行生成 Fence。
> - D2/D3/D5 不得成为权威来源。
> - D1.b 不作为第六个独立参与者。
>
> 发现的 P1-01 是上述权威命名空间契约的具体不一致。
>
> **维度 4：三语镜像一致性**
>
> <badge color="success">结构核验通过</badge>
>
> 已核验：
>
> - 根规范：489 行。
> - 英文镜像：491 行。
> - 中文镜像：489 行。
> - 13 个主章节及对应子章节。
> - D1–D5 定义。
> - 五阶段状态机。
> - Witness 定义及攻击矩阵。
> - 实施债务登记表。
> - 验收标准。
>
> 英文与中文镜像的 Source Revision 均为：
>
> `99e153aee39e6991b29bb9ca8eaadd443f23ee26`
>
> 直接通过 Git 获取根规范 blob SHA，结果完全一致。
>
> 章节结构和主要规范条款均有对应翻译。双语覆盖门禁通过。
>
> **维度 5：复杂度与范围克制**
>
> <badge color="success">通过</badge>
>
> - 仅三个新增 Markdown 文件。
> - 没有 `crates/**` 改动。
> - 没有无关脚本或 Workflow 改动。
> - 没有修改既有基线文档。
> - 所有 Rust 工作明确登记为解冻后债务。
> - `git diff --check`：exit code 0。
>
> **维度 6：运维与发布风险**
>
> 两项非必选检查的失败已核实：
>
> | 检查 | 结果 | 失败原因 |
> |---|---|---|
> | GOV-DOC-002 | FAILURE | 日志报告 Work Item manifest 缺少 `work_item.identifier_status` |
> | Session Evidence | FAILURE | PR 描述缺少规定的 Related issue(s) 和 Session evidence reference(s) |
>
> 这两项属于文档治理元数据及会话证据要求，不是本 PR 的五域架构实现或规范正确性问题。
>
> 六项必选 CI 和双语覆盖检查全部通过。
>
> ### 4. 审查汇总
>
> | 维度 | 结果 |
> |---|---|
> | 1. 主链路正确性 | 发现 P1-01 |
> | 2. D1–D5 / Witness | 发现 P1-01 |
> | 3. 基线契约一致性 | 发现 P1-01 |
> | 4. 三语镜像 | 通过 |
> | 5. 范围与复杂度 | 通过 |
> | 6. 运维与发布风险 | 必选门禁通过 |
>
> **缺陷统计**
>
> | 级别 | 数量 |
> |---|---:|
> | P0 | 0 |
> | P1 | 1 |
> | P2 | 0 |
>
> ### 最终裁决
>
> <badge color="danger" size="lg">REQUEST_CHANGES</badge>
>
> PR #3188 的总体架构方向、五域恢复闭环、三语规范结构及必选 CI 均有充分的实证支撑。
>
> 但 P1-01 涉及跨命名空间防回滚判定，属于必须在架构规范阶段明确的安全与一致性边界。
>
> 建议仅修正 Witness Fence Generation 的命名空间定义，并补充对应的跨域负向向量，再进行下一轮独立审查。
>
> 严格只读审查结束。没有修改任何文件，没有执行 Git 写操作，也没有对 GitHub PR 执行评论、审批或合并。
>
> Verdict: REQUEST_CHANGES

---

### Session 6b18da79-8dbc-83ec-9334-bdfae0b5fb54

> ### 5. Trilingual parity and hygiene metadata
>
> <badge color="success">PASS</badge>
>
> Verified all three files directly.
>
> | Check | Result |
> |---|---|
> | Root / EN / ZH structural sections | 19 corresponding headings |
> | Normative phase and participant structure | Consistent |
> | `archival_reason` | `null` in all three |
> | Root blob SHA | `98973aa785e3745e6e8cac2e283f73f9b6d0bdba` |
> | EN `Source revision:` | Exact match |
> | ZH `源版本：` | Exact match |
>
> Executed:
>
> ```bash
> python3 scripts/check_source_revision_pointers.py
> ```
>
> <badge color="success">Exit 0</badge>
>
> Results:
>
> - `BAD=0`
> - `STALE=0`
> - `UNRESOLVED=0`
> - `POINTERS=54`
> - `ACCURATE=48`
> - `DEREFERENCED=6`
> - `BAD_DEREFERENCE=0`
>
> ### 6. Pure-architecture red-line and CI
>
> <badge color="warning">PARTIAL — two P1 findings</badge>
>
> **Architecture scope passes:**
>
> - Three Markdown files only.
> - Zero changed `crates/**` files.
> - No individual file reaches 1,000 lines.
> - §10 contains all ten deferred debt entries, `UFD-01`–`UFD-10`.
> - `git diff --check` exits 0.
>
> **Important freshness discrepancy:**
>
> The live GitHub compare API reports:
>
> <box border radius="lg" padding={3} gap={2}>
>   <row justify="between">
>     <text color="secondary" size="sm">Ahead of base</text>
>     **14**
>   </row>
>   <row justify="between">
>     <text color="secondary" size="sm">Behind base</text>
>     <badge color="danger">1</badge>
>   </row>
>   <divider color="subtle"/>
>   Current base tip: `5dd3778303cdde9f59add7840b835cb4f4d0170d`
>
>   Merge base: `fe00937251679638cc58f5ce3978d5792715f40e`
> </box>
>
> The intervening base commit is #3078, which modifies:
>
> - `02-domain-model/phase-2-domain-extension.md`
> - `02-domain-model/phase-2-domain-extension.zh-CN.md`
>
> The local checkout's release ref is stale, explaining why its local `rev-list` comparison reported zero behind. The live GitHub result is authoritative for current freshness.
>
> **Required CI results at the frozen HEAD:**
>
> | Required check | Result |
> |---|---|
> | BMCP conformance suite (hard gate) | <badge color="success">SUCCESS</badge> |
> | GOV-DOC-001 structural checks | <badge color="success">SUCCESS</badge> |
> | Test reachability | <badge color="success">SUCCESS</badge> |
> | crate-layering | <badge color="success">SUCCESS</badge> |
> | rt-gates | <badge color="success">SUCCESS</badge> |
> | rust-workspace-test | <badge color="success">SUCCESS</badge> |
> | Bilingual docs coverage (ratchet) | <badge color="success">SUCCESS</badge> |
> | Repository hygiene (hard gate) | <badge color="success">SUCCESS</badge> |
>
> Two additional failures deserve explicit disclosure:
>
> - **GOV-DOC-002 metadata checks — FAILURE:** DM-14 reports the two historical archive files above as modified. These are not among the three files in PR #3188's raw diff.
> - **Session Evidence — FAILURE:** the validator reports `MISSING: Issue #3128: LEGACY_UNDECLARED requires a pre-policy Issue and N/A`.
>
> ## P1 findings
>
> **P1-01 — PR branch is behind its current base**
>
> Evidence: live GitHub comparison, `behind_by=1`, with base tip `5dd3778303cdde9f59add7840b835cb4f4d0170d`.
>
> This violates the explicitly requested `behind_by == 0` condition. The successful Branch freshness check does not supersede the newer live comparison.
>
> **P1-02 — Invalid legacy session-evidence classification**
>
> Evidence: PR #3188 description, work-item evidence table, line 28:
>
> `| #3128 | LEGACY_UNDECLARED | N/A |`
>
> The live Session Evidence validator rejects this classification because `LEGACY_UNDECLARED` requires a pre-policy Issue. The reported Issue #3128 does not satisfy that prerequisite.
>
> This is a PR-specific governance metadata failure, not an architectural state-machine defect.
>
> ## Final assessment
>
> <box border radius="lg" padding={3} gap={2}>
>   <title size="xl" color="danger">P0: 0, P1: 2</title>
>   <divider color="subtle"/>
>   - Dimensions 1–5: Pass.
>   - Dimension 6: Architecture scope passes; live freshness and session-evidence requirements do not.
>   - Required named CI gates: 6/6 SUCCESS.
>   - Additional bilingual and repository hygiene gates: 2/2 SUCCESS.
>   - Two additional CI failures disclosed above.
> </box>
>
> **Verdict: REQUEST_CHANGES**

---

### Session 6b18d24b-a500-83ee-99eb-8de48b6b14e7

> ## 四、六维架构对抗审查结果
>
> ### 1. 状态空间与结构复杂度收敛
>
> <badge color="success">架构检查通过</badge>
>
> 已检查根规范 §1–§5：
>
> - 五个顺序阶段完整，转换顺序明确。
> - 两个边界态：`IDLE`、`READY`。
> - 两个闭门故障态：`DEGRADED_FENCED`、`ABORTED_ROLLBACK_DETECTED`。
> - `RESTORE_FENCED` 是贯穿阶段的闭门不变量，而非额外中间状态。
> - 没有发现 `QUARANTINED` 等未定义状态别名。
> - 没有发现重复引入第六个 DomainId 或 D1.b 独立锁等级。
>
> 状态转换：
>
> ```text
> IDLE
>   |
>   v
> PHASE_1_FENCE_SNAPSHOT
>   |
>   v
> PHASE_2_STAGE_VALIDATE
>   |
>   v
> PHASE_3_RECONCILE
>   |
>   v
> PHASE_4_COMMIT_PREPARED
>   |
>   v
> PHASE_5_ACTIVATE
>   |
>   v
> READY
> ```
>
> 故障状态与正常阶段分离，提交点前后分别规定安全中止和仅前滚恢复。
>
> ### 2. 失败路径闭环与零静默吞错
>
> <badge color="success">架构检查通过</badge>
>
> 已逐项审阅 §3、§3.1、§4、§5.2、§7.2。
>
> 关键约束：
>
> | 故障 | 规范处置 |
> |---|---|
> | Timeout | `DEGRADED_FENCED` |
> | Unknown ACK | `resolve_*` 读回 |
> | 持久化读回失败 | 闭门 |
> | Witness 不可达 | `DEGRADED_FENCED` |
> | 仲裁丢失 | `DEGRADED_FENCED` |
> | 过期 CoordinatorEpoch | `STALE_COORDINATOR` |
> | Fence 回滚 | `ABORTED_ROLLBACK_DETECTED` |
> | Witness 分叉 | `ABORTED_ROLLBACK_DETECTED` |
> | 离线 Lease 过期 | 闭门等待在线对账 |
> | 时钟连续性不可证明 | 闭门 |
>
> 特别确认：
>
> - `resolve_forget` / `resolve_restore` 是只读解析操作。
> - 未知 ACK 不会被推断为成功或中止。
> - 超时不能释放屏障。
> - 挂钟时间仅用于诊断，不能替代 Witness 单调时间。
> - 已持久化 COMMIT 后仅允许前滚。
>
> ### 3. 主链路与 D1–D5 恢复围栏不变量
>
> <badge color="success">架构检查通过</badge>
>
> 检查 §1、§4、§5、§6。
>
> 主链路完整：
>
> `Canonical Write → Context Build → Forget → Old-Backup Restore`
>
> 确认：
>
> - D1 是规范主真相。
> - D1.b `context_version_store` 纳入 D1，不形成第六个域。
> - D2、D3 是派生域，不能覆盖 D1 权威。
> - D4 保持事件接纳权威。
> - D5 对象存在不代表其仍然有效。
> - 旧备份不能覆盖当前 D/I 权威水位。
> - 所有受保护访问必须在最终可见性或提交边界检查围栏。
>
> 尤其是阶段 5：
>
> 持久化 `READY` + Witness seal，完成读回验证，严格先于任何 `release_restore_gate` 指令。
>
> 这一顺序在 §3、§5.1、§5.2 中一致。
>
> ### 4. 独立 Witness 与 #3178 命名空间对齐
>
> <badge color="success">架构检查通过</badge>
>
> 直接读取了基线：
>
> `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`
>
> 基线 blob：
>
> `27aa2ab53e611a070de71f1f2cd60f688c1d3102`
>
> 确认锁序一致：
>
> ```text
> D4 → D1 → D2 → D3 → D5
> ```
>
> 命名空间也保持分离：
>
> | 维度 | 规范定义 |
> |---|---|
> | `witness_epoch` | 在 `tenant_scope` 内严格单调 |
> | `fence_generation` | 在精确 `fence_scope_key` 内单调 |
> | `fence_scope_key` | `(TenantId, PartitionId, ForgetTargetScopeDigest)` |
>
> 检查了 §7.1 的密码学绑定：
>
> - authority ledger ID
> - namespace / partition
> - target scope digest
> - checkpoint ID 与 digest
> - Witness profile
> - CoordinatorEpoch
> - 两种 epoch
> - state_digest
>
> 均纳入证明绑定范围。
>
> **W-12 跨分区乱序向量：**
>
> ```text
> Partition A / Scope X = 20
> Partition B / Scope Y = 4
>
> B/Y 的 4：接受
> A/X 的 19：拒绝
> B/Y 的 3：拒绝
> ```
>
> 该测试正确区分了两个独立 fence 命名空间，避免跨分区误报回滚。
>
> ### 5. 三语严格结构与技术内容镜像
>
> <badge color="success">结构核验通过</badge>
>
> 直接读取三个 blob 并比较：
>
> | 指标 | 根规范 | English | 中文 |
> |---|---:|---:|---:|
> | 行数 | 266 | 267 | 267 |
> | 标题数量 | 18 | 18 | 18 |
> | 表格行数 | 59 | 59 | 59 |
> | F/R/D/W 向量 | 一致 | 一致 | 一致 |
>
> 检查了：
>
> - 所有章节结构。
> - §3.1 错误分类。
> - 五阶段转换。
> - D1.b 定义。
> - Witness 双重命名空间。
> - W-12 测试向量。
> - UFD-01 至 UFD-10 债务编号。
> - 两个镜像的精确 blob 指针。
>
> 镜像指针：
>
> `2cf292e42667b216b9c35d4cdc94b0caebaf4a24`
>
> 与根规范实际 Git blob SHA 完全一致。
>
> 但发现两个镜像在 Source revision 配套源链接方面存在实际缺陷，详见 P1-2。
>
> ### 6. 范围、实施债务与运维风险
>
> <badge color="success">范围核验通过</badge>
>
> - `0 crates/**`
> - `0 scripts/ci/**`
> - `0 .github/workflows/**`
> - 仅新增三个 Markdown 文件。
> - §10 包含 UFD-01 至 UFD-10 共十项解冻后实施债务。
> - 明确声明未来测试向量不代表已经执行。
> - 未发现把文档通过等同于运行时实现通过的证据混淆。
>
> ---
>
> ## 五、真实问题与严重程度
>
> <badge color="danger">发现 3 项 P1</badge>
>
> ### P1-1：三个文档均使用错误的 archival metadata 字段
>
> 涉及：
>
> 1. `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md:29`
> 2. `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md:29`
> 3. `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md:29`
>
> 实际内容：
>
> ```yaml
> archival:
>   archived_date: null
>   archived_reason: null
>   archival_reference: null
> ```
>
> 实际 schema `scripts/check_document_management.py:325` 定义：
>
> ```python
> ARCHIVAL_KEYS = {
>     "archived_date",
>     "archival_reason",
>     "archival_reference"
> }
> ```
>
> 因此，三个文件均触发：
>
> ```text
> DM-02 archival.archived_reason:
> unknown key
> ```
>
> <badge color="danger">CI 硬门禁失败</badge>
>
> 证据：
>
> - Check：`GOV-DOC-002 metadata checks`
> - Job：`148029437876`
> - 结果：`completed / failure`
>
> **最小修复：**
>
> 三个文件统一将 `archived_reason` 更正为 `archival_reason`，保持三语 metadata 一致。
>
> ### P1-2：两个双语镜像缺少 Source revision 对应的 Markdown 源链接
>
> 涉及：
>
> - `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md:55`
> - `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md:55`
>
> 现有内容只有：
>
> ```text
> Source revision: 2cf292e42667b216b9c35d4cdc94b0caebaf4a24
> ```
>
> 以及普通的 `Canonical source` 文本路径。
>
> 但 `scripts/check_source_revision_pointers.py` 要求：
>
> 1. 有对应的 Source revision。
> 2. 有 `Source:` 格式的源文件链接。
> 3. 能解析源文件并验证其 Git blob SHA。
>
> 实际 CI：
>
> ```text
> SOURCE_POINTER_SCAN
> POINTERS=54
> ACCURATE=46
> STALE=0
> UNRESOLVED=2
> DEREFERENCED=6
> BAD_DEREFERENCE=0
> NON_BLOB_REFERENCE=0
> BAD=2
> ```
>
> 两项 unresolved 正好对应这两个新增镜像。
>
> <badge color="danger">CI 硬门禁失败</badge>
>
> 证据：
>
> - Check：`Repository hygiene (hard gate)`
> - Job：`148029437276`
> - 失败步骤：`Verify source revision pointers`
>
> **最小修复：**
>
> 在两个镜像中分别增加指向根规范的相对 Markdown 源链接，例如：
>
> ```markdown
> - Source: [canonical source](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
> ```
>
> 保留当前正确的 blob SHA，不要将 blob SHA 替换为 commit SHA。
>
> ### P1-3：Session Evidence 必需 PR 描述字段缺失
>
> 证据：
>
> - Check：`Session Evidence`
> - Job：`148029436489`
> - 结果：`completed / failure`
>
> 原始日志明确报告：
>
> ```text
> MISSING: PR description: missing Related issue(s)
>
> Required PR fields:
> - Related issue(s)
> - AI-assisted work
> - Session evidence reference(s)
> ```
>
> 虽然 PR 描述有 `Refs #3128`，但未满足检查器要求的完整字段结构。
>
> **最小修复：**
>
> 只修改 PR 描述，补充：
>
> - Related issue(s)
> - AI-assisted work
> - Session evidence reference(s)
>
> 其中 Session evidence 必须使用真实存在的证据引用，不能编造。
>
> ---
>
> ## 六、P2 非阻断问题
>
> ### P2-1：PR 描述的债务章节编号不准确
>
> PR 描述 Architecture Scope 部分写：
>
> `explicitly registered in §12`
>
> 但实际规范的债务登记表位于：
>
> `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md §10`
>
> 建议将 PR 描述中的 §12 改为 §10。
>
> 这是可直接核实的描述与正文不一致。
>
> ---
>
> ## 七、最终审查汇总
>
> | 审查维度 | 结果 |
> |---|---|
> | 1. 状态空间收敛 | 通过 |
> | 2. 失败路径闭环 | 通过 |
> | 3. D1–D5 恢复围栏 | 通过 |
> | 4. Witness / #3178 对齐 | 通过 |
> | 5. 三语结构及技术镜像 | 通过，源链接需修复 |
> | 6. 范围与债务记录 | 通过，CI 有额外失败 |
>
> ### CI 最终事实
>
> <box border radius="lg" padding={3} gap={2}>
>   <row justify="between">
>     **指定必选 CI**
>     <badge color="success">7/7 success</badge>
>   </row>
>   <row justify="between">
>     **全部 Check Runs**
>     <title size="xl" color="default" tabularNums>31</title>
>   </row>
>   <row justify="between">
>     <text color="success" size="sm">成功</text>
>     **27**
>   </row>
>   <row justify="between">
>     <text color="danger" size="sm">失败</text>
>     **3**
>   </row>
>   <row justify="between">
>     <text color="secondary" size="sm">跳过</text>
>     **1**
>   </row>
>   <divider color="subtle"/>
>   三项失败分别为 GOV-DOC-002、Repository hygiene、Session Evidence。
>   <text color="secondary" size="xs">所有 31 项 Check Run 的 app_id 均已直接核验为 15368，HEAD 均对应冻结提交。</text>
> </box>
>
> ## 八、最小修复清单
>
> 1. 三份 Markdown：`archived_reason` → `archival_reason`。
> 2. 两份双语 Markdown：增加符合检查器格式的 `Source:` Markdown 链接。
> 3. PR 描述：补齐三个 Session Evidence 必需字段。
> 4. PR 描述：§12 更正为 §10。
> 5. 在修复后的新 HEAD 上重新执行三个失败检查，并复核原有七项必选检查。
>
> **只读执行声明：** 本轮没有修改文件、创建提交、Push、评论、审批或合并 PR。
>
> **最终裁决：**
>
> 存在三个可复现的 P1 门禁问题，不能批准当前冻结提交。
>
> Verdict: REQUEST_CHANGES

## Provenance limitations

`prompt-v1.md` is the exact retrieved user prompt from implementing session `6b18ca65-a410-83e8-86c9-a0b873b71c48`. The fourth session's transcript was not retrievable; its reference is retained without inventing its content.
