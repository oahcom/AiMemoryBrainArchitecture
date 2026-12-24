Create a clean 1-to-1 retroactive attestation PR targeting `release/2026-12-24` for historical PR #4238 (commit `3f67df375b6047b7ad654dc041d0f4ebd957416f`, `docs(04-memory-compiler): converge CM15-04 candidate serialization profile & 16-class ValidationReport contract (AID-2027-1297, #3420)`), which blocks `unit:issue:3420` (`#4289` `4fbfc9c8f3a7`) as an unverified sibling.

Requirements:
1. Work in an isolated `/tmp/amba-attest-pr4238-XXXXXX` clone and delete it before replying.
2. Never touch `oahcom/aimba-release-train`, never use `--admin` or bypasses, and never touch files modified by open PRs #4722, #4748, #4749, or #4750.
3. Resolve the exact 40-char SHA of PR #4238 on `origin/release/2026-12-24`, verify no existing `Aimba-Attests-Commit:` trailer attests it, and match recent merged 1-to-1 attestation PR structure with commit trailer and PR body `Aimba-Attests-Commit: 3f67df375b6047b7ad654dc041d0f4ebd957416f`, `Refs #3420`, and fresh claimed work-item `AID-2028-015`.
4. Audit the full diff of PR #4238 (`git show 3f67df375b6047b7ad654dc041d0f4ebd957416f`) and verify clean replay on `origin/main` via `git merge-tree --write-tree --merge-base=3f67df375b6047b7ad654dc041d0f4ebd957416f^1 origin/main 3f67df375b6047b7ad654dc041d0f4ebd957416f`.
5. Run local governance/hygiene checks before pushing and open the PR targeting `release/2026-12-24` without merging or adding `ready-for-release`.
