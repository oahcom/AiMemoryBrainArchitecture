# Prompt Snapshot — AID-2027-420 (Issue #3488 / SEC16-05)

Task: Deliver Stage 1 zero-collision Pure-Arch specification and 1:1 EN/ZH bilingual mirrors for Issue #3488 (`[SEC16-05] Phase 2 Partitioned PermissionEpoch, High-Fanout Revocation Propagation & Split-Brain Quarantine/Rejoin Contract`) targeting `release/2026-12-10`.

Constraints:
- Base branch: `origin/release/2026-12-10`
- Zero edits to `crates/**`, `14-ai-development/work-items/INDEX.md`, `main`, or any contested files in open PRs.
- Preserve canonical invariants `I-01`..`I-24` (zero `I-25`) and `I-22` `TO_VALIDATE` honesty labels.
- Deliver:
  1. `09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md`
  2. `docs/en/09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md`
  3. `docs/zh-CN/09-security-governance/phase2-permission-epoch-partitioning-and-high-fanout-revocation-contract.md`
  4. `14-ai-development/work-items/AID-2027-420/{manifest.yaml,prompt-v1.md,session-evidence.md}`
- Run local markdown link integrity, document management, bilingual docs, contract/pure-arch, and test reachability checks to PASS.
