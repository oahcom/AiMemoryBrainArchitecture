IMPORTANT: Inspect ALL_TOOLS immediately and directly use your available GitHub / remote VM / session orchestration MCP tools to execute this Work Item remediation on oahcom/AiMemoryBrainArchitecture PR #3169 in an isolated /tmp clone and verify CI.

Date: 2026-12-09
Repository: oahcom/AiMemoryBrainArchitecture
PR: #3169 (base: release/2026-12-09, current HEAD: 8303ef86144b0d5f31e9017c3ddc8c20d9dc7bbf)
Your Worker session UUID: 6b19391b-69b4-83ec-a0b5-040a3592689d

Context:
Dual cold-start reviewers on 8303ef86144b0d5f31e9017c3ddc8c20d9dc7bbf both raised a genuine P1: PR #3169's body references AID-2027-052, which is bound to PR #2851 with an exhaustive scope.in_scope excluding PR #3169's 3 files.

Required Steps (execute in order):
1. Work strictly in an isolated clone under /tmp (e.g., /tmp/aimba-pr3169-wi-fix) on the remote VM. NEVER touch vm-43-ubuntu's dirty main worktree.
2. Fetch origin (including origin/release/2026-12-09, origin/work-item-claims, and PR #3169's head branch). Inspect both origin/work-item-claims and 14-ai-development/work-items/ to find the next unclaimed AID-2027-* ID.
   - CRITICAL: Strictly skip AID-2027-100! Start from AID-2027-101 or the next higher unclaimed ID to avoid colliding with parallel PR #3183.
   - Register/claim the chosen AID-2027-XXX on origin/work-item-claims. If the repo's claim script hits HTTP 403 with the default PAT, use `gh auth token` or GitHub write tools / authenticated git push to register the claim on origin/work-item-claims.
3. Inspect recent valid Work Items (e.g., 14-ai-development/work-items/AID-2027-078/) and any local validation scripts (work item schema, session evidence, repo hygiene, GOV-DOC-001) so the new files pass all gates cleanly.
4. On PR #3169's branch (rebased cleanly onto latest origin/release/2026-12-09 if needed so behind_by == 0), add ONLY these 3 files:
   - 14-ai-development/work-items/AID-2027-XXX/manifest.yaml
   - 14-ai-development/work-items/AID-2027-XXX/prompt-v1.md
   - 14-ai-development/work-items/AID-2027-XXX/session-evidence.md
   Ensure manifest.yaml accurately covers PR #3169's 3 existing architecture deliverable files and binds PR #3169, and session-evidence.md honestly records your Worker session UUID (6b19391b-69b4-83ec-a0b5-040a3592689d) without fabricating any reviewer UUIDs or fake approvals.
   HARD CONSTRAINTS:
   - NEVER modify 14-ai-development/work-items/INDEX.md
   - NEVER modify crates/**
   - NEVER modify any referenced GitHub Issue body
   - NEVER modify PR #3169's 3 existing architecture deliverable files
   - Verify `git diff --name-only origin/release/2026-12-09...HEAD` lists ONLY 6 files (PR #3169's 3 existing files + the 3 new AID-2027-XXX files).
5. Run local validators if available, commit cleanly, and push to PR #3169's head branch.
6. Update PR #3169's PR body (description) on GitHub to bind the new AID-2027-XXX (replacing stale AID-2027-052). Verify isDraft == false and behind_by == 0 against latest release/2026-12-09.
7. Wait for CI checks on the exact new 40-char HEAD SHA to complete and verify all 6 platform required checks (`rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering`) plus `Repository hygiene (hard gate)` and `Session Evidence` are SUCCESS. (Note: `Architecture document management gate` / GOV-DOC-002 fails repo-wide on unrelated pre-existing docs and is non-required; do NOT touch unrelated docs.)

Return a concise structured summary containing:
- Exact new 40-char HEAD SHA
- Allocated AID-2027-XXX and origin/work-item-claims commit SHA
- Exact 6 changed files vs release/2026-12-09 (confirming 0 crates/**, 0 INDEX.md)
- Latest release/2026-12-09 tip SHA, behind_by, isDraft
- Full status of the 6 required CI checks + Repository hygiene (hard gate) + Session Evidence.