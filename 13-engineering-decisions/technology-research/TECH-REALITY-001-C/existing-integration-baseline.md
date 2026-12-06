# Existing Integration Baseline

**Document:** `TECH-REALITY-001-C`  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Purpose:** Preserve the evidence boundary between historical repository observations and the M12 working baseline. This document is a research snapshot, not an approval record.

## 1. Evidence classification and reading rules

This baseline separates four evidence layers. A commit SHA identifies a Git object; it does not by itself establish that the associated design was accepted, deployed, or remains current.

The following labels are mandatory when interpreting the records below:

- `HISTORICAL_ONLY`: a point-in-time record. It must not be treated as a current branch, current main, or current production state.
- `HISTORICAL_BASELINE`: a historical main-branch commit used as a research reference.
- `HISTORICAL_BRANCH_SNAPSHOT`: a historical Owner or research branch HEAD.
- `HISTORICAL_PR_SNAPSHOT`: a historical pull-request HEAD and lifecycle state.
- `CURRENT_M12_BASELINE`: the explicitly identified M12 documentation baseline. It is distinct from the historical records and from unrelated live checkouts.

### Normative requirements

- **TR1C-MUST-01** — Every historical SHA and historical branch or PR state MUST retain its `HISTORICAL_ONLY` classification and an `as-of` date.
- **TR1C-MUST-02** — A historical branch snapshot MUST identify its Owner or research role, branch name, HEAD SHA, and observation date whenever those values are available.
- **TR1C-MUST-03** — A PR's closed state MUST NOT be described as approval. Approval, merge, and closure are distinct facts.
- **TR1C-MUST-04** — Historical CI results MUST NOT be represented as CI results for the current M12 baseline or another current HEAD.
- **TR1C-MUST-05** — The four evidence layers MUST remain separate; evidence from one layer MUST NOT be silently promoted into another.
- **TR1C-MUST-06** — Unknown or unverified values MUST remain explicitly unknown or `NOT VERIFIED`; they MUST NOT be completed by inference.
- **TR1C-MUST-07** — The M12 baseline MUST be identified independently from the historical baseline and branch snapshots.
- **TR1C-MUST-08** — Relative commit counts not freshly recalculated for a named pair of refs and an `as-of` date MUST be marked as historical observations that are no longer maintained.

## 2. HISTORICAL_BASELINE

**Classification:** `HISTORICAL_ONLY`  
**Evidence type:** Git commit objects and historical repository observations.  
**Repository:** `oahcom/AiMemoryBrainArchitecture`

| Historical role | Branch | Commit | Commit timestamp (UTC) | Classification |
|---|---|---|---|---|
| Original C research base | `main` | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | 2026-11-17 12:13:55 | `HISTORICAL_ONLY` |
| Subsequent main snapshot | `main` | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-17 16:35:22 | `HISTORICAL_ONLY` |

The C research branch `research/tech-reality-001-c` was originally created from `b3c666e67982cb3d3374e759cfb6552c7765aacb`. It was therefore based on that historical main snapshot, not automatically on the later `e52594f181d2edb77448adcfed64a0fbdffaf3aa` snapshot.

The two commits are separate historical points. The later commit records a main-branch tree restoration after an accidental review-document change; it does not retroactively change the base from which the C research branch was created.

### What this layer proves

- The exact identities and commit timestamps of the two historical main commits.
- The historical main commit used as the original C research branch base.
- That the research base and the subsequent main snapshot are different Git commits.

### What this layer does not prove

- The present-day HEAD of `main` or any Owner branch.
- That all Owner branches were merged into either historical main commit.
- That a proposal, schema, contract, or technology was approved merely because it existed in a commit.
- Current CI status, production deployment, runtime readiness, or operational adoption.

## 3. HISTORICAL_BRANCH_SNAPSHOT

**Classification:** All rows are `HISTORICAL_ONLY`.  
**Evidence type:** Historical Git branch HEAD observations and the associated research snapshot.  
**Observation date:** 2026-11-18 UTC, unless a row explicitly identifies a PR snapshot elsewhere in this document.

The following records preserve the branch names and HEADs captured in the historical integration-baseline research. They are not claims about present branch tips.

| Owner / role | Historical branch | Historical HEAD | As-of | Classification |
|---|---|---|---|---|
| B research | `research/domain-reality-001-b` | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` | 2026-11-18 | `HISTORICAL_ONLY` |
| C Owner | `session-c-agent-integration-2026-11-16` | `71047cdb51139ca4080ac67f451e38a48698859d` | 2026-11-18 | `HISTORICAL_ONLY` |
| C research | `research/tech-reality-001-c` | `69783fea3507ac9913ab4eae75441e4232fa017d` | 2026-11-18 | `HISTORICAL_ONLY` |
| D | `session-d-memory-brain-2026-11-16` | `194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f` | 2026-11-18 | `HISTORICAL_ONLY` |
| E | `session-e-memory-compiler-2026-11-16` | `ee098e14747d9915de5b3efb63b3a8dd77f670ed` | 2026-11-18 | `HISTORICAL_ONLY` |
| F | `session-f-memory-runtime` | `1908ce4d233b20f7cafd00cb679affd01bd15174` | 2026-11-18 | `HISTORICAL_ONLY` |
| G | `session-g-memory-context` | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | 2026-11-18 | `HISTORICAL_ONLY` |
| H | `session-h-bmcp-protocol` | `6608cde89d959257db612d8ff8080f631333f3f3` | 2026-11-18 | `HISTORICAL_ONLY` |
| I | `session-i-security-governance-2026-11-16` | `0d071bf1ee7cc71912398c6ae57e4496e08f44ab` | 2026-11-18 | `HISTORICAL_ONLY` |
| Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `830a559bd2f4ec72608f5a51e1a0b43779f2b989` | 2026-11-18 | `HISTORICAL_ONLY` |

The C Owner branch and C research branch are different branches with different recorded HEADs. The C research branch HEAD shown here is the PR #69 head snapshot; it must not be substituted for the C Owner branch HEAD.

The B row is the historical B research branch snapshot. It is not evidence that every B research artifact was merged into `main` or that B's domain decisions were approved.

### What this layer proves

- The listed branch names and HEAD SHAs were recorded as historical branch snapshots.
- Owner work existed on separate branches at the recorded observation point.
- The C Owner branch, C research branch, and other Owner branches were separate Git references.

### What this layer does not prove

- That any listed branch still exists or retains the same HEAD.
- That the branch content was merged into `main`, accepted by another Owner, or approved as a cross-owner contract.
- That a branch HEAD's entire tree was independently reviewed merely because selected files or Blob SHAs were read.
- That historical tests or CI runs apply to a later commit or to the current M12 baseline.

### Historical branch interpretation notes

- The historical C Owner branch was recorded as diverged from the historical main comparison point. The old comparison reported 167 commits ahead, 56 behind, and 104 changed files. Those are historical comparison observations, not current divergence measurements.
- The historical H branch snapshot included H 1.2.15-related schema, validator, and test artifacts. Their presence in a historical branch does not establish that Storage or another Owner had jointly frozen that version.
- The historical Storage v3.3.2 manifest was recorded as binding H 1.2.14. This is a historical compatibility observation, not a statement about the current Storage branch.
- The historical G snapshot recorded Applied freeze as blocked and implementation/execution as not verified. A branch snapshot does not establish that the block was later resolved.

## 4. HISTORICAL_PR_SNAPSHOT

**Classification:** `HISTORICAL_ONLY`  
**Evidence type:** GitHub pull-request metadata, including head/base refs, head/base SHAs, lifecycle state, and merge timestamps.  
**Metadata read:** 2026-12-06 UTC.  
**Lifecycle timestamps below:** GitHub-reported historical timestamps.

| PR | Title / role | Head branch | Head SHA | Base branch | Base SHA | GitHub state | Merged | Merged at (UTC) |
|---|---|---|---|---|---|---|---|---|
| #69 | `research: TECH-REALITY-001-C agent integration and inference boundary` | `research/tech-reality-001-c` | `69783fea3507ac9913ab4eae75441e4232fa017d` | `main` | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | closed | true | 2026-11-17 19:09:26 |
| #92 | `review(C): C-REVIEW-001 evidence refresh and owner-boundary remediation` | `review/c-review-001-remediation-2026-11-18` | `104d288d1be8e6799b161a8da2a963ee6b2a2480` | `research/tech-reality-001-c` | `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | closed | true | 2026-11-17 18:51:14 |
| #94 | `ci(C): trigger Provider Outcome conformance for schema 1.0.1` | `review/c-ci-trigger-1.0.1-2026-11-18` | `47e41a739de42621452a07e041b64d9826098c4a` | `session-c-agent-integration-2026-11-16` | `9826cba51132efc41b65dbb3ddc0a02f5e27907e` | closed | true | 2026-11-17 18:45:15 |

All three PRs are recorded as merged by GitHub, not merely closed. Their recorded PR heads and merge outcomes are historical facts. A merged PR establishes that GitHub merged that PR's change into its stated base; it does not establish approval of every research conclusion, acceptance by every Owner, or production deployment.

### What this layer proves

- The recorded PR numbers, titles, head/base branch names, head/base SHAs, and GitHub lifecycle metadata.
- GitHub reported all three PRs as merged, with the merge timestamps shown above.
- PR #69 targeted the historical main base `b3c666e...`; PR #92 and PR #94 targeted their respective recorded base branches.

### What this layer does not prove

- That closing or merging a PR is equivalent to an architecture decision, Owner sign-off, or independent review approval.
- That all claims in a PR description were independently verified.
- That the PR head is the current HEAD of its source branch.
- That a workflow result associated with one of these PRs is a current CI result for the M12 baseline.
- That the merge made the resulting behavior available in a production deployment.

### PR-specific interpretation

- **PR #69:** merged research package. Its merge does not convert the research package into a blanket technology approval or production-readiness declaration.
- **PR #92:** merged C review-remediation change. Its merge records the code/document change; it does not erase the distinction between evidence refreshed at that time and evidence still unproven.
- **PR #94:** merged workflow trigger correction for the C Provider Outcome conformance workflow. Its recorded successful workflow runs are evidence about the relevant historical workflow commits and trigger paths only. They are not CI evidence for the current M12 baseline.

## 5. Relative commit-count observations

The earlier research material included relative counts such as “7 commits ahead / 2 behind” and, for the historical C branch comparison, “167 ahead / 56 behind.”

This document chooses **not** to recompute or maintain those historical relative counts. They are retained only as historical observations when explicitly tied to their original comparison context. The reason is that ahead/behind counts depend on the exact base ref, head ref, and observation time; carrying them forward without a fresh comparison would create a false impression of current branch state.

Accordingly:

- The historical C comparison `167 ahead / 56 behind` is `HISTORICAL_ONLY`.
- Any earlier “7 ahead / 2 behind” observation is also a historical observation, not a maintained current measurement.
- No current ahead/behind relationship is asserted in this document.
- A future comparison must identify both exact refs and its own `as-of` timestamp.

## 6. CURRENT_M12_BASELINE

**Classification:** `CURRENT_M12_BASELINE`  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**M12 branch:** `docs/pure-arch-m12-tech-reality-001c`  
**M12 baseline SHA:** `40afc35eb83761aa0f64dac893198bb064542a49`  
**Acquisition method:** local Git checkout; `git rev-parse HEAD`.  
**As-of:** 2026-12-06, based on the M12 baseline record supplied for this task.

This is the designated M12 documentation baseline. It is not one of the historical commits above and must not be replaced by a historical Owner branch HEAD or PR head.

### Independent live-checkout observations during this response

The remote nodes were checked independently. Neither checkout was on the designated M12 branch at the time of inspection:

| Node | Repository checkout | Observed branch | Observed `git rev-parse HEAD` |
|---|---|---|---|
| `oachom-local` | `/mnt/d/code/AiMemoryBrainArchitecture` | `fix/m20-required-ctx-snapshot-test-reachability` | `b3afec4ffa9aa80adb5750b437c5431e48b1411a` |
| `vm-43-ubuntu` | `/home/ubuntu/AiMemoryBrainArchitecture` | `fix/2803-release-train-stability-hardening` | `112b3aaf4729e95c239173985f178c3c5232b795` |

These are separate live checkout observations, not replacements for the task-designated M12 baseline. The first checkout also had untracked files; the second had modified tracked files. Neither was used to claim that `40afc35...` was the live HEAD of those nodes.

### What this layer proves

- The exact M12 baseline SHA and branch designated for this documentation task.
- The stated acquisition method: local `git rev-parse HEAD`.
- That the two remote checkouts inspected during this response were on different branches and different HEADs at inspection time.

### What this layer does not prove

- That either inspected remote checkout currently contains the designated M12 branch.
- That the two unrelated live checkout HEADs are descendants of the designated M12 baseline.
- That the M12 baseline has passed CI, been merged, or been deployed.
- That the task-designated baseline is the current default-branch HEAD.

## 7. Cross-document compatibility boundaries

This baseline must be read consistently with the other `TECH-REALITY-001-C` documents and the existing Owner authority boundaries.

### Provider and inference

- `HANDOFF_ACCEPTED` means that the handoff was accepted at the handoff boundary. It does not mean `Inference Completed`.
- Provider acceptance, provider execution, output receipt, output validation, and downstream application are distinct evidence stages.
- A Provider or Model response is not automatically a verified fact or trusted memory content.

### Tool execution and Brain application

- `Tool Success` does not mean `Brain Commit`.
- A successful external tool operation does not by itself prove that the resulting information was validated, authorized, durably committed, or applied to canonical Brain state.
- `Verified Read` does not mean `Content Trusted`. Read verification and content trust are separate judgments with separate evidence requirements.

### Telemetry and audit

- A Trace is observability correlation evidence, not immutable audit evidence.
- Ordinary logs and traces do not replace the authoritative audit record or authorization decision owned by I.
- Trace identifiers and request, operation, idempotency, and principal identities remain distinct.

### BMCP and Owner authority

- Phase 1 BMCP remains read-only. It must not be interpreted as write, mutation, commit, or authorization capability.
- Historical H protocol artifacts do not authorize C, G, I, or Storage to assume H's protocol authority.
- A historical Owner branch or merged PR does not transfer another Owner's decision authority.
- I remains the authority for authorization and audit policy. A proposal or technical mechanism does not become effective I policy merely because it appears in a repository snapshot.

## 8. Baseline conclusion

The historical evidence establishes a sequence of main commits, separate Owner/research branch snapshots, and three merged PR records. It also establishes that the designated M12 documentation baseline is a separate, explicitly identified commit and branch.

The evidence does **not** establish that all historical Owner work was jointly accepted, that historical CI results apply to the M12 baseline, or that the M12 baseline is deployed or production-ready. The two live remote checkouts inspected during this response were on other branches and were not treated as the M12 checkout.

Any future update must preserve the four-layer separation, identify the exact refs and observation dates, and keep unknown or unmeasured state explicit.

---

## 完整中文版本

# 现有集成基线

**文档：** `TECH-REALITY-001-C`  
**仓库：** `oahcom/AiMemoryBrainArchitecture`  
**目的：** 保留历史仓库观察与 M12 工作基线之间的证据边界。本文件是研究快照，不是批准记录。

## 1. 证据分类与阅读规则

本基线将证据严格分为四层。Commit SHA 只能标识一个 Git 对象；它本身不能证明相关设计已被采纳、部署或仍然有效。

解释下列记录时，必须遵守以下标签：

- `HISTORICAL_ONLY`：某一时间点的历史记录。不得将其视为当前分支、当前 main 或当前生产状态。
- `HISTORICAL_BASELINE`：研究时使用的历史 main 分支提交。
- `HISTORICAL_BRANCH_SNAPSHOT`：历史 Owner 分支或研究分支 HEAD。
- `HISTORICAL_PR_SNAPSHOT`：历史 Pull Request 的 HEAD 与生命周期状态。
- `CURRENT_M12_BASELINE`：明确指定的 M12 文档基线。它与历史记录及其他无关的实时检出目录分别处理。

### 规范性要求

- **TR1C-MUST-01** — 每个历史 SHA、历史分支状态或 PR 状态都必须保留 `HISTORICAL_ONLY` 分类及 `as-of` 日期。
- **TR1C-MUST-02** — 历史分支快照在相关值可用时，必须标明 Owner 或研究角色、分支名称、HEAD SHA 和观察日期。
- **TR1C-MUST-03** — 不得将 PR 的 closed 状态描述为已批准。批准、合并和关闭是不同事实。
- **TR1C-MUST-04** — 不得将历史 CI 结果表述为当前 M12 基线或其他当前 HEAD 的 CI 结果。
- **TR1C-MUST-05** — 四个证据层必须保持分离；不得将某一层的证据未经说明地提升为另一层的证据。
- **TR1C-MUST-06** — 未知或未核验的值必须明确保持未知或标记为 `NOT VERIFIED`；不得通过推断补齐。
- **TR1C-MUST-07** — M12 基线必须与历史基线和历史分支快照分别标识。
- **TR1C-MUST-08** — 对于没有针对明确 refs 和 `as-of` 日期重新计算的相对提交数，必须标记为不再维护的历史观察值。

## 2. HISTORICAL_BASELINE（历史基线）

**分类：** `HISTORICAL_ONLY`  
**证据类型：** Git commit 对象及历史仓库观察记录。  
**仓库：** `oahcom/AiMemoryBrainArchitecture`

| 历史角色 | 分支 | Commit | Commit 时间（UTC） | 分类 |
|---|---|---|---|---|
| C 研究的原始基线 | `main` | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | 2026-11-17 12:13:55 | `HISTORICAL_ONLY` |
| 后续 main 快照 | `main` | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-17 16:35:22 | `HISTORICAL_ONLY` |

C 研究分支 `research/tech-reality-001-c` 最初从 `b3c666e67982cb3d3374e759cfb6552c7765aacb` 创建。因此，它基于该历史 main 快照，而不是自动基于后续的 `e52594f181d2edb77448adcfed64a0fbdffaf3aa` 快照。

这两个 Commit 是不同的历史时间点。后一个 Commit 记录了 main 分支在意外加入审查文档后的树恢复操作；它不会追溯性地改变 C 研究分支最初的创建基线。

### 本层能够证明什么

- 两个历史 main Commit 的精确身份和提交时间。
- C 研究分支最初使用的历史 main 提交。
- 研究基线与后续 main 快照是两个不同的 Git Commit。

### 本层不能证明什么

- 当前 `main` 或任何 Owner 分支的 HEAD。
- 所有 Owner 分支都已合并到上述任一历史 main Commit。
- 某个提案、Schema、合同或技术仅因存在于某个 Commit 中就已经获批。
- 当前 CI 状态、生产部署、运行时就绪状态或实际运营采纳情况。

## 3. HISTORICAL_BRANCH_SNAPSHOT（历史分支快照）

**分类：** 所有记录均为 `HISTORICAL_ONLY`。  
**证据类型：** 历史 Git 分支 HEAD 观察记录及相关研究快照。  
**观察日期：** 2026-11-18 UTC；如某行另有 PR 快照说明，则以对应 PR 快照章节为准。

以下记录保留历史集成基线研究中记录的分支名称和 HEAD。它们不代表当前分支指针。

| Owner / 角色 | 历史分支 | 历史 HEAD | As-of | 分类 |
|---|---|---|---|---|
| B 研究 | `research/domain-reality-001-b` | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` | 2026-11-18 | `HISTORICAL_ONLY` |
| C Owner | `session-c-agent-integration-2026-11-16` | `71047cdb51139ca4080ac67f451e38a48698859d` | 2026-11-18 | `HISTORICAL_ONLY` |
| C 研究 | `research/tech-reality-001-c` | `69783fea3507ac9913ab4eae75441e4232fa017d` | 2026-11-18 | `HISTORICAL_ONLY` |
| D | `session-d-memory-brain-2026-11-16` | `194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f` | 2026-11-18 | `HISTORICAL_ONLY` |
| E | `session-e-memory-compiler-2026-11-16` | `ee098e14747d9915de5b3efb63b3a8dd77f670ed` | 2026-11-18 | `HISTORICAL_ONLY` |
| F | `session-f-memory-runtime` | `1908ce4d233b20f7cafd00cb679affd01bd15174` | 2026-11-18 | `HISTORICAL_ONLY` |
| G | `session-g-memory-context` | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | 2026-11-18 | `HISTORICAL_ONLY` |
| H | `session-h-bmcp-protocol` | `6608cde89d959257db612d8ff8080f631333f3f3` | 2026-11-18 | `HISTORICAL_ONLY` |
| I | `session-i-security-governance-2026-11-16` | `0d071bf1ee7cc71912398c6ae57e4496e08f44ab` | 2026-11-18 | `HISTORICAL_ONLY` |
| Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `830a559bd2f4ec72608f5a51e1a0b43779f2b989` | 2026-11-18 | `HISTORICAL_ONLY` |

C Owner 分支与 C 研究分支是两个不同的分支，记录的 HEAD 也不同。本表中的 C 研究分支 HEAD 是 PR #69 的分支 HEAD 快照，不得用它替代 C Owner 分支 HEAD。

B 行记录的是历史 B 研究分支快照。它不能证明所有 B 研究产物都已合并到 `main`，也不能证明 B 的领域决策已获批准。

### 本层能够证明什么

- 所列分支名称和 HEAD SHA 曾作为历史分支快照被记录。
- 在记录的观察时间点，Owner 工作存在于彼此独立的分支上。
- C Owner 分支、C 研究分支及其他 Owner 分支是不同的 Git 引用。

### 本层不能证明什么

- 所列分支目前仍然存在，或仍保留相同 HEAD。
- 分支内容已合并到 `main`、被其他 Owner 接受，或已批准为跨 Owner 合同。
- 仅因为读取了某些文件或 Blob SHA，就证明该分支 HEAD 的完整文件树已接受独立审查。
- 历史测试或 CI 结果适用于后续 Commit 或当前 M12 基线。

### 历史分支解释说明

- 历史 C Owner 分支曾被记录为相对于历史 main 比较点处于分叉状态。旧比较报告为领先 167 个 Commit、落后 56 个 Commit、104 个文件存在变化。这些数字是历史比较观察值，不是当前分支差异测量。
- 历史 H 分支快照包含与 H 1.2.15 相关的 Schema、Validator 和测试产物。这些产物存在于历史分支中，不代表 Storage 或其他 Owner 已联合冻结该版本。
- 历史 Storage v3.3.2 Manifest 被记录为绑定 H 1.2.14。这是历史兼容性观察，不是当前 Storage 分支状态声明。
- 历史 G 快照记录 Applied freeze 仍受阻，且实现/执行未核验。分支快照不能证明阻塞后来已经解除。

## 4. HISTORICAL_PR_SNAPSHOT（历史 PR 快照）

**分类：** `HISTORICAL_ONLY`  
**证据类型：** GitHub Pull Request 元数据，包括 head/base 引用、head/base SHA、生命周期状态和合并时间。  
**元数据读取时间：** 2026-12-06 UTC。  
**下表生命周期时间：** GitHub 报告的历史时间戳。

| PR | 标题 / 角色 | Head 分支 | Head SHA | Base 分支 | Base SHA | GitHub 状态 | 已合并 | 合并时间（UTC） |
|---|---|---|---|---|---|---|---|---|
| #69 | `research: TECH-REALITY-001-C agent integration and inference boundary` | `research/tech-reality-001-c` | `69783fea3507ac9913ab4eae75441e4232fa017d` | `main` | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | closed | true | 2026-11-17 19:09:26 |
| #92 | `review(C): C-REVIEW-001 evidence refresh and owner-boundary remediation` | `review/c-review-001-remediation-2026-11-18` | `104d288d1be8e6799b161a8da2a963ee6b2a2480` | `research/tech-reality-001-c` | `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | closed | true | 2026-11-17 18:51:14 |
| #94 | `ci(C): trigger Provider Outcome conformance for schema 1.0.1` | `review/c-ci-trigger-1.0.1-2026-11-18` | `47e41a739de42621452a07e041b64d9826098c4a` | `session-c-agent-integration-2026-11-16` | `9826cba51132efc41b65dbb3ddc0a02f5e27907e` | closed | true | 2026-11-17 18:45:15 |

GitHub 记录这三个 PR 均已合并，而不只是关闭。其 PR HEAD 和合并结果是历史事实。PR 已合并只能证明 GitHub 将该 PR 的变更合并到其指定 base；它不能证明所有研究结论都已批准、所有 Owner 都已接受，或相关内容已部署到生产环境。

### 本层能够证明什么

- 记录的 PR 编号、标题、head/base 分支名称、head/base SHA 及 GitHub 生命周期元数据。
- GitHub 报告三个 PR 均已合并，合并时间如上表所示。
- PR #69 指向历史 main 基线 `b3c666e...`；PR #92 和 PR #94 分别指向各自记录的 base 分支。

### 本层不能证明什么

- PR 关闭或合并等同于架构决策、Owner 签字或独立审查批准。
- PR 描述中的所有主张都经过独立核验。
- PR head 就是其源分支当前 HEAD。
- 与这些 PR 相关的 Workflow 结果是当前 M12 基线的 CI 结果。
- 合并操作已经使相应行为在生产部署中可用。

### PR 专项解释

- **PR #69：** 已合并的研究包。其合并不能将整个研究包转化为全面技术批准或生产就绪声明。
- **PR #92：** 已合并的 C 审查整改变更。其合并记录了代码/文档变更，但不会消除当时已刷新证据与仍未证明事项之间的区别。
- **PR #94：** 已合并的 C Provider Outcome conformance Workflow 触发路径修正。其记录的成功 Workflow Run 只证明相关历史 Workflow Commit 和触发路径，不是当前 M12 基线的 CI 证据。

## 5. 相对 Commit 数观察值

此前研究材料包含“领先 7 个 Commit / 落后 2 个 Commit”等相对数量；历史 C 分支比较还包含“领先 167 个 / 落后 56 个”。

本文件选择**不重新计算或维护**这些历史相对数量。只有在明确绑定原始比较上下文时，才保留为历史观察值。原因是 ahead/behind 数量取决于精确的 base ref、head ref 和观察时间；如果没有重新比较就继续沿用，会制造当前分支状态仍已核验的错误印象。

因此：

- 历史 C 比较中的 `167 ahead / 56 behind` 属于 `HISTORICAL_ONLY`。
- 此前任何“7 ahead / 2 behind”观察值也属于历史观察，不是持续维护的当前测量。
- 本文件不声明任何当前 ahead/behind 关系。
- 后续比较必须标明两个精确 refs 和本次比较的 `as-of` 时间戳。

## 6. CURRENT_M12_BASELINE（当前 M12 基线）

**分类：** `CURRENT_M12_BASELINE`  
**仓库：** `oahcom/AiMemoryBrainArchitecture`  
**M12 分支：** `docs/pure-arch-m12-tech-reality-001c`  
**M12 基线 SHA：** `40afc35eb83761aa0f64dac893198bb064542a49`  
**采集方式：** 本地 Git checkout，使用 `git rev-parse HEAD`。  
**As-of：** 2026-12-06，依据本任务提供的 M12 基线记录。

这是指定的 M12 文档基线。它不是上述历史 Commit 之一，也不得被历史 Owner 分支 HEAD 或 PR head 替代。

### 本次响应期间的独立实时检出观察

本次独立检查了远程节点。检查时两个检出目录都不在指定的 M12 分支上：

| 节点 | 仓库检出目录 | 观察到的分支 | 观察到的 `git rev-parse HEAD` |
|---|---|---|---|
| `oachom-local` | `/mnt/d/code/AiMemoryBrainArchitecture` | `fix/m20-required-ctx-snapshot-test-reachability` | `b3afec4ffa9aa80adb5750b437c5431e48b1411a` |
| `vm-43-ubuntu` | `/home/ubuntu/AiMemoryBrainArchitecture` | `fix/2803-release-train-stability-hardening` | `112b3aaf4729e95c239173985f178c3c5232b795` |

这些是不同的实时检出观察，不是任务指定 M12 基线的替代品。第一个检出目录还存在未跟踪文件；第二个检出目录存在已修改的跟踪文件。本文件没有声称 `40afc35...` 是这两个节点的实时 HEAD。

### 本层能够证明什么

- 本文档任务指定的 M12 基线 SHA 和分支。
- 指定的采集方式：本地 `git rev-parse HEAD`。
- 本次响应期间检查的两个远程检出目录，在检查时位于其他分支并具有不同 HEAD。

### 本层不能证明什么

- 两个被检查的远程检出目录当前包含指定的 M12 分支。
- 两个无关的实时检出 HEAD 是指定 M12 基线的后代。
- M12 基线已通过 CI、已合并或已部署。
- 任务指定的基线就是当前默认分支 HEAD。

## 7. 跨文档兼容性边界

本基线必须与其他 `TECH-REALITY-001-C` 文档及现有 Owner 权限边界一致阅读。

### Provider 与 Inference

- `HANDOFF_ACCEPTED` 表示 handoff 边界接受了交接，不表示 `Inference Completed`。
- Provider 接受、Provider 执行、输出接收、输出验证和下游应用是不同的证据阶段。
- Provider 或 Model 响应不会自动成为已核验事实或可信 Memory 内容。

### Tool 执行与 Brain 应用

- `Tool Success` 不等于 `Brain Commit`。
- 外部 Tool 操作成功本身不能证明结果已经过验证、授权、持久化提交或应用到 Canonical Brain 状态。
- `Verified Read` 不等于 `Content Trusted`。读取核验与内容信任是两个独立判断，具有各自的证据要求。

### Telemetry 与 Audit

- Trace 是可观测性关联证据，不是不可变审计证据。
- 普通日志和 Trace 不能替代由 I 持有权威性的审计记录或授权决定。
- Trace 标识符与 Request、Operation、Idempotency 和 Principal 身份必须保持区分。

### BMCP 与 Owner 权限

- Phase 1 BMCP 仍然是只读能力。不得将其解释为写入、变更、提交或授权能力。
- 历史 H 协议产物不能授权 C、G、I 或 Storage 代行 H 的协议权限。
- 历史 Owner 分支或已合并 PR 不会转移其他 Owner 的决策权。
- I 仍然是授权和审计策略的权威方。提案或技术机制不会仅因出现在仓库快照中就自动成为有效的 I 策略。

## 8. 基线结论

历史证据建立了 main 分支提交序列、相互独立的 Owner/研究分支快照，以及三个已合并 PR 的记录。同时，证据也明确指定了一个独立的 M12 文档基线及其分支。

这些证据**不能**证明所有历史 Owner 工作都已联合接受，不能证明历史 CI 结果适用于 M12 基线，也不能证明 M12 基线已经部署或达到生产就绪状态。本次响应期间检查的两个远程实时检出目录均位于其他分支，未被当作 M12 检出目录。

任何后续更新都必须保留四层证据分离，标明精确 refs 和观察日期，并明确保留未知或尚未测量的状态。
