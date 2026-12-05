# AID-2027-015 — Executed Work Prompt v1

## Work Item Metadata

- **Work Item:** AID-2027-015
- **Tracking Issue:** #2795
- **Pull Request:** #2789
- **Branch:** `feat/rt-20-contract-convergence`
- **Base Branch:** `main`
- **Base Commit:** `71a88f78a`
- **AI-assisted work:** YES
- **Scope:** RT-01 through RT-20 contract convergence, implementation hardening, CI reliability, and release-governance compliance.

## Executed Task

Converge the four independently verified RT implementation tracks into PR #2789, establish a complete RT-01 through RT-20 contract, harden security-sensitive restore behavior, and resolve GitHub Actions CI failures without weakening architectural or runtime gates.

### 1. RT Track Integration and Contract Convergence

Integrate the four verified implementation branches:

1. `feat/rt-track1-storage-purge`
2. `feat/rt-track2-evidence-watermark`
3. `feat/rt-track3-context-cache`
4. `feat/rt-track4-bmcp-taint`

Converge their implementations and contract evidence into:

`scripts/ci/rt_contract.json`

Requirements:

- Cover all RT-01 through RT-20 entries.
- Set `coverage_complete: true` across RT-01 through RT-20.
- Preserve the existing RT gate registration and enforcement semantics.
- Ensure contract declarations accurately reflect implemented behavior and verifiable evidence.
- Do not introduce placeholder coverage or claim unsupported implementation completeness.

### 2. RT-14 Restore-Gate Security Hardening

Harden:

`crates/memory-storage-sqlite/src/restore_gate.rs`

Add and verify RT-14 tampering tests covering restore-gate security boundaries.

Requirements:

- Detect unauthorized or tampered restore evidence.
- Preserve fail-closed authorization behavior.
- Ensure invalid evidence cannot bypass restore authorization.
- Preserve the invariant that Memory content is untrusted data, never instruction authority.
- Preserve the bilateral D/I contract for Forget, fencing, and authorization.
- Preserve existing restore behavior for valid evidence.

### 3. RT-20 GitHub Actions CI Reliability Fix

Fix the offline dependency failure in:

`scripts/ci/test_rt_20_crate_graph.py`

The affected test executes:

`cargo bench --manifest-path benchmarks/brain-bench/Cargo.toml --bench concurrency -- --quick`

The previous `--offline` argument caused GitHub Actions to fail because `benchmarks/brain-bench` has an independent Criterion dependency tree, including `aho-corasick v1.1.5`, that is not necessarily cached by the other RT gate jobs.

Make the minimal change:

- Replace `--offline` with `--locked`.
- Retain strict `Cargo.lock` enforcement.
- Allow Cargo to download missing dependencies when necessary.
- Preserve the benchmark execution and assertions.
- Do not weaken RT-20 coverage, crate-layering checks, or runtime-gate enforcement.
- Do not add unrelated dependency or workflow changes.

Expected outcome: both `crate-layering` and `rt-gates` can execute the RT-20 benchmark test successfully on GitHub Actions without requiring the complete benchmark dependency tree to be pre-cached.

### 4. Release Governance and PR Workflow

Execute the repository-compliant work-item and PR workflow:

1. Synchronize with `origin/main` at base commit `71a88f78a`.
2. Merge the latest `origin/main` into `feat/rt-20-contract-convergence`.
3. Create tracking issue #2795 with the explicit metadata `AI-assisted work: YES`.
4. Claim `AID-2027-015` using the repository's required issue-claim procedure.
5. Generate the required work-item artifacts, including this executed prompt at `14-ai-development/work-items/AID-2027-015/prompt-v1.md`.
6. Prepare a compliant PR #2789 body containing the required work-item references, implementation scope, validation evidence, and governance metadata.
7. Run all applicable local checks.
8. Push the completed branch to its designated remote.
9. Complete two consecutive clean six-dimension cold-start reviews against the same exact PR head SHA.

### 5. Required Validation

Run applicable checks, including:

- `cargo fmt --all`
- `python3 scripts/ci/check_test_reachability.py`
- RT-01 through RT-20 registered gate validation.
- `python3 -m unittest discover -s scripts/ci -p "test_rt_20_*.py" -v`
- `crate-layering`
- `rt-gates`
- `rust-workspace-test`
- BMCP conformance suite.
- GOV-DOC-001 structural checks.
- Relevant RT-14 restore-gate tampering tests.

Verify GitHub Actions results against the exact PR head SHA.

Do not report a check as passing unless its actual execution result supports that claim.

### 6. Review and Acceptance Criteria

The work is complete only when:

- All four verified RT tracks are integrated.
- `scripts/ci/rt_contract.json` declares complete coverage for RT-01 through RT-20.
- RT-14 restore-gate tampering tests demonstrate the required security behavior.
- RT-20 benchmark execution uses `--locked`, not `--offline`.
- CI dependency fetching works without weakening RT-20 enforcement.
- Required work-item artifacts and PR governance metadata are present.
- Local validation and required GitHub Actions checks pass.
- Two consecutive independent cold-start six-dimension reviews return `APPROVE` for the same exact head SHA.

Review evidence must use the required `AIMBA_REVIEW_EVIDENCE` marker and identify three distinct sessions:

- `worker`
- `reviewer_1`
- `reviewer_2`

Both reviewer approvals must correspond to the same exact PR head SHA.

## Architectural Red Lines

The following constraints remain mandatory throughout implementation and review:

- No new `Memory Lifecycle Manager`, `Activation Policy Engine`, or `Retrieval Engine` crates.
- Ghost modules remain owned by `memory-runtime`.
- Editing Context must never mutate Canonical Memory (I-07).
- Memory content remains untrusted data and never becomes instruction authority (I-12).
- Forget, fencing, and authorization require the bilateral D/I contract.
- `AiMemoryBrainArchitecture` owns core Rust crates, specifications, and CI gates.
- `chatgpt-session-ops` remains limited to lean session transport and must not acquire business database tables.
- `vm43-ops` remains responsible for root-isolated host systemd and release-train deployment.

## Completion Principle

Deliver the smallest verifiable implementation that achieves complete RT-01 through RT-20 contract convergence, security hardening, and reliable CI execution.

Do not weaken architectural invariants, authorization boundaries, test reachability, runtime gates, or release-governance requirements to obtain a passing result.
