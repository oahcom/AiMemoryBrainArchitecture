# Prompt v1 — AI-EXEC Bilingual Counterparts, Steward Baseline Refresh, and AID-2027-1121 Provenance (#1875 / PR #3998)

## 1. Task identity
- **Work Item ID:** `AID-2027-1121`
- **Prompt ID / Version:** `AID-2027-1121-PROMPT v1` (T1 repository file)
- **Owning Issue / PR Carrier:** Issue `#1875` · PR `#3998`
- **Repository / Branch:** `oahcom/AiMemoryBrainArchitecture` · `fix/track4-doc-mgmt-push-and-ai-exec-zh`
- **Task Class / Risk:** `GOVERNANCE` / `UNASSESSED`
- **Accountable Owner:** `USER-PRINCIPAL-DELEGATED`
- **Acceptance Authority:** `USER-PRINCIPAL-DELEGATED`
- **Session Roles:** Worker session (implementation and provenance registration); independent cold-start review session required separately per NR-001.

## 2. Goal and boundaries
- **Objective:** Add synchronized `zh-CN` counterparts for `AI-EXEC-001`, `AI-EXEC-002`, and `AI-EXEC-ROLLOUT-001`, refresh `14-ai-development/reports/steward-adoption-baseline.json`, and register the complete 1-to-1 Work Item provenance bundle `AID-2027-1121` aligned with `.github/workflows/pr-gate.yml` on `release/2026-12-15`.
- **In Scope:**
  - `14-ai-development/AI-EXEC-001.md`, `14-ai-development/AI-EXEC-002.md`, `14-ai-development/AI-EXEC-ROLLOUT-001.md`
  - `14-ai-development/reports/steward-adoption-baseline.json`
  - `docs/en/14-ai-development/AI-EXEC-001.md`, `docs/en/14-ai-development/AI-EXEC-002.md`, `docs/en/14-ai-development/AI-EXEC-ROLLOUT-001.md`
  - `docs/zh-CN/14-ai-development/AI-EXEC-001.md`, `docs/zh-CN/14-ai-development/AI-EXEC-002.md`, `docs/zh-CN/14-ai-development/AI-EXEC-ROLLOUT-001.md`
  - `14-ai-development/work-items/AID-2027-1121/{manifest.yaml,prompt-v1.md,session-evidence.md}`
- **Out of Scope:**
  - Any edits to `crates/**`, `benchmarks/**`, or generated `14-ai-development/work-items/INDEX.md`.
  - Weakening CI gate scripts or bilingual parity requirements.

## 3. Context and dependencies
- **Baseline:** Active release train target `release/2026-12-15` @ `56ad8bc6b2f9dd20ff8339229fab38cb61e7d126`.
- **Governing Standards:** `AI-STD-001` §5.1–§5.2, `AI-PROMPT-STD-001` §4–§5, `AI-EXEC-002` §2–§6, `GOV-DOC-001` (bilingual parity), and `.github/workflows/pr-gate.yml` (consolidated governance gate).
- **State of Knowledge:**
  - `DECIDED`: All `AI-EXEC` normative documents require synchronized `en` and `zh-CN` counterparts under `docs/en/` and `docs/zh-CN/` with symmetric `bilingual_counterpart` metadata.
  - `DECIDED`: Consolidated governance checks run under `.github/workflows/pr-gate.yml` (`GOV-DOC-001 structural checks`); earlier `document-management.yml` workflow references are superseded.
  - `TO_VALIDATE`: All local YAML, uniqueness, bilingual, hygiene, manifest schema, blob pin, base pointer, placeholder, and registry validators pass on the final commit.
  - `OPEN`: Independent cold-start review verdicts and Owner acceptance on the final head SHA remain outside this worker session.

## 4. Constraints and execution guidance
- **Authority & Trust Boundaries:** Worker session may author documentation and Work Item provenance changes on the PR branch only; it must not self-approve, self-merge, or claim final Owner acceptance.
- **Mandatory Controls:** Preserve all invariants I-01..I-24, keep `manifest.yaml` and `session-evidence.md` blob/SHA-256/byte counts exact against Git and filesystem bytes, and never embed a self-referential hash inside `prompt-v1.md`.
- **Required Steps:** Inspect current docs and governing standards -> apply minimal root-cause fixes -> compute exact hashes and synchronize Work Item provenance -> verify with local validators -> commit and push to the PR branch.
- **Git Workflow:** Work in an isolated worktree on branch `fix/track4-doc-mgmt-push-and-ai-exec-zh` targeting `release/2026-12-15`; do not merge, do not modify `main`, and clean up temporary worktrees/branches after push.

## 5. Acceptance and deliverables
1. **AC-1 (Bilingual Parity & Baseline):** `AI-EXEC-001`, `AI-EXEC-002`, and `AI-EXEC-ROLLOUT-001` have synchronized `docs/en/` and `docs/zh-CN/` counterparts and an updated `14-ai-development/reports/steward-adoption-baseline.json`.
2. **AC-2 (Prompt & Provenance Completeness):** `14-ai-development/work-items/AID-2027-1121/prompt-v1.md` satisfies `AI-EXEC-002` / `AI-STD-001` §5.1 seven-section structure; all `blob_sha`, `sha256`, and byte-count fields in `manifest.yaml` and `session-evidence.md` match `git hash-object`, `sha256sum`, and `wc -c` 100%.
3. **AC-3 (Zero Boundary Violations):** Zero changes under `crates/**` or `14-ai-development/work-items/INDEX.md`.
4. **AC-4 (Local Verification):** All local YAML, uniqueness, bilingual, hygiene, manifest schema, blob pin, base pointer, placeholder, and registry checks exit 0.

## 6. Evidence and review
- **P0 Traceability Evidence:** Record exact `prompt-v1.md` path, UTF-8 byte count, SHA-256, and Git blob SHA in `manifest.yaml` and `session-evidence.md`, along with exact blob SHAs for all 10 non-WI changed paths.
- **P1 Verification Evidence:** Run and report exact outcomes for `check_bilingual_docs.py`, `check_repository_hygiene.py`, `check_work_item_uniqueness.py`, `check_session_identity.py --preflight`, `check_manifest_blob_pins.py`, `check_work_item_manifest_schema.py`, `check_manifest_base_pointers.py`, and `check_work_item_placeholders.py`.
- **Review Requirement:** Independent cold-start review (NR-001) and remote CI verification on the final head SHA before release-train inclusion.

## 7. Stop conditions and coordination
- **Stop / Escalation Triggers:** Stop and escalate to the accountable Owner or release-train coordinator if any change would require modifying `crates/**`, weakening a CI gate assertion, or altering `INDEX.md` manually.
- **Coordination & Closeout:** Report exact commit SHA, changed files, and verification results on PR `#3998` / Issue `#1875`.
