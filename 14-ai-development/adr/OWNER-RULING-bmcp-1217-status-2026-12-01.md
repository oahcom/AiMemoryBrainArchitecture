---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Revoked
      evidence_reference:
        - "本文件 §1.3：仓库外本机文件的 size、SHA-256、创建时间与最后写入时间"
        - "本文件 §1.3：该文件未入库，且无签署字段、签署人标识、密钥或时间戳"
        - "本文件 §1.3：该文件自述 OWNER DECIDED（权威裁决，立即生效）及其裁决依据"
        - "本文件 §1.3：commit:779d3b51b1fb80ec4d8c7eac3221255273eb9156、commit:b4dfbfbbadb44a00b35cc7e8d34c5eea32d0c22e、commit:5ce776eaadfe7dfc894e56568508d25c9cb38879、commit:1de64cdcab5afdc41da1b83a3ee74e81cb3923b1 的时序与引用事实"
        - "08-bmcp-protocol/protocol-index.md:219-240"
        - "docs/en/08-bmcp-protocol/protocol-index.md:219-226"
        - "docs/zh-CN/08-bmcp-protocol/protocol-index.md:223"
        - "08-bmcp-protocol/protocol-index.zh-CN.md: DECIDED 与 1.2.17 | 检索结果均为 0 命中"
        - "ARCHITECTURE_ROADMAP.md:11"
        - "04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22"
        - "git merge-base --is-ancestor 779d3b51b1 origin/main: rc=1"
      revocation:
        revocation_decision_id: "GOV-REV-2026-12-02-BMCP-1217-STATUS"
        revoked_date: "2026-12-02"
        revoker: "Architecture Governance"
        revocation_reason: "本裁定提出时的争议点（BMCP 1.2.17 的 `DECIDED` 声称缺少可审计批准依据、应回退 `CANDIDATE`）已被 2026-12-02 的 V3 批准与 Owner 裁决 2 取代：Phase 1 基线确认为 BMCP 1.2.17（DECIDED），`canonical current version` 仍为 `NOT DECLARED`。本文件不再作为当前口径，仅保留为历史记录。"
        revocation_evidence:
          - "08-bmcp-protocol/protocol-index.md §Dual approval record — Unified 1.2.17：H Owner 与 Architecture Owner 双批准，并明确取代此前的 pending-ratification 表述"
          - "docs/en/08-bmcp-protocol/protocol-index.md §Dual approval record — Unified 1.2.17（英文镜像同名段落）"
          - "docs/zh-CN/08-bmcp-protocol/protocol-index.md §双重批准记录 — Unified 1.2.17（中文镜像同名段落）"
          - "08-bmcp-protocol/protocol-index.zh-CN.md §双重批准记录 — Unified 1.2.17（中文镜像同名段落）"
          - "2026-12-02 V3 批准（V3_APPROVED_EXECUTION_UNLOCKED）：原文未入库，本机 D:\\code\\opencode-supervisor\\research_reports\\ARCH_FREEZE_2180_2186_V3.md"
          - "PR #2251（M4 车道，已开）：在四份 protocol-index 中记录『批准已记录』，与本文件结论方向相反"
        superseding_document: "08-bmcp-protocol/protocol-index.md §Dual approval record — Unified 1.2.17"
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
      last_verification_note: "已按所列本地证据文件、协议索引行号、双语镜像命中情况及提交祖先关系核对。本裁定只确认当前 DECIDED 声称缺乏可审计的批准依据，并规定回退与追认门槛；不将候选基线提升为规范权威。"
    usage_status: Superseded
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: "本文件记录 BMCP 1.2.17 Phase 1 基线状态的裁定、镜像修复要求、未合入引用提交的处置规则及正式追认门槛；不替代协议规范本身。"
      effective_date: "2026-12-01"
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "BMCP 1.2.17 Phase 1 protocol baseline status, DECIDED claim validity, candidate-state correction, mirrored protocol-index treatment, and auditable ratification requirements"
    canonical_scope_id: "ai-development/owner-ruling-bmcp-1217-status-2026-12-01"
    canonical_scope_keywords:
      - "BMCP 1.2.17"
      - "Phase 1"
      - "protocol baseline"
      - "DECIDED"
      - "CANDIDATE"
      - "OWNER_RULING_20261201"
      - "ratification"
    canonical_conflict_status: None
    normative_status: Normative
---

> STATUS: PROPOSED — awaiting Owner acceptance. This record is not an Owner approval and must not be cited as one.

> **Superseded notice（2026-12-02）** — 本裁定提出时的争议点（BMCP 1.2.17 的 `DECIDED` 声称缺少可审计的批准依据）已由 2026-12-02 的 V3 批准（`V3_APPROVED_EXECUTION_UNLOCKED`）与 Owner 裁决 2 解决；本文件保留作为历史记录，不再作为当前口径。取代记录见 `08-bmcp-protocol/protocol-index.md` 的 §Dual approval record — Unified 1.2.17 及其三份双语镜像，以及 PR #2251 的同向结论；V3 批准原文未入库，在本机 `D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md`。以下正文为 append-only 原始内容，未作任何删改。

# OWNER RULING — BMCP 1.2.17 Phase 1 基线状态、证据效力与追认门槛

本裁定适用于仓库内所有将 BMCP 1.2.17 声称为 `DECIDED` 的文档、索引、提交说明及其他状态引用。裁定结论为：现有 `DECIDED` 声称缺少可审计的双批准决定记录，不能作为有效终态；BMCP 1.2.17 应统一回退为 `CANDIDATE`。该版本仍可作为 Phase 1 一致性比较基准，但不得据此宣称其已获规范权威批准。真正追认必须由 H Owner 与 Architecture Owner 双方以可审计、可验证的仓库内决定记录完成。

本文件放在 `adr/` 目录，元数据 `role` 取闭集值 `decision-record`。本文件对状态证据和仓库修复作出规范性裁定；它本身不代替 BMCP 1.2.17 的正式双批准追认记录。

## §1 事实与时序

### 1.1 仓库内协议索引的直接证据

`08-bmcp-protocol/protocol-index.md` 同一文件包含互相冲突的状态规则与状态声明：

- `:219` 明确规定：`Until both approvals are recorded, all dispositions remain proposals. No implementation, index entry, or test result independently converts a proposed status into a terminal lifecycle state.`
- `:221` 标题为 `## Phase 1 Protocol Baseline (Owner decided, 2026-12-01)`。
- `:225` 表格将 BMCP 1.2.17 标为 `DECIDED`，Authority 栏写为 `Architecture Owner ruling, 2026-12-01`。
- `:226` 同一表格将 BMCP 1.3.0 标为 `CANDIDATE`、Phase 2。
- `:228` 声称 `BMCP 1.2.17 is the sole DECIDED protocol baseline for Phase 1.`，后续原文在现有证据中未完整提供，本裁定不补写其余内容。
- `:236` 另有标题 `## Unified 1.2.17 Candidate Baseline Convergence Ledger (CANDIDATE)`。
- `:240` 明确写明：`Status: CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.`

因此，索引文件一方面规定双批准记录形成前所有处置仍为提案，另一方面又将 1.2.17 标记为 `DECIDED`；同时，该文件自己的收敛账本仍明确表示等待 H Owner 与 Architecture Owner 批准。`:225` 的终态声明不满足 `:219` 的门槛，也与 `:240` 的待批准状态冲突。

### 1.2 四份双语镜像的现状

四份镜像的实测情况如下：

| 文件 | 已核对位置或结果 | 现状 |
|---|---|---|
| `08-bmcp-protocol/protocol-index.md` | `:221`、`:225`、`:228` | 存在 `DECIDED` 标题、表格行及正文声明 |
| `docs/en/08-bmcp-protocol/protocol-index.md` | `:219`、`:223`、`:226` | 存在对应的 `DECIDED` 声明 |
| `docs/zh-CN/08-bmcp-protocol/protocol-index.md` | `:223` | 表格 Authority 列存在对应 `DECIDED` 声明 |
| `08-bmcp-protocol/protocol-index.zh-CN.md` | `DECIDED` 与 `1.2.17 \|` 均为 0 命中 | 缺少对应基线段 |

四份镜像并非同一内容的完整双语对应：三份含有 `DECIDED` 声明，根中文索引缺少对应段落。修复必须同时解决状态错误与镜像缺失，不能把缺失误认为已经完成同步。

### 1.3 本地文件证据及其时序

该证据来自仓库外的本机文件，该文件从未入库、无法在仓库内复现，因此其全部可核实事实均在本节内联；以下列出文件属性、内容特征及其与仓库提交的时序关系：

- 文件位置：仓库外本机，未入库；`git log --all --diff-filter=A -- "*OWNER_RULING*"` 输出为空。
- 大小：`4938 bytes`
- SHA-256：`bd7088117a20aa76dbfc3f24de197d7e722de2c9c5464710509ec51b72e607e6`
- 创建时间：`2026-12-01 22:25:41 (+08)`
- 最后写入时间：`2026-12-01 23:19:45 (+08)`
- `in_repo: NO`；`git log --all --diff-filter=A -- "*OWNER_RULING*"` 为空
- `signature: 无`；没有签署字段、签署人标识、密钥或时间戳

证据文件 `:21-23` 记录了被审查文件的自述内容：

- `状态：**OWNER DECIDED（权威裁决，立即生效）**`
- `裁决 2：Phase 1 唯一 DECIDED 协议基线锁定为 BMCP 1.2.17（对应 #2062、#1999）`

证据文件 `:28-34` 给出的时序为：

| 时间 | 事件 |
|---|---|
| `22:25:41` | 本地文件创建 |
| `22:54:26` | 提交 `779d3b51b1` 首次写入 `DECIDED` |
| `23:11:28` | 提交 `b4dfbfbbad` 引用该标识符 |
| `23:13:44` | 提交 `5ce776eaad` 引用该标识符 |
| `23:13:52` | 提交 `1de64cdcab` 引用该标识符 |
| `23:19:45` | 本地文件最后修改 |

时序推论必须严格区分创建时间与最终内容时间：

1. **“文件晚于提交才出现”不成立。** 文件创建于 `22:25:41`，早于最早引用提交 `779d3b51b1` 的 `22:54:26`，两者相差 29 分钟。
2. **“提交所依据的文本 ≠ 现在盘上的文本”成立。** 文件最后写入时间为 `23:19:45`，晚于全部四个引用提交。因此，无法证明这些提交所依据的文本就是当前磁盘上的最终文本。

本裁定不把“文件创建早于提交”错误推导为“提交时文件内容已经与当前内容相同”。现有时序只证明文件对象先已创建、最终文本后于四个引用提交；它不能证明提交时所引用的内容与当前文件逐字一致。

### 1.4 本地文件与 main 的关系

本地证据文件 `:42-48` 记录了该文件不构成权威依据的理由：

- 文件不在版本库内；
- 文件没有签署；
- 文件以 `#2062`、`#1999` 作为裁决依据，而 `#2062` 是 draft PR，`#1999` 同类，构成自我引用循环；
- 文件与 main 中现存陈述冲突：
  - `ARCHITECTURE_ROADMAP.md:11` 使用原词 `candidate baseline`；
  - `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22` 写明 `Owner approval not obtained; implementation not verified.`

同一证据文件 `:48` 记录：

`git merge-base --is-ancestor 779d3b51b1 origin/main` → `rc=1`

因此，提交 `779d3b51b1` 不在 `origin/main` 的祖先历史中。四个引用提交均未合入 main。

## §2 裁定

### 2.0 第一顺位证据：元数据自证冲突

本节证据列为第一顺位：front matter 与正文均为仓库内机器可读内容，可由固定路径和行号复现，不依赖任何外部裁决；相较 §1 的索引正文与本地文件证据，它直接呈现文件自身声明的批准适用性和规范状态。

三项并列事实：

- `approval_applicability: Not-Applicable-To-Current-Version`：该批准不适用于当前版本。
- `modification_status: Pending-Reapproval`：该文件待重新批准。
- 正文 `:205`（zh-CN `:201`）声称 front matter 为 `decision_status: Draft`、`normative_status: Informative`，与实际 front matter 的 `Approved`、`Normative` 两个值写反，即 `Draft` ↔ `Approved`、`Informative` ↔ `Normative`。

元数据自身即声明“该批准不适用于当前版本且待重新批准”，因此正文 `:203`/`:199` 的 “sole authoritative” 与文件自身的机器可读状态直接冲突，`DECIDED` 不成立具有独立于任何裁决的自证依据。

来源链如下：

1. `a52f851605373de9ea5d594496ae448a12764279` — `2026-12-01 22:41:12 +0800` — `docs(bmcp): converge Unified 1.2.0-1.2.16 into the 1.2.17 candidate baseline (#2062)`。
2. `6425a5f5e0892e1724b53c6b1dd032aada7429fc` — `2026-12-01 23:24:05 +0800` — `feat(convergence): converge Pillar A/B/C (FTS5 + TAB-001 freeze, owner sign-offs, 3-gate CI) (#1993)`；`git log -S` 将 front matter 改为 `decision_status: Approved` / `normative_status: Normative` 定位到此提交。
3. `113b3885ac0f1a06a234a8785a64090c7400e553` — `2026-12-01 23:52:14 +0800` — `docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)`。
4. `3ed0f068f4b0b2f6a7c5bf9c289587a8308b3897` — `2026-12-02 00:20:32 +0800` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)`。

上述元数据与正文矛盾早于 #2080，故不属于 #2080 引入；但 #2080 在这一既存矛盾之上追加了 `DECIDED`。

本节为新增证据，不改变 §2.1–§2.3 的结论，只把证据顺序提前。


### 2.1 当前 `DECIDED` 声称无效：五维机器判据

现有证据不满足将 BMCP 1.2.17 标记为 `DECIDED` 的最低可审计门槛。以下五项均为独立判据；任何一项失败，都不得把对应材料作为有效终态批准依据。

**A. 可审计性**

判据：若作为决定依据的文件不在被审计提交的 Git tree 中，或无法通过该提交中的路径和对象内容稳定取回，则该文件不得作为该提交的权威决定来源。

机器检验形式：

- 对被引用文件执行 `git ls-tree -r <audited-commit> -- <path>`；
- 若无匹配 tree entry，则判定 `FAIL`；
- 不得以工作区存在、个人磁盘存在、聊天记录存在或提交说明提及文件名替代 tree 内证据。

本地文件实测为 `in_repo: NO`，且对应 `git log --all --diff-filter=A -- "*OWNER_RULING*"` 为空，不满足该判据。

**B. 签署与身份**

判据：若决定记录未同时包含可识别的批准角色、可验证的签署身份和可验证的签署凭据，则该记录不得作为对应角色已批准的证据。

机器检验形式：

- 检查决定记录是否包含批准角色、签署身份、签署凭据或签名验证材料；
- 任一必需字段缺失，或凭据无法验证，判定 `FAIL`；
- 文档作者自称 Owner、文件名包含 `OWNER_RULING`、表格 Authority 栏写有 Owner，均不得替代签署验证。

本地文件没有签署字段、签署人标识、密钥或时间戳，故不满足该判据。

**C. 文本同一性与时序**

判据：若引用提交的时间早于被引用决定文件的最终写入时间，且没有保存在该提交中的文件快照、内容哈希或等价证据证明当时文本内容，则不得认定提交所依据的文本与当前文件相同。

机器检验形式：

- 对比引用提交时间与决定文件最后写入时间；
- 若最后写入时间晚于引用提交，必须在该提交的 tree 或可验证证据中找到与当前文本相同的内容哈希；
- 若找不到该快照或哈希，判定 `FAIL`，不得将当前文件内容追溯认定为提交时已存在的批准文本。

本案中，文件创建早于最早引用提交 29 分钟，因此“文件晚于提交才出现”不成立；但文件最终写入晚于四个引用提交，因此“提交所依据的文本 ≠ 现在盘上的文本”成立，无法证明提交所依据的文本即当前文本。

**D. 自证循环**

判据：若决定记录用尚未获批准的 draft PR、未合入提交或同一待裁决事项的引用作为其自身授权来源，而没有独立的授权记录，则该决定记录构成自证循环，不得作为批准依据。

机器检验形式：

- 对决定记录中的每个授权引用，解析其对象类型、合入状态及其是否独立于当前决定；
- 若引用对象是 draft PR、未合入提交或当前待裁决事项本身，且没有独立的已批准决定记录支撑，则判定 `FAIL`；
- 仅在记录中列出 PR 编号、Issue 编号或提交号，不构成批准。

本地文件以 `#2062`、`#1999` 为据，而证据表明 `#2062` 是 draft PR、`#1999` 同类；这两个引用不能独立证明本地文件所声称的 Owner 授权。

**E. 与 main 冲突**

判据：若待引用的决定记录与被审计 main 中现存的规范性陈述冲突，且没有一份可审计、有效且范围明确的后续决定记录明确取代旧陈述，则冲突未解决，不得将该记录作为终态批准依据。

机器检验形式：

- 在被审计 main tree 中检索决定对象及其状态；
- 对比决定记录与 `ARCHITECTURE_ROADMAP.md:11`、`04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22` 等现存证据；
- 若 main 仍保留 `candidate baseline` 或 `Owner approval not obtained`，而没有可审计的有效双批准记录明确取代它们，则判定 `FAIL`。

当前 main 证据仍使用 `candidate baseline`，并明确记载尚未取得 Owner approval，故本地文件的 `OWNER DECIDED` 自述与 main 现存陈述冲突。

**综合判定：** 本地文件在可审计性、签署与身份、文本同一性、自证循环、与 main 冲突五个维度均未满足有效终态批准门槛。它不能支持 `DECIDED`，也不能通过引用该文件的提交间接获得权威性。

### 2.2 本地 `OWNER_RULING_20261201.md` 不构成权威依据

裁定如下：

1. 权威来源禁令：MUST NOT 将仓库外本机未入库文件（本文件 §1.3 内联其事实）作为 `DECIDED` 的权威来源。
2. 不得将其当前磁盘内容追溯解释为四个引用提交当时已经存在的相同文本。
3. 不得将文件创建时间早于最早引用提交解释为文本同一性已经得到证明。
4. 不得将 `#2062`、`#1999` 或引用该文件的未合入提交视为对该文件的独立批准。
5. 不得以该文件的自我状态声明 `OWNER DECIDED` 取代 H Owner 与 Architecture Owner 的双批准记录。

本裁定否定的是该文件作为终态批准依据的证据效力，不否认该文件在本地曾经存在，也不把本地文件的创建时间错误描述为晚于相关提交。

### 2.3 回退目标：唯一选择 `CANDIDATE`

BMCP 1.2.17 的统一回退状态为：

`CANDIDATE`

不得改为 `TO_VALIDATE`。理由是 main 的 `ARCHITECTURE_ROADMAP.md:11` 已明确使用原词 `candidate baseline`，将 `CANDIDATE` 作为状态标签与既有基线表述保持一致；本次裁定是撤销缺少批准依据的终态声明，并恢复现有证据支持的候选基线状态，不是另行创造一个不同的生命周期标签。

回退后，1.2.17 的用途必须拆分为比较基准与规范权威两个不同维度：

- **可以作比较基准，因为** `ARCHITECTURE_ROADMAP.md:11` 已将 BMCP 1.2.17 明确称为 `candidate baseline`，且候选基线可以用于 Phase 1 实现、文档和一致性检查之间的比较；因此 Lane B 的 15 条补丁可以按该候选基线开展一致性比较和排期，但排期不得被表述为该版本已经获得规范批准。
- **不得作规范权威，因为** 当前没有可审计的 H Owner 与 Architecture Owner 双批准决定记录，索引中的 `DECIDED` 声明又与同文件 `:219`、`:240` 及 main 现存陈述冲突；因此不得将 BMCP 1.2.17 当作已批准的终态规范，不得仅凭其候选基线身份宣称实现或补丁已满足已批准的规范义务。

四份镜像的唯一修复方式为：**补齐根中文索引缺失段**，而不是删除其余三份已有段落。

执行口径：

1. 保留四份索引中 Phase 1 基线及候选收敛账本的对应结构。
2. 将三份已有的 `DECIDED` 标题、表格状态和正文状态声明统一改为 `CANDIDATE`。
3. 在 `08-bmcp-protocol/protocol-index.zh-CN.md` 补齐对应的 Phase 1 基线段、状态行及语义对应的中文说明，状态必须为 `CANDIDATE`。
4. 四份文件必须表达同一状态、同一 Phase 1 范围和同一批准边界。
5. 不得删除其余三份段落来迁就根中文索引的缺失。选择补齐是为了保留四份索引的基线账本结构，并恢复完整双语镜像，而不是通过删除现有结构掩盖镜像缺失。

## §3 生效边界与全仓执行判据

### 3.1 状态判定适用范围

本裁定的状态判定适用于全仓所有涉及 BMCP 1.2.17 且将其标记为 `DECIDED`、称为已决定基线或以等价措辞声称其已获终态批准的引用，不限于四份 `protocol-index` 文件。

纯粹提及版本号、描述候选收敛工作或引用其技术内容，不等同于 `DECIDED` 声称，不要求删除版本引用。执行者必须区分“引用版本”与“宣称生命周期状态”。

### 3.2 必须完成的状态修正

对全仓所有 BMCP 1.2.17 的终态状态声明：

- `DECIDED` 必须改为 `CANDIDATE`，或删除明确宣称其已获终态批准的措辞。
- `Owner decided`、`sole DECIDED protocol baseline`、`Architecture Owner ruling` 等表达若被用来宣称该版本已获批准，必须一并修正。
- 任何将 `CANDIDATE` 与 `TO_VALIDATE` 并列或混用为该版本当前状态的条目，必须统一为 `CANDIDATE`。
- 版本引用、技术讨论和候选基线比较用途可以保留，但不得附加已获双批准或规范终态的含义。

### 3.3 可执行的全仓检查

执行者必须在待合入提交的完整 tree 上运行检索和审查，不得只检查工作区局部文件。

建议的初筛命令：

```bash
git grep -n -E 'DECIDED|Owner decided|sole DECIDED|Architecture Owner ruling' -- .
```

对命中结果逐项确认是否与 BMCP 1.2.17 相关。随后对四份索引执行定点检查：

```bash
git grep -n -E 'BMCP 1\.2\.17|1\.2\.17.*DECIDED|DECIDED.*1\.2\.17' -- \
  08-bmcp-protocol/protocol-index.md \
  docs/en/08-bmcp-protocol/protocol-index.md \
  docs/zh-CN/08-bmcp-protocol/protocol-index.md \
  08-bmcp-protocol/protocol-index.zh-CN.md
```

合入前必须满足以下判据：

1. 四份索引中不存在将 BMCP 1.2.17 标为 `DECIDED` 的状态行或等价声明。
2. 四份索引均存在对应的 Phase 1 基线段，且状态统一为 `CANDIDATE`。
3. 四份索引对候选基线与双批准边界的表述语义一致。
4. 全仓所有 BMCP 1.2.17 的终态批准声称均已修正；全仓检索命中中不得残留未经修正的 BMCP 1.2.17 `DECIDED` 声称。
5. 允许存在不带终态批准含义的 `DECIDED` 其他事项，以及不带生命周期状态的 BMCP 1.2.17 版本引用；不得将它们误判为本裁定要求删除的内容。

### 3.4 候选基线与批准边界

`CANDIDATE` 状态允许：

- 将 BMCP 1.2.17 用作 Phase 1 一致性比较基准；
- 以该候选基线对照实现、协议文档和测试；
- 对 Lane B 的 15 条补丁进行一致性分析、拆分和排期；
- 在证据中明确标注候选基线身份和未批准边界。

`CANDIDATE` 状态不允许：

- 将其称为已获批准的规范权威；
- 将比较结果解释为已满足正式批准的规范义务；
- 以实现、索引、测试或提交记录代替双批准；
- 将候选状态自动升级为 `DECIDED`。

## §4 四个未合入提交的处置

### 4.1 唯一处置选择

对以下四个未合入提交，统一选择：

**须改引 in-repo ADR。**

不得原样合入并继续引用本地文件 `OWNER_RULING_20261201.md`；也不采用“允许合入但只删除引用”的方案。提交若需要保留其决策背景或状态依据，必须改为引用版本库内、路径稳定且可审计的决定记录。

目标引用路径为：

`14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md`

引用该 ADR 时，必须准确说明它裁定的是现有 `DECIDED` 声称无效、状态回退为 `CANDIDATE` 及其追认门槛；不得把它描述成已经批准 BMCP 1.2.17 为规范权威的追认记录。

### 4.2 逐提交处置口径

| 提交 | 必须执行的处置 |
|---|---|
| `cc3c44b1a5` | 检查其对 `OWNER_RULING_20261201` 的引用；改为引用仓库内本 ADR，并修正任何将 1.2.17 声称为 `DECIDED` 的内容 |
| `b4dfbfbbad` | 删除对本地文件作为权威依据的引用，改引仓库内本 ADR；若提交内容保留终态状态声称，必须同步改为 `CANDIDATE` |
| `5ce776eaad` | 同上；不得仅保留标识符而不更换其证据来源 |
| `1de64cdcab` | 同上；不得以此前提交已经引用该文件为由继续沿用该引用 |

`cc3c44b1a5` 与其他三个提交均须单独检查提交内容和父子关系；不得因它们引用同一标识符而假设其修改内容完全相同。

### 4.3 合入门槛

每个提交只有同时满足以下条件才允许进入合入流程：

1. 引用的 ADR 路径存在于该提交所依赖的被审计 tree 中，或存在于明确纳入同一合入序列且可解析的前置提交 tree 中。
2. 引用内容明确指向本仓库内 ADR，而非本地磁盘文件、个人路径或不可验证的附件。
3. 不再把 `OWNER_RULING_20261201.md` 当作授权来源。
4. 不再包含 BMCP 1.2.17 已获 `DECIDED` 终态批准的声称。
5. 不将本裁定 ADR 误述为 H Owner 与 Architecture Owner 已完成的 BMCP 1.2.17 双批准追认。

若提交不能满足上述条件，则该提交不得合入。不得通过只改提交说明、保留正文旧引用或只在后续提交补充说明来绕过检查。

## §5 禁令

自本裁定生效起，执行者、文档维护者及提交作者必须遵守以下禁令：

1. **禁止事后追认本地文件。** 不得以“文件在最早提交前已经创建”为理由，将其当前最终文本视为最早提交时已存在的批准文本。
2. **禁止以工作区文件充当仓库权威。** 不得引用未进入被审计 Git tree 的本地文件作为终态批准依据。
3. **禁止以自我授权替代双批准。** 不得用 draft PR、同类未合入事项或依赖当前待裁决事项自身的引用，证明该事项已经获得授权。
4. **禁止只修一处。** 不得只修改根 EN 文件而保留 `docs/en`、`docs/zh-CN` 或根中文文件中的旧状态或缺失结构。
5. **禁止保留镜像缺口。** 根中文索引必须补齐对应段落；不得以其他三份文件存在段落为由忽略该缺失。
6. **禁止以改标题代替改状态。** 必须同时核对并修正标题、表格状态行、正文状态声明、Authority 说明及相关交叉引用。
7. **禁止混用生命周期标签。** BMCP 1.2.17 的回退状态统一为 `CANDIDATE`，不得混用 `TO_VALIDATE`。
8. **禁止保留误导性 Authority 声明。** 不得继续使用 `Architecture Owner ruling` 等文字暗示已经完成正式批准；除非引用的是实际存在、可审计且满足双批准要求的决定记录。
9. **禁止扩散无效状态引用。** 不得在 README、路线图、ADR、协议索引、实现映射、测试说明、PR 描述或提交说明中复制未经批准的 `DECIDED` 声称。
10. **禁止将比较基准等同规范权威。** 不得因 Lane B 使用 BMCP 1.2.17 作一致性比较，就将其写成已获批准的规范版本。
11. **禁止将本 ADR 误作正式追认。** 本 ADR 对当前状态和证据效力作出裁定，不构成 H Owner 与 Architecture Owner 对 BMCP 1.2.17 的双批准。
12. **禁止以未合入提交互相背书。** 四个未合入提交不得通过相互引用或共同引用本地文件形成授权链。
13. **禁止以检索无命中替代审查。** 全仓检索必须结合上下文识别等价终态声明，不得只依赖字面 `DECIDED` 命中结果。
14. **禁止篡改时序结论。** 不得写“文件晚于提交才出现”；正确结论是文件创建早于最早引用提交 29 分钟，但最终内容晚于全部四个引用提交，故无法证明提交所依据文本即当前文本。

## §6 正式追认的最小可审计形式

### 6.1 决定记录的最小形式

若要真正追认 BMCP 1.2.17 为 Phase 1 的规范权威基线，必须创建独立的、进入版本库的 ADR 决定记录。记录必须位于：

`14-ai-development/adr/`

文件必须使用符合 `architecture-document-metadata.schema.yaml` 的 `document_metadata:` front matter，并包含下列最小字段。以下字段是正式追认 ADR 的内容要求，不得以本裁定中的候选状态声明代替。

### 6.2 ADR 骨架字段清单

| 字段 | 必须记录的内容 | 可审计性作用 |
|---|---|---|
| `decision_id` | 全局唯一、稳定且不可歧义的决定标识 | 使提交、PR、索引和测试可以引用同一项决定，避免仅凭标题或文件名识别 |
| `decision_status` | `Approved`，且只能在全部批准要素完成后设置 | 让 CI 可以机器检查决定是否处于批准状态 |
| `decision_object` | 明确写出 `BMCP 1.2.17`，并界定其作为 Phase 1 协议基线的范围 | 防止批准对象被扩大到其他版本、Phase 或未列明协议范围 |
| `baseline_scope` | 明确列出纳入基线的协议范围、适用阶段、排除范围及相关规范边界 | 使批准范围可被复核，避免只批准版本号却无法判断具体批准了什么 |
| `approving_roles` | 明确列出 `H Owner` 与 `Architecture Owner` 两个必需批准角色 | 使双批准责任主体成为可检查字段，而不是正文中的模糊描述 |
| `signer_identities` | 每个批准角色对应的可验证签署身份标识 | 证明签署者身份与批准角色之间的对应关系，避免仅凭姓名或自称 Owner 推断授权 |
| `signatures` | 每个批准角色的签署凭据、签署时间及验证方式 | 使批准行为可以独立验证，并可核对签署是否发生在决定生效前 |
| `approval_requirements` | 明确声明必须同时取得 H Owner 与 Architecture Owner 两项批准；任一缺失均不得为 `Approved` | 将双批准要求变为机器可检查的门槛，防止单方签署或部分批准被解释为完整批准 |
| `effective_scope` | 明确决定适用的仓库、分支或提交范围、文档范围、阶段及生效边界 | 让审查者确定决定从何处、对哪些对象生效，避免对未审计提交或其他分支作无依据的追溯适用 |
| `effective_date` | 明确生效日期，并与两项批准时间相容 | 使决定生效时间可核对，避免倒签或不明确的追溯生效 |
| `revocation_conditions` | 列明可撤销条件、触发主体、撤销记录方式及撤销后状态处理 | 使决定的失效路径可审计，避免批准成为无法追踪的永久状态 |
| `evidence_references` | 引用可在被审计仓库提交中定位的规范、实现、测试、评审及批准证据 | 使决定依据可复现；每条引用均可检查路径、版本和内容 |
| `evidence_commit` | 记录决定依据所针对的仓库提交 SHA | 固定批准时所依据的仓库快照，防止后续文件变化被误认为原始批准依据 |
| `verification_method` | 说明签署验证、引用完整性、范围一致性及 CI 检查方式 | 使第三方能够重复验证决定有效性，而不依赖作者口头解释 |
| `review_record` | 记录复核角色、复核时间、复核结论及关联证据 | 让决定在合入前后均有可追溯的独立复核记录 |

### 6.3 双批准的强制结构

正式追认必须同时具备以下两个独立批准要素：

- `H Owner`：对 BMCP 1.2.17 作为 Phase 1 基线的批准及其范围承担明确签署责任。
- `Architecture Owner`：对同一决定对象、同一基线范围及同一生效边界承担明确签署责任。

两项批准必须指向同一个 `decision_id`、同一个 `decision_object` 和同一个 `baseline_scope`。若两方批准范围不同，必须先形成一致的决定文本，再分别签署该同一版本。

下列情形均不得将 `decision_status` 设为 `Approved`：

1. 只有 H Owner 签署。
2. 只有 Architecture Owner 签署。
3. 只有角色名称，没有可验证的签署身份。
4. 只有签署人姓名，没有可验证的签署凭据。
5. 两项签署针对不同版本的 ADR 文本。
6. 两项签署的决定对象或批准范围不一致。
7. 任一批准发生在被审计提交之后，却没有明确、可审计的生效规则。
8. 决定记录不在被审计提交的 Git tree 中，且没有被审计提交可验证的固定引用。

### 6.4 CI 必须执行的验证判据

CI 必须以被审计提交的 Git tree 为准，不得以 runner 工作区中偶然存在的未跟踪文件、外部个人路径或 PR 描述作为批准证据。

最低验证规则如下：

1. **决定记录存在性**

   若索引或其他规范性文件引用某个决定 ADR，则该 ADR 必须存在于被审计 commit 的 tree 中；否则 CI 判定失败。

2. **决定状态**

   若某条规范性声明声称 BMCP 1.2.17 已获批准，则被引用 ADR 的 `document_metadata.lifecycle.approval.decision_status` 必须为 `Approved`；否则 CI 判定失败。

3. **批准角色完整性**

   若决定对象为 BMCP 1.2.17 Phase 1 基线，则 ADR 必须声明 H Owner 与 Architecture Owner 两个必需批准角色；任一缺失，CI 判定失败。

4. **签署身份与凭据**

   若任一批准角色没有对应的签署身份和可验证凭据，或签署验证失败，CI 判定失败。

5. **双批准完整性**

   若 H Owner 与 Architecture Owner 未分别批准同一 `decision_id`、同一文本版本和同一基线范围，CI 判定失败。

6. **引用完整性**

   若索引中的决定标识、ADR 路径或证据引用无法在被审计 tree 中解析，CI 判定失败。

7. **提交快照一致性**

   若 ADR 声明的 `evidence_commit` 与批准所依据的仓库快照不一致，或引用文件在该快照中不存在，CI 判定失败。

8. **范围一致性**

   若索引声称的协议版本、Phase 或批准范围超出 ADR 的 `decision_object`、`baseline_scope` 或 `effective_scope`，CI 判定失败。

9. **撤销状态**

   若 ADR 已被撤销，或其撤销条件已经触发且撤销记录已生效，则 CI 不得继续接受该 ADR 作为有效批准依据。

10. **无记录不得终态**

    若 BMCP 1.2.17 被标记为 `DECIDED`，但不存在满足以上条件的有效 ADR，CI 必须失败；不得以实现已完成、测试已通过、索引已有记录或提交已存在替代批准记录。

11. **当前回退状态**

    在正式双批准 ADR 尚未满足上述全部条件时，CI 必须要求 BMCP 1.2.17 的状态为 `CANDIDATE`，并拒绝 `DECIDED` 或 `TO_VALIDATE`。

12. **本地文件隔离**

    CI MUST NOT 读取或信任仓库外本机未入库文件（本文件 §1.3 内联其事实）或其他仓库外本地路径作为批准依据；此类路径不得成为规范性决定记录的可接受来源。

## §7 落地归属与复核

### 7.1 执行归属

协议文档治理与协议基线维护泳道负责执行本裁定规定的仓库修正，交付内容必须包括：

1. 四份 `protocol-index` 镜像的统一 `CANDIDATE` 状态。
2. 根中文索引缺失段的补齐。
3. 全仓 BMCP 1.2.17 终态批准声称的检索、分类和修正。
4. 四个未合入提交对本地文件引用的替换。
5. Lane B 15 条补丁按候选基线进行一致性比较和排期时的状态标注。
6. 修正后的检索结果、提交 SHA 和 CI 结果。

执行者不得自行把候选状态提升为规范权威，也不得把本裁定解释为已经完成双批准追认。

### 7.2 复核归属

Architecture Governance 负责复核：

- 五维证据判据是否逐项满足；
- 四份镜像是否同状态、同范围、双语语义一致；
- 全仓是否仍存在 BMCP 1.2.17 的 `DECIDED` 声称；
- 四个提交是否全部改引仓库内 ADR；
- Lane B 的比较基准用法是否仍明确区分候选状态与规范权威；
- CI 是否按 §6.4 验证决定记录存在性、批准状态、双批准、签署凭据和范围一致性。

BMCP 1.2.17 的正式追认必须由 H Owner 与 Architecture Owner 分别完成批准。Architecture Governance 的文档复核不能代替这两个批准角色的签署。

### 7.3 完成判据

本裁定规定的状态修复只有在以下条件全部满足时才算完成：

1. 四份索引均有对应 Phase 1 基线段，且均标记为 `CANDIDATE`。
2. 三份原有 `DECIDED` 声明已修正，根中文索引缺失段已补齐。
3. 全仓不存在将 BMCP 1.2.17 声称为已获终态批准的残留引用。
4. 四个未合入提交均已按 §4 改引仓库内 ADR，或因未满足合入门槛而保持不合入。
5. Lane B 15 条补丁的比较和排期材料明确标注 BMCP 1.2.17 为候选比较基准，不把它描述为已批准规范权威。
6. 复核证据包含被审计提交 SHA、四份镜像的核对结果、全仓检索结果和 CI 结果。
7. 若出现正式追认，必须另有满足 §6 全部字段与双批准要求的 ADR；本裁定不得被用作该追认记录。

## §8 证据引用

本裁定依据以下可定位证据，不将未提供的文件内容或截断文本补写为事实。

### 8.1 本地文件及其时序证据

- 本文件 §1.3 内联事实：文件 size、SHA-256、创建时间及最后写入时间。
- 本文件 §1.3 内联事实：文件未入库；commit:779d3b51b1fb80ec4d8c7eac3221255273eb9156 首次写入 `DECIDED`。
- 本文件 §1.3 内联事实：文件无签署字段、签署人标识、密钥或时间戳。
- 本文件 §1.3 内联事实：文件自述 `OWNER DECIDED`；commit:b4dfbfbbadb44a00b35cc7e8d34c5eea32d0c22e、commit:5ce776eaadfe7dfc894e56568508d25c9cb38879、commit:1de64cdcab5afdc41da1b83a3ee74e81cb3923b1 引用该文件。
- 本文件 §1.3 内联事实：创建早于最早引用提交，最终内容晚于全部四个引用提交。
- `git log --all --diff-filter=A -- "*OWNER_RULING*"`：无新增文件记录。
- `git merge-base --is-ancestor 779d3b51b1 origin/main`：返回 `rc=1`，证明该提交不是 `origin/main` 的祖先。

### 8.2 根英文协议索引

- `08-bmcp-protocol/protocol-index.md:219`：双批准记录形成前所有处置仍为 proposals，且实现、索引或测试结果不能单独将提案转为终态。
- `08-bmcp-protocol/protocol-index.md:221`：`Phase 1 Protocol Baseline (Owner decided, 2026-12-01)` 标题。
- `08-bmcp-protocol/protocol-index.md:225`：BMCP 1.2.17 的 `DECIDED` 表格行及 `Architecture Owner ruling, 2026-12-01` Authority 声明。
- `08-bmcp-protocol/protocol-index.md:226`：BMCP 1.3.0 的 `CANDIDATE`、Phase 2 表格行。
- `08-bmcp-protocol/protocol-index.md:228`：BMCP 1.2.17 是 Phase 1 唯一 `DECIDED` 基线的正文声明；现有证据仅提供该句开头及后续省略号，本裁定不补写省略内容。
- `08-bmcp-protocol/protocol-index.md:236`：`Unified 1.2.17 Candidate Baseline Convergence Ledger (CANDIDATE)` 标题。
- `08-bmcp-protocol/protocol-index.md:240`：`CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.` 状态声明。

### 8.3 双语镜像证据

- `08-bmcp-protocol/protocol-index.md:221/:225/:228`：根英文索引的标题、表格及正文 `DECIDED` 声明。
- `docs/en/08-bmcp-protocol/protocol-index.md:219/:223/:226`：docs 英文索引的对应 `DECIDED` 声明。
- `docs/zh-CN/08-bmcp-protocol/protocol-index.md:223`：docs 中文索引表格中的对应 `DECIDED` 声明。
- `08-bmcp-protocol/protocol-index.zh-CN.md`：`DECIDED` 与 `1.2.17 |` 检索均为 0 命中，证明根中文索引缺少对应段。

### 8.4 main 中的反证

- `ARCHITECTURE_ROADMAP.md:11`：原文使用 `candidate baseline` 描述 BMCP 1.2.17。
- `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`：原文为 `Owner approval not obtained; implementation not verified.`

### 8.5 未合入引用提交

本裁定审查并规定处置的提交标识为：

- `cc3c44b1a5`
- `b4dfbfbbad`
- `5ce776eaad`
- `1de64cdcab`

这些提交不得以本地 `OWNER_RULING_20261201.md` 作为权威依据；必须按 §4 改引仓库内 ADR，并满足各自被审计 tree 中的引用可解析性及状态修正门槛。

## Erratum: execution premise

### E1 事实更正

提交 `113b3885ac0f1a06a234a8785a64090c7400e553`（`2026-12-01 23:52:14 +0800`，`docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)`）仅将两份根索引翻转为 `DECIDED`：根 EN `:203`、根 zh-CN `:199`；两份 `docs/` 镜像未动，仍为 `CANDIDATE`，当前为 **2/4 翻转**。
原 §1.2/§2.3 所述“根 zh-CN 缺段”在原裁定产出时成立，但已被 #2080 推翻；不得继续以“根 zh-CN 缺段”作为当前执行前提。
原裁定结论不变：`DECIDED` 无效，统一回退 `CANDIDATE`；判据是缺少有效决定记录，与四份文件中有几份写了 `DECIDED` 无关。

### E2 最小改动集

只反向撤销 #2080 在两份根索引上的改动：root EN `8` 行、root zh-CN `4` 行；`docs/en` 与 `docs/zh-CN` 一律不动，因为它们本来就是 `CANDIDATE`。
可执行方式：`git revert --no-commit 113b3885ac` 后执行 `git checkout HEAD -- <该提交改动的其他路径>`，只保留两份根索引的反向改动；或者仅对这两个路径执行该提交补丁的 `git apply -R`。
明确禁止任何“补齐根 zh-CN”动作——该文件现有基线段，不存在待补齐的缺段；验收必须满足：两份根文件 `DECIDED` 命中数均为 `0`、行数分别恢复为 `331`/`327`，且 `docs/en` 与 `docs/zh-CN` 的 `git diff` 均为空。

### E3 引用漂移定稿

回退后的 EN 引用必须指向状态行 `08-bmcp-protocol/protocol-index.md:203`、`canonical current version: NOT DECLARED` 锚点 `:122`；zh-CN 引用必须指向状态行 `08-bmcp-protocol/protocol-index.zh-CN.md:199`、同一语义锚点 `:118`。
这两处引用漂移均早于 #2080，不能归因于本次翻转：EN `:329` 错指状态 `:195`（该行是 CSubmitOutcome 边界段），EN `:305` 与 `:331` 错指 `:114`（该行是 recovery-cutoff schema 文件项）；zh-CN `:301` 与 `:327` 错指 `:110`。
引用修复必须与回退在同一次改动内完成；用 `grep -n 'Status: CANDIDATE' 08-bmcp-protocol/protocol-index.md`、`grep -n 'canonical current version: NOT DECLARED' 08-bmcp-protocol/protocol-index.md` 及对应中文锚串 `grep -n '状态：CANDIDATE' 08-bmcp-protocol/protocol-index.zh-CN.md`、`grep -n 'canonical current version: NOT DECLARED' 08-bmcp-protocol/protocol-index.zh-CN.md` 重算行号。
不得依赖固定行号：行号会随前置段落增删而漂移，锚串定位结果才是回退及引用修复后的定稿依据。

本勘误不改变 §2 的裁定结论，只更正执行前提。

## Addendum: decision register scope

### A1 回退范围
结论：回退 `CANDIDATE` **必须包含 `C-DEC-008`**；只回退四份索引中的两份，仍会留下索引与登记册的状态矛盾。  
依据：`decision-register.md` 是独立的决策登记记录，不是 `protocol-index` 的派生副本；其 `C-DEC-008=DECIDED` 与本裁定的回退范围直接冲突。  
不改登记册时，`C-DEC-008` 不会被本裁定自动撤销，也不应推定二者互相覆盖；必须在登记册中另补一条明确撤销 `C-DEC-008` 的 C-DEC 记录。

### A2 证据锚
结论：`#2062`、`#1999`、`#2022` 作为唯一证据锚**不满足仓库内可审计要求**。  
依据：PR 是评审载体而非内容标识，其内容可被后续 force-push 改写，且 PR 编号不进入 commit graph，无法固定被采纳的具体内容。  
最小替代锚格式：`commit:<40hex>#<随该提交稳定的 hunk 标识> · <path>:<line-anchor>`；每条记录必须指向可在仓库历史中定位的提交内容及对应文件锚点。

### A3 重复登记
结论：`:87`/`:99` 所属的 §5 与 §5.1 整表重复，是登记册唯一性规范缺陷，要求独立修复单；**目前无脚本读取该文件，所以是未被门禁覆盖的规范缺陷，不是门禁失败**。  
依据：重复范围涵盖 `C-DEC-007` 至 `C-DEC-011`，并非仅 `C-DEC-008`/`009` 两行的排版重复。  
门禁最小判据：以登记册全部决策行作为输入，以 `C-DEC` ID 为唯一键；同一 ID 出现超过一次即失败，并报告重复 ID、全部行号及对应章节。  
该唯一性检查应由独立 PR 引入并纳入 CI，避免与本次状态回退混为一项变更。

本附录不改变 §2 的裁定结论。

## Revocation record: field spec

供 Lane A 落盘的撤销登记字段规范：

1. **编号规则**：新 `C-DEC` 编号取现有最大值加一，当前 `C-DEC-011` 后使用 `C-DEC-012`；编号固定三位零填充，全仓唯一。

2. **状态词**：撤销记录自身使用 `DECIDED`，表示撤销动作已作出；被撤销对象 `C-DEC-008` 的目标状态改为 `CANDIDATE`。不使用 `TO_VALIDATE`，因为该状态表示能力待验证，登记册已在 `C-DEC-011` 的 FTS5 条目中使用，不能代替基线状态。

3. **登记正文必须包含以下三句，逐字粘贴：**
   - `本记录撤销 C-DEC-008（BMCP 1.2.17 是 Phase 1 唯一 DECIDED 协议基线）的 DECIDED 状态。`
   - `撤销后，C-DEC-008 的目标状态为 CANDIDATE；四份 protocol-index 与 decision-register 必须保持同一状态口径。`
   - `撤销依据为 ADR commit:9d1a03d9f20f08d79edb706a6bf2b00e1d04fd32 的 §2.0 元数据自证冲突及 §2.3 裁定。`

4. **证据锚格式**：统一使用 `commit:<40hex>#<hunk> · <path>:<line>`。本次登记使用以下两行锚：
   - `commit:113b3885ac0f1a06a234a8785a64090c7400e553#@@ -200,19 +200,19 @@ · 08-bmcp-protocol/protocol-index.md:203`；`commit:113b3885ac0f1a06a234a8785a64090c7400e553#@@ -196,7 +196,7 @@; @@ -216,6 +216,8 @@ · 08-bmcp-protocol/protocol-index.zh-CN.md:199`。
   - `commit:9d1a03d9f20f08d79edb706a6bf2b00e1d04fd32#§2.3 · 14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md:§2.3`。

5. **是否同步 `decision-register.en.md`：是。** 英文登记册当前同样是 16 行决策行、存在 `C-DEC-007`…`C-DEC-011` 重复，且 `C-DEC-011` 位于 `:211`；必须同步撤销记录，避免两份登记册状态分叉。

6. `decision-register` 没有任何脚本读取（`git grep -l decision-register origin/main -- scripts` 为空），因此该撤销记录不会被门禁强制，必须依靠人工复核；这正是要求独立修复单引入唯一性与锚点检查的原因。

本记录不改变 §2 的裁定结论，只把结论落成可登记的撤销条目。
