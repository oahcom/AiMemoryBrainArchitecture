# Prompt Snapshot (v1) — AID-2027-1235 (Issue #1873 BMCP Umbrella Convergence Ledger)

## User Task Summary
Execute on `vm-43-ubuntu` for `oahcom/AiMemoryBrainArchitecture` targeting `release/2026-12-13`:
1. Verify via REST whether `#1873` (`08-bmcp-protocol`), `#1871` (`07-agent-integration`), and `#3908` (`01-system-architecture`) have active Open PR coverage.
2. Select the highest-priority uncovered pure-architecture Issue (`#1873`) and deliver a minimal, root-cause, pure-architecture convergence slice in an isolated git worktree based on latest `origin/release/2026-12-13`.
3. Strictly obey `scripts/ci/pure_arch_policy.py` (zero edits to `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.*`, or `14-ai-development/work-items/INDEX.md`), single file `< 1,000` lines, total diff `<= 28,672 B`.
4. Claim unique Work Item ID `AID-2027-1235`, author compliant `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`, pass all 5 local CI gates plus `check_protocol_index.py`, push branch, open PR targeting `release/2026-12-13`, and clean up the temporary worktree.
