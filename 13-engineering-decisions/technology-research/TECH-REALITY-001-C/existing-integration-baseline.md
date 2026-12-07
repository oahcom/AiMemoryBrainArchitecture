# Existing Integration Baseline

**Document:** TECH-REALITY-001-C
**Owner:** C — Agent Integration
**Purpose:** Preserve evidence boundaries between historical repository observations and the designated M12 documentation baseline.
**Evidence layer:** HISTORICAL_ONLY / CURRENT_M12_BASELINE / REPOSITORY_OBSERVED / NOT VERIFIED.
**Decision Owner:** C for baseline research records; each external Owner retains its own architecture decisions.
**Status:** Research snapshot, not approval record.

## 1. Evidence classification and normative requirements

A commit SHA identifies a Git object. It does not establish design acceptance, deployment or currentness.

Evidence layers:
- `HISTORICAL_ONLY`: point-in-time evidence, not current branch/main/production state.
- `HISTORICAL_BASELINE`: historical main-branch research commit.
- `HISTORICAL_BRANCH_SNAPSHOT`: historical Owner/research branch HEAD.
- `HISTORICAL_PR_SNAPSHOT`: historical PR HEAD and lifecycle state.
- `CURRENT_M12_BASELINE`: designated M12 documentation baseline, separate from historical records and unrelated live checkouts.

### Normative requirements

- **TR1C-MUST-01:** Every historical SHA and historical branch/PR state retains `HISTORICAL_ONLY` and an `as-of` date.
- **TR1C-MUST-02:** A historical branch snapshot identifies Owner/research role, branch, HEAD SHA and observation date whenever available.
- **TR1C-MUST-03:** PR closed state is not approval; approval, merge and closure are distinct facts.
- **TR1C-MUST-04:** Historical CI results are not CI results for the current M12 baseline or another current HEAD.
- **TR1C-MUST-05:** The four evidence layers remain separate; evidence is not silently promoted between layers.
- **TR1C-MUST-06:** Unknown/unverified values remain explicitly unknown or `NOT VERIFIED`; they are not completed by inference.
- **TR1C-MUST-07:** M12 baseline is identified independently from historical baseline and branch snapshots.
- **TR1C-MUST-08:** Relative commit counts not freshly recalculated for named refs and an `as-of` date remain historical, unmaintained observations.

Decision Owner for these baseline classification rules: C. External approval and architecture decisions remain with their respective Owners.

## 2. HISTORICAL_BASELINE

**Classification:** `HISTORICAL_ONLY`
**Evidence type:** Historical Git commit objects and repository observations.
**Repository:** `oahcom/AiMemoryBrainArchitecture`

| Historical role | Branch | Commit | Commit timestamp UTC |
|---|---|---|---|
| Original C research base | `main` | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | 2026-11-17 12:13:55 |
| Subsequent main snapshot | `main` | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-17 16:35:22 |

The C research branch `research/tech-reality-001-c` was created from the first commit, not automatically from the later main snapshot. The later commit records a main-tree restoration after an accidental review-document change; it does not retroactively change the research branch's base.

This layer proves the two commit identities/timestamps and their distinct historical roles.

It cannot prove present-day `main`, current Owner branch tips, joint Owner acceptance, current CI, production deployment or runtime readiness.

## 3. HISTORICAL_BRANCH_SNAPSHOT

**Classification:** All rows `HISTORICAL_ONLY`.
**Observation date:** 2026-11-18 UTC unless otherwise stated.

| Owner / role | Historical branch | Historical HEAD |
|---|---|---|
| B research | `research/domain-reality-001-b` | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` |
| C Owner | `session-c-agent-integration-2026-11-16` | `71047cdb51139ca4080ac67f451e38a48698859d` |
| C research | `research/tech-reality-001-c` | `69783fea3507ac9913ab4eae75441e4232fa017d` |
| D | `session-d-memory-brain-2026-11-16` | `194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f` |
| E | `session-e-memory-compiler-2026-11-16` | `ee098e14747d9915de5b3efb63b3a8dd77f670ed` |
| F | `session-f-memory-runtime` | `1908ce4d233b20f7cafd00cb679affd01bd15174` |
| G | `session-g-memory-context` | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` |
| H | `session-h-bmcp-protocol` | `6608cde89d959257db612d8ff8080f631333f3f3` |
| I | `session-i-security-governance-2026-11-16` | `0d071bf1ee7cc71912398c6ae57e4496e08f44ab` |
| Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `830a559bd2f4ec72608f5a51e1a0b43779f2b989` |

These rows prove only the historical recorded branch/HEAD relationships. They do not prove current tips, merges into current main, approval or deployment.

## 4. HISTORICAL_PR_SNAPSHOT

**Classification:** `HISTORICAL_ONLY`

| PR | Purpose | Head branch / SHA | Base branch / SHA | Recorded state |
|---|---|---|---|---|
| #69 | Initial C research package | `research/tech-reality-001-c` / `69783fea3507ac9913ab4eae75441e4232fa017d` | `main` / `b3c666e67982cb3d3374e759cfb6552c7765aacb` | Closed, merged; 2026-11-17 19:09:26 UTC |
| #92 | C review remediation | `review/c-review-001-remediation-2026-11-18` / `104d288d1be8e6799b161a8da2a963ee6b2a2480` | `research/tech-reality-001-c` / `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | Closed, merged; recorded 2026-11-17 18:51:14 UTC |
| #94 | Provider Outcome conformance workflow trigger | `review/c-ci-trigger-1.0.1-2026-11-18` / `47e41a739de42621452a07e041b64d9826098c4a` | `session-c-agent-integration-2026-11-16` / `9826cba51132efc41b65dbb3ddc0a02f5e27907e` | Closed, merged; recorded 2026-11-17 18:45:15 UTC |

Interpretation:
- #69 merged a research package; it did not approve all technologies or production readiness.
- #92 merged a C review-remediation change; it did not prove every evidence item.
- #94 corrected a workflow trigger; its successful runs apply only to the historical commits and trigger paths.

PR closure or merge does not itself constitute blanket architecture or technology approval.

## 5. Relative commit-count observations

Earlier counts included `7 ahead / 2 behind` and `167 ahead / 56 behind`.

The historical C comparison `167 ahead / 56 behind` is `HISTORICAL_ONLY`. The earlier `7 ahead / 2 behind` is also historical.

No current ahead/behind relationship is asserted. Any future comparison must name both exact refs and its own `as-of` timestamp.

## 6. CURRENT_M12_BASELINE

**Classification:** `CURRENT_M12_BASELINE`
**Repository:** `oahcom/AiMemoryBrainArchitecture`
**M12 branch:** `docs/pure-arch-m12-tech-reality-001c`
**M12 baseline SHA:** `40afc35eb83761aa0f64dac893198bb064542a49`
**Acquisition:** Local Git checkout, `git rev-parse HEAD`.
**As-of:** 2026-12-06, based on the designated M12 baseline record supplied for this task.

This is the designated M12 documentation baseline. It is not one of the historical commits above and must not be replaced by a historical Owner branch HEAD or historical PR HEAD.

### Recorded live-checkout observations

| Node | Checkout | Observed branch | Observed HEAD |
|---|---|---|---|
| `oachom-local` | `/mnt/d/code/AiMemoryBrainArchitecture` | `fix/m20-required-ctx-snapshot-test-reachability` | `b3afec4ffa9aa80adb5750b437c5431e48b1411a` |
| `vm-43-ubuntu` | `/home/ubuntu/AiMemoryBrainArchitecture` | `fix/2803-release-train-stability-hardening` | `112b3aaf4729e95c239173985f178c3c5232b795` |

These are recorded live-checkout observations, not replacements for the designated M12 baseline. The first checkout had untracked files; the second had modified tracked files. Neither was used to claim that `40afc35...` was the live HEAD of those nodes.

This layer proves the designated M12 branch/SHA record and the two observed checkout states at their observation time.

It cannot prove either checkout currently contains the M12 branch, that either unrelated HEAD descends from the M12 baseline, that the baseline passed CI, merged or deployed, or that it is the current default-branch HEAD.

## 7. Cross-document compatibility boundaries

Read this baseline consistently with the other TECH-REALITY-001-C documents and existing Owner authority.

- **Provider/inference:** `HANDOFF_ACCEPTED` is handoff acceptance, not `Inference Completed`. Provider acceptance, execution, output receipt, validation and downstream application are distinct stages. Provider/Model response is not automatically trusted content.
- **Tool/Brain:** Tool Success is not Brain Commit. External Tool success does not prove validation, authorization, durable commit or canonical application. `Verified Read` is not `Content Trusted`.
- **Telemetry/Audit:** Trace is observability correlation, not immutable Audit evidence. Logs/Traces do not replace I's audit record or authorization decision. Trace, Request, Operation, idempotency and Principal identities remain distinct.
- **BMCP/Owner authority:** Phase 1 BMCP remains read-only. Historical H protocol artifacts do not transfer H authority. Historical Owner branches or merged PRs do not transfer Owner decision rights. I retains authorization and audit-policy authority.

The detailed controlling V3 reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`.

## 8. Baseline conclusion

The evidence establishes historical main commits, Owner/research branch snapshots, three historical PR records and a separately designated M12 baseline.

It does not establish joint acceptance of historical Owner work, transfer of historical CI results to M12, deployment or production readiness.

**Decision Owner:** C for this baseline record; each external Owner retains its decisions.
**Evidence layer:** HISTORICAL_ONLY / CURRENT_M12_BASELINE / REPOSITORY_OBSERVED / NOT VERIFIED.
**Cannot prove:** Current default-branch state, production status, CI success, external approval or runtime behavior.

## 9. 中文要点

本文件区分历史基线、历史 Owner 分支快照、历史 PR 快照和指定 M12 文档基线。Git SHA 只能标识 Git 对象，不能证明批准、部署或当前性。

历史 Commit、CI 和 PR 状态必须保留 HISTORICAL_ONLY 及观察时间。PR 关闭、合并和批准是不同事实。未知状态不得通过推断补齐。

指定 M12 基线为 `40afc35eb83761aa0f64dac893198bb064542a49`，不得与历史分支或 PR Head 混淆。远程节点的不同分支状态不构成对 M12 基线的替代。

Provider、Tool、Brain、Telemetry、Audit 和 BMCP 仍须遵守各自 Owner 的权威边界。

证据层：HISTORICAL_ONLY / CURRENT_M12_BASELINE / REPOSITORY_OBSERVED / NOT VERIFIED。
裁决 Owner：C 负责基线记录；其他 Owner 保留其决策权。
不能证明：当前生产状态、批准、部署或当前 CI。

## 10. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-MUST-01–08 all retained. |

## 11. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Detailed session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
