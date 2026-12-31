---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/replay-parity-pr-3976-20261231.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/replay-parity-pr-3976-20261231.md"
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
        - "14-ai-development/reports/replay-parity-pr-3976-20261231.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-31"
      last_verification_note: "Clean-carrier replay verification for PR #3976 (eb555bcda380231627085ec888e4f026500ebfc3) against origin/main 2a5ff57cd710fb53df4af63c9b672a0054156145 and Step B release base 1cf99892574e55ac24c22c7ea9292072572623af: Step A (PR #5173) temporarily withdraws an 8-path gate/test payload to the main baseline, and Step B restores those 8 paths plus this report's three mirrors. Six paths return byte-identically. The required-contexts test module adds 22 lines of explicit main-only skip guards for four tests, and the mutation-suite test module adds an 18-line module-level skip when CI targets main or the release-only mutation suite is absent; no assertion is removed. Release executes all 32 required-context tests and kills 14/14 gate mutants. Six release-only RT paths are excluded from this carrier, four claim-held AID-2027-1025 files remain excluded, and the AID-2027-1294 manifest remains unhandled; none is counted complete. Separate main-target forward-only admin patches remain required."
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
    canonical_scope: "Clean-carrier replay parity and verification record for PR #3976 against origin/main on release/2026-12-31: 8-path temporary withdrawal and restoration, two minimal main-only test guards, six retained RT paths excluded from the carrier, and residual work-item and admin gaps."
    canonical_scope_id: "ai-development/replay-parity-pr-3976-20261231"
    canonical_scope_keywords:
      - "replay-parity"
      - "clean-carrier"
      - "pr-3976"
      - "release-2026-12-31"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Clean-Carrier Replay Parity and Verification Record: PR #3976 (2026-12-31)

- **Source Commit**: historical PR `#3976` (`eb555bcda380231627085ec888e4f026500ebfc3`, parent `1f3e867fe3d1cfc713f97e808dbfb71ed33db5e0`, merged 2026-12-14, base `release/2026-12-14`)
- **Target Main Baseline**: `origin/main` @ `2a5ff57cd710fb53df4af63c9b672a0054156145`
- **Pre-Step-A Release Baseline**: `origin/release/2026-12-31` @ `0cc2e3c0d67e599c34356054788854946464ab80`
- **Step B PR Base (post-Step-A release tip)**: `1cf99892574e55ac24c22c7ea9292072572623af`
- **Carrier Mode**: two-step clean carrier with no issue reference and no commit-combining declaration; both changes use `Related issue(s): NONE` and `no-issue-required`, so the train sees no #3328 payload linkage
- **Outcome Scope**: this record covers an **8-path carrier** that withdraws and restores gate/test paths plus this report's three mirrors. Six additional RT paths remain only on release and are **not delivered** by this carrier. This is **not** a claim that all 14 paths of #3976 are complete on main.

## Root Cause of the Replay Block

- `cherry-pick eb555bcda380` onto `origin/main` is rejected as `cherry_pick_blocked_by_missing_ancestor`: the commit's first parent `1f3e867fe3d1` is release-only and not an ancestor of `main`, so main never received the `#3976` CI gate changes (RT verdict v2, merge_group meta-gate YAML AST, mutation suite).
- The earlier `Aimba-Combine-With-Commit` carrier path is unusable: `#3976` is a poisoned `unit:issue:3328` blocker on the release train, and an isolated simulation with the actual metadata defers a marker-bearing `#5149` as `unit:issue:3328`; without the marker, `#5149` survives as `unit:solo:pr:5149`. This carrier therefore carries neither the issue key nor the combine marker.
- Release `scripts/test_check_required_contexts_merge_group.py` (blob `f0957fc98d3af77fa065a41fa168ab2798d415e9`) has 32 tests while main's blob `0e7c46ef6367ae4184cb683a8a03ae7a95617a3d` has 15. Restoring the release module directly on main fails 16 release-only expectations tied to workflow concurrency and checker capabilities main lacks, while retaining it during the Step A withdrawal fails 15 checks against the older gate scripts. The module is therefore withdrawn and restored with the gate code, with explicit main-only skips for four release-only tests.
- A first 14-path design is not implementable within the repository gates. The PR size guard rejects it at **5489/4000 logical lines** when all release-only RT paths are withdrawn, and no bypass or hotfix label is used. The work-item manifest guard references the retained RT schema and test; the retained RT test imports both RT modules and the mutation-suite module. Resetting the checkers in Step A also makes five mutation-suite mutants lose their anchors and fail. These dependencies require a smaller carrier and one additional guarded test restoration.

## Carrier Design

- **Step A (release baseline withdrawal, PR #5173)**: withdraws exactly **8 paths**. Six paths are reset to exact `origin/main` blobs: `scripts/check_declared_check_contexts.py`, `scripts/check_governance_operation_traceability.py`, `scripts/check_required_contexts_merge_group.py`, `scripts/test_check_declared_check_contexts.py`, `scripts/test_check_required_contexts_merge_group.py`, and `tests/test_check_governance_operation_traceability.py`. Two release-only test paths absent from main are removed: `tests/ci/fast_track/test_check_declared_check_contexts_contract.py` and `tests/merge_group/test_run_gate_mutation_suite.py`. The earlier Step A PR #5170 was closed as superseded; its branch and head are preserved, and #5149 remains closed.
- **Transitional risk**: Step A restores the older gate scripts and removes the two release-only test modules while keeping all runtime RT modules, the schema, the mutation-suite runner, and the retained RT tests. The required-contexts tests run all 15 main-compatible checks; the mutation-suite test is absent during this intermediate state. No workflow or release/main branch configuration is changed. Step B must merge to restore the full release test protection.
- **Step B (clean restoration)**: restores the same **8 paths** and adds this report's three bilingual mirrors. Six paths return byte-identically to the release payload. Two test modules receive minimal guards only, detailed below. No product/runtime behavior, workflow, governance-protection file, or work-item file is modified.
- **Six retained release-only RT paths**: `scripts/ci/rt_gates_provenance.py`, `scripts/ci/rt_verdict_v2.py`, `scripts/ci/schemas/rt_verdict_v2.schema.json`, `scripts/run_gate_mutation_suite.py`, `tests/merge_group/test_rt_verdict_v2_and_provenance.py`, and `tests/ci/fast_track/test_rt_gates_provenance_contract.py`. They remain byte-identical to the release payload and absent on `main`. They are excluded from this carrier and are **not counted as delivered**. The retained RT test imports both RT modules and the mutation-suite runner, and the AID-2027-1294 manifest references the schema and the retained RT test.
- **Unhandled work items**: the four claim-held files under `14-ai-development/work-items/AID-2027-1025/` (`manifest.yaml`, `prompt-v1.md`, `prompt-v2.md`, `session-evidence.md`) remain untouched and excluded. A separate main-targeted forward-only admin patch preserves them byte-identically (266 lines, SHA-256 `d8fd450969e5c6700c506988638fdce6d1595c220b032ac69216ad16a7a55dd9`). The `14-ai-development/work-items/AID-2027-1294/` manifest and its untouched prompt/session-evidence siblings remain unhandled because the manifest still references the retained schema and test. None of these work-item files is deleted, modified, or claimed complete.

## Exact Test-Guard Diffs

### Required-contexts test module

- Release blob `f0957fc98d3af77fa065a41fa168ab2798d415e9` becomes Step B blob `da6aa8aec2a480cdaa7f3df564ae36dd7c6bd657`: **22 added lines, 0 deletions**. No assertion is deleted or changed. The complete literal diff is:

```diff
diff --git a/scripts/test_check_required_contexts_merge_group.py b/scripts/test_check_required_contexts_merge_group.py
index f0957fc98d..da6aa8aec2 100644
--- a/scripts/test_check_required_contexts_merge_group.py
+++ b/scripts/test_check_required_contexts_merge_group.py
@@ -10,6 +10,7 @@ from __future__ import annotations
 
 import contextlib
 import io
+import os
 import sys
 import tempfile
 import textwrap
@@ -408,6 +409,23 @@ class GateTest(unittest.TestCase):
 
 
 
+def _targets_main_branch() -> bool:
+    """Return whether CI is running for main, without inspecting tested behavior."""
+    base_ref = os.environ.get("GITHUB_BASE_REF", "").strip()
+    ref = os.environ.get("GITHUB_REF", "").strip()
+    return (
+        base_ref == "main"
+        or ref == "refs/heads/main"
+        or ref.startswith("refs/heads/gh-readonly-queue/main/")
+    )
+
+
+_SKIP_RELEASE_ONLY_ON_MAIN = unittest.skipIf(
+    _targets_main_branch(),
+    "release-branch regression coverage for #3639/#4234; main predates those features",
+)
+
+
 class TestStandardizedWorkflowConcurrency(unittest.TestCase):
     """Regression coverage for issue #3639 P0 CI concurrency standardization."""
 
@@ -453,6 +471,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
             suffix = f"{event_name}-{ref}"
         return f"{workflow}-{suffix}", (event_name == "pull_request")
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_standardized_workflows_declare_exact_non_colliding_concurrency(self):
         import yaml
 
@@ -467,6 +486,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
                 self.assertEqual(conc.get("group"), self.EXPECTED_GROUP)
                 self.assertEqual(conc.get("cancel-in-progress"), self.EXPECTED_CANCEL)
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_no_push_workflow_uses_literal_cancel_in_progress_true(self):
         import yaml
 
@@ -487,6 +507,7 @@ class TestStandardizedWorkflowConcurrency(unittest.TestCase):
                     f"{path.name} must not set literal cancel-in-progress: true on push",
                 )
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_required_context_execution_workflow_dispatch_scopes_by_pr_input(self):
         import yaml
 
@@ -820,6 +841,7 @@ jobs:
             [],
         )
 
+    @_SKIP_RELEASE_ONLY_ON_MAIN
     def test_status_functions_always_and_not_cancelled_are_merge_group_safe(self) -> None:
         from check_required_contexts_merge_group import (
             is_constant_false_if,
```

### Mutation-suite test module

- Release blob `6b6b7dc71c31fdd7bd3d435ce11be19306009bb5` becomes Step B blob `ac097012513204027ff7245c9f3d86822473d6d6`: **18 added lines, 0 deletions**. The guard is evaluated at module level before importing the release-only `run_gate_mutation_suite` module: it raises `unittest.SkipTest` when CI targets `main` or when that module is absent. Release CI runs every original test and all 14 mutants; main skips the module and has no import failure. No assertion is removed. The complete literal diff is:

```diff
diff --git a/tests/merge_group/test_run_gate_mutation_suite.py b/tests/merge_group/test_run_gate_mutation_suite.py
index 6b6b7dc71c..ac09701251 100644
--- a/tests/merge_group/test_run_gate_mutation_suite.py
+++ b/tests/merge_group/test_run_gate_mutation_suite.py
@@ -3,6 +3,7 @@
 
 from __future__ import annotations
 
+import os
 import sys
 import tempfile
 import unittest
@@ -13,6 +14,23 @@ SCRIPTS_DIR = REPO / "scripts"
 if str(SCRIPTS_DIR) not in sys.path:
     sys.path.insert(0, str(SCRIPTS_DIR))
 
+
+def _targets_main_branch() -> bool:
+    """Return whether CI is running for main, without inspecting tested behavior."""
+    base_ref = os.environ.get("GITHUB_BASE_REF", "").strip()
+    ref = os.environ.get("GITHUB_REF", "").strip()
+    return (
+        base_ref == "main"
+        or ref == "refs/heads/main"
+        or ref.startswith("refs/heads/gh-readonly-queue/main/")
+    )
+
+
+if _targets_main_branch() or not (SCRIPTS_DIR / "run_gate_mutation_suite.py").is_file():
+    raise unittest.SkipTest(
+        "release-branch mutation-suite coverage; main lacks the release-only mutation suite module"
+    )
+
 import run_gate_mutation_suite as suite  # noqa: E402
 
 
```

## Verification

- **Step A (#5173) final head `e697e19e8304dd54d1ae48ffa6fe4cfcb65c7468`**: exact merge-group unittest **Ran 15 tests ... OK**; targeted pytest including the checker/traceability tests, all `tests/ci/fast_track`, all `tests/merge_group`, and AC-3 fail-closed fixtures **772 passed, 2 skipped, 754 subtests**; declared-check mutation tests **PASS (both mutations detected)**; test reachability **276/276**, gate wiring 56/4/4/0; declared-check contexts, merge-group required-context wiring, and governance operation traceability gates **PASS**; work-item manifest schema gate **0 new-manifest noncompliance, 0 regressions**; PR size guard **8/50 files, 2322/4000 lines** (220 additions, 2102 deletions). This head was verified against pre-Step-A release base `0cc2e3c0d67e599c34356054788854946464ab80`; subsequent unrelated release advances (including clean-carrier pairs #5172/#5174, #5175/#5176, #5177, and the main-to-release sync #5178) lead to the Step B PR base `1cf99892574e55ac24c22c7ea9292072572623af`. None of those advances overlaps the 8 carrier paths or the 6 retained RT paths.
- **Step B on the post-Step-A release base with both guards**: exact merge-group unittest **Ran 32 tests ... OK**; targeted pytest plus all `tests/ci/fast_track` and `tests/merge_group` **817 passed, 2 skipped, 772 subtests**; declared-check mutation tests **PASS**; gate mutation suite **14/14 killed (100%)**; reachability **279/279**, gate wiring 56/4/4/0; declared-check, required-context, and governance traceability gates **PASS**; manifest gate **0 noncompliance, 0 regressions**; PR size guard **PASS (9/50 logical files, 2564/4000 logical lines; 11 total files and 2968 total lines with mirrors)**. The two guarded modules execute their full release coverage; no release assertion is skipped.
- **Simulated main after the 8-path carrier (Step A+B net), without admin patches**: the six retained RT paths are absent as required. Exact merge-group unittest **Ran 32 tests ... OK (skipped=4)**; targeted pytest plus all fast-track/merge-group tests **722 passed, 7 skipped, 557 subtests** (the skip count comprises four required-context guards, one module-level mutation-suite skip, and two pre-existing skips); declared-check mutation tests **PASS**; reachability **240/240**, gate wiring 51/3/3/0; declared-check, required-context, and governance traceability gates **PASS**. The release-only mutation-suite runner is absent on main, so the module-level guard avoids importing it; the full 14/14 gate-mutation run is a release-only result.
- **Main cherry-pick documentation-gate baseline note**: on the simulated main tree, `check_bilingual_docs.py` and the PR body path-claims check pass. `check_document_management.py --require-changed origin/main` reports four pre-existing DM-12 errors for `docs/en/14-ai-development/reports/attestations/wave1-2026-12-18.md`, `wave2-2026-12-18.md`, and their `docs/zh-CN` mirrors (missing `bilingual_counterpart.source`). The same four errors reproduce on an unmodified `origin/main` worktree; they are not introduced by this carrier, and the release-targeted document-management gate passes.
- **Six-path main-target forward-only RT admin patch**: adds the retained RT modules, schema, mutation-suite runner, retained RT test, and provenance contract test as new files (3203 lines, 129000 bytes, SHA-256 `7178fd905df00b24ef63b3f40d4c5b6f8f98c8df53f9e245026a96f085ccac33`). It is **not applied** to main by this carrier. On the simulated main+Step B tree it passes `git apply --check`; after application, targeted pytest is **766 passed, 7 skipped, 663 subtests**, declared-check mutation tests pass, gate mutation is **14/14**, and reachability is **242/242**. These results verify a proposed admin follow-up only; they do not make the retained paths complete.
- **Final main difference from `origin/main` (before admin patches)**: the 8 carrier paths plus this report's three files = **11 paths**. No release or main test is deleted; two test modules carry only additive guards. The AID-2027-1025 four-file patch also passes `git apply --check` on the simulated main+Step B tree and remains unapplied.
- **Release differences**: the Step B PR restores 8 carrier paths and adds this report's three mirrors = **11 paths** relative to its post-Step-A release base. Across Step A and Step B, the carrier's net effect relative to the pre-Step-A release baseline is the two guarded test modules plus this report's three mirrors; unrelated release changes outside this carrier are not included in that net effect. All other carrier paths return byte-identically to their release blobs. `check_document_management.py --require-changed origin/release/2026-12-31` and `check_bilingual_docs.py` pass on the Step B report mirror set.
- **Scope**: clean-carrier replay record, minimal guard documentation, and verification. Step A's temporary withdrawal is the only transitional risk; Step B restores the release protection. Six RT paths, four claim-held AID-2027-1025 files, and the unhandled AID-2027-1294 manifest remain outside this carrier and are not claimed complete.
