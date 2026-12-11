IMPORTANT: Inspect ALL_TOOLS first and directly use your available GitHub MCP, remote VM/Node MCP (`vm-43-ubuntu` — do NOT use offline `oachom-local`), and session orchestration MCP tools to read source, PR, and CI state and execute fixes on `vm-43-ubuntu`; caller MCP connection instructions are not automatically visible remotely.

Task: Fix the `Session Evidence` CI failure on PR #3187 (`oahcom/AiMemoryBrainArchitecture`, Issue `#3223`, branch `docs/3129-production-readpath` -> check exact PR headRefName, current `head_sha`: `1413bd54de29963bd8826ca42c6bff1847202021`).

Verified Facts:
- PR #3187 already passes 6/6 Branch Protection Required CI + `Branch freshness vs base` (`behind_by: 0`), and ONLY `Session Evidence` fails (`MISSING: PR description: missing Related issue(s)`).
- Inspection of PR #3187 changed files showed `0` files under `14-ai-development/work-items/`.

Execution Steps (use `vm-43-ubuntu` with a clean temporary `git worktree` — NEVER touch `/home/ubuntu/AiMemoryBrainArchitecture` main dirty directory; use `GH_TOKEN="$(gh auth token -u oahcom)"` for GitHub writes; combine commands to minimize RMC sessions):
1. Check `scripts/governance/session_evidence/validate.py` and existing passing examples (like PR `#3235` or `#3188` `AID-2027-088`) as well as `14-ai-development/work-items/` registry to determine the next free `AID-2027-XXX` ID and required schema (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
2. Check if an earlier `AID` for Issue `#3223` / `#3129` already exists in the repo or on branch `docs/3129-production-read-path-authority-gating`; if missing, create a compliant work-item directory with `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md` using ONLY real, verified session provenance (including this real ChatGPT session ID `6b19694a-bc90-83e8-ab2a-bb29063bfe5f` on `acct1` and real PR/Issue metadata — NEVER fabricate identities or approvals).
3. Update PR #3187's branch with the compliant work-item files, verify locally with `python3 -m scripts.governance.session_evidence.validate` and `check_work_item_registry.py` and `check_bilingual_docs.py`, push to the PR branch, and update PR #3187's description to include `Related issue(s): #3223`, `AI-assisted work: YES`, `Session evidence reference(s): <path>`, and the mapping table (preserving existing `Refs` and `BILINGUAL-MANIFEST: COMPLETE`).
4. Wait for CI checks to run on the new `head_sha` and report the new 40-char `head_sha`, `Session Evidence` status, and 6/6 Required CI status.
