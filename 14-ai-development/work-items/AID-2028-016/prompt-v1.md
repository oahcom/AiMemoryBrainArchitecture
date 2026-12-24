Create a clean 1-to-1 retroactive attestation PR targeting `release/2026-12-24` for historical PR #4137 (commit `457d9d2e0b8218f6eb2399a06ec7405c837bf42b`, `ci(reference-model): wire 06-memory-context/reference-model tests into ci-docs-protocol-hygiene PR gate (Refs #4109)`), which currently blocks `unit:issue:4109,4135` (`#4232` `30b04f30f186`) as an unverified sibling.

Requirements:
1. Work in an isolated `/tmp/amba-attest-pr4137-XXXXXX` clone and delete it before replying.
2. Never touch `oahcom/aimba-release-train`, never use `--admin` or bypasses, and never touch files modified by open PRs #4722, #4749, #4750, #4751, or #4752.
3. Resolve the exact 40-char SHA of PR #4137 on `origin/release/2026-12-24`, verify no existing `Aimba-Attests-Commit:` trailer attests it, and mirror the exact canonical structure of PR #4752 with commit trailer and PR body `Aimba-Attests-Commit: 457d9d2e0b8218f6eb2399a06ec7405c837bf42b`, `Refs #4109` (verified `is_pr: false`), and fresh atomically claimed work-item `AID-2028-016`.
4. Audit the full diff of PR #4137 (`git show 457d9d2e0b8218f6eb2399a06ec7405c837bf42b`) and verify `git merge-tree --write-tree --merge-base=457d9d2e0b8218f6eb2399a06ec7405c837bf42b^1 origin/main 457d9d2e0b8218f6eb2399a06ec7405c837bf42b`.
5. Run all required local governance/hygiene checks before pushing and open the PR targeting `release/2026-12-24` without merging or adding `ready-for-release`.
