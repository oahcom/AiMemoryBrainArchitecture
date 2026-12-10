# Prompt Snapshot — AID-2027-418 (Issue #3459 / SR19-05)

Task: Deliver Stage 1 zero-collision Pure-Arch specification and 1:1 EN/ZH bilingual mirrors for Issue #3459 (`[SR19-05] Phase 2+ Split-DB Fencing Epoch Lease Authority, Asymmetric PENDING_D1/D4 Recovery & Zero-Rollback Compensation (SC-5D-04)`) targeting `release/2026-12-10`.

Constraints:
- Base branch: `origin/release/2026-12-10`
- Zero edits to `crates/**`, `14-ai-development/work-items/INDEX.md`, `main`, or any contested files in open PRs.
- Preserve canonical invariants `I-01`..`I-24` (zero `I-25`).
- Deliver:
  1. `10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md`
  2. `docs/en/10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md`
  3. `docs/zh-CN/10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md`
  4. `14-ai-development/work-items/AID-2027-418/{manifest.yaml,prompt-v1.md,session-evidence.md}`
- Run local markdown link integrity, document management, bilingual docs, contract/pure-arch, and test reachability checks to PASS.
