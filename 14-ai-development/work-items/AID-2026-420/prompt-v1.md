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
        - "14-ai-development/work-items/AID-2026-420/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Specification registered; implementation not started; independent review pending."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "manifest-base-pointer"
      - "cross-repository-validation"
      - "pr-merge-ref"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-420 — Implement repository-qualified manifest base-pointer validation

## Role and authority boundary

You are the implementation session for AID-2026-420 in
oahcom/AiMemoryBrainArchitecture.

The accepted specification is the design recorded in this Work Item and
the decisions below. Implement only after the SESSION_OWNER has separately
authorized the exact implementation paths and the current branch/head.
This prompt describes the required implementation; it does not itself grant
repository write, commit, push, PR Ready, merge, or branch-protection authority.

Do not modify AID-2026-313/manifest.yaml, the base-pointer baseline,
PR #161, Issue #1562, branch protection, merge-queue configuration, or
unrelated work-item records.

Do not claim that a test, gate, workflow, or manual experiment passed unless
you actually ran it and can provide its command, exit code, and unabridged
relevant output. If it was not run, say NOT RUN. Never turn a planned test
into a reported result.

## Objective

Extend scripts/ci/check_manifest_base_pointers.py so that a manifest's
base_commit_sha is validated in the Git repository named by that manifest,
rather than being treated as an object that must exist in the brain
repository's local object database.

The checker must establish all of the following for a cross-repository
declaration:

1. The declared repository identity is valid and is restricted to GitHub
   owner/repository identities on github.com.
2. The declared SHA resolves to a commit in that repository.
3. The manifest's declared PR number identifies a fetchable PR merge ref.
4. The first parent of refs/pull/<PR_NUMBER>/merge is the PR base commit;
   the second parent is the PR head commit.
5. The PR base commit is in the history of the declared base branch.
6. The manifest's base_commit_sha is an ancestor of the PR base commit.
7. All required Git evidence is complete enough to prove the result.
8. Any inability to establish the evidence is INCOMPLETE, not a false
   INVALID or POLICY conclusion.
9. The existing exact-finding baseline cannot suppress an INCOMPLETE result.

Do not use the GitHub REST compare endpoint or REST pull-request metadata
as the cross-repository validation path. The accepted strategy is Git-only:
use the PR merge ref and its parent identities. Do not claim that this
proves the PR base.ref string independently; the first-parent commit is
the Git evidence used for the PR base identity.

## Finalized implementation conditions

1. Repository parsing and safety
   - Read the top-level repository declaration.
   - Accept a strict owner/repository identity and supported GitHub HTTPS,
     SSH, or git@github.com forms.
   - Normalize accepted forms to owner/repository.
   - Reject malformed identities, unexpected hosts, unsupported protocols,
     extra path components, query/fragment tricks, credentials, and
     ambiguous values as INVALID.
   - Do not accept arbitrary URLs, arbitrary hosts, local paths, or
     user-controlled Git transport helpers.
   - Do not silently fall back to the local repository when an explicit
     repository value is malformed or null.
   - Preserve the existing same-repository behavior where it is already
     valid and covered by regression tests.
   - Do not permit manifest values to cause arbitrary network access.

2. Isolated Git object database
   - For each cross-repository validation, use a newly created isolated
     temporary bare Git object database.
   - Do not fetch into, write to, or alter the brain repository's object
     database, refs, index, or working tree.
   - Use explicit GitHub HTTPS remotes and explicit refspecs.
   - Disable tag fetching; do not fetch all refs.
   - Ensure temporary resources are cleaned in finally-style cleanup on
     success, error, timeout, and interruption.
   - Never persist a cache or downloaded repository state between scans.

3. PR base and head identity
   - Fetch refs/pull/<PR_NUMBER>/merge from the declared repository.
   - Resolve the fetched merge commit and inspect its commit object.
   - Require exactly the expected two-parent merge structure.
   - First parent is the PR base commit; second parent is the PR head.
   - Missing ref, missing object, malformed parent count, malformed commit,
     or an unresolvable identity is INCOMPLETE unless the evidence proves
     a confirmed invalid declaration.
   - Do not substitute FETCH_HEAD, the current base-branch tip, the PR head,
     or a REST compare result for the PR base first parent.

4. Base-branch consistency
   - Fetch the explicitly declared refs/heads/<base_branch>.
   - Verify that the PR merge ref's first parent is an ancestor of the
     fetched declared base-branch tip.
   - A branch that has advanced after the PR base is acceptable when the
     PR base remains in its history.
   - Missing branch, fetch failure, incomplete graph, or inability to prove
     this ancestry is INCOMPLETE.
   - A confirmed contradiction is POLICY, not INCOMPLETE.

5. Manifest base-pointer ancestry
   - Verify that base_commit_sha resolves to a commit in the declared
     repository.
   - Verify that base_commit_sha is an ancestor of the PR merge ref's
     first parent.
   - Equality is valid.
   - Do not test only against the current base-branch tip.
   - A confirmed non-ancestor result from a complete object graph is POLICY.
   - Missing objects or incomplete history are INCOMPLETE.

6. Bounded history completion
   - Start with a bounded shallow fetch (initial depth 200).
   - If a negative ancestry result may be caused by shallow history, deepen
     incrementally (increments of 200) and retry.
   - A negative ancestry result in a shallow repository is never sufficient
     to emit POLICY.
   - Apply a documented maximum depth/attempt budget.
   - If the budget is exhausted before ancestry can be proved or disproved,
     emit INCOMPLETE.
   - Do not silently treat a shallow negative as a complete-history result.

7. Ref stability and retry
   - Record the PR merge-ref identity before the ancestry checks.
   - Re-fetch or re-resolve the PR merge ref after the checks.
   - If the identity changed during validation, retry the complete
     cross-repository validation a bounded number of times.
   - If it continues to change, emit INCOMPLETE with a stable reason such
     as remote_base_changed_during_validation.
   - Do not combine the first parent from one merge-ref version with the
     second parent or branch evidence from another version.

8. Fail-closed classification and baseline ordering
   - INVALID: malformed SHA, malformed explicit repository identity,
     confirmed object type other than commit, or another confirmed
     declaration-format violation.
   - POLICY: complete Git evidence proves that the declared base commit
     is not an ancestor of the PR base, or proves a confirmed contradiction
     with the declared base branch.
   - INCOMPLETE: network failure, timeout, inaccessible repository,
     missing/unavailable PR merge ref, missing branch, unavailable object,
     shallow/incomplete history after the bounded deepen budget, unstable
     remote ref after bounded retry, malformed/incomplete Git response,
     or any other inability to establish the required facts.
   - Do not downgrade INCOMPLETE to INVALID or POLICY merely because the
     expected evidence could not be retrieved.
   - Add a hard_incomplete decision that is evaluated before baseline
     comparison. If any hard INCOMPLETE condition exists, return exit code 2
     before comparing the exact-finding baseline.
   - Keep confirmed INVALID/POLICY findings on the existing failure path.
   - Do not let an existing baseline entry suppress INCOMPLETE.
   - Do not modify the baseline to make the candidate pass.
   - When a repaired finding disappears, allow the normal BASELINE_STALE
     process to report it; do not add a replacement baseline entry.

9. Cache and compatibility boundaries
   - Any cache is scan-local only and keyed by the full repository identity
     plus the relevant SHA, PR number, or ref identity.
   - Do not reuse an object, PR, or ancestry result across repositories.
   - Do not write cache state to disk or persist it across invocations.
   - Keep same-repository validation behavior and existing CLI behavior
     compatible unless a specific regression test proves a necessary
     change.
   - Keep output deterministic and distinguish INVALID, POLICY,
     INCOMPLETE, and any existing external-repository informational result.
   - Do not change unrelated manifest fields or claim-ledger semantics.

## Offline test requirements — exactly 24 tests

Add or update offline tests using fake Git runners, fixture repositories,
and temporary local bare repositories. Tests must not contact GitHub,
the public internet, or any live API. The tests must prove:

01. A valid owner/repository identity is accepted and normalized.
02. A valid GitHub HTTPS URL is normalized to owner/repository.
03. A valid GitHub SSH or git@ URL is normalized to owner/repository.
04. A malformed explicit repository value is INVALID and is not treated
    as the local repository.
05. An unexpected host, protocol, credential, or path form is rejected
    without making a network request.
06. A valid external commit object is resolved as a commit in the declared
    repository's isolated object database.
07. A missing external commit object is classified according to the
    established complete/incomplete evidence, never guessed.
08. A blob or tree supplied where a commit is required is INVALID.
09. The PR merge ref is fetched by explicit refspec and its first parent
    is used as the PR base.
10. The PR merge ref's second parent is identified as the PR head and is
    never substituted for the PR base.
11. A missing PR merge ref is INCOMPLETE.
12. A merge ref with an unexpected parent count or malformed commit data
    is INCOMPLETE.
13. A PR base that is an ancestor of the declared base-branch tip passes
    the base-branch consistency check.
14. A branch that advanced after the PR base still passes when the PR base
    remains in its history.
15. A confirmed PR-base/base-branch contradiction is POLICY.
16. A manifest base commit equal to the PR base commit passes.
17. A manifest base commit that is an ancestor of the PR base passes.
18. A complete-history non-ancestor result is POLICY.
19. A shallow negative ancestry result triggers deepening and is not
    prematurely classified as POLICY.
20. A history that remains incomplete after the configured deepen budget
    is INCOMPLETE.
21. Network failure, timeout, inaccessible repository, and unavailable
    required ref evidence are INCOMPLETE.
22. A PR merge-ref identity change during validation triggers the bounded
    retry; persistent change is INCOMPLETE.
23. A scan-local cache is repository-qualified and cannot leak a result
    across two repositories or two PR identities.
24. An INCOMPLETE finding returns exit code 2 before baseline comparison;
    a matching baseline entry cannot suppress it.

If one test combines several failure modes, it must still assert each
required classification and side-effect boundary explicitly. Keep the
suite deterministic and independent of network availability.

## Out of scope

- Do not change AID-2026-313/manifest.yaml or its claim record.
- Do not change the base-pointer baseline or add a baseline exception.
- Do not modify PR #161 in oahcom/chatgpt-session-ops.
- Do not modify Issue #1562.
- Do not modify branch protection, required checks, merge queue, or
  repository Actions permissions.
- Do not introduce a PAT, token, secret, REST compare dependency, or
  network-dependent CI test.
- Do not modify unrelated work items, manifests, or workflows.
- Do not claim that this implementation resolves AID-2026-313's separate
  claim-binding issue.
- Do not mark the PR Ready, merge it, or close Issue #1499.

## Required implementation report

When implementation is actually authorized and performed, report:
- exact repository, branch, base SHA, and implementation head SHA;
- exact changed paths;
- the 24 test names and actual command output;
- every gate command, exit code, and relevant output;
- whether any network access occurred during tests (expected: none);
- the actual PR merge-ref fixture identities used in offline tests;
- any test or gate not run, explicitly marked NOT RUN;
- any unresolved limitation or INCOMPLETE case.

Never report planned tests as executed tests. Never invent test output,
commit identities, PR metadata, session identifiers, or evidence.
