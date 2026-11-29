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
        - "14-ai-development/work-items/AID-2026-033/manifest.yaml"
        - "#1576"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "本记录中的测试、验收、ratchet、变异测试和其他门禁数字为实施工作树的本地实测值；作者会话未独立复核 GitHub Actions CI、独立评审或 Owner 验收状态。"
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
    canonical_scope: "本文件是 AID-2026-033 实施范围内事故背景、设计判据、验收情形及本地验证结果的证据记录。"
    canonical_scope_id: "ai-development/aid-2026-033-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-033"
      - "verification"
      - "acceptance"
      - "failure-set-diff"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

```
---

# Evidence — AID-2026-033

## 1. Work item

- Work item: `AID-2026-033`
- Issue: [#1576](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1576)
- Title: Change required manifest blob-pin checks to base-relative failure-set differences
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pre-rebase task starting base: `96e01d9d04717b2b110ac33317b05e5b60480aa0`
- Final implementation parent after rebase: `a4550edc7b847318797de8e1caba221b8da1660f`
- Incident date: **2026-11-28**
- Implementation session: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`

## 2. Incident summary

On 2026-11-28, the required Repository hygiene check entered a merge-blocking state. The incident produced **22 consecutive red runs** and blocked **19 of 20 open PRs**.

The first observed red run was at `12:51:56` (UTC+08:00), following the ledger change at commit `2ab66153`. The main branch was at `f0843a8f` at `12:53:13`. PR #1543 was merged at `15:28:11`, and the check was green at `15:28:19`.

The interval from the recorded main-branch state at `12:53:13` to the PR #1543 merge at `15:28:11` was **154 minutes 58 seconds**, approximately **155 minutes**.

The incident exposed a mismatch between the absolute blob-pin check and the intended pull-request policy: a pull request was being judged against repository-wide absolute findings instead of against the findings introduced relative to its base.

## 3. Failure mechanism and deadlock

The absolute check treated existing repository findings as failures for every candidate commit, even when a pull request did not introduce those findings. This made unrelated open pull requests inherit the same pre-existing failure state.

The merge-blocking required check then prevented ordinary pull-request merges that could have helped resolve the underlying state. This formed the operational deadlock:

1. The required check was red because of findings already present in the repository state.
2. Unrelated pull requests were blocked by that same absolute failure set.
3. The blocked pull requests could not proceed through the normal merge path.
4. The required check continued to block the queue.

The operational freeze was broken by setting branch-protection `enforce_admins` to `false`, allowing the administrative recovery path. This was an operational unfreeze, not the intended permanent CI policy.

## 4. Corrected decision rule

The pull-request check now evaluates the difference between structured findings on the candidate and structured findings on the base.

For a base failure set `B` and candidate failure set `C`, the regression set is:

`NEW = C - B`

The check fails when `NEW` is non-empty. Findings already present on the base do not become new regressions merely because they remain present on the candidate.

The comparison uses structured failure identity rather than rendered log text. The identity includes the finding dimensions used by the checker; evidence remains attached to the finding for diagnosis and is not used as a substitute for the stable identity.

The absolute mode remains available when `--diff-base` is not supplied. The differential mode requires `--commit`, and it rejects the combination of `--diff-base` with `--allow-missing-ledger`, because both the base and candidate scans must have complete ledger evidence.

## 5. Scope of implementation

The implementation changes the required repository-hygiene job's existing check flow. It does not add a new required context and does not change unrelated work items.

Changed files:

- `.github/workflows/repository-hygiene.yml`
- `14-ai-development/work-items/INDEX.md`
- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/test_check_manifest_blob_pins.py`
- `scripts/ci/failure_set_diff.py`
- `scripts/ci/test_failure_set_diff.py`

After the rebase, `test_check_manifest_blob_pins.py` contains **46** tests, all passing. The total consists of **17** tests already present on `main` before the rebase, **14** differential tests added by this work, and **15** additional tests introduced upstream after the rebase. The assertion semantics of the original 17 tests were retained.

## 6. Historical acceptance scenarios

All scenarios below were executed against the recorded implementation worktree.

### (a) Candidate contains findings absent from base

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base 0194920a
```

Result: **exit 1**, with exactly **4** `NEW` findings:

- `AID-2026-101` — `NON_ANCESTOR_REPIN`
  - Evidence: `ledger repin commit 6045af65fcc2e89d1895e09ed666af4d737203bf is not an ancestor of target f0843a8f38a420883921cfda96b515204967f885`
- `AID-2026-102` — `NON_ANCESTOR_REPIN`
  - Same evidence, with the subject referring to `AID-2026-102`.
- `AID-2026-101` — `NON_MATCHING_REPIN_TRANSITION`
  - Evidence: `repin 6045af65fcc2e89d1895e09ed666af4d737203bf is not a matching first-parent transition`
- `AID-2026-102` — `NON_MATCHING_REPIN_TRANSITION`
  - Same evidence, with the subject referring to `AID-2026-102`.

This confirms that the candidate is red when it introduces these findings relative to the base.

### (b) Base equals candidate

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit 0194920a --diff-base 0194920a
```

Result: **exit 0**.

No new findings are introduced when the base and candidate are identical.

### (c) Candidate equals the historically deadlocked state

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --diff-base f0843a8f
```

Result: **exit 0**.

This is the critical deadlock-closure scenario: the historically blocked PR #1543 state, when evaluated against its own base, is green because it introduces no new findings relative to that base. This is the key regression test for the policy correction.

### (d) Absolute mode remains available

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit origin/main
```

Result: **exit 1**, with the same **2** `PATH_MISSING` findings present on `main`:

- `path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0000...0000`
- `path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0`

These findings match the current `main` state. This branch did not introduce new absolute-mode violations.

## 7. CLI rejection and incomplete-evidence scenarios

The following invalid or incomplete invocations were executed and rejected as expected.

### (e) `--diff-base` without `--commit`

Result: **exit 2**.

Argparse diagnostic:

```text
error: the following arguments are required: --commit
```

### (f) `--diff-base` combined with `--allow-missing-ledger`

Result: **exit 2**.

Argparse diagnostic:

```text
--diff-base cannot be combined with --allow-missing-ledger: both base and candidate scans must have complete ledger evidence
```

### (g) Candidate ref cannot be resolved

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit nonexistent-ref --diff-base origin/main
```

Result: **exit 2**.

Standard error:

```text
INCOMPLETE: candidate commit cannot be resolved: 'nonexistent-ref'
```

### (h) Base ref cannot be resolved

Command:

```text
python scripts/ci/check_manifest_blob_pins.py --commit origin/main --diff-base nonexistent-ref
```

Result: **exit 2**.

Standard error:

```text
INCOMPLETE: diff base commit cannot be resolved: 'nonexistent-ref'
```

## 8. `gate_ratchet` verification

The equivalent invocation for repository-hygiene workflow step 7 was executed with the output-prefix filter including `VIOLATION`.

Result: **exit 0**.

```text
ratchet: baseline-path=scripts/ci/baselines/manifest-blob-pins.txt
ratchet: baseline-ref=a4db252087781c21934b9750ade71fe9105dccfe
ratchet: base=2 candidate=2 added=0 removed=0
ratchet: current=2 regressions=0 remaining_fixed=0
ratchet: PASS - failure set matches the authorized baseline.
```

`baseline-ref` is resolved at runtime from `origin/main` by the workflow; it is not pinned to this work item's parent commit and may change as `main` advances.


The base and candidate each contain 2 baseline findings; the differential ratchet reports 0 added and 0 removed, with 0 regressions.

## 9. Verification results

All results in this section are measurements from the final implementation worktree. They are local verification results, not a claim that GitHub Actions CI has run.

### 9.1 Unit tests and self-check

| Command | Exit | Observed result |
|---|---:|---|
| `python -m unittest test_failure_set_diff` | 0 | `Ran 10 tests`; `OK` |
| `python -m unittest test_check_manifest_blob_pins` | 0 | `Ran 46 tests`; `OK` |
| `python scripts/ci/failure_set_diff.py --self-check` | 0 | `PASS` |

The 46 manifest-blob-pin tests consist of 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase. All 46 tests passed.

### 9.2 Differential acceptance and CLI validation

The eight scenarios (a) through (h) in Sections 6 and 7 were executed:

- (a) candidate `f0843a8f` against base `0194920a`: exit 1, exactly 4 `NEW` findings.
- (b) candidate and base both `0194920a`: exit 0.
- (c) candidate and base both `f0843a8f`: exit 0; the historical deadlock-closure case.
- (d) absolute check of `origin/main`: exit 1, exactly 2 existing `PATH_MISSING` findings, matching `main`.
- (e) missing `--commit` with `--diff-base`: exit 2.
- (f) incompatible `--diff-base` and `--allow-missing-ledger`: exit 2.
- (g) unresolved candidate ref: exit 2 with the recorded `INCOMPLETE` diagnostic.
- (h) unresolved base ref: exit 2 with the recorded `INCOMPLETE` diagnostic.

The `--allow-missing-ledger` base-scan mode does not suppress non-ancestor repin findings. The measured candidate/base comparison in (a) reports both `NON_ANCESTOR_REPIN` findings and both `NON_MATCHING_REPIN_TRANSITION` findings.

### 9.3 Ratchet

The equivalent step-7 ratchet invocation exited 0 and reported:

- `base=2`
- `candidate=2`
- `added=0`
- `removed=0`
- `regressions=0`
- `remaining_fixed=0`

It ended with:

`PASS - failure set matches the authorized baseline.`

### 9.4 Mutation testing

Two deliberate defects were injected into `failure_set_diff.py` to verify that the tests detect incorrect difference behavior.

**M1 — replace `set(candidate) - set(base)` with `set(candidate)`**

The following **3** tests failed:

- `test_candidate_addition_is_red`
- `test_empty_difference`
- `test_line_number_is_not_part_of_identity`

**M2 — replace the difference result with an unconditional empty list**

The following **4** tests failed:

- `test_candidate_addition_is_red`
- `test_different_subjects_are_distinct`
- `test_different_violation_types_are_distinct`
- `test_new_failure_is_detected`

After restoring the implementation, the file was byte-identical to the verified version:

- SHA-256: `BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D`

The tests were green after restoration.

### 9.5 Other repository gates

| Check | Observed result |
|---|---|
| `python scripts/ci/check_manifest_parse.py` | exit 0; `173 manifests found, 173 parsed, 0 failed` |
| `python scripts/ci/check_bilingual_docs.py` | No new violations on this branch; `main` baseline: 89 violations / 89 baselined / 0 new |
| Extracted repository-hygiene new-step shell script | `bash -n` on the extracted 47-line script; exit 0 |

- **GOV-DOC-002 BOM regression and recovery:** `scripts/ci/failure_set_diff.py` was initially written with a UTF-8 BOM. The GOV-DOC-002 self-check's `run_single_entry_callers` raised `SyntaxError: invalid non-printable character U+FEFF`; the reported case count fell from 392 to 391 (`391 executed, 0 skipped`). The BOM was removed. The file then began with bytes `23 21 2f`, and `ast.parse` succeeded.
- **Review contract migration:** Added `review: PENDING` to `manifest.yaml` in the required nine-key review-contract migration shape. This resolved the `REVIEW_CONTRACT_INVALID` repository-hygiene finding.

## 10. Verification status

**Local implementation verification: PASS.**

Measured results:

- `test_failure_set_diff.py`: 10 tests, exit 0, `OK`.
- `test_check_manifest_blob_pins.py`: 46 tests, exit 0, `OK`; 17 tests already present on `main` before the rebase, 14 differential tests added by this work, and 15 additional tests introduced upstream after the rebase.
- `failure_set_diff.py --self-check`: exit 0, `PASS`.
- Differential acceptance (a): exit 1 with exactly 4 `NEW` findings, comprising 2 `NON_ANCESTOR_REPIN` and 2 `NON_MATCHING_REPIN_TRANSITION`.
- Differential acceptance (b): exit 0 for identical base and candidate `0194920a`.
- Differential acceptance (c): exit 0 for identical base and candidate `f0843a8f`, closing the historical deadlock acceptance case.
- Absolute-mode acceptance (d): exit 1 with the same 2 `PATH_MISSING` findings as `main`; no new absolute-mode violations were introduced.
- CLI rejection/incomplete-evidence cases (e)–(h): all exit 2 with the recorded diagnostics.
- `gate_ratchet` equivalent step-7 invocation: exit 0; base 2, candidate 2, added 0, removed 0, regressions 0, remaining fixed 0.
- Mutation M1: 3 expected tests failed, with names recorded in Section 9.4.
- Mutation M2: 4 expected tests failed, with names recorded in Section 9.4.
- Restored `failure_set_diff.py`: byte-identical to the verified version, SHA-256 `BFF7A0A1C30035549425F859B5335E211BA7B5AB0189D9FD4487917DA85BF54D`; tests green after restoration.
- Manifest parser: 173 manifests found, 173 parsed, 0 failed.
- Bilingual-doc gate: 0 new violations against the `main` baseline of 89.
- Extracted 47-line shell script: `bash -n` exit 0.

**Not yet completed / not claimed:**

- GitHub Actions CI has **not** been run for this implementation.
- Independent review is **NOT_ASSIGNED**.
- Owner acceptance is **NOT_ASSIGNED**.

These local results establish implementation and local verification only. They do not establish CI success, independent approval, Owner acceptance, or merge completion.
