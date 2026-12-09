IMPORTANT: Inspect ALL_TOOLS immediately and directly use your available GitHub (`mcp__GitHub__*`) and remote VM (`mcp__RMC__exec_command` on `vm-43-ubuntu`) MCP tools to complete Phase 2 in `/tmp/aimba-pr3183-fix` for `oahcom/AiMemoryBrainArchitecture` PR #3183.

### Context from Phase 1
- Clean isolated clone already exists at `/tmp/aimba-pr3183-fix` on `vm-43-ubuntu` (branch `docs/issue-3120-phase1-event-store-contract`, merged cleanly with `origin/release/2026-12-09` at local HEAD `65b233cf57a3943e92a8741e9b8a9766d25bcd0d`).
- `AID-2027-099` is already claimed; next candidate is `AID-2027-100`. `scripts/ci/claim_work_item.py` previously hit `HTTP 403` using the default env PAT on `vm-43-ubuntu`.

### Strict Safety Redlines
- Work ONLY in `/tmp/aimba-pr3183-fix`. NEVER touch `vm-43-ubuntu` dirty main working tree.
- NEVER modify `crates/**`, `.rs`, or `Cargo.*`.
- NEVER edit any referenced GitHub Issue body.
- NEVER modify `14-ai-development/work-items/INDEX.md` (`git diff --name-only origin/release/2026-12-09...HEAD` MUST NOT include `INDEX.md`).
- **DO NOT wait for GitHub Actions CI in this turn** — push and return immediately.

### Phase 2 Steps
1. In `/tmp/aimba-pr3183-fix`, `git fetch origin release/2026-12-09 work-item-claims`, merge `origin/release/2026-12-09` if newer, and verify `git diff --name-only origin/release/2026-12-09...HEAD` does NOT include `INDEX.md` or `crates/**`.
2. Apply & programmatically verify all 3 confirmed P1 fixes across PR #3183's event store contract docs (`04-memory-compiler/phase-1-event-store-contract.md`, `04-memory-compiler/phase-1-event-store-contract-zh-CN.md`, and any other touched contract/mirror files in PR #3183):
   - **P1-1**: Strip all 11 SQLite engine bindings symmetrically across root doc & bilingual mirror so the contract is storage-engine-agnostic.
   - **P1-2**: Align all 42 pairs of EN/ZH RFC 2119 normative keywords (wording + bold emphasis symmetry, including line 107 `**FORBIDDEN**` ↔ `**严禁**` and every other normative keyword pair). Verify 0 mismatches with a Python check.
   - **P1-3**: Clarify `dedup_retention_lower_bound` priority/precedence rules unambiguously, and explicitly mark `CANDIDATE_ENCODING_V1` as a non-frozen illustrative format (`非冻结示意格式`), symmetrically in EN and ZH.
3. **Claim `AID-2027-100` (or next free `AID-2027-XXX`)**:
   - Check `gh auth status`, SSH, and `GITHUB_TOKEN=$(gh auth token)` on `vm-43-ubuntu`. If `claim_work_item.py` still gets HTTP 403, read `scripts/ci/claim_work_item.py` to match its exact claim-ref (`aid-claims/AID-2027-XXX`) and `work-item-claims` ledger format, and use your `mcp__GitHub__*` write tools (`create_branch`, `create_file`/`update_file`, `create_commit`, `update_ref`) to claim `AID-2027-100` (or next free ID) cleanly!
   - On PR #3183's branch, add ONLY the standalone `14-ai-development/work-items/AID-2027-XXX/` manifest (`manifest.yaml`) and evidence directory matching neighboring `AID-2027-*` manifests (do NOT touch `INDEX.md`).
4. Verify `git diff --name-only origin/release/2026-12-09...HEAD` has `0 crates/**` and `0 INDEX.md`. Run any local doc/manifest validator scripts in `scripts/ci/` to verify before pushing.
5. Commit and push PR #3183 (`docs/issue-3120-phase1-event-store-contract`) via `git push` on `vm-43-ubuntu` (or via `mcp__GitHub__*` if local git push lacks auth).

### Return Immediately After Push
- New 40-char `head_sha` and commit URL (or exact auth error if push failed)
- Claimed Work Item ID (`AID-2027-XXX`) and `work-item-claims` commit SHA
- Verification summary of P1-1, P1-2, P1-3 (exact files & counts)
- Complete `git diff --name-only origin/release/2026-12-09...HEAD` list confirming `0 crates/**` and `0 INDEX.md`.
