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
