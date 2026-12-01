---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "SESSION_OWNER ruling, round 60, 2026-11-29, chatgpt-session-ops account acct6 reply reply-6b08f751-171718.md, Q3(a): authorized as a no-AID governance design document; body produced by ChatGPT, not edited by the executor"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - work-item-id
      - claim-ownership
      - required-check-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
---

# Work Item ID 双 claim 系统所有权与一致性协议 v1

规范状态：SESSION_OWNER_ACCEPTED / 设计裁定稿 · 版本：1.0 · 日期：2026-11-29

## 0. 规范目的与适用范围

本规范解决 `oahcom/AiMemoryBrainArchitecture` 中 Work Item ID 的双 claim 系统所有权、并发分配、部分成功、历史残留和 required check 一致性问题。

本规范适用于：

- `refs/heads/work-item-claims`：系统 A；
- `refs/heads/aid-claims/<AID>`：系统 B；
- `scripts/ci/claim_work_item.py`；
- `scripts/ci/claim_work_item_id.py`；
- `scripts/ci/check_work_item_uniqueness.py`；
- `scripts/ci/check_work_item_claims.py`；
- GOV-DOC-002 内嵌的 Work Item ID uniqueness 检查；
- 所有消费 Work Item ID claim 状态的 required checks。

本规范的核心裁定是：

> **系统 A 是 Work Item ID 唯一权威所有权记录。系统 B 不再拥有独立分配、独立占号或独立授予所有权的权力。系统 B 的现有记录作为历史兼容证据保留；系统 B 的 required check 改为验证系统 A 的权威所有权结果，不再以 B ref 是否存在作为所有权成立条件。**

本规范是协议设计，不代表相关代码、工作流或门禁已经修改，也不代表已经完成部署。

---

# 第一章：权威来源与所有权契约

## R1 — 唯一权威来源

1. `refs/heads/work-item-claims` 是 Work Item ID 的唯一权威所有权来源。
2. `14-ai-development/work-items/registry/work-item-claims.yaml` 是系统 A 的权威记录文件。
3. 系统 A 的记录通过 `claim_work_item.py` 的非强制 push CAS 写入。
4. 系统 B 的 `refs/heads/aid-claims/<AID>` 不再是独立权威来源，不得独立授予、转让或撤销 Work Item ID 所有权。
5. 系统 B 已有记录是历史 claim 证据，不因本规范而删除、覆盖、释放或转让。
6. 新协议生效后，系统 B 不再执行独立的新 ID claim 写入。原系统 B required check 保留其 required check 身份，但其判定逻辑必须改为调用统一的权威所有权判定器，读取系统 A。
7. 所有 required checks 对同一候选 Work Item ID、同一 PR、同一 repository、同一权威 ledger SHA，必须得到相同的所有权结论。

**冲突判定规则：**

```text
当系统 A 与系统 B 的记录对同一 Work Item ID 给出不同归属、
不同状态或不同所有权结论时，以系统 A 的有效权威记录为准。

系统 B 的冲突记录不得覆盖、推翻或补足系统 A 的所有权。
系统 B 的记录不得单独使任何 PR 获得 Work Item ID 所有权。

系统 A 不存在有效权威记录时，系统 B 的记录不得被提升为
系统 A 的 claim，也不得被自动转录为某个 PR 的所有权。
该 ID 进入 LEGACY_QUARANTINED，直到经过单独审计和明确裁定。
```

### R1.1 — 选择系统 A 的理由

系统 A 当前具备：

- 明确的 `repository`；
- 明确的 `pull_request`；
- 明确的 `owner_work_item`；
- `CLAIMED` / `MERGED` 状态；
- CAS 并发写入；
- `LOST_THE_RACE` 失败语义；
- claim history；
- 已有的同 PR、同 repository 所有权判定基础。

系统 B 当前 writer 恒写：

```yaml
claim:
  pull_request_number: null
```

这使系统 B 的记录无法独立证明其属于哪个 PR。其 create-only ref 只能证明某个 ID 对应的 ref 已被创建，不能证明当前 PR 是该 ID 的合法所有者。

因此，系统 B 不能继续与系统 A 并列授予所有权。

## R2 — 唯一所有权定义

对 Work Item ID `I`、PR `P`、repository `R`、权威 ledger snapshot `L`，定义：

```text
Owns(I, P, R, L)
```

其成立的充分必要条件为：

1. `L` 是成功读取且完整解析的系统 A 权威 ledger；
2. `I` 在 `L` 中恰好有一条有效记录；
3. 记录的 `work_item_id` 精确等于 `I`；
4. 记录的 `status` 为 `CLAIMED` 或 `MERGED`；
5. 记录的 `repository` 与 `R` 规范化后完全相同；
6. 记录的 `pull_request` 是非空正整数，且等于 `P`；
7. 记录的 `owner_work_item` 精确等于 `I`；
8. ledger 中不存在同 ID 的重复或相互矛盾记录；
9. ledger snapshot 的读取、解析和完整性检查均成功。

只有以上条件全部成立，才允许返回 `OWNED_BY_THIS_PR`。

形式化伪代码：

```text
Owns(I, P, R, L) :=
    Complete(L)
    AND Count(records(L), work_item_id == I) == 1
    AND record(I).status IN {"CLAIMED", "MERGED"}
    AND record(I).repository == NormalizeRepository(R)
    AND record(I).pull_request IS INTEGER
    AND record(I).pull_request > 0
    AND record(I).pull_request == P
    AND record(I).owner_work_item == I
    AND NOT ConflictingDuplicate(I, L)
```

任何条件无法验证时，不得返回 `OWNED_BY_THIS_PR`。

## R3 — `pull_request: null` 的明确语义

`pull_request: null` 表示：

```text
该记录没有绑定到任何 PR。
该记录不属于任何 PR。
该记录不能使任何 PR 的 claim ownership check 通过。
该记录仍然占用该 Work Item ID，除非存在独立授权的终态处置。
```

因此：

| 记录状态 | `pull_request` | 对 PR 的归属判定 | 是否阻止其他 PR |
|---|---:|---|---|
| CLAIMED | 当前 PR 编号 | 当前 PR 可以通过其他条件后认领 | 是 |
| CLAIMED | 其他 PR 编号 | 当前 PR 不拥有 | 是 |
| CLAIMED | null | 没有 PR 拥有 | 是 |
| MERGED | 原 PR 编号 | 原 PR 是历史所有者 | 是 |
| ABANDONED | 任意 | 不授予任何 PR 所有权 | 是，墓碑 |
| 其他状态 | 任意 | 按状态机处理 | 不得自行推断 |

**禁止把 null 解释为通配符、当前 PR、调用者 PR 或可自动绑定状态。**

## R4 — `source_branch` 不构成所有权证据

系统 B 的：

```yaml
claim:
  source_branch: ...
```

仅是来源线索，不是所有权证明。

禁止使用以下推理：

```text
source_branch 名称包含 AID
=> claim 属于当前 PR

source_branch 对应某个 PR
=> claim 属于该 PR

source_branch 与当前分支同名
=> claim 属于当前 PR
```

原因是分支可被复用、重命名、删除、由其他 PR 引用，且分支名称不是不可变的 PR 所有权绑定。

`source_branch` 只允许出现在审计记录和历史调查中，不得参与 `Owns()` 的 true 判定。

## R4.1 — PR_BOUND 绑定的 Issue 关联与分支否定校验（事件 schema v2）

`refs/heads/aid-claim-events/<AID>/<event_id>` 上的 `PR_BOUND` 事件是 PR 绑定的唯一凭据。`schema_version: 2` 的事件在 v1 的七个必填字段之外再记录两个身份字段，并服从两条否定校验：

| 字段 | 写入侧 `bind_claim_to_pull_request.py` | 检查侧 `check_work_item_uniqueness.py` |
|---|---|---|
| `issue_number` | 从 claim 记录读出。claim 有号时必须与 `--issue` 相同，且必须是目标 PR 的真实 closing issue reference（GraphQL `closingIssuesReferences`）；claim 为 `null` 时禁止凭空补号 | 必须与 claim 记录的 `issue_number` 相等。claim 有号而事件无号 → 不授权；claim 无号而事件有号 → 不授权 |
| `source_branch` | 必须等于 PR 实际 head ref（GraphQL `headRefName`）；不等 → `BRANCH_MISMATCH`，拒绝绑定 | 必须等于 claim 记录的 `source_branch`；不等 → 不授权 |

两条都是**否定校验**：只能否决绑定，不能单独构成授权。授权仍要求恰好一个 `PR_BOUND` 事件同时匹配 `work_item_id`、`related_pr`、`claim_ref_sha`（见 R4：分支同名不是 PR 身份证明）。writer 在发布任何 blob / tree / commit / ref 之前完成全部校验，被拒绝时不产生任何写入。

### R4.1.1 — 兼容规则

`PR_BOUND` 是 append-only 的授权凭据：一旦某次合入依赖它，事后收紧 schema 不能把它追溯成未授权。因此：

- `schema_version: 1` 事件**不宣告** `issue_number` 与 `source_branch`，因此不存在可比对的矛盾。它们继续按 v1 契约授权，两条否定校验只作用于 v2 事件。这是按版本分派，而不是按字段缺失与否猜测。
- `schema_version: 2` 是新事件的契约；v2 事件缺任一字段属于 malformed（`CLAIM_EVENT_INVALID`），不按 legacy 处理。
- writer 只发布 v2 事件，不存在新增 v1 事件的正规路径。

2026-12-01 对 main 的盘点（`refs/heads/aid-claim-events/*`）共 12 条 `PR_BOUND`，全部为 v1：`AID-2026-448 → #1795`、`AID-2026-465 → #1844`、`AID-2026-466 → #1881`、`AID-2026-477 → #1895`、`AID-2026-478 → #1896`、`AID-2026-488 → #1907`、`AID-2026-489 → #1902`、`AID-2026-493 → #1908`、`AID-2026-494 → #1912`、`AID-2026-522 → #1864`、`AID-2026-540 → #1882`、`AID-2026-546 → #1893`。

决定兼容规则的正是 `AID-2026-466`：它的 claim 记录 `issue_number: 1701`，而绑它的 v1 事件没有任何 `issue_number`。若把「claim 有号 → 事件必须同号」无条件施加到 v1 事件，这条已经决定合入 #1881 的绑定会被追溯撤销。因此规则是：**「claim 有号时事件必须携带且匹配」只适用于 v2 事件**；对 v1 事件，缺失即「未宣告」，不与 claim 比对。

残留：`--issue` 之前创建的 claim 记录 `issue_number: null` 且不可改写，其绑定只能记录 `issue_number: null`，没有可验证的 Issue 关联；新建 claim 应带 `--issue`。

## R5 — `manifest_path` 不构成所有权证据

系统 B 的：

```yaml
target:
  manifest_path: ...
```

仅表示 claim 创建时声明的目标路径。

它不证明：

- manifest 是由谁创建的；
- manifest 当前属于哪个 PR；
- 当前 PR 有权使用该 ID；
- claim 的 PR 绑定已完成。

因此 `manifest_path` 不得参与 `Owns()` 的 true 判定。

## R6 — 同一 ID 的唯一性与拒绝规则

一个 Work Item ID 在系统 A 中最多只能存在一条权威记录。

以下情况均不得被判定为可分配：

- ID 已存在于 `CLAIMED`；
- ID 已存在于 `MERGED`；
- ID 已存在于 `ABANDONED`；
- ID 已存在于无 PR 绑定的 `CLAIMED` 记录；
- ID 存在重复记录；
- ledger 不完整或无法解析；
- ID 被历史系统 B ref 占用，但尚未完成历史归属审计。

对于重复、损坏、缺失或无法解释的记录，判定为 `UNRESOLVED` 或 `LEGACY_QUARANTINED`，不得自动选一条记录作为胜者。

---

# 第二章：双门禁统一判定

## R7 — 唯一判定器

必须建立一个唯一的 Work Item ID claim 判定实现，供所有相关门禁调用。

逻辑名称：

```text
evaluate_work_item_id_ownership
```

它是规范中的逻辑接口名称，不表示当前仓库已经存在同名函数。

输入：

```text
work_item_id
candidate_repository
candidate_pull_request
candidate_manifest_path
authoritative_ledger_snapshot
legacy_aid_claim_evidence
```

输出必须属于以下枚举之一：

```text
OWNED_BY_THIS_PR
OWNED_BY_OTHER_PR
UNBOUND_CLAIM
UNCLAIMED
LEGACY_QUARANTINED
LEDGER_INCOMPLETE
CONFLICT
INVALID
```

输出必须包含：

```text
work_item_id
candidate_repository
candidate_pull_request
authoritative_ledger_sha
decision
reason_code
evidence_refs
```

如果读取不到 ledger SHA，填写：

```text
authoritative_ledger_sha: NOT_RECORDED
```

不得虚构 snapshot SHA。

## R8 — 两个 required check 必须共享同一判定

以下两个 required check：

- `Work-item claim uniqueness`
- `Work item ID claim`

必须调用同一判定器，或消费同一判定结果 artifact。

GOV-DOC-002 内嵌的 Work Item ID uniqueness 检查也必须调用同一判定器。

禁止三个位置各自实现不同的 ID 所有权规则。

三个检查必须在输出中报告：

```text
decision
reason_code
authoritative_ledger_sha
work_item_id
candidate_pull_request
```

在同一 commit、同一 ledger snapshot 和相同输入条件下，三个检查的决策必须相同。

## R9 — Required check 结果映射

| 判定结果 | Required check 结果 | 含义 |
|---|---|---|
| OWNED_BY_THIS_PR | success | 权威记录证明属于当前 PR |
| OWNED_BY_OTHER_PR | failure | ID 已属于其他 PR |
| UNBOUND_CLAIM | failure | ID 已占用，但未绑定 PR |
| UNCLAIMED | failure | 当前没有有效 claim |
| LEGACY_QUARANTINED | failure | 历史记录未完成归属审计 |
| LEDGER_INCOMPLETE | failure | 无法取得完整权威记录 |
| CONFLICT | failure | 存在重复或互相矛盾记录 |
| INVALID | failure | 输入格式或声明不合法 |

`LEDGER_INCOMPLETE`、`CONFLICT` 和 `LEGACY_QUARANTINED` 不得降级为 warning，也不得因旧 baseline 而通过。

## R10 — 系统 B required check 的迁移语义

系统 B required check 在协议迁移完成后继续存在，但名称不再代表独立占号行为。

其语义变为：

> 验证当前 PR 是否拥有系统 A 中唯一、完整、有效、同 repository 且同 PR 绑定的 Work Item ID 权威记录。

它不得再仅凭：

```text
refs/heads/aid-claims/<AID> exists
```

返回 success。

系统 B 的旧 ref 只用于：

1. 历史冲突识别；
2. 迁移审计；
3. 防止旧 writer 被误认为已取得新协议下的权威所有权；
4. 记录不可变历史证据。

---

# 第三章：部分成功、孤儿 claim 与禁止操作

## R11 — 新协议下的写入原则

新协议不再采用：

```text
先写 A，再写 B
```

或：

```text
先写 B，再写 A
```

作为双权威系统的两阶段分配。

**新协议只允许向系统 A 写入新的权威 claim。系统 B 不再执行新 claim 写入。**

这不是宣称两个独立写操作已经原子化，而是通过取消系统 B 的独立所有权写入，从协议上消除跨系统双写。

系统 B 的历史 ref 不删除、不转让、不重写。

## R12 — 部分成功的处理

### R12.1 — 系统 A 成功，旧系统 B 没有对应 ref

在新协议中，这是正常状态，不是部分成功。

```text
A = CLAIMED and bound to current PR
B = no new ref required
```

判定：

```text
OWNED_BY_THIS_PR
```

条件是 R2 全部满足，且 R7 判定器及 required check 已完成新协议迁移。

在迁移完成之前，旧版系统 B required check 仍可能要求 B ref；因此不能提前宣布该状态可通过现有门禁。

### R12.2 — 系统 A 成功，旧系统 B 存在其他来源的 ref

系统 A 的所有权仍以 A 为准，但 B ref 作为历史冲突证据记录。

若 B ref 与 A 的 PR 归属不一致：

```text
joint_state = LEGACY_SPLIT
```

该 ID 不得用于新 PR，也不得自动改写 B ref。

若 B ref 的来源无法确定：

```text
joint_state = LEGACY_UNVERIFIED
```

该 ID 保持隔离，直至历史审计结束。

### R12.3 — 系统 A 写入失败

- `REFUSED`：该 ID 已被占用，不得重写。
- `LOST_THE_RACE`：必须读取最新 ledger，重新判定，不得使用旧 snapshot 直接重试。
- `INCOMPLETE`：停止，不得猜测 ID 是否空闲。
- `CONFIGURATION`：停止，修复配置必须经过单独授权。

## R13 — 禁止的补偿操作

任何执行者不得因为 claim 部分成功或门禁失败而自行：

1. 删除 `refs/heads/aid-claims/<AID>`；
2. 删除或覆盖系统 A 中既有记录；
3. 将记录改为 `ABANDONED`；
4. 将系统 A 的 `pull_request` 从一个 PR 改为另一个 PR；
5. 将系统 B 的 `pull_request_number` 手工填成某个 PR；
6. 把 `source_branch` 改成当前分支以制造归属；
7. 把 `manifest_path` 改成当前 manifest 以制造归属；
8. force-push claim ref；
9. 将失败 claim 解释为自动释放；
10. 将另一执行者的 claim 转让给当前 PR。

上述操作需要新的、明确的治理协议和独立授权；本规范不授予此类权限。

## R14 — 允许的操作

允许：

- 读取两个 claim 系统；
- 保存完整的读前、读后 ref SHA；
- 执行系统 A 的 dry-run；
- 对系统 A 执行已有 CAS claim writer；
- 在 `LOST_THE_RACE` 后重新读取 ledger；
- 对未占用 candidate 重新进行完整预检；
- 把冲突 ID 标记为 `LEGACY_QUARANTINED`；
- 在 PR body 中披露孤儿 claim；
- 在审计文档中记录 claim 状态及证据；
- 由经过独立授权的新实现迁移 required check 语义。

## R15 — 孤儿 claim 的固定声明格式

当系统 A 或系统 B 中出现无法与当前 PR 形成完整有效所有权的残留时，必须使用以下声明结构：

```yaml
claim_disposition:
  work_item_id: AID-YYYY-NNN
  protocol_version: 1
  state: ORPHAN
  authoritative_system: A
  system_a:
    ref: refs/heads/work-item-claims
    ledger_sha: NOT_RECORDED
    status: NOT_RECORDED
    pull_request: NOT_RECORDED
  system_b:
    ref: refs/heads/aid-claims/AID-YYYY-NNN
    claim_commit: NOT_RECORDED
    pull_request_number: NOT_RECORDED
    source_branch: NOT_RECORDED
  current_pr: NOT_RECORDED
  reason: NOT_RECORDED
  disposition:
    deleted: false
    released: false
    transferred: false
    abandoned: false
  resolution_status: UNRESOLVED
```

实际记录时，已知事实必须替换 `NOT_RECORDED`；未知事实必须保留 `NOT_RECORDED`。

不得通过猜测 PR 编号、source branch 或 ledger SHA 填充字段。

PR body 中对应的固定标题：

```markdown
### Work Item ID claim disposition
```

---

# 第四章：取号协议

## R16 — 新协议生效前禁止分配新 ID

在以下条件全部满足之前，**不得恢复新的 Work Item ID 分配**：

1. 系统 A 被正式确定为唯一权威来源；
2. 系统 B 独立 writer 已停止产生新的权威 claim；
3. 系统 B required check 已迁移为 R7/R8 规定的统一判定；
4. GOV-DOC-002 已迁移为同一判定器；
5. 新旧 claim 记录的历史迁移清单已经形成；
6. 相关离线并发测试通过；
7. main 上实际 required checks 验证通过；
8. SESSION_OWNER 对迁移后的确切 commit SHA 作出接受裁定。

仅提交规范文档不满足以上条件。

## R17 — 新协议下的合法取号顺序

协议生效后，每次取号必须严格按以下顺序执行。

### 步骤 1：确认 PR 载体

必须先有一个 Draft PR，且满足：

- PR 属于 `oahcom/AiMemoryBrainArchitecture`；
- target branch 为 `main`；
- PR head SHA 已记录；
- PR body 明确标记当前 ID 状态为 `UNRESOLVED`；
- manifest 不得宣称尚未取得的 ID 已经有效 claim。

没有真实 PR 编号时，不得填入虚构编号。

### 步骤 2：读取权威 ledger

读取：

```text
refs/heads/work-item-claims
```

保存：

```text
ledger_ref_before
ledger_commit_sha
ledger_blob_sha
record_count
duplicate_count
max_work_item_number
```

任何一项无法确认：

```text
STOP: LEDGER_INCOMPLETE
```

### 步骤 3：读取历史系统 B 冲突索引

读取：

```text
refs/heads/aid-claims/*
```

对目标 ID 检查：

- 是否已有 ref；
- ref 指向的 commit SHA；
- 对应 record 是否可读取；
- 其 provenance 是否可确认；
- 是否存在与系统 A 冲突的历史归属。

有历史 B ref 而无法证明它只是当前系统 A claim 的兼容证据时：

```text
candidate_state = LEGACY_QUARANTINED
```

跳过该 ID，不得尝试覆盖。

### 步骤 4：选择 candidate

candidate 只从系统 A 的最新权威 ledger 中选择。

```text
candidate = next available ID according to the approved registry policy
```

在当前协议 v1 中，注册表编号策略必须保持连续性；不允许通过人为 OFFSET 跳号解决并发。

多个执行者选择同一个 candidate 是允许的，因为唯一写入权由系统 A CAS 决定。

### 步骤 5：执行系统 A dry-run

必须把真实 PR 编号传给 writer：

```powershell
python scripts/ci/claim_work_item.py `
  --id <CANDIDATE> `
  --repository oahcom/AiMemoryBrainArchitecture `
  --pull-request <PR_NUMBER> `
  --expires-days 14 `
  --ref refs/heads/work-item-claims `
  --base-commit <FRESH_LEDGER_SHA> `
  --dry-run
```

dry-run 结果必须与预期的：

- candidate；
- repository；
- PR；
- owner_work_item；
- reservation ref；
- expiry；

完全一致。

否则停止。

### 步骤 6：执行系统 A CAS 写入

只有 dry-run 通过后，才允许执行相同命令并去掉 `--dry-run`。

成功条件：

```text
exit code = 0
status = CLAIMED
repository = expected repository
pull_request = expected PR
owner_work_item = candidate
```

记录写入前后 ref SHA 和 claim commit SHA。

### 步骤 7：CAS 失败分支

| Writer 结果 | 动作 |
|---|---|
| `CLAIMED` / exit 0 | 进入步骤 8 |
| `REFUSED` / exit 1 | 重新读取 ledger，记录 candidate 已占用 |
| `INCOMPLETE` / exit 2 | 停止整次分配 |
| `LOST_THE_RACE` / exit 3 | 重新读取最新 ledger，重新选择 candidate |
| `CONFIGURATION` / exit 4 | 停止整次分配 |

同一轮最多允许 3 次实际 CAS 写入尝试。

dry-run 不计入实际 CAS 尝试，但不得通过重复 dry-run 隐藏 ledger 不完整或状态漂移。

三次实际尝试均未成功：

```text
STOP: CLAIM_RETRY_BUDGET_EXHAUSTED
```

不得自动扩大 OFFSET、指定更大的号码或绕过 registry。

### 步骤 8：绑定载体

系统 A 成功后：

1. 使用真实 candidate 更新 manifest；
2. 更新 INDEX；
3. 更新 prompt；
4. 更新 session evidence；
5. 更新 PR body；
6. 保持所有路径和 ID 一致；
7. 保持 Draft；
8. 不得修改系统 A claim 记录以匹配错误的 manifest。

### 步骤 9：重新运行统一判定

三个门禁必须对同一 ledger SHA 和 PR head 得到：

```text
OWNED_BY_THIS_PR
```

且输出中的：

```text
work_item_id
candidate_repository
candidate_pull_request
authoritative_ledger_sha
```

必须一致。

### 步骤 10：留存证据

必须保存：

- 两个 claim namespace 的 preflight 结果；
- A ledger 读前 ref SHA；
- A ledger 写后 ref SHA；
- 新增 claim 完整记录；
- writer stdout；
- writer stderr；
- exit code；
- PR 编号；
- PR head SHA；
- manifest 和 INDEX 的最终 blob SHA；
- 三个 required checks 的 run ID、URL、head SHA、conclusion；
- 统一判定器的 decision 和 reason code。

缺任一必要证据，不得宣布取号成功。

## R18 — 不再允许系统 B 独立抢号

新协议生效后：

```text
claim_work_item_id.py claim
```

不得继续作为独立 ID allocator 使用。

该命令必须被禁用、改为拒绝新 claim，或迁移为只读兼容命令。具体实现方式属于新工作项，不由本规范直接修改代码。

系统 B 的旧 ref 保持不可变。

## R19 — 为什么不采用 pending 双写

本规范不采用：

```text
A = PENDING
B = PENDING
A = CLAIMED
B = CLAIMED
```

作为跨系统事务替代方案。

原因：

1. A、B 没有共同事务协调器；
2. pending 状态本身不能保证两个系统同时成功；
3. 进程中断仍可能留下半完成状态；
4. 两个 ref 的 CAS 仍然是两个独立提交；
5. 没有一个全局 commit 能原子地提交两个 ref；
6. 引入 pending 后还必须解决租约、超时、恢复、所有者确认和补偿权限。

因此，v1 选择消除第二个独立写入者，而不是把两个独立写操作包装成伪原子事务。

---

# 第五章：联合状态机

## R20 — 状态定义

联合状态由系统 A 权威状态、系统 B 历史状态和当前 PR 所有权判定共同决定。

| 联合状态 | 条件 | 可执行动作 | 禁止动作 |
|---|---|---|---|
| `UNCLAIMED` | A 无记录，B 无历史冲突 | 可按 R17 申请 | 未预检就写入 |
| `A_CLAIMED` | A 有效绑定当前 PR | 更新载体、运行统一门禁 | 独立创建 B claim |
| `A_OWNED_B_LEGACY` | A 属于当前 PR，B 有兼容历史记录且无已知冲突 | 保留 B，审计 | 覆盖 B |
| `A_OWNED_B_CONFLICT` | A 属于当前 PR，B 指向其他来源 | 隔离、披露、审计 | 把 B 转让给当前 PR |
| `B_ONLY` | B 有 ref，A 无权威记录 | `LEGACY_QUARANTINED` | 自动导入为 A claim |
| `UNBOUND_CLAIM` | A 为 CLAIMED，但 `pull_request=null` | 保留、审计 | 自动绑定 PR |
| `OWNED_BY_OTHER_PR` | A 绑定其他 PR | 拒绝当前 PR | 改写 pull_request |
| `REFUSED` | writer 发现已占用 | 换回最新 ledger 重新判断 | 覆盖既有 claim |
| `LOST` | CAS 非 fast-forward | 读取最新 ledger | 用旧 SHA 重试 |
| `UNRESOLVED` | 必需数据缺失或矛盾 | 停止、记录 | 通过门禁 |
| `ORPHAN` | 一套系统成功，另一套历史记录不能与其关联 | 保留、披露 | 删除或转让 |
| `SPLIT` | A、B 指向不同 PR 或不同来源 | 隔离、调查 | 自动选择一方改写 |
| `LEGACY_QUARANTINED` | B-only 或历史归属不明 | 保留并禁止分配 | 作为空闲 ID 重用 |
| `MERGED` | A 已记录对应 PR 合并 | 只读历史所有权 | 再分配 |
| `ABANDONED` | 有正式授权的历史墓碑 | 只读、永久阻止重用 | 复用 ID |

## R21 — `ORPHAN` 和 `SPLIT` 不自动过期

`ORPHAN`、`SPLIT` 和 `LEGACY_QUARANTINED` 不得因 `expires_at` 到期而自动释放。

`expires_at` 是原始 claim 的记录字段，不是跨系统释放授权。

## R22 — 状态转移限制

允许：

```text
UNCLAIMED -> A_CLAIMED
UNCLAIMED -> LOST -> UNCLAIMED
UNCLAIMED -> REFUSED -> UNCLAIMED
A_CLAIMED -> MERGED
B_ONLY -> LEGACY_QUARANTINED
A_CLAIMED + conflicting B -> A_OWNED_B_CONFLICT
```

禁止自动转移：

```text
SPLIT -> A_CLAIMED
ORPHAN -> UNCLAIMED
LEGACY_QUARANTINED -> UNCLAIMED
UNBOUND_CLAIM -> A_CLAIMED
OWNED_BY_OTHER_PR -> A_CLAIMED
ABANDONED -> UNCLAIMED
```

上述禁止状态如需迁移，必须由独立、明确的治理授权处理。

---

# 第六章：离线并发验收标准

## R23 — 测试总要求

实现本规范的工作项必须增加确定性的离线测试。

测试不得：

- 访问 GitHub；
- 访问公共网络；
- 使用真实 PAT；
- 修改远程 claim refs；
- 删除历史 claim；
- 依赖实际 CI 当前状态；
- 依赖真实时间竞争。

并发测试使用临时 bare repositories、可控 fake writer、屏障同步和可重复调度。

每项测试必须同时断言：

1. 最终权威 ledger 状态；
2. 是否产生第二条 claim；
3. 是否出现错误的 PR 所有权；
4. 是否留下可解释的残留；
5. 门禁输出是否符合统一判定；
6. 是否发生未经授权的删除或覆盖。

## R24 — 最少 12 个离线测试

### T01 — 两个执行者竞争同一 ID

| 项目 | 内容 |
|---|---|
| 初始状态 | A、B 均无该 ID |
| 并发动作 | PR-A、PR-B 同时对 A 执行 CAS claim |
| 期望结局 | 只有一个 CAS 成功 |
| 期望残留 | A 中只有一个 CLAIMED 记录 |
| 断言 | loser 返回 LOST_THE_RACE 或 REFUSED |
| 门禁 | 赢家 OWNED_BY_THIS_PR；输家 OWNED_BY_OTHER_PR |

### T02 — A 成功后执行者中断

| 项目 | 内容 |
|---|---|
| 初始状态 | A、B 均无该 ID |
| 并发动作 | A claim 成功后模拟进程中断 |
| 期望结局 | A 记录保留，B 无新 ref |
| 期望残留 | A_CLAIMED |
| 断言 | 不发生自动释放 |
| 门禁 | 新协议下统一判定可证明当前 PR 所有权 |

### T03 — 旧系统 B ref 先被创建

| 项目 | 内容 |
|---|---|
| 初始状态 | A 无记录 |
| 并发动作 | 模拟旧 writer 创建 B ref，然后新 writer 申请同 ID |
| 期望结局 | candidate 被隔离 |
| 期望残留 | B_ONLY / LEGACY_QUARANTINED |
| 断言 | 不创建 A claim，不覆盖 B |
| 门禁 | LEGACY_QUARANTINED 必须 failure |

### T04 — A 记录绑定 PR-A，PR-B 尝试使用

| 项目 | 内容 |
|---|---|
| 初始状态 | A 为 CLAIMED，绑定 PR-A |
| 并发动作 | PR-B 引入同一个 ID |
| 期望结局 | PR-B 被拒绝 |
| 期望残留 | A 记录不变 |
| 断言 | pull_request 不得被改写 |
| 门禁 | PR-A success；PR-B failure |

### T05 — `pull_request: null`

| 项目 | 内容 |
|---|---|
| 初始状态 | A 为 CLAIMED，pull_request 为 null |
| 并发动作 | PR-A、PR-B 同时引入该 ID |
| 期望结局 | 两者均不拥有 |
| 期望残留 | UNBOUND_CLAIM |
| 断言 | null 不被解释为通配符 |
| 门禁 | 两个 PR 均 failure |

### T06 — B-only 历史 claim

| 项目 | 内容 |
|---|---|
| 初始状态 | A 无记录，B 有旧 ref |
| 并发动作 | PR-A 申请该 ID |
| 期望结局 | ID 隔离 |
| 期望残留 | LEGACY_QUARANTINED |
| 断言 | 不自动把 B record 导入 A |
| 门禁 | failure，reason 为 LEGACY_QUARANTINED |

### T07 — A/B 历史归属冲突

| 项目 | 内容 |
|---|---|
| 初始状态 | A 绑定 PR-A，B 来源指向 PR-B |
| 并发动作 | PR-A 与 PR-B 同时检查 |
| 期望结局 | A 是唯一权威；B 冲突被披露 |
| 期望残留 | A_OWNED_B_CONFLICT |
| 断言 | 不覆盖 B，不转让 claim |
| 门禁 | PR-A 根据 A 通过；PR-B failure |

### T08 — CAS LOST_THE_RACE 后重新读取

| 项目 | 内容 |
|---|---|
| 初始状态 | A ledger SHA 为 L0 |
| 并发动作 | 另一个 writer 先更新 ledger；当前 writer 用 L0 写入 |
| 期望结局 | 当前 writer 得到 LOST_THE_RACE |
| 期望残留 | 新 ledger L1 保持完整 |
| 断言 | 当前 writer 必须读取 L1，不得直接重放 L0 |
| 门禁 | 在新 snapshot 上重新计算 ownership |

### T09 — ledger 不完整

| 项目 | 内容 |
|---|---|
| 初始状态 | ledger YAML 损坏或记录截断 |
| 并发动作 | PR-A 检查 claim |
| 期望结局 | LEDGER_INCOMPLETE |
| 期望残留 | 原 ledger 不变 |
| 断言 | 不将 parse failure 当作未占用 |
| 门禁 | failure，不能 baseline-suppress |

### T10 — 重复 ID 记录

| 项目 | 内容 |
|---|---|
| 初始状态 | A 中存在两个同 ID 记录 |
| 并发动作 | PR-A、PR-B 检查 |
| 期望结局 | CONFLICT |
| 期望残留 | 两条记录原样保留 |
| 断言 | 不自动选择较新或较早记录 |
| 门禁 | 两个 PR 均 failure |

### T11 — 三个门禁同一 snapshot

| 项目 | 内容 |
|---|---|
| 初始状态 | A 中一个有效 PR-A claim，B 存在历史 ref |
| 并发动作 | 三个 required check 使用相同输入和 ledger SHA |
| 期望结局 | 三者返回相同 decision 和 reason code |
| 期望残留 | 无写入 |
| 断言 | 三个检查输出完全一致 |
| 门禁 | 三个 checks 均 success 或均 failure，不得相反 |

### T12 — 系统 B 旧 writer 被禁用

| 项目 | 内容 |
|---|---|
| 初始状态 | 新协议已部署 |
| 并发动作 | 模拟调用旧 `claim_work_item_id.py claim` |
| 期望结局 | 明确拒绝新 claim |
| 期望残留 | A、B 均不改变 |
| 断言 | 不产生新的 B ref |
| 门禁 | 不得因旧 writer 返回成功而使任何 PR 通过 |

## R25 — 测试通过条件

12 项全部通过才允许提出协议实施验收。

任何测试出现：

- 两个 PR 同时获得 OWNED；
- `pull_request: null` 使 PR 通过；
- B-only 记录使 PR 通过；
- 三个门禁对相同输入得出相反结论；
- 无法读取 ledger 时被当作空闲；
- 旧 writer 在新协议下仍能创建 B ref；

均判定为：

```text
PROTOCOL_V1_REJECTED
```

不得通过调整 fixture 或屏蔽失败断言使其通过。

---

# 第七章：迁移与恢复

## R26 — 既有 409 残留

根据本轮共享事实：

```text
AID-2026-409:
  system A:
    status: CLAIMED
    pull_request: 1661
  system B:
    ref created for PR #1633
```

新协议下标记为：

```text
joint_state: A_OWNED_B_CONFLICT
authoritative_owner: PR #1661
legacy_conflict: PR #1633
resolution_status: UNRESOLVED
```

系统 A 是唯一权威来源；系统 B ref 作为历史冲突保留。

**不删除、不转让、不释放、不改写、不设 ABANDONED。**

本条是对已报告事实的协议归类，不代表独立读取或验证了两个远程 ref。

## R27 — 既有 412 残留

根据本轮共享事实：

```text
AID-2026-412:
  system B:
    claim_commit: b497b8304fe65a7e341f7c32795a1eb358d697d0
    source: this execution's branch
  system A:
    status: CLAIMED
    pull_request: 1663
```

新协议下标记为：

```text
joint_state: A_OWNED_B_CONFLICT
authoritative_owner: PR #1663
legacy_conflict: current execution's B ref
resolution_status: UNRESOLVED
```

不删除 B ref，不修改 A 的 PR 绑定。

## R28 — 411 与 410 历史状态

对 AID-2026-410 和 AID-2026-411，现有共享事实表明系统 B 由 PR #1633 占用；AID-2026-410 另有系统 A 绑定 PR #1633 的记录。

在取得对应历史 ref 和记录原文之前：

```text
AID-2026-410:
  system B: LEGACY_EVIDENCE_REPORTED
  system A: CLAIMED_BY_PR_1633_REPORTED
  exact cross-system record identity: NOT_RECORDED

AID-2026-411:
  system B: LEGACY_EVIDENCE_REPORTED
  system A: NOT_RECORDED
  exact cross-system record identity: NOT_RECORDED
```

不得把“同一 PR 编号”自动升级成“同一 claim 记录”，也不得据此改写历史。

## R29 — PR #1661 的最小恢复步骤

PR #1661 当前状态按共享事实记录为：

```text
state: OPEN / DRAFT
head: aa26e6e5...
Work Item ID: UNRESOLVED
```

最小恢复顺序：

1. 保持 Draft，不修改为 Ready，不 merge。
2. 保留 body 中的 `Work Item ID: UNRESOLVED`。
3. 保留 409、412 的残留披露。
4. 不把 411 继续描述为有效 claim。
5. 不修改 manifest、INDEX、prompt、session evidence 来制造一个新 ID。
6. 完成 R1–R25 的实现和离线验收。
7. 在 main 部署统一所有权判定器和新 required check 语义。
8. 对当前 candidate 重新执行双系统历史扫描。
9. 按 R17 通过系统 A 获得新的、明确绑定 PR #1661 的权威 claim。
10. 更新 manifest、INDEX、prompt、session evidence 和 PR body。
11. 重新运行三个 required checks。
12. 只有所有必需 gate 都对同一 head 和同一 ledger snapshot 给出成功结论，才允许另行申请 Ready 审查。

任何步骤失败，都保持 `UNRESOLVED` 和 Draft。

---

# 第八章：实施、迁移和授权边界

## R30 — 本规范属于独立治理工作项

本规范要求的实现至少涉及：

```text
scripts/ci/claim_work_item.py
scripts/ci/claim_work_item_id.py
scripts/ci/check_work_item_uniqueness.py
scripts/ci/check_work_item_claims.py
GOV-DOC-002 implementation
shared ownership evaluator
offline concurrency tests
workflow wiring and required-check validation
legacy claim inventory
```

以上路径是设计范围，不是当前已授权修改清单。

该实现必须作为**新的独立治理工作项**处理。

## R31 — 新工作项 ID 的引导限制

当前取号仍处于暂停状态。

因此：

- 本规范不自行分配新 Work Item ID；
- 不指定具体 ID；
- 不使用 OFFSET；
- 不允许先创建系统 B ref 再补系统 A；
- 不允许手工写入系统 A 记录；
- 不允许使用 PR body 中的临时 ID 冒充已取得的 claim。

本规范可以先作为治理设计文本保存，但不能以此宣称已创建有效的实现 Work Item。

在新协议部署前，实施工作项的合法登记路径为：

```text
NOT_ESTABLISHED
```

必须由 SESSION_OWNER 单独批准 bootstrap 登记机制，或者先通过其他已授权且合法的现有治理载体完成协议实现。不得由执行者自行发明第三套 claim 系统。

## R32 — 实施顺序

实施必须按以下顺序：

1. 建立统一所有权判定器及其纯离线测试；
2. 将系统 A 明确设为唯一权威；
3. 将系统 B writer 改为拒绝新 claim；
4. 将系统 B required check 迁移为统一判定器消费者；
5. 将 GOV-DOC-002 uniqueness 检查迁移为同一判定器消费者；
6. 建立历史 B ref 清单和 quarantine 分类；
7. 执行 R24 全部测试；
8. 在 main 上验证所有 required checks；
9. 生成迁移审计报告；
10. 由 SESSION_OWNER 按确切 SHA 验收；
11. 才恢复新 ID 分配。

不允许先恢复取号，再补所有权协议。

## R33 — 迁移不得改变既有治理对象

本规范不授权修改：

- AID-2026-313；
- ops PR #161；
- Issue #1499；
- Issue #1562；
- PR #1661 的 Ready / merge 状态；
- branch protection；
- merge queue；
- 既有 claim 的删除、转让、释放或墓碑状态。

这些对象若需修改，必须另行授权。

---

# 第九章：规范验收与版本管理

## R34 — 协议生效条件

本规范文本被接受，不等于协议已经生效。

协议状态分为：

```text
DRAFT
DESIGN_ACCEPTED
IMPLEMENTATION_IN_PROGRESS
IMPLEMENTATION_VALIDATED
ACTIVE
SUSPENDED
```

本轮状态：

```text
DESIGN_ACCEPTED
```

`ACTIVE` 只能在 R16、R25、R32 全部完成后由 SESSION_OWNER 对确切 main SHA 明确宣布。

## R35 — 版本升级

以下变更必须提升协议版本：

- 更换唯一权威来源；
- 修改 Owns() 充分必要条件；
- 改变 `pull_request: null` 语义；
- 恢复系统 B 独立写入；
- 引入新的 claim 状态；
- 允许删除、转让、释放或 ABANDONED 补偿；
- 修改候选编号分配规则；
- 改变两个 required check 的共享判定契约。

未经版本升级，不得在执行脚本中静默改变这些语义。

---

# 本规范未解决项

以下事项不能在 v1 规范内假装已经解决：

1. **新协议实现工作项的合法登记路径：`NOT_ESTABLISHED`。** 当前双系统取号已暂停，v1 本身不能靠未取得的 ID 自动创建自己的实现工作项。

2. **系统 B 历史 ref 的完整清单：`NOT_RECORDED`。** 目前有部分 ID 的共享事实，但没有本规范可引用的完整 ref inventory、每个 ref 的完整 commit 和 record 原文。

3. **409、412 的历史冲突最终处置：`UNRESOLVED`。** 本规范规定保留和隔离，不授权解决已有冲突。

4. **410、411 的系统 A/B 记录逐条对应关系：`NOT_RECORDED`。** 当前事实不足以证明每个 B ref 与 A ledger record 是同一 claim 生命周期。

5. **系统 B writer 的禁用实现：`NOT_IMPLEMENTED`。** 本规范要求停止独立新 claim，但具体代码修改和防止旧执行者继续调用的部署机制尚未实施。

6. **required check 的实际调用拓扑：`NOT_RECORDED`。** 需要实现审计确认三个检查能否共享一个 evaluator，以及当前工作流如何传递 ledger snapshot。

7. **统一判定器的具体文件路径与 API：`NOT_ASSIGNED`。** 本规范定义了逻辑接口，不虚构已经存在的模块、函数或调用方式。

8. **历史 B ref 的迁移分类数据：`NOT_RECORDED`。** 需要只读扫描和审计输出，不能通过推测 source branch 或 manifest path 自动认领。

9. **系统 A ledger 的损坏恢复和历史重复记录处理：`NOT_SPECIFIED`。** v1 规定 fail-closed，不规定自动修复或选取胜出记录的机制。

10. **claim writer 的幂等重试能力：`NOT_VERIFIED`。** v1 要求以 CAS 为唯一权威写入机制，但具体 writer 在超时、客户端失去响应、服务端已成功 push 等情形下的幂等行为必须通过实现审查和测试确认。

11. **required check 运行期间 ledger 变化的快照一致性：`NOT_IMPLEMENTED`。** 必须确保同一次判定使用同一个权威 ledger snapshot；具体 artifact 或 checkout 固定方式留给实现设计。

12. **旧协议的切换窗口：`NOT_SCHEDULED`。** 在 B writer 停用和新判定器部署之间，不能宣称两个系统已完成一致性迁移。

---

## SESSION_OWNER 最终裁定记录

```text
SESSION_OWNER_ACCEPTED

Protocol:
  Work Item ID 双 claim 系统所有权与一致性协议 v1
  version: 1.0
  state: DESIGN_ACCEPTED
  active: false

Authority:
  system A: sole authoritative ownership source
  system B: legacy evidence / no independent new claims

Ownership:
  pull_request_number=null:
    belongs to no PR
    remains ID-blocking
  source_branch:
    not ownership proof
  manifest_path:
    not ownership proof

Consistency:
  all required checks use one evaluator
  GOV-DOC-002 uses the same decision
  incomplete/conflicting evidence fails closed

Partial success:
  no new A+B dual-write protocol
  no release/delete/transfer/ABANDONED authorization

Allocation:
  suspended until implementation and deployment
  no OFFSET
  no specific ID
  no max+1 before ACTIVE

Legacy:
  AID-2026-409: preserve and quarantine conflict
  AID-2026-412: preserve and quarantine conflict
  AID-2026-410 / 411: preserve; exact record linkage NOT_RECORDED

PR #1661:
  OPEN / DRAFT
  Work Item ID: UNRESOLVED
  recovery only after protocol ACTIVE

Implementation:
  separate governance work item required
  ID: NOT_ASSIGNED
  source write authorization: NOT_GRANTED
  PR Ready: NOT_AUTHORIZED
  merge: NOT_AUTHORIZED
```

**本规范的决定性原则：Work Item ID 只有一个权威所有者记录；任何其他系统只能提供历史证据或消费权威判定，不能再独立授予所有权。**

---

# 第十章：ALLOCATION-GOVERNANCE v2（取代 R1 的占用语义）

生效日期：2026-12-01。来源裁定：`chatgpt-session-ops` 账号 acct1 会话 `6b0e8a5f-2dc8-83ec-ad08-f69df37111e8`（`reply-6b0e8a5f-165232.md`、`reply-6b0e8a5f-192826.md`、`reply-6b0e8a5f-193212.md`、`reply-6b0e8a5f-193924.md`）。

本章**取代 R1 第 1 条**（`refs/heads/work-item-claims` 为唯一权威所有权来源）所表达的占用语义，并保留 R1 的历史文本不删改。

## R36 — 占用不变式 v2

```text
Occupied(x)  ⇔  B(x) ∨ D(x)
```

| 符号 | 定义 |
|---|---|
| `B(x)` | 权威账本中存在该 AID 的记录 |
| `D(x)` | main 上存在 `14-ai-development/work-items/<AID>/` |
| `A(x)` | `refs/heads/aid-claims/<AID>` 当前存在 |

`A` 的唯一职责是**分配过程中的并发线性化锁**。`A` 不再承担永久占用证明、历史存在性证明或 ABANDONED 历史证明。

`A only` **不构成占用**，也不构成可复用：它表示该认领尚未被权威账本或目录接纳，必须进入准入审查。

## R37 — 账本的唯一权威位置

`14-ai-development/work-items/registry/work-item-claims.yaml` 的权威位置是 **main**。`work-item-claims` 分支自本章生效起退役为历史存储，不再是任何检查器的数据源。

区分两个层次，不得混用：

- `scripts/ci/aid-claims/records/<AID>.yaml` 与 `scripts/ci/aid-claims/events/<AID>/*.yaml`：**per-claim record 与 event**，继续只存在于 claim ref / event ref 指向的提交内，不进 main、在 main 上不具权威性。
- `registry/work-item-claims.yaml`：**registry 账本**，在 main 上具权威性。

## R38 — 完成判据

```text
Completed(x)  ⇔  PR(x).mergedAt ≠ null  ∧  D(x)
```

`PR 已合并` 不等于 `该 AID 已交付`。绑定 PR 已合并但 `D(x)` 为假时，不得记为 `MERGED`。

## R39 — 终态与永不复用

```text
MERGED | ABANDONED | EXPIRED | INVALIDATED
```

四者皆为终态，`reusable_statuses: []`。

```text
ABANDONED(x) ∨ EXPIRED(x) ∨ INVALIDATED(x) ⇒ NeverAllocateAgain(x)
```

不因 claim ref 是否仍存在、原 PR 是否重新打开、目录后来是否被删除、账本是否迁移、认领人是否退出而改变。

`INVALIDATED` 的语义：**该次分配未通过治理准入，或经显式治理决定被判定无效**。它不表示认领期限届满（那是 `EXPIRED`），也不表示绑定 PR 关闭未合并（那是 `ABANDONED`）。每条 `INVALIDATED` 至少需要一项 `evidence`，说明准入失败或交付物缺失的事实。

## R40 — 绑定生命周期

```text
PR_BOUND → PR CLOSED(unmerged) → BOUND_TO_CLOSED_PR → UNBOUND_PENDING_REBIND
                                                        ├─ 合法转绑（PR_REBOUND）→ PR_BOUND
                                                        └─ 期限届满 → ABANDONED
```

`event` 记录不可覆盖的绑定变更历史；`record` 与 `ledger` 是当前状态的投影。一次合法转绑必须在同一变更里同时新增 `PR_REBOUND` event、更新 record、更新 ledger，且新 PR 必须为 OPEN 并实际修改该 AID 的目录。只改 record 或只改 ledger 属于违规，不是部分转绑。

## R41 — 认领准入与期限

1. 认领必须与第一个实质工作载体同事务：`manifest.yaml` 必需字段、至少一个实质产物、claim ref、ledger `CLAIMED` 记录。
2. 单独创建 claim ref 不构成合法认领。
3. 自 `claimed_at` 起 24 小时内必须出现有效承载 PR（OPEN，且实际修改该 AID 目录），否则转 `ABANDONED`。
4. 期限届满仍未承载的，`EXPIRED`。
5. 准入条件本身不成立（无目录、无有效 manifest）的，`INVALIDATED`，不以未到期的 TTL 为其提供有效性。

## R42 — 号码分配权与工作完成权分离

号码分配权不等于工作完成权，PR 合并权不等于交付完成权，历史号码的永久性高于当前认领状态。三者为本章不可妥协的边界。
