REMINDER: Inspect ALL_TOOLS and directly use your available GitHub, remote VM/Node (Rmc on device vm-43-ubuntu), and session orchestration MCP tools to read source, PR and CI state and verify on the remote node; caller MCP connection instructions are not automatically visible remotely.

ROLE: CI & Governance Worker for PR #4071 (oahcom/AiMemoryBrainArchitecture, Refs #4063, current HEAD b6ee7c43ad, base release/2026-12-13).

HARD RULES:
1. NEVER modify /home/ubuntu/AiMemoryBrainArchitecture directly. Create an isolated git worktree under /tmp/wt-pr4071-$(date +%s), checkout PR #4071's head branch, and do all work there.
2. NEVER push to main or release/2026-12-13. Push ONLY to PR #4071's head branch.
3. NEVER weaken any Fail-Closed governance check.

TASK:
1. Read PR #4071 comment https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4071#issuecomment-7656889251 and inspect the 4 failing CI checks (GOV-DOC-002 metadata checks, GOV-DOC-001 structural checks, etc.) at HEAD b6ee7c43ad.
2. Merge origin/release/2026-12-13 into PR #4071's branch (it is currently BEHIND) with zero conflicts.
3. Allocate a collision-free AID-2027-* work-item ID (checking both git refs/aid-claims/* and existing registry entries on origin/release/2026-12-13), create/push the aid-claims/* ref if required by repo convention, add the complete work-item triad (manifest/prompt/report as required by GOV-DOC-002 & check_work_item_registry.py), and update the PR body with a compliant ## Session Evidence section if needed.
4. Run local validators (GOV-DOC-001, GOV-DOC-002, check_work_item_registry.py, check_work_item_manifest_schema.py, workflow YAML syntax checks) and confirm 100% PASS.
5. Commit and push to PR #4071's head branch, and report:
   - Exact new head_sha (40-char)
   - Allocated AID-2027-* ID
   - Files modified & validator PASS outputs.
