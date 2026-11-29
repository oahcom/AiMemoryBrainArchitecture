---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-383/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Preserves the independent r8 exact-head review report. The report's findings are recorded as received; this document does not independently re-perform the review."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Independent exact-head review evidence for AID-2026-383 / PR #1617."
    canonical_scope_id: "ai-development/aid-2026-383-r8-exact-head-review"
    canonical_scope_keywords:
      - "AID-2026-383"
      - "PR #1617"
      - "independent review"
      - "BLOCKED"
      - "BLK-01"
      - "BLK-05"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Independent exact-head review — r8

## Review metadata

- Review round: `r8`
- Review result: `BLOCKED`
- Reviewer session identifier supplied at dispatch: `6b0a5152-d1e8-83ec-8f8c-d5b8b5b9b56e`
- Reviewer identity: `NOT_VERIFIED` (a dispatch identifier is not proof of authorship)
- Review timestamp: `NOT_RECORDED`
- Reviewed head SHA: `6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b`
- Reviewed base SHA: `f31cd40ec597606d7a9a7fc6812ea821f3b0d45a`
- `origin/main` observed at dispatch: `349e840281b2af99b944bac6e9a5eea738ab0040`
- Blocking findings recorded: `BLK-01`, `BLK-02`, `BLK-03`, `BLK-04`, `BLK-05`

## Preservation note

The reviewer's report is reproduced below verbatim as received. Its headings and
wording are the reviewer's own; this wrapper adds only the metadata above and
performs no review of its own.

### A. Exact target

- **Repository / PR:** `oahcom/AiMemoryBrainArchitecture` / #1617
- **Reviewed head:** `6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b` — 与指定值一致
- **PR 当前记录 base:** `f31cd40ec597606d7a9a7fc6812ea821f3b0d45a` — 与指定值一致
- **review dispatch 时观察到的 `main`:** `349e840281b2af99b944bac6e9a5eea738ab0040` — 与指定值一致
- **独立计算的 merge-base（PR base…head）：** `f31cd40ec597606d7a9a7fc6812ea821f3b0d45a`
- **merge-base 是否等于 PR recorded base：** 是。
- **PR 状态：** `open`，`merged=false`。

因此，目标校验通过，可以继续审查。另一个重要的新鲜度事实是：当前 `main` 已从 recorded base `f31cd40e` 前进到 `349e8402`；`main…head` 比较显示分叉，merge-base 仍为 `f31cd40e`。这不改变 PR 当前 base 的 merge-base 校验结果，但说明不能把分支描述成已经包含 dispatch 时的最新 `main`。 

### 已确认的关键差异

1. **PR #1617 的 diff 统计与八路径清单吻合。** GitHub compare API 对 `f31cd40e…` → `6578b9ec…` 返回 8 个路径、1,004 additions、12 deletions；与 `AID-2026-383/manifest.yaml` 的 `implementation.files_changed` 八项一致，且不包含 AID-2026-268。
2. **精确 head 的 CI 并非全绿。** 36 个 check runs 按名称归并为 22 个最新结果；21 个成功，`Session Evidence` 在 `2026-11-29T07:05:49Z` 以 `failure` 结束。该 run 的 head SHA 正是 `6578b9ec…`，不能用此前成功的 Session Evidence run 覆盖最新失败。
3. **INDEX 中 AID-2026-361 行仍有状态冲突。** manifest 的 `acceptance_authority` 已记载 post-merge disposition 为 `SIGNED`、effective，并明确 Owner acceptance `NOT_RECORDED`；但 INDEX 行仍写 post-merge disposition “pending”，并将 acceptance 列写为 `PENDING`。这与签署文件及 manifest 不一致。
4. **签署 disposition 的 erratum 形式正确。** 原签署正文仍保留 AID-2026-382 的错误 locator；文末追加 `AID-2026-383-ERRATA-001`，改指 AID-2026-383 的 review report，并限定为 locator-only，不修改签署决定、签名或生效时间。

以上已经足以否定 `PASS`。我继续核对 PR #1500 的历史正文证据、AID-2026-268 的上游字节归属，以及签署正文是否确为 append-only 保留。 

### B. Findings

#### B1. D1–D5 corrections

| 项目 | 结论 | 核验结果 |
|---|---|---|
| **D1 — implementation inventory** | <badge color="success">PASS</badge> | `AID-2026-383/manifest.yaml` 的 `implementation.files_changed` 恰为 diff 的八个路径；没有 `AID-2026-268/manifest.yaml`。 |
| **D2 — decision attribution** | <badge color="success">PASS</badge> | `scope.decisions` 将 AID-2026-268 第三条 session-evidence normalization 归因于 upstream PR #1619、commit `695040001`，并明确不是 AID-2026-383 的 implementation action。 |
| **D3 — evidence inventory** | <badge color="success">PASS</badge> | `AID-2026-383/evidence.md` 的 `# Files changed` 明确说 AID-2026-268 不在本 PR diff，归因 PR #1619，且不列入本 work item 的 `files_changed`。但该节另有一条关于 pre-correction tree 字节相同的错误陈述，见 D7。 |
| **D4 — signed disposition erratum** | <badge color="success">PASS</badge> | 当前文件在原签署正文后追加 `AID-2026-383-ERRATA-001`。原签署正文中的 AID-2026-382 locator 保留；新 erratum 指向 `AID-2026-383/post-merge-review.md`，且限定为 locator-only。 |
| **D5 — AID-2026-361 references and authority** | <badge color="danger">BLOCKED</badge> | Manifest 的 `review.evidence_refs` 和 `exception_ref` 已指向 AID-2026-383 的 review/disposition；exception 明确 `SIGNED`、`EFFECTIVE_FROM_SIGNATURE`、时间 `2026-11-29T05:15:54Z`，且没有 retroactive exception。`acceptance_authority` 也不再称 disposition pending，并保留 Owner acceptance `NOT_RECORDED`。**但 INDEX 的 AID-2026-361 行仍称 post-merge disposition pending，最后一列仍为 `PENDING`**，与 manifest 和签署文件冲突。 |

D4 的 append-only 判断有额外的 Git 对照：旧 disposition 在 PR 记录的 pre-correction head `21cf456d…` 上 blob 为 `64180e2c…`；当前文件 blob 为 `67677210…`。当前文件内容以旧文件全文为前缀，之后才追加 erratum。签署正文没有被直接改写。

#### B2. PR #1500 历史事实

**已由 GitHub / Git 对象记录确认：**

- PR #1500 当前 GitHub 记录为 `closed`、`merged=true`。
- merge 时 head：`d2be277a7e900eac029040e2588dd15aaeafbb07`。
- merge 时 base：`a30cd767b5a9df0f367cab5706096cba775445ad`。
- merge commit：`3b2456d288cffcea04328e6f8736b2032ff38579`。
- GitHub `merged_at`：`2026-11-29T03:54:25Z`。
- GitHub `merged_by.login`：`oahcom`。
- merge commit 只有一个 parent，且 parent 正是 `a30cd767…`。
- GitHub PR reviews API 返回 `[]`。

**Merge method：有支持证据，但不能把 commit parent 数量当成 GitHub 独立提供的 method 字段。** 当前 PR 记录写 `SQUASH`，merge commit 为单 parent 且 commit message 带 `(#1500)`，与 squash merge 一致；标准 REST PR 对象本身没有独立的 `merge_method` 字段。

**PR #1500 body 在 merge 时的三个字段：`NOT_VERIFIED`。**

PR #1500 当前 body 确实记录了历史上的 `Disposition: BLOCKED` 和 `Review state: NOT_REVIEWED`。但当前 body 的 `updated_at` 是 `2026-11-29T05:38:25Z`，晚于 merge 时间；当前 body 已包含 merge 后的记录。GitHub issue events readback 只返回关闭事件，没有提供 merge 时的 body 快照。因此，我不能把当前 body 中的历史描述冒充为 merge 时 body 的直接快照，也不能独立证明当时确实逐字包含 `Actual merge commit SHA: NOT MERGED`。

这部分仍需一份可核验的 merge-time PR body 快照或其他直接历史记录。

#### B3. 签署的 post-merge disposition

<badge color="success">PASS — 文档记录内容</badge>

文件 `14-ai-development/work-items/AID-2026-383/post-merge-disposition.md` 记录：

- Decision ID：`OA-POSTMERGE-PR1500-2026-11-29`
- Decision status / Signature status：`SIGNED`
- Effective status：`EFFECTIVE_FROM_SIGNATURE`
- Signer recorded：`YG`
- Role recorded：`Integration Owner`
- Signed at：`2026-11-29T05:15:54Z`

正文明确：

1. 承认 PR #1500 merge 是已发生的 repository fact。
2. 不认定该 merge 在现有证据下符合治理要求。
3. 不授予 retroactive exception。
4. 不仅因治理记录违规而要求 rollback。
5. AID-2026-361 顶层状态仍为 `BLOCKED`。
6. AID-2026-361 review 状态仍为 `BLOCKED`。
7. implementation 状态为 `IMPLEMENTED`。
8. Owner acceptance 仍为 `NOT_RECORDED`。

**Authority limitation：准确披露，但没有被独立解决。**

- 文件引用 `14-ai-development/PR-GOVERNANCE-001.md`，其中确实记载 `approver: Integration Owner`。
- 文件也明确记录：repository 没有单独的自然人任命或 delegation 记录来指认当前 Integration Owner。
- 我没有找到独立、直接的自然人 appointment/delegation 证据，因此不确认 YG 的现任任命或授权。
- 文件记录的是签署者、所声明的角色和签署指令；它明确不声称存在 cryptographic signature。
- 该签署不是 AID-2026-361 的 Owner acceptance。

因此，文档对权威限制的披露是准确的；不能把它提升为已独立核实的自然人任命或 Owner acceptance。

#### B4. AID-2026-383 自身状态

<badge color="success">PASS</badge>

`14-ai-development/work-items/AID-2026-383/manifest.yaml` 当前记录：

- `implementation.pull_request: 1617`
- `implementation.status: IN_PROGRESS`
- `review.status: PENDING`
- `review.reviewer_identity: NOT_ASSIGNED`

与 PR 仍 open 的状态一致。PR 存在不等于 implementation 已 merge；本次审查也不把 review 状态改成 `PASSED`。

#### B5. D7 — AID-2026-268 上游归属

<badge color="danger">BLOCKED — 一项历史字节相同性陈述不成立</badge>

**上游归属本身成立：**

- PR #1619 已合并。
- merge commit 为 `695040001604bc7555a4cb763b1fe370b021b740`。
- 该 commit 的 diff 将 AID-2026-268 manifest 中的 `implementing_ai_session` 从带 `ChatGPT-...-acct3` 的值改为裸 UUID `6b0a1fba-10a4-83ec-af85-8b199b214178`。
- 当前 main 文件保留 `# Original recorded value: ...` provenance comment，并使用裸 UUID。
- 当前 PR #1617 head 的 AID-2026-268 manifest blob 与当前 main 相同：`90053b1d1b78f1c31cc91d23d86eb5ecfbd1d18b`。
- AID-2026-268 不在 PR #1617 的八路径 diff 中，也不在 AID-2026-383 `files_changed` 中。

**但 manifest 和 evidence 中的“当前 upstream main 与 branch pre-correction tree 字节相同”不成立：**

| 比较对象 | AID-2026-268 manifest blob |
|---|---|
| 当前 upstream main `349e8402…` | `90053b1d…` |
| PR #1617 pre-correction head `21cf456d…` | `27ae7444…` |
| PR #1619 merge commit `695040001…` | `27ae7444…` |
| 当前 PR #1617 head `6578b9ec…` | `90053b1d…` |

逐行比较显示：pre-correction tree 缺少当前 main 中的 `# Original recorded value: ...` 注释；当前 main 和当前 PR head 均保留该注释。也就是说，当前 head 的最终树已与 main 对齐，但“pre-correction tree 已经字节相同”的历史陈述不准确。

这不推翻 normalization 由 PR #1619 独立落地的归属，却使 AID-2026-383 对 pre-correction tree 的描述必须得到更正或明确限定。

#### B6. D8 — PR #1617 diff accounting

<badge color="success">PASS</badge>

独立 compare `f31cd40ec597606d7a9a7fc6812ea821f3b0d45a...6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b` 得到：

| 指标 | 独立结果 |
|---|---:|
| Changed paths | 8 |
| Additions | 1,004 |
| Deletions | 12 |

八个路径与用户列出的八项以及 `implementation.files_changed` 的集合完全一致：

1. `14-ai-development/work-items/AID-2026-361/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-383/evidence.md`
3. `14-ai-development/work-items/AID-2026-383/manifest.yaml`
4. `14-ai-development/work-items/AID-2026-383/post-merge-disposition.md`
5. `14-ai-development/work-items/AID-2026-383/post-merge-review.md`
6. `14-ai-development/work-items/AID-2026-383/prompt-v1.md`
7. `14-ai-development/work-items/AID-2026-383/session-evidence.md`
8. `14-ai-development/work-items/INDEX.md`

没有额外路径，也没有遗漏路径。

#### B7. AID-2026-361 的状态保持

<badge color="danger">BLOCKED — INDEX 不一致</badge>

`AID-2026-361/manifest.yaml` 本身符合要求：

- 顶层 `status: BLOCKED`
- `implementation.status: IMPLEMENTED`
- `implementation.pull_request: 1500`
- merge commit：`3b2456d288cffcea04328e6f8736b2032ff38579`
- merge method：记录为 `SQUASH`
- `review.status: BLOCKED`
- reviewer identity：`NOT_AVAILABLE`
- review mapping 保留九个键
- Owner acceptance：`NOT_RECORDED`

但 `INDEX.md` 的 AID-2026-361 行仍写：

- `post-merge governance disposition and Owner acceptance remain pending`
- acceptance 栏为 `PENDING — authorized Integration Owner post-merge disposition and Owner acceptance not recorded`

这不再准确：Integration Owner disposition 已被记录为 `SIGNED` 且 effective；尚未记录的是 Owner acceptance。INDEX 必须区分这两件事。当前状态不能认定为“完全一致”。

#### B8. CI 与本地验证证据

<badge color="danger">BLOCKED — exact-head CI 有失败</badge>

精确 head `6578b9ec…` 的 GitHub check-runs API 返回 36 个 runs，按 context 名称取最新结果后为 22 个 contexts：

- 21 个 `success`
- 1 个 `failure`
- 没有将其他 head 的结果混入

失败项：

- `Session Evidence`
- run：`46236399745`
- job：`141263274812`
- 结束时间：`2026-11-29T07:05:49Z`
- head SHA：`6578b9ec7fdc67a0869b9b3189b6fdb3b191a46b`
- [失败 job](https://github.com/oahcom/AiMemoryBrainArchitecture/actions/runs/46236399745/job/141263274812)

同一 run 的 `Session Evidence self-test (base)` 和 `(head)` 均成功，但这不能抵消 `Validate session evidence` 步骤的失败。此前同一 context 的成功 run 也不能覆盖最新失败结果。

其他关键结果包括：

- Repository hygiene：success
- Work Item manifest schema：success
- Work Item registry validator：success
- Prompt-to-commit trace：success
- Session identity ratchet：success
- Branch freshness vs base：success

**本地验证：`NOT_VERIFIED`，且留存记录有冲突。**

`AID-2026-383/evidence.md` 自己记录的 working-tree 输出包括：

- Traceability：`0 errors / 138 warnings`，而协调方提供的是 `141 warnings`。
- Repository hygiene：文档中记录 `manifests=180`、`violations=0`、exit 0。
- Manifest blob pins：同一证据文件还记录 `check_manifest_blob_pins.py --commit HEAD` 返回 `path_missing=2`、exit 1。

这些是证据文件中的工作树记录，不是我在本轮可重放的本地命令输出；证据文件的 metadata 也将 verification 标为 `Unverified`，并明确不声称 CI 结果。因此不能把协调方列出的本地结果全部记为独立 PASS。尤其需要解释 `138` 与 `141` 的差异，以及 blob-pin 命令 exit 1 与协调方所称 exit 0 的具体命令/参数差别。

#### B9. Review independence

<badge color="success">PASS — 状态保持 pending</badge>

- PR #1617 GitHub reviews API 返回 `[]`。
- AID-2026-383 manifest 仍为 `review.status: PENDING`、`reviewer_identity: NOT_ASSIGNED`。
- AID-2026-383 post-merge review 文件明确标记其所保存的是 PR #1500 的第七轮 post-merge review；其中 reviewer login 为 `NOT_RECORDED`、session identity 为 `NOT_VERIFIED`、review timestamp 为 `NOT_RECORDED_IN_AVAILABLE_METADATA`。
- 本次 dispatch 提供的 reviewer session identifier 不构成平台身份或作者身份的独立证明。

本报告不把 PR #1500 的第七轮 review 当作 PR #1617 的 review，也不把本次会话的结果写入 manifest 或 GitHub review submission。

---

### C. Governance and attribution conclusion

| 判断项 | 结论 |
|---|---|
| PR #1500 的 merge commit、head/base、时间、actor、parent | **已核实** |
| PR #1500 的 `SQUASH` 描述 | **与当前 PR 记录和单 parent commit 相符；API 无独立 method 字段** |
| PR #1500 body 在 merge 时逐字记录三个 pre-merge 字段 | **NOT_VERIFIED**；当前 body 在 merge 后更新，缺少 merge-time 快照 |
| PR #1500 的 post-merge review 与 pre-merge approval 保持区分 | **PASS**；归档 review 明确为 post-merge，身份和时间仍未验证 |
| Signed disposition 的决定字段和实质内容 | **PASS — 作为文件记录** |
| Integration Owner 自然人任命/委托 | **NOT_VERIFIED**；文件正确披露缺少单独任命记录 |
| AID-2026-268 normalization 归因 PR #1619 | **PASS** |
| AID-2026-268 pre-correction tree 与当前 main 字节相同 | **FAIL**；blob 不同，provenance comment 不同 |
| AID-2026-361 保持 `BLOCKED / IMPLEMENTED / review BLOCKED` | **manifest PASS，INDEX FAIL** |
| AID-2026-361 Owner acceptance 保持 `NOT_RECORDED` | **manifest PASS，INDEX 表述不一致** |
| AID-2026-383 保持 `IN_PROGRESS`、review `PENDING` | **PASS** |

---

### D. CI and diff conclusion

- **Exact-head CI：FAIL**，最新 `Session Evidence` context 在目标 head 上失败。
- **Diff：PASS**，8 paths、1,004 additions、12 deletions。
- **Local validations：NOT_VERIFIED**，当前留存文本有 warning 数量差异和 blob-pin exit-code 差异。
- **Target stability：PASS**。审查结束时再次读取 GitHub PR 和 main：PR 仍 open，head 仍为 `6578b9ec…`，recorded base 仍为 `f31cd40e…`，main 仍为 `349e8402…`。本轮没有修改 repository 或 PR 状态。
- **Freshness boundary：** branch 相对 PR recorded base 的 merge-base 仍匹配；但当前 main 比 recorded base 多两个 commits。`Branch freshness vs base` 成功只证明它通过了该 workflow 对 recorded base 的检查，不代表分支已包含当前 main tip。

---

### E. Final decision

<badge color="danger" size="lg">BLOCKED</badge>

以下阻断项必须分别解决，不能用签署 disposition 或其他绿色 checks 替代：

| ID | 阻断项 | 需要的证据 / 修正 |
|---|---|---|
| **BLK-01** | Exact-head `Session Evidence` 失败 | 修复或解释失败原因；在同一 exact head 或新 head 上重新运行并取得成功结果。若 head 改变，必须重新进行 exact-head review。 |
| **BLK-02** | AID-2026-361 INDEX 行仍称 disposition pending、acceptance PENDING | 修正 INDEX 的状态描述，使 disposition `SIGNED` / effective 与 Owner acceptance `NOT_RECORDED` 分开表达。 |
| **BLK-03** | AID-2026-268 pre-correction tree byte-identity 陈述不实 | 更正 manifest/evidence 中的历史描述，明确 `21cf456d…` 与当前 main 的 blob 差异，以及当前 PR head 已恢复到与 main 相同的 blob。 |
| **BLK-04** | PR #1500 merge-time body 的三个字段缺少直接历史快照 | 提供可核验的 merge-time PR body 归档或其他直接历史证据；不能用 merge 后更新的当前 body 代替。 |
| **BLK-05** | Local validation claims 未独立核实且记录不一致 | 提供带 exact head、命令、参数、退出码的留存输出；解释 traceability `138` vs `141`，以及 manifest blob pins exit `1` vs 所报 exit `0`。 |

**结论：不得据此推荐合并 PR #1617。** AID-2026-383 的 review 状态应继续保持 `PENDING`，直到阻断项解决并由独立审查流程另行记录结果。没有执行任何写操作、批准、合并或状态变更。
