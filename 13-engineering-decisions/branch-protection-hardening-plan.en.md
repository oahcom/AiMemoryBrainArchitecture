---
document_metadata:
  domain: architecture
  role: design-specification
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

- Status: CANDIDATE

# M20-PROTECT — Main Branch Protection Hardening Plan

**Target file:** `13-engineering-decisions/branch-protection-hardening-plan.en.md`  
**Chinese counterpart:** `13-engineering-decisions/branch-protection-hardening-plan.md`  
**Baseline date:** 2026-12-02  
**Baseline commit:** `93ae9faa599d968d9c1fd0608005011aaa2b8571`  
**Protected branch:** `main`  
**Document status:** Configuration design and implementation prerequisites only. This document does not authorize or perform configuration changes.

---

## §1 Required Context Target-State Overview

### 1.1 Current protection state and design principles

A direct GraphQL read of `repository.branchProtectionRules` confirmed that `main` currently has exactly one branch protection rule, with `pattern: main`.

The rule currently has:

- Required status checks enabled.
- Exactly three required contexts:
  - `rust-workspace-test`
  - `BMCP conformance suite (hard gate)`
  - `GOV-DOC-001 structural checks`
- `isAdminEnforced = true`.
- No required approving reviews.
- Strict status checks disabled.
- Code owner reviews disabled.
- Force pushes disabled.
- Branch deletions disabled.

There is also exactly one ACTIVE ruleset, `Protect AID claim refs (tombstones)`. It is unrelated to main's required-check merge gate and does not provide a second required-check mechanism for main.

This plan adopts the following principles:

1. Required context names must match GitHub Actions job display names character for character.
2. Required checks must execute on both ordinary PR and merge queue paths.
3. Jobs in path-filtered workflows must not be unconditionally required.
4. Jobs that only run on push must not become PR required contexts.
5. A permanently skipped job must not be treated as a successful check.
6. Required contexts must be introduced incrementally, with an API-level merge rejection experiment at every stage.
7. Unverified candidates must remain explicitly deferred rather than being represented by invented names or assumed execution results.

### 1.2 Candidate context decision table

“Runs” means that the workflow's trigger and filtering conditions permit job scheduling. It does not mean the check is guaranteed to pass.

| Job display name (exact) | Required? | Reason | Only 13-engineering-decisions/ | Changes under 14-ai-development/ | Only crates/** |
|---|---|---|---|---|---|
| `rust-workspace-test` | Yes; existing | No PR paths filter; supports merge_group | Runs | Runs | Runs |
| `BMCP conformance suite (hard gate)` | Yes; existing | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `GOV-DOC-001 structural checks` | Yes; existing | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `GOV-DOC-002 metadata checks` | Deferred | PR paths allowlist excludes 13 and crates | Does not run | Runs | Does not run |
| `Repository hygiene (hard gate)` | Deferred | Workflow has a PR paths allowlist | Does not run | Runs | Does not run |
| `Work Item manifest schema (read-only baseline)` | Yes; staged | Full PR coverage; supports merge_group; exact full name required | Runs | Runs | Runs |
| `Session Evidence` | Yes; staged | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `Work-item claim uniqueness` | Deferred | Shares the path-filtered document-management workflow | Does not run | Runs | Does not run |
| `Work item ID claim` | No | Job-level if only permits pull_request; skipped on merge_group | Runs | Runs | Runs |
| `Schema non-empty audit (hard gate)` | Yes; staged | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `Bilingual docs coverage (ratchet)` | Yes; staged | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `Prompt-to-commit trace (ratchet)` | Yes; staged | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `Work Item registry validator (hard gate)` | Yes; staged | Full PR coverage; supports merge_group | Runs | Runs | Runs |
| `Branch freshness vs base` | Yes; staged | PR and merge_group execution branches exist; job-level if requires verification | Runs | Runs | Runs |
| `Session identity preflight` | Yes; staged | Safe pull_request and merge_group condition branches | Runs | Runs | Runs |
| `Session identity ratchet` | Yes; staged | Safe pull_request and merge_group condition branches | Runs | Runs | Runs |
| `Required context drift` | No | Workflow has no pull_request trigger | Does not run | Does not run | Does not run |
| `Required context drift baseline` | No | Push-only execution | Does not run | Does not run | Does not run |
| `Merge group coverage` | No | No pull_request trigger | Does not run | Does not run | Does not run |
| `Markdown link integrity (ratchet)` | No | Workflow has no pull_request trigger | Does not run | Does not run | Does not run |
| Other AI Owner worker jobs | No | No pull_request trigger; handle other event workflows | Does not run | Does not run | Does not run |

The additional recommended contexts are based on the exact job display names in A4.

In particular, `Session Evidence self-test (head)`, `Session Evidence self-test (base)`, and `Session Evidence` are three distinct jobs. This plan includes only `Session Evidence` in the final required list. It does not treat the two self-test jobs as interchangeable substitutes.

### 1.3 Exact-name matching conclusions

The following names must be used exactly:

- `GOV-DOC-002 metadata checks`, not `GOV-DOC-002 metadata`.
- `Work Item manifest schema (read-only baseline)`, not `Work item manifest schema`.
- `Repository hygiene (hard gate)`.
- `Work-item claim uniqueness`.
- `Session Evidence`.

GitHub required contexts are exact string matches. A shortened name is not an alias and does not automatically resolve to an existing job.

If the two shortened names from the Owner ruling are entered into `contexts`, GitHub will wait for contexts that do not exist. The result is not an ordinary red check awaiting completion. It is an unsatisfiable expected context, potentially blocking every PR.

### 1.4 Items that cannot be required yet and their prerequisites

**Category one: path-filtered workflows.**

`GOV-DOC-002 metadata checks`, `Work-item claim uniqueness`, and `Repository hygiene (hard gate)` cannot currently be added unconditionally.

Reasons:

- The PR paths allowlist in `document-management.yml` excludes `13-engineering-decisions/**` and `crates/**`.
- The PR paths allowlist in `repository-hygiene.yml` also excludes those directories.
- When a workflow is excluded by its paths filter, its jobs are not scheduled. This is neither a job failure nor a successful result.

The prerequisite for including these contexts is removing the relevant PR paths scheduling restrictions and validating every PR category and the merge queue.

That prerequisite requires changes under `.github/workflows/**`, which are outside this plan's permitted scope. These three contexts therefore remain deferred.

**Category two: jobs permanently skipped in the merge queue.**

`Work item ID claim` has a merge_group workflow trigger, but its job-level if only permits `pull_request`. Consequently, the job does not produce a context in the merge queue. Making it required could prevent merge queue completion.

`Required context drift` has a job condition containing `pull_request || merge_group`, but its workflow has no pull_request trigger. `Required context drift baseline` runs only on push. Neither is eligible to become required.

**Category three: unresolved audit candidates.**

The audit confirms that six checks treated verbally by the team as gates were never included in the required list. However, A2 does not enumerate all six names and their individual mappings.

Names that cannot be established precisely from A4 and A5 must not be invented as facts. Their complete mapping must be calibrated against the original audit materials after the freeze is lifted.

---

## §2 Staged Rollout Sequence

### 2.1 Overall rollout principles

All target contexts must not be added to required in one operation.

The audit found that all 30 sampled merged PRs had `statusCheckRollup = FAILURE` at merge time. Four additional PRs were merged even though a required context was still red.

Immediately expanding the required list would therefore turn historical deficiencies into simultaneous merge blockers for in-flight PRs.

This plan defines three stages. Each stage requires independent validation, control of in-flight PR volume, declaration synchronization, and rollback criteria.

An in-flight PR means an open, unmerged PR targeting main. The limits below are rollout-window control thresholds, not claims about the current number of PRs.

### 2.2 Stage 1: Establish verifiable baseline gates

**New required contexts:**

- `Work Item manifest schema (read-only baseline)`
- `Schema non-empty audit (hard gate)`

The three existing required contexts remain unchanged.

**Prerequisites:**

1. Reduce the number of failures in the full main-branch `check_document_management.py` run from 42 to 0, using the same execution scope and baseline methodology.
2. Obtain actual execution records for both new checks on ordinary PR and merge_group.
3. Verify that `Work Item manifest schema (read-only baseline)` does not depend on a path-filtered workflow.
4. Synchronize `scripts/ci/config/main-required-contexts.json` with the Stage 1 target set.
5. Synchronize the declaration fence block in §7 of `14-ai-development/PR-GOVERNANCE-001.md`.
6. Obtain zero differences from `Required context drift` when comparing the live protection payload against the JSON snapshot.
7. Repeat the #1038-style deliberately failing head experiment and confirm that the merge API rejects a normal merge request when a required check fails.

**Capacity limits:**

- Maximum in-flight PRs: 3.
- Acceptable failures among newly required contexts: 0.
- Acceptable failures among existing required contexts: 0.

Do not proceed if any threshold is exceeded.

**Stage completion verification:**

Create a dedicated test branch and a deliberately failing test PR. Ensure that at least one newly required context has an explicit failure result.

Submit a normal merge API request for that PR and preserve the HTTP status and response body.

Acceptance criteria:

- A failed required check causes the normal merge request to be rejected.
- `mergeable: true` is not accepted as proof of merge eligibility.
- After the failing check is repaired, the normal merge path becomes available again.

### 2.3 Stage 2: Expand repository-wide governance checks

**New required contexts:**

- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

Stage 1 and the three original required contexts remain unchanged.

**Prerequisites:**

1. All Stage 1 checks continue to satisfy their required conditions.
2. `Session Evidence` produces stable, distinguishable results on ordinary PR and merge_group.
3. `Session Evidence self-test (head)` and `Session Evidence self-test (base)` are not incorrectly treated as substitutes for `Session Evidence`.
4. All four new checks complete successfully as scheduled across at least three different categories of test PR.
5. Both declaration files are synchronized.
6. `required-context-drift` agrees with the live protection payload.
7. Repeat the #1038-style deliberately failing head experiment covering all Stage 2 additions.

**Capacity limits:**

- Maximum in-flight PRs: 2.
- Acceptable failures among newly required contexts: 0.
- Acceptable missing contexts in merge_group: 0.

**Stage completion verification:**

Test both failing and successful outcomes for the newly required checks.

For failures, submit a merge request and confirm API rejection. For successful outcomes, confirm that all required contexts are satisfied and that the normal merge path is available.

If merge_group fails to produce any required context, Stage 2 fails and Stage 3 must not begin.

### 2.4 Stage 3: Final protection configuration

**Final required contexts:**

- `rust-workspace-test`
- `BMCP conformance suite (hard gate)`
- `GOV-DOC-001 structural checks`
- `Work Item manifest schema (read-only baseline)`
- `Schema non-empty audit (hard gate)`
- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

Strict status checks are also enabled, requiring the PR branch to be up to date with the target branch.

**Prerequisites:**

1. Stages 1 and 2 have both passed.
2. `GOV-DOC-002 metadata checks`, `Repository hygiene (hard gate)`, and `Work-item claim uniqueness` remain deferred unless their workflow paths restrictions have separately been removed and fully validated.
3. A second independent write identity has been introduced and tested for its ability to submit a valid approving review on another author's PR.
4. The second identity's permissions, ownership, and audit records have been verified.
5. The minimum-one-approval requirement has been validated on an independent test PR.
6. Both declaration files have been synchronized.
7. `required-context-drift` reports no differences against the final protection configuration.
8. A #1038-style failing-head experiment covers all nine target contexts.
9. Every in-flight PR has rerun the target checks, with no permanently absent or unsatisfiable required context.

**Capacity limits:**

- Maximum in-flight PRs: 1.
- Acceptable required-context failures: 0.
- Acceptable PRs awaiting approval: 0.
- Acceptable missing merge_group contexts: 0.

**Stage completion verification:**

Use an isolated test PR to verify separately that:

- A failed required context causes API merge rejection.
- Missing required review approval causes API merge rejection.
- All required contexts passing and the approval requirement satisfied permits the normal merge path.
- Every required context produces an actual result in the merge queue.

Stage 3 is complete only when all criteria pass.

---

## §3 Exact Configuration Changes

### 3.1 Endpoint and final target

Target endpoint:

PATCH `/repos/{owner}/{repo}/branches/main/protection`

The following payloads define proposed configurations for completion of Stage 3. They do not represent executed changes or the currently observed platform state.

The final configuration uses the REST API `contexts` string array and does not simultaneously provide the new `checks` object array.

Rationale:

- This plan requires exact control over required context display names.
- The `contexts` representation directly corresponds to the GraphQL fields observed in this audit.
- It simplifies comparison with the version-controlled JSON snapshot.
- Mixing `checks` objects and `contexts` strings is deferred to avoid unverified differences in names, GitHub App source binding, and compatibility.
- Compatibility between the two representations must be tested after the freeze is lifted, as specified in §6.

### 3.2 Stage 1 PATCH body

Stage 1 retains the three existing contexts and adds two validated, globally scheduled checks.

```json
{
  "required_status_checks": {
    "strict": false,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks",
      "Work Item manifest schema (read-only baseline)",
      "Schema non-empty audit (hard gate)"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": null,
  "required_conversation_resolution": {
    "enabled": false
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

Stage 1 does not require approval because a single write identity cannot provide independent approval.

Strict mode is also not enabled prematurely. This separates validation of the new checks from branch-freshness enforcement.

### 3.3 Stage 2 PATCH body differences

Stage 2 adds these four contexts to the Stage 1 array:

- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

All other protection fields remain unchanged.

The Stage 2 context array must consist of the complete Stage 1 array plus these four entries. No existing required context may be removed.

### 3.4 Stage 3 final PATCH body

The following is the proposed final configuration:

```json
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks",
      "Work Item manifest schema (read-only baseline)",
      "Schema non-empty audit (hard gate)",
      "Bilingual docs coverage (ratchet)",
      "Prompt-to-commit trace (ratchet)",
      "Work Item registry validator (hard gate)",
      "Session Evidence"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 1
  },
  "required_conversation_resolution": {
    "enabled": true
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

`required_linear_history` remains disabled in the final target. The current evidence does not establish the repository's merge strategy, rebase requirements, or compatibility with mandatory linear history. It is therefore excluded from this hardening change.

Enabling `required_conversation_resolution` is a proposed target, not a claim about the current value confirmed by A1. Its original value must be retrieved and recorded before any production PATCH.

### 3.5 Declaration files that must be synchronized

The platform configuration must remain consistent with both of the following files:

1. `scripts/ci/config/main-required-contexts.json`
   - Update the actual required-context set.
   - Do not retain a snapshot inconsistent with the platform configuration.
   - Ensure that `check_required_context_drift.py` passes its comparison against the live protection payload.

2. `14-ai-development/PR-GOVERNANCE-001.md`
   - Update the declaration fence block in §7, which is consumed by `scripts/check_declared_check_contexts.py`.
   - Satisfy the inclusion contract: every platform-required context must appear in the document declaration.
   - Updating explanatory prose without updating the machine-readable fence block is insufficient.

These two files are synchronization prerequisites for implementation after the freeze is lifted. This plan identifies the paths and requirements only; neither file is modified here.

### 3.6 Resolution of the single-writer approval conflict

Owner ruling C-1 requires at least one `required_pull_request_review` approval. However, all 30 sampled merges have `mergedBy = oahcom`.

Section 7 of `PR-GOVERNANCE-001.md` explicitly records that when author, merger, and approver are the same identity, requiring an independent approving review creates a PR deadlock.

Therefore, it is impossible to promise both that `required_pull_request_reviews = 1` is enforced and that all existing single-identity PRs remain normally mergeable.

Three possible paths are:

| Path | Prerequisite | Who can merge | Decision |
|---|---|---|---|
| A: Introduce a second write identity | A second identity has the necessary write permissions and can independently approve another author's PR | An author submits; the second identity approves; an authorized merger completes the merge | Recommended |
| B: Ruleset bypass actor | Explicitly configure and audit a designated bypass actor | Authorized actors may bypass some restrictions within the ruleset's effective scope | Not recommended as the default |
| C: Keep approval requirement BLOCKED | Second identity is not yet available | Normal single-identity PR mergeability cannot be promised | Blocking state for Stage 3 |

Path B must not be treated as an ordinary branch-protection approval exception. The actual effects of ruleset bypass actors on required checks, review requirements, and merge queue behavior must be independently tested. Their use must also be assessed against the protection strength intended by `enforce_admins`.

This plan selects Path A. Until the second identity is available, the required-review tightening remains BLOCKED and must not be replaced by self-approval under the single identity.

---

## §4 Rollback

### 4.1 Mandatory pre-rollback procedure

The first rollback step is to save the original live protection payload. It must not be reconstructed from memory or an older document.

Request:

GET `/repos/{owner}/{repo}/branches/main/protection`

Original-response preservation path:

`evidence/branch-protection/main-before-rollback-20261202.json`

Preserve:

- HTTP status code.
- Original response-body bytes.
- Request timestamp and target repository.
- Identity used for the request and available audit information.
- The corresponding main HEAD.

Do not assume that `restore_branch_protection.py` in the coordination directory is available. It is outside this repository and is not a dependency of this plan.

### 4.2 PATCH body restoring the A1-confirmed values

The following JSON restores the four groups of core values explicitly confirmed by A1: the three required contexts, strict=false, enforce_admins=true, and no required reviews. Other fields use conservative baseline values.

```json
{
  "required_status_checks": {
    "strict": false,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": null,
  "required_conversation_resolution": {
    "enabled": false
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

**Important limitation:** A1 does not establish the original values of `required_conversation_resolution`, `required_linear_history`, or `restrictions`.

The JSON above must therefore not be represented as a field-by-field verified copy of the original payload. Before a production rollback, compare it with the saved GET response and restore the actual original values for all unverified fields. If the original values differ, the GET response takes precedence.

### 4.3 Immediate effects after rollback

After a successful rollback:

1. Additional required contexts from Stages 1, 2, and 3 no longer form prerequisites for merging into main.
2. PRs blocked solely by missing, failing, or unscheduled newly added contexts can return to evaluation against the original three required contexts.
3. The original three required contexts remain mandatory.
4. `enforce_admins` remains enabled; rollback does not automatically grant administrators a bypass.
5. Rollback does not repair failures in the original checks or automatically resolve other merge queue restrictions.

### 4.4 Declaration consistency consequences

Rollback restores the platform configuration, not the declaration files.

If both declaration files still record the Stage 3 final list:

- `scripts/ci/check_required_context_drift.py` will detect a mismatch between the live protection payload and `main-required-contexts.json`.
- The inclusion contract in `scripts/check_declared_check_contexts.py` may still pass because the document declares additional contexts. That does not establish consistency between the declaration snapshot and the actual platform configuration.
- If the JSON snapshot is also not rolled back, Required context drift will continue to fail.

Rollback must therefore create a corresponding declaration-restoration task. Rollback must not be declared complete until the platform configuration and both declaration files are consistent again.

---

## §5 Risks

### 5.1 Risks of blocking in-flight PRs

The current evidence does not provide the individual file lists, branch names, or check results for the 11 in-flight PRs. Consequently, it cannot establish exactly how many will be blocked.

The following table provides a risk forecast by change category:

| PR shape | Expected impact | Main blocking contexts |
|---|---|---|
| Only changes `13-engineering-decisions/**` | The three target jobs in the two path-filtered workflows will not be scheduled; incorrectly requiring them would block these PRs | `GOV-DOC-002 metadata checks`, `Repository hygiene (hard gate)`, `Work-item claim uniqueness` |
| Changes `14-ai-development/**` | The relevant path-filtered workflows can be scheduled; their results still require verification | The three contexts above |
| Only changes `crates/**` | The three path-filtered jobs will not be scheduled; requiring them would block these PRs | The three contexts above |
| Changes only other directories | Depends on each workflow's trigger and filtering scope; it is unsafe to assume every new check executes | Any required context that is not scheduled |
| Merge queue PR | Depends on merge_group events and job conditions | Contexts skipped in merge_group, including `Work item ID claim` |

The estimate for the 11 in-flight PRs must be recorded as follows:

- PRs changing only `13-engineering-decisions/**`: if any exist, incorrectly requiring the three path-filtered contexts exposes all of them to blocking.
- PRs changing only `crates/**`: if any exist, they face the same risk.
- PRs changing `14-ai-development/**`: they are not excluded by the specified paths filters, but can still be blocked by failed checks or other missing required contexts.

Until the actual changed-file lists for all 11 PRs have been retrieved, the affected counts must remain `[待实测校准]`. No unsupported numerical estimate is permitted.

### 5.2 Branch naming and gate distribution

The Owner's temporary merge restriction currently applies:

- Until the full main-branch `check_document_management.py` run reaches exit 0, only `fix/gate-*` PRs are permitted to merge.
- Pure-documentation PRs must have a zero intersection under `--require-changed`.

A branch name matching `fix/gate-*` does not automatically exempt the PR from required checks. It identifies one of the PR categories permitted under the temporary merge policy.

Other branch names must not receive undocumented gate exemptions merely because they contain `docs`, `fix`, `gate`, or `hotfix`.

Observable criterion: record the PR head ref, changed-file set, required contexts, and merge API response together.

### 5.3 Single-writer and approval deadlock

All 30 sampled merges have `mergedBy = oahcom`.

Without a second independent approval identity:

- A PR author cannot provide an independent approving review for their own PR.
- Requiring one approving review may leave ordinary PRs permanently awaiting approval.
- `enforce_admins=true` must not be interpreted as permission for administrators to bypass the review requirement.
- `mergeable: true` does not establish that required review has been satisfied.

Therefore, although the Owner has administrative privileges, the Owner cannot rely solely on administrator status to skip required reviews after the target configuration is enforced.

Observable criterion: a test PR without a valid independent approval must be rejected by the merge API. It can enter the normal merge path only after approval from the second identity.

### 5.4 Risk of merging with red required checks

The audit confirmed four PRs that merged while a required context was red:

- #2173
- #2188
- #2165
- #2192

Two had CANCELLED results and two had FAILURE results. All four results ended before the corresponding merge.

Read-only GraphQL evidence cannot distinguish whether protection had not yet been tightened or whether an administrator bypass occurred. These four cases must not all be attributed to administrator actions.

Observable criterion: after the freeze is lifted, use the admin-only audit interface to inspect the branch protection state and bypass events at the corresponding merge times. Independently validate current API rejection behavior using a deliberately failing test PR.

### 5.5 Cost of not tightening protection

If the protection is not tightened:

1. Checks that the team verbally considers mandatory will still not be equivalent to platform-required checks.
2. The historical 30/30 FAILURE merge pattern will not be adequately governed by the existing three required contexts alone.
3. Checks outside the required list will remain audit signals rather than reliable merge blockers.
4. The Owner has explicitly rejected treating rollup=FAILURE merges as acceptable noise.
5. Platform protection and governance declarations may remain inconsistent.

Observable criterion: continue measuring `statusCheckRollup` at merge time and compare every failed item against the required-context set effective at that time.

### 5.6 Configuration and declaration drift

If the platform configuration is updated before the two declaration files:

- `Required context drift` will fail because the live protection payload differs from the JSON snapshot.
- `check_declared_check_contexts.py` will fail if a platform-required context is absent from the document declaration.

The platform PATCH, JSON snapshot update, and governance-document fence update must therefore be treated as one coordinated change transaction. Performing only one part is insufficient.

Observable criterion: both checks exit 0, and the live required set, JSON set, and document declaration set satisfy their respective contracts.

---

## §6 [Pending Empirical Calibration]

The following items are not sufficiently established by A1–A5. They must be tested after the freeze is lifted. Expected behavior must not be presented as observed platform behavior.

| ID | What must be tested | Command or operation | Acceptance threshold |
|---|---|---|---|
| P01 | Whether REST quota has recovered and PATCH still returns 403 | GET `/repos/{owner}/{repo}/branches/main/protection`; inspect quota response headers; perform a controlled PATCH during an authorized window | GET succeeds and quota permits writes; PATCH does not return 403 due to quota or permissions |
| P02 | Complete original protection payload | GET the same protection endpoint | Preserve the complete response; obtain explicit values for all fields not confirmed by A1 |
| P03 | Interaction between branch protection and the existing ACTIVE ruleset | GET protection; GET `/repos/{owner}/{repo}/rulesets` and relevant ruleset details | Clearly distinguish the effective scope and bypass behavior of both mechanisms |
| P04 | Whether merge queue is actually enabled | GET `/repos/{owner}/{repo}`; GET `/repos/{owner}/{repo}/rulesets`; inspect repository settings and relevant rules | Confirm whether an active merge queue exists; do not infer enablement from merge_group workflow triggers |
| P05 | Compatibility between the `checks` object form and `contexts` | Submit contexts-only and checks-only requests in an isolated test repository | Establish accepted payload forms, display-name matching, and source-binding behavior |
| P06 | Exact platform treatment of missing path-filtered workflow jobs | Create test PRs changing only `13-engineering-decisions/**` and only `crates/**`; read Checks API | Distinguish absent, skipped, neutral, and failure; never treat skipped as success |
| P07 | Actual `Work item ID claim` behavior in merge_group | Create a PR entering the merge queue and inspect merge_group checks | Confirm that job-level if causes a skip that does not produce a successful context satisfying required status checks |
| P08 | Relationship among the three Session Evidence jobs | Read Checks API results for ordinary PR and merge_group | Independently identify all three job names and conclusions; prevent incorrect mapping |
| P09 | Compatibility of `Branch freshness vs base` with strict mode | Test a head commit behind main | Re-evaluate after updating the head; before updating, block merging as expected |
| P10 | Synchronization order for `Required context drift` | Change an isolated configuration snapshot and run the relevant check | Pass when the platform and JSON sets match; fail when they differ |
| P11 | `PR-GOVERNANCE-001.md` fence-block contract | Run `check_declared_check_contexts.py` | Every platform-required context is declared |
| P12 | Full `check_document_management.py` failure count | Run the full check against the main baseline | Failure count decreases from 42 to 0; exit 0 |
| P13 | Real #1038-style merge rejection | Construct a deliberately failing head, submit a merge API request, and preserve the response | Normal merge path is rejected; record HTTP status and body; do not rely only on the mergeable cache |
| P14 | Approval capability of the second write identity | Have the second identity submit an approving review on a test PR authored by another identity | API recognizes valid approval; original author cannot self-approve to satisfy the requirement |
| P15 | Boundaries between single identity and bypass actors | Test using an ordinary write identity and an authorized bypass actor separately | Identify exactly which rules can be bypassed; separately approve risks if required checks or reviews can be bypassed |
| P16 | Actual number of blocked in-flight PRs | Retrieve files, head SHA, checks, and review status for every open PR | Classify every PR; explain every missing required context; totals match the actual open PR count |
| P17 | Consistency across stage declarations and protection configuration | Read live payload, inspect JSON snapshot, and run both declaration checks | All three satisfy their respective set contracts without unexplained differences |
| P18 | Rollback payload recoverability | Save original GET response before rollback; restore in an isolated environment and GET again | Every original protection field matches individually and the restoration request succeeds |

**Final release condition:** P01, P02, P03, P04, P06, P10, P11, P12, P13, P14, P16, P17, and P18 must have auditable results. If any critical item fails, Stage 3 must not be declared complete.

This plan does not modify GitHub configuration. It does not modify workflows, Rust source code, or existing checkers. All configuration payloads are implementation specifications for use after the freeze is lifted. Until prerequisites are satisfied, the Owner authorizes implementation, and independent validation is complete, main retains the protection state empirically established by A1.
