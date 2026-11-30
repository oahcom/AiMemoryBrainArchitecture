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
        - "14-ai-development/work-items/AID-2026-467/manifest.yaml"
        - "#1826"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本记录中的缺陷描述、实现范围、测试和命令输出均依据本轮提供的执行事实；Owner 平台更新已尝试但因权限不足返回 HTTP 404；GitHub Actions CI、独立评审和 Owner 验收尚未取得。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "本文件记录 AID-2026-467 的 required-context 修复死锁、NEW 差分判据、实现边界、执行验证和 Owner 平台更新受阻状态。"
    canonical_scope_id: "ai-development/aid-2026-467-required-context-ratchet-evidence"
    canonical_scope_keywords:
      - "AID-2026-467"
      - "required-context"
      - "ratchet"
      - "NEW"
      - "baseline"
      - "verification"
      - "repair-deadlock"
      - "owner-update-denied"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-467

## 1. Problem statement and repair deadlock

AID-2026-451 introduced an independent required-context drift detector. Its absolute comparison evaluates the candidate repository snapshot against the platform's current required-context set.

That behavior correctly detects drift, but it creates a repair deadlock when a candidate change adds a new context to the repository snapshot before the Owner adds the same context to platform branch protection:

1. The candidate snapshot contains the new context.
2. The platform does not yet require that context.
3. Absolute comparison reports `extra_in_snapshot`.
4. The required check is red, so branch protection prevents the pull request from merging.
5. The change that would synchronize the platform and repository representations is consequently blocked by the very check it is intended to repair.

For this work item, the new context is `Required context drift`.

The repair must not simply suppress this finding or weaken absolute comparison. It must distinguish pre-existing drift from drift newly introduced by the candidate, while continuing to block newly introduced violations.

## 2. Acceptance criterion

Ratchet mode, selected with `--diff-base <ref>`, evaluates the base tree and candidate tree against exactly one shared platform observation.

Let:

- \(V(base)\) be the base tree's drift violations against that observation.
- \(V(candidate)\) be the candidate tree's drift violations against that same observation.
- \(NEW = V(candidate) - V(base)\).

The ratchet blocks only on `NEW`.

The output distinguishes:

- `BASELINE <violation_type>: <context>` for violations already present in the base.
- `NEW <violation_type>: <context>` for violations introduced by the candidate.

Each new violation receives a `::error::NEW ...` annotation. Existing base violations are reported for transparency but do not block the ratchet.

Candidate-local `duplicate_in_declaration` remains blocking in both absolute and ratchet modes. It is not part of the base/candidate drift difference.

The implementation must fail closed. An unresolved ref, missing base-side snapshot or declaration file, malformed base-side content, or the combination of `--diff-base` and `--offline` produces `INCOMPLETE` with exit code 2. Base files are obtained with `git show`; the platform observation is obtained once and shared by the two tree comparisons.

Absolute mode remains unchanged.

## 3. Implementation

The work repairs the detector introduced by AID-2026-451, whose implementation was merged as PR #1787 at `4e6e90c8f`.

The implementation branch is:

`feat/2026-11-30-required-context-ratchet`

The branch base was:

`8edd801145ee5cc691682dd63c6a94773b7ef8b5`

The tracking Issue is #1826:

`Break required-context repair deadlock with the --diff-base NEW = V(candidate) - V(base) ratchet`

The pull request is #1838. Its recorded head is `a327fa8e0bc2c76670deac88b9bfbabf6f5336ea`. The branch was merged with the then-current `main`; this records branch synchronization, not completion or merge of the pull request.

The implementation paths are:

- `.github/workflows/required-context-drift.yml`
- `scripts/ci/check_required_context_drift.py`
- `scripts/ci/test_check_required_context_drift.py`
- `scripts/ci/config/main-required-contexts.json`
- `14-ai-development/PR-GOVERNANCE-001.md`
- `14-ai-development/work-items/AID-2026-467/manifest.yaml`
- `14-ai-development/work-items/AID-2026-467/evidence.md`
- `14-ai-development/work-items/AID-2026-467/session-evidence.md`
- `14-ai-development/work-items/AID-2026-467/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

The governance declaration change is limited to the fenced `declared-check-contexts` block. It retains `Required context drift` because that block declares contexts produced by repository workflows, not only contexts required by platform protection.

The detector implements the base/candidate comparison using one platform observation. It reads base-side repository files through `git show`, calculates the NEW set difference, prints baseline and new findings separately, and preserves candidate-local duplicate declaration violations as blocking findings.

The dedicated workflow checks out with `fetch-depth: 0` and invokes the checker with `--diff-base origin/main`.

No other workflow is in scope. The implementation does not change GitHub branch protection or repository rulesets, and does not modify `scripts/check_declared_check_contexts.py`.

## 4. Executed verification

The following results are the supplied execution facts. No additional test result or CI status is inferred.

### 4.1 Local unit tests

Command:

`python scripts/ci/test_check_required_context_drift.py`

Literal result:

```text
Ran 29 tests in 0.068s

OK
```

The 29 cases comprise 12 pre-existing cases and 17 new cases.

### 4.2 Offline absolute verification

Command:

`python scripts/ci/check_required_context_drift.py --offline`

Literal output:

```text
mode=absolute
source=offline
declared_only=Protection fingerprint
REQUIRED CONTEXT DRIFT: PASS
```

Exit code: `0`.

This verifies the offline absolute-mode path and retains the declaration-only `Protection fingerprint` diagnostic.

### 4.3 Unresolvable base ref

Command:

`python scripts/ci/check_required_context_drift.py --diff-base nosuchref`

Literal output:

```text
mode=ratchet
incomplete: Base snapshot is unavailable at ref 'nosuchref': Cannot read base ref 'nosuchref' file 'scripts/ci/config/main-required-contexts.json': fatal: invalid object name 'nosuchref'.
REQUIRED CONTEXT DRIFT: INCOMPLETE
```

Exit code: `2`.

The unresolved ref is not treated as an empty baseline and does not trigger fallback to absolute comparison.

### 4.4 Ratchet combined with offline mode

Command:

`python scripts/ci/check_required_context_drift.py --diff-base origin/main --offline`

Literal output:

```text
mode=ratchet
incomplete: --diff-base cannot be combined with --offline; ratchet evaluation requires a platform observation
REQUIRED CONTEXT DRIFT: INCOMPLETE
```

Exit code: `2`.

Ratchet mode requires the shared live platform observation. The offline flag is therefore rejected rather than silently comparing repository files without platform evidence.

### 4.5 Historical live absolute run against the twentieth-entry candidate

The live absolute run used a PAT and occurred before the Owner protection update, against the candidate snapshot that contained `Required context drift`.

Literal result:

```text
source=protection
extra_in_snapshot: Required context drift
REQUIRED CONTEXT DRIFT: VIOLATION
```

Exit code: `1`.

This is the expected absolute-mode result in that historical state: the candidate snapshot claimed `Required context drift`, but the platform's required set did not contain it.

### 4.6 Historical live ratchet run against the same candidate

The live ratchet run used:

`python scripts/ci/check_required_context_drift.py --diff-base origin/main`

It ran against the same pre-update platform state and twentieth-entry candidate as the historical absolute check.

Literal result:

```text
mode=ratchet
NEW extra_in_snapshot: Required context drift
```

Exit code: `1`.

The finding was expressed as the one new violation rather than being silently ignored. These two historical runs remain part of the execution history; they do not describe the final snapshot state that merges.

## 5. Platform update attempt and current repository truth

The platform protection state was read before the update attempt:

```text
GET  /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
-> 200, 19 required contexts, strict: true, enforce_admins.enabled: true, 19 checks entries
```

The executor then attempted the Owner platform action by issuing:

```text
PATCH /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
body: required_status_checks{strict, contexts[19 + "Required context drift"], checks[19 + the same context with app_id 15368]},
      enforce_admins, required_linear_history, allow_force_pushes, allow_deletions, block_creations,
      required_conversation_resolution, lock_branch, allow_fork_syncing echoed unchanged
-> 404 Not Found
```

A subsequent read-back returned:

```text
GET  /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
-> 200, still 19 required contexts
```

The update was attempted and denied. Because the credential can read the protection endpoint but the update returned HTTP 404, the executor lacks administration permission for repository branch protection. The platform update is a blocked Owner action, not an outstanding engineering implementation task. Completing it requires a credential with administration permission for this repository's branch protection.

The repository records were corrected to reflect the observed platform state:

- `scripts/ci/config/main-required-contexts.json` was restored to the platform observation: the same 19 contexts and the same `source` and `note` strings as on `main`. It does not claim `Required context drift` as platform-required.
- The fenced `declared-check-contexts` block in `14-ai-development/PR-GOVERNANCE-001.md` retains `Required context drift`. It declares contexts produced by repository workflows, not the subset required by platform protection. `Protection fingerprint` is already declared under the same rule and is not platform-required.
- The declaration therefore records 21 produced contexts, of which 19 are platform-required. The two declaration-only contexts are `Protection fingerprint` and `Required context drift`.

With the snapshot restored to the 19-context platform observation and the declaration retaining the produced context, the current pull-request ratchet evaluation passes. Its reported comparison is:

- `V(base)` is empty.
- `V(candidate)` is empty.
- `NEW` is empty.
- The only declaration notice is `declared_only=Required context drift`.

This is the current passing ratchet result after the snapshot restoration. It does not mean the Owner platform update succeeded; the read-back confirms that the platform still has 19 required contexts.

## 6. What the ratchet enables for the remaining Owner action

The ratchet makes the eventual platform update safe to perform without requiring a repository snapshot to claim a platform context prematurely.

Once an Owner-authorized credential successfully adds `Required context drift` and the platform has 20 required contexts, a pull request that repairs the snapshot can pass the ratchet: the base snapshot's missing entry is reported as `BASELINE missing_from_snapshot: Required context drift`, the repaired candidate has no violations, and `NEW` is empty.

That outcome is derived from the executed ratchet behavior and regression tests. It is not claimed as a live demonstration against a platform with 20 required contexts. The attempted platform update in this execution was denied, and the observed platform state remains at 19 required contexts.

## 7. Platform and local execution notes

The initial platform protection read at approximately `2026-11-30T14:1xZ` returned HTTP 200 with 19 required contexts and `strict: true`. The post-attempt read-back also returned HTTP 200 and 19 required contexts.

The local Windows development host intercepts TLS. Local live-API runs therefore require an unverified SSL context on that host. CI does not require that local development-host workaround.

This environment note does not change the detector's fail-closed behavior or establish any CI result.

## 8. Outstanding verification and governance

The following are not claimed:

- GitHub Actions CI success.
- Independent review completion or approval.
- Owner acceptance.
- Pull-request merge completion.
- A merge commit SHA or post-merge SHA.

The local 29-test result, the supplied command outputs, the historical live pre-restoration observations, the current passing ratchet result, and the branch-protection permission-denial response are recorded as separate facts. The Owner platform update remains blocked because the executing credential lacks branch-protection administration permission.

The work item remains `DRAFT`, its ID status remains `PROVISIONAL`, implementation CI status is `NOT_CLAIMED`, and review status is `PENDING`.

## 9. Identifier renumbering

`AID-2026-452` could not be claimed because the create-only claim ref `refs/heads/aid-claims/AID-2026-452` already existed at `fbe30383985ad322a999c1ec92e0943ab566beff`. Its claim record was written at `2026-11-30T09:54:37Z` by a different session and names Issue #1750, no pull request, source branch `fix/aid-claim-ref-durability`, and expiry `2026-12-14T09:54:37Z`. Issue #1750 is closed and pull request 1750 does not exist; the leftover ref nevertheless holds the identifier and cannot be taken over by the create-only tool. The two fallback identifiers, `AID-2026-453` and `AID-2026-454`, were also held in the claim ledger by pull requests #1699 and #1743 respectively. `AID-2026-467` was free in both claim refs and the ledger and is the identifier now used by this work item.

Renumbering was mechanical: the work-item directory, manifest identifier and paths, evidence and session-evidence identifiers and scope IDs, prompt archive front matter, and index row were rewritten to `AID-2026-467`. The archived prompt bodies under `## Round 1` through `## Round 3` in `prompt-v1.md` remain verbatim historical prompt text and therefore retain their original `AID-2026-452` references.

The identifier change does not change the defect, implementation, or verification results recorded for this work item. The manifest prompt digest, byte count, and Git blob SHA are recorded in the manifest; this evidence text does not independently recalculate or verify those values.
