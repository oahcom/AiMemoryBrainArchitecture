---
document_metadata:
  domain: architecture
  role: decision-record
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

# Owner 裁决登记表（2026-12-01 / 2026-12-02）

文档状态：CANDIDATE

## 1. 这份登记表做什么

本登记表将此前只存在于会话与本机 `D:\code\opencode-supervisor\` 目录中的 Owner 裁决整理为仓库内可核验的结构化记录。登记内容依据已提供的源文件引用及仓库实测证据，不补写未获证实的事实。本表只登记与转引，不新增裁决、不改变源文件的权威性。未能提供落地证据的事项明确标记为 `EVIDENCE-REQUIRED`，并注明具体缺失内容。

## 2. 状态词汇

| 状态 | 含义 |
|---|---|
| DECIDED | 源文件标记为已作出决定。 |
| CANDIDATE | 候选决定，尚待进一步批准或验证。 |
| FROZEN | 源文件标记为冻结状态。 |
| SUPERSEDED | 已被后续事实或决定取代。 |
| TO_VALIDATE | 尚待验证，不得视为已批准。 |
| EVIDENCE-REQUIRED | 缺少足以核验相应主张的证据。 |

状态列的取值照抄源文件，不作升级或推断。本登记表自身状态固定为 `CANDIDATE`，在 Owner 逐条复核之前不得标记为 `DECIDED`。

## 3. 证据口径

证据分为三种强度：

1. **仓库内提交**：存在可核验的 PR、提交 SHA、文件及行号。可以据此核对实际落地内容，但不能自动证明未被记录的裁决条款。
2. **仅分支存在**：通过远端分支列表确认分支存在，但未合入 main。只能证明工作成果存在于分支，不能声称已落地到主分支。
3. **无落地物**：没有仓库内文件、提交或测试支持相应主张。必须标记 `EVIDENCE-REQUIRED`，只列出缺少的证据。

证据优先级：main 上的实际文件与提交记录优先于未合入分支；可执行测试结果优先于设计说明；源文件中的状态词不得因局部实现或机制证据而升级。仓库外本机路径只能作为来源线索，不能视为仓库内可复核证据。

复核命令：

- `git log --oneline origin/main | Select-String "<PR>"`
- `git ls-remote --heads origin`
- `python -X utf8 scripts/check_document_management.py`

## 4. 裁决登记表

| RULING-ID | 日期 | 一句话裁决 | 状态 | 适用范围 | 落地证据 | 源文件与章节 |
|---|---|---|---|---|---|---|
| R-2026-1201-01 | 2026-12-01 | 保留现有物理 crate 边界，不做破坏性合并；4 逻辑支柱映射到物理 crate，`crates/memory-runtime` 随 #2108 归入 brain-context。 | DECIDED | 全仓 Cargo 拓扑、ARCHITECTURE_ROADMAP.md | E1：#2207 `3eee2fb8a8`、#2231 `f0693b4253`；roadmap:121；`test_roadmap_crate_topology.py`。 | OWNER_RULING_20261201.md 裁决 1；OWNER_ADJUDICATION_20261202.md §一 结论 1 |
| R-2026-1201-02 | 2026-12-01 | Phase 1 唯一协议基线锁为 BMCP 1.2.17，1.3.0 及以上特性归 Phase 2。 | DECIDED | 08-bmcp-protocol、协议实现与 conformance | E2：#2224 `56803a11f6`；protocol-index.md:346、341-342。 | OWNER_RULING_20261201.md 裁决 2；ADJ §一 结论 2 |
| R-2026-1201-03 | 2026-12-01 | 撤销后禁止静默恢复（恢复只能作为新 Revision/Claim + 新 provenance 追加）；ActorRef/ScopeRef/单调 Epoch 为权威基准，失败 fail-closed。 | DECIDED | 02-domain-model、09-security-governance、提交复验路径 | E3：`ActorRef` 存在于 `crates/memory-domain/src/lib.rs`；runtime-overview.md:175。 | OWNER_RULING_20261201.md 裁决 3；ADJ §一 结论 3 |
| R-2026-1201-04 | 2026-12-01 | D 为唯一逻辑 Fence/Cursor 签发者，禁止本地 SQLite 自增序列分叉。 | DECIDED | 10-storage-consistency、memory-store/storage-sqlite/event-store | E4：#2233 `fa095347ce`；contract:396。 | OWNER_RULING_20261201.md 裁决 4；ADJ §三 阻塞 1 |
| R-2026-1201-04F | 2026-12-01 | FTS5 保持 TO_VALIDATE，可作外部内容索引并发测；SC-04..18、TAB-G1..G5、Forget 擦除一致性全过且 Owner 批准后才可升 DECIDED。 | TO_VALIDATE | 10-storage-consistency、检索 Port、记忆擦除 | E4：contract:368/370/376/403；三项晋升条件全绿实测记录与 Owner 批准：EVIDENCE-REQUIRED。 | OWNER_RULING_20261201.md 裁决 4；ADJ §一 结论 5、§二 异议 4 |
| R-2026-1201-05 | 2026-12-01 | 上下文注入三项硬前提：A 宿主必须提供可见 thinking/reasoning；B 必须实时读取当前 thinking 与方向并允许工具循环内动态重召回；C 稳定性由前向后递减，且必须提供 High-Cache / Balanced / Low-Cache 可配档位。 | CANDIDATE | 06-memory-context、07-agent-integration、宿主 adapter | E5：#2218 `6665159451`；两处 CANDIDATE 档位记录。A/B 宿主实时读取认证测试：EVIDENCE-REQUIRED。 | OWNER_RULING_20261201.md 裁决 5；ADJ §一 结论 6/7、§二 异议 3 |
| R-2026-1201-06 | 2026-12-01 | OD-01：单文件 brain.sqlite 的最终取舍待拍板。 | CANDIDATE | 存储布局、备份迁移 | EVIDENCE-REQUIRED：源文件仅存一行摘要，无条款正文；仓库内无对应决定记录。 | OWNER_RULING_20261201.md「架构评审期汇总与未决跟踪单」OD-01 |
| R-2026-1201-07 | 2026-12-01 | OD-02：Forget T1/T2 与 L3/L4 SLA 待拍板。 | CANDIDATE | Forget 时限、擦除 SLA | EVIDENCE-REQUIRED：源文件仅存摘要，无条款正文；仓库内无对应决定记录。 | OWNER_RULING_20261201.md「架构评审期汇总与未决跟踪单」OD-02 |
| R-2026-1201-08 | 2026-12-01 | OD-03：Balanced 档位与校准边界待拍板；Balanced 不得自动成为默认。 | CANDIDATE | 缓存档位、参数校准 | E5：档位文档为 CANDIDATE；拍板本身：EVIDENCE-REQUIRED。 | OWNER_RULING_20261201.md「架构评审期汇总与未决跟踪单」OD-03；ADJ §一 5C、§二 异议 3 |
| R-2026-1201-09 | 2026-12-01 | OD-04：Phase 2 bitemporal 与 BMCP Transport 待拍板。 | CANDIDATE | 02-domain-model 时间语义、协议传输 | EVIDENCE-REQUIRED：源文件仅存摘要，无条款正文；ADJ 已判 DEFER-PHASE-2。 | OWNER_RULING_20261201.md「架构评审期汇总与未决跟踪单」OD-04；ADJ §二 异议 5 |
| R-2026-1202-FRZ | 2026-12-02 | 架构评审冻结令：禁止新建/推进/合并 crates 功能代码、新骨架、未经逐项终审的源码改动；白名单为只读审计、调研收口、已有门禁修绿、纯文档、不接 CI 的只读脚本；解除需 Owner 逐项书面授权。 | FROZEN | crates/**、08-bmcp-protocol/schemas、benches | EVIDENCE-REQUIRED：仓库内无冻结文件或解冻记录；E6 反证：冻结生效后仍有至少 12 个 crates 提交合入。 | FREEZE_ARCH_REVIEW_20261202.md 全文；OWNER_SESSION_RULING_20261202_B.md ⑦ |
| R-2026-1202-B1 | 2026-12-02 | 批准 7 条 Pillar A 文档分支按序开 PR 并合并，每合一条对后续 rebase。 | DECIDED | docs（01-10 入口文档、roadmap、bmcp、storage） | E10：#2207、#2209 `0f35b21a51`、#2242 `e816633736`、#2243 `61782b0155`、#2224、#2233、#2247 `97f68978b7`。 | OWNER_SESSION_RULING_20261202_B.md ①；MERGE_ORDER_20261202.md |
| R-2026-1202-B2 | 2026-12-02 | #2128 已 CLOSED，关闭动作作废，无需操作。 | SUPERSEDED | PR #2128 | 无需落地物；源文件 §0 记录 CLOSED 事实锚点。 | OWNER_SESSION_RULING_20261202_B.md ② |
| R-2026-1202-B3 | 2026-12-02 | 采纳 Fence 补救方案 C 作为评审方向（final_publication_gate 收紧走 D 签发、record_forget/install_fence 划 local-only、forget_* 收回签发语义），代码实施延后，不构成对裁决 4 的豁免。 | DECIDED（仅方向） | 10-storage-consistency、fence 调用链 | E11：`docs/m20-fence-remediation-options` 分支存在但未合入；方案文档未入仓：EVIDENCE-REQUIRED。 | OWNER_SESSION_RULING_20261202_B.md ③ |
| R-2026-1202-B4 | 2026-12-02 | issuer == "D" 校验升级为非对称签名（D 持私钥 + IssuerTrustRegistry + 凭据覆盖七个字段），排 Phase 1 后段；冻结期只出规格不写 Rust。 | CANDIDATE | memory-authorization 签发/验证分离 | EVIDENCE-REQUIRED：无规格文档、无实现；仅有会话原文。 | OWNER_SESSION_RULING_20261202_B.md ④ |
| R-2026-1202-B5 | 2026-12-02 | 批准 dm10fix（AID-2026-930）合并：9 文件 × 2 行 front matter，零正文改动。 | DECIDED | 14-ai-development/work-items | E8：AID-2026-930、#2165 `6a8a81986f`、#2222 `e1b3beb5d5`；E7：DM-10 = 0。 | OWNER_SESSION_RULING_20261202_B.md ⑤ |
| R-2026-1202-B6 | 2026-12-02 | 批准把 work-items front matter 违规（927 / 730 / 822 / 828）合并为一个 PR 一并修复，避免 INDEX.md 并发冲突。 | DECIDED | 14-ai-development/work-items front matter | E7：规则违规 0；E8：四个目录存在；门禁 exit 2 属未分类而非违规。 | OWNER_SESSION_RULING_20261202_B.md ⑥ |
| R-2026-1202-C1 | 2026-12-02 | 主分支止血：main 全量 check_document_management.py exit 0 之前，只允许 fix/gate-* 与「纯文档且 --require-changed 交集为零」两类 PR 合并；rollup=FAILURE 仍合入须在 PR body 逐条记录红项与无关性；branch protection 收紧（6 项入 required、评审 ≥1）排解冻后第一优先，先出方案不改配置。 | DECIDED | 合并门禁、branch protection、PR 流程 | E13：3 个 required、30/30 FAILURE、4/30 required 红仍合入；E7：当前 exit 2，止血未解除；E11：branch protection 方案分支未合入，收紧部分 EVIDENCE-REQUIRED。 | OWNER_SESSION_RULING_20261202_B.md §4 C-1；MERGE_GATE_BYPASS_AUDIT.md |
| R-2026-1202-ADJ-S1 | 2026-12-02 | 阻塞 1：D Fence/Cursor 的 writer/reader/transaction 矩阵为 MUST-RESOLVE-BEFORE-CODING，须扫全部 crate 形成可审查矩阵并加自动检查证明无本地 issuer 分叉。 | CANDIDATE | 13/14 crate、fence 权威路径 | E12：main 上只有 crate 拓扑检查器；E11：`docs/m20-fence-authority-matrix` 未合入；矩阵与自动检查：EVIDENCE-REQUIRED。 | OWNER_ADJUDICATION_20261202.md §三 1、§五 PR-1 |
| R-2026-1202-ADJ-S2 | 2026-12-02 | 阻塞 2：Outbox 与业务提交/ACK 原子闭环须以崩溃注入证明不丢事件、不提前 ACK、重复消费可识别。 | CANDIDATE | memory-event-store(-sqlite) | E11：`test/m20-outbox-atomicity`、`docs/m20-outbox-state-machine` 均未合入；崩溃注入测试：EVIDENCE-REQUIRED。 | ADJ §三 2、§五 PR-2 |
| R-2026-1202-ADJ-S3 | 2026-12-02 | 阻塞 3：在线备份/迁移/恢复/anti-rollback 须做中断与旧备份恢复演练，证明已 Forget 内容不会被旧数据复活。 | CANDIDATE | storage、备份迁移、Fence/Forget 状态 | EVIDENCE-REQUIRED：无演练记录、无恢复测试在 main。 | ADJ §三 3 |
| R-2026-1202-ADJ-S4 | 2026-12-02 | 阻塞 8：CAS/Lease 最终线性化边界须分别明确单条 CAS、跨条目 Lease、草稿审校的事务边界并故障注入；CAS/Lease 不得替代最终复验。 | CANDIDATE | compiler、domain、authorization | EVIDENCE-REQUIRED：main 上无对应测试。 | ADJ §三 8、§五 PR-3 |
| R-2026-1202-ADJ-S5 | 2026-12-02 | 阻塞 12：principal/audience/namespace 授权须完成来源认证、绑定与跨租户/越权/重放测试后，才开放不可信 Agent 通用写入与跨租户聚合检索。 | CANDIDATE | authorization、agent-integration | E6：#2234 封 AuthenticatedContext、#2237 I-Authorization store gate 已合入，为部分落地；跨租户与重放测试：EVIDENCE-REQUIRED。 | ADJ §三 12、§一 结论 8 |
| R-2026-1202-ADJ-P1 | 2026-12-02 | 采用版本 A 的 D Fence/Cursor authority matrix 作为 PR-1 首发最小切片，27 项参数登记移出关键依赖链；PR-2/3/4 随 PR-1 合入后并行，PR-5 等 PR-3，PR-6 等 PR-1。 | DECIDED（仅依赖序列） | 施工顺序 | E12/E11：PR-1 主体未落地；序列已定、切片未落地：EVIDENCE-REQUIRED。 | ADJ §五 |
| R-2026-1202-ADJ-X2 | 2026-12-02 | 异议 2：暂不删除 R14 内部状态；须先完成 writer/reader/consumer/authority/transaction/recovery 矩阵并证明等价测试覆盖，才允许单项替换或删除。 | ADOPT-WITH-CONDITIONS | memory-compiler 内部状态 | EVIDENCE-REQUIRED：无矩阵文档、无等价测试。 | ADJ §二 异议 2 |
| R-2026-1202-ADJ-X6 | 2026-12-02 | 异议 6：不得推测 R11 消费者与事务细节，须补齐原报告与真实调用链后才能签发持久化完整性结论。 | ADOPT-WITH-CONDITIONS | 持久化完整性结论 | EVIDENCE-REQUIRED：无 R11 调用链文档。 | ADJ §二 异议 6 |
| R-2026-1202-ADJ-PARAM | 2026-12-02 | 27 项 [待实测校准] 参数分级：会决定实现策略/运行时准入/对外性能结论者必须先测才可进结论 DECIDED；人日估算与旧快照仅作占位，不得成为 API 或生产默认值。 | CANDIDATE | 存储、检索、注入、缓存、图扩展参数 | EVIDENCE-REQUIRED：参数登记未入仓，27 项均无测量记录。 | ADJ §四 |
| R-2026-1202-BL | 2026-12-02 | 禁止为过门禁而刷新基线（baseline）；基线只由 Owner 维护，缺陷须改文件而非改基线。 | CANDIDATE | scripts/ci/baselines、scripts/bilingual-baseline.txt、steward 基线 | E9：red-required-merges-debt.json `_comment` 明确 Owner-maintained only、CI MUST NOT append or modify records；`bilingual-baseline.txt` 自 `87c4ae9d06`（2026-11-28）未动。机制可核验；Owner 原始禁令文本：EVIDENCE-REQUIRED。 | 会话（无源文件原文）；M20-STEWARD-GAP 报告缺口 |

## 5. 合并与去重说明

1. ADJ 结论 1–4 与 OWNER_RULING 裁决 1–4 同源，分别保留一行，不重复登记。
2. ADJ 异议 3/4/5 与 R-2026-1201-04F、R-2026-1201-08、R-2026-1201-09 对应内容合并，不另增行。
3. B⑦ 与 R-2026-1202-FRZ 合并，仅保留冻结令一行。
4. 27 项参数作为一行登记，不逐参数展开。
5. 五项阻塞（S1–S5）分别占一行，不拆分为子裁决。
6. 本表保持 28 个登记 ID；合并仅消除重复表达，不改变源文件状态。

## 6. 已知缺口

以下行仍存在全部或部分 `EVIDENCE-REQUIRED`：

- 第 5 行：缺 FTS5 三项晋升条件全绿实测记录及 Owner 批准。
- 第 6 行：缺宿主实时读取 thinking/reasoning 的认证测试。
- 第 7 行：缺 OD-01 条款正文及对应决定记录。
- 第 8 行：缺 OD-02 条款正文及对应决定记录。
- 第 9 行：缺 OD-03 的 Owner 拍板记录。
- 第 10 行：缺 OD-04 条款正文及对应决定记录。
- 第 11 行：缺仓库内冻结文件与解冻记录。
- 第 14 行：缺已入仓的 Fence 补救方案文档。
- 第 15 行：缺非对称签名规格文档与实现证据。
- 第 18 行：缺 branch protection 收紧方案的合入证据。
- 第 19 行：缺完整 writer/reader/transaction 矩阵及自动检查。
- 第 20 行：缺 Outbox 崩溃注入测试及原子性证明。
- 第 21 行：缺在线备份、迁移、中断恢复及 anti-rollback 演练记录。
- 第 22 行：缺 CAS/Lease 事务边界与故障注入测试。
- 第 23 行：缺跨租户、越权与重放测试。
- 第 24 行：缺 PR-1 authority matrix 实际落地证据。
- 第 25 行：缺 R14 状态矩阵与等价测试。
- 第 26 行：缺 R11 原报告及真实调用链文档。
- 第 27 行：缺参数登记文件及 27 项实测记录。
- 第 28 行：缺 Owner 明令禁止刷基线的原始文本。

**禁止刷基线的证据边界：** 当前只能核验机制层面的约束，即 red-required-merges-debt.json 中明确记载的 Owner 维护责任及 CI 不得追加或修改记录。没有 Owner 原始禁令文本，不能将机制证据升级为 Owner 已正式作出该项裁决的仓库内证明。

另：当前 `python -X utf8 scripts/check_document_management.py` 实测 exit 2；规则违规为 0，但仍有 407 个 governed documents 未分类，DM-15 有 353 个已分类文档缺 steward。不得将规则违规为 0 表述为门禁通过。

## 7. 复核方式

1. 核验 PR 与 main 提交：
   `git log --oneline origin/main | Select-String "<PR>"`
2. 核验分支是否存在：
   `git ls-remote --heads origin`
3. 复测文档管理门禁：
   `python -X utf8 scripts/check_document_management.py`
4. 核验 crate 拓扑：
   检查 `ARCHITECTURE_ROADMAP.md:121` 与 `scripts/ci/test_roadmap_crate_topology.py`。
5. 核验协议与 Fence 状态：
   检查 `08-bmcp-protocol/protocol-index.md:341-346` 与 `10-storage-consistency/storage-physical-consistency-contract.md:368-403`。

复核结果应记录实际提交、文件行号和命令退出码；未取得新证据前，不得改变本表状态。
