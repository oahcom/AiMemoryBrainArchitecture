# User task snapshot — PR #3089 Session Evidence repair

P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account).

[TASK — FIX PR #3089 SESSION EVIDENCE ONLY (MINIMAL INVASION)]
Repository: `oahcom/AiMemoryBrainArchitecture`
PR: `#3089` (base `release/2026-12-09`, branch `fix/3082-rt-contract-stdout-isolation`; user-supplied head SHA `8dff68dc976f260cf144fe9502f17541617c73ed`)
Related Issue: `#3082` (CRITICAL: DO NOT edit Issue `#3082`'s body! Editing an issue body after PR cross-reference breaks `Session Evidence`.)

CURRENT STATE (user-reported; verify against live sources):
- All core hard gates on `#3089` are already green (`rt-gates` 20/20 including `RT-15`, `rust-workspace-test`, `pure-arch-guard`, `GOV-DOC-001`, `crate-layering`, `BMCP conformance suite (hard gate)`, `Test reachability`, `Repository hygiene (hard gate)`).
- Only `Session Evidence` failed (exit code 1) with this error:
  `MISSING: PR description: Work Item ID NONE is only valid when AI-assisted work is NO with N/A references; a pull request that declares AI-assisted work YES must name a work item, because its session evidence entry is validated against that work item's manifest`

STRICT EXECUTION RULES:
- Use only RMC `exec_command` on `vm-43-ubuntu`; never call RMC `write_file`. Write files through Python/heredoc inside `exec_command`.
- Never modify the four Python script files already in `#3089`: `scripts/ci/check_rt_contract.py`, `scripts/ci/check_rt_gates.py`, `scripts/ci/test_check_rt_contract.py`, `scripts/ci/test_check_rt_gates.py`.
- Never touch Rust code (`crates/**`), weaken governance scripts, or merge to `main`.
- Do not modify Issue `#3082`'s body.

REQUIRED WORK:
1. Verify the live PR head, branch, base and repo state; isolate work in `/tmp/wt-pr3089-se`.
2. Inspect the Session Evidence validator, AID claim workflow/scripts, manifest schema/registry validators, and a recent work-item example.
3. Claim a fresh unused `AID-2027-xxx` through the official repository claim tool, bound to PR #3089.
4. Add only the minimal compliant work-item bundle: `manifest.yaml`, `session-evidence.md`, `prompt-v1.md`; update `14-ai-development/work-items/INDEX.md` only if required.
5. Run the manifest schema, work-item registry, and Session Evidence validators locally before committing.
6. Commit only those new work-item files and `INDEX.md` if needed; push to `origin fix/3082-rt-contract-stdout-isolation` and update PR #3089's body so `Work Item ID`, `Session evidence reference(s)`, and the #3082 mapping row all reference the new `session-evidence.md`.
7. Remove `/tmp/wt-pr3089-se` after completion.

AUDIT REQUIREMENTS:
In the final report, answer: (1) what problem was fixed; (2) resolution rate; (3) whether practical execution/tests were performed; (4) added complexity; (5) how complexity was controlled and possible hidden bugs; (6) whether every new element directly addresses the root cause and has concrete value.
Return the claimed AID ID, final 40-character HEAD SHA, exact committed files, local validator exit codes, and the six audit answers.
