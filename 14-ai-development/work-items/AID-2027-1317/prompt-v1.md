# Executed Prompt Snapshot — AID-2027-1317 (Issue #1168)

Implement Stage-2 legacy reconciliation for AMBA Issue #1168 (`MemorySource` vs `Provenance.source_edges[]`) on `oahcom/AiMemoryBrainArchitecture`, targeting `release/2026-12-20`:

1. Create a fresh git worktree from `origin/release/2026-12-20` on branch `docs/issue-1168-memory-source-stage2`.
2. Read Issue #1168, `02-domain-model/memory-source-provenance-contract.md` (§1–§2 + frontmatter), `02-domain-model/core-entities.md` (§9 + frontmatter), `02-domain-model/relationships-and-provenance.md` (§5 + frontmatter), and their `docs/en/` and `docs/zh-CN/` mirrors.
3. Apply minimal, fail-closed Stage-2 cross-reference/reconciliation updates to `02-domain-model/core-entities.md` and `02-domain-model/relationships-and-provenance.md` (and their EN/ZH mirrors) so legacy `Memory Source` attribute wording defers to `02-domain-model/memory-source-provenance-contract.md` (`Provenance.source_edges[]` / `Evidence`), preserving its exact `Draft / Candidate / Unverified` status without overclaiming canonical/approved promotion and without touching `crates/**`, `00-governance/**`, `14-ai-development/work-items/INDEX.md`, DM-14-frozen `phase-2-domain-extension*.md`, or `02-domain-model/scope-and-permission-model.md`.
4. Claim a unique Work Item ID (`AID-2027-1317`) via `scripts/ci/claim_work_item_id.py` and create schema-v2 compliant `14-ai-development/work-items/AID-2027-1317/{manifest.yaml,prompt-v1.md,session-evidence.md}`.
5. Run all local CI gates, commit cleanly, push `docs/issue-1168-memory-source-stage2`, and open a PR targeting `release/2026-12-20` with `Closes #1168`, `AI-assisted work: YES`, `Session evidence reference(s)`, and `BILINGUAL-MANIFEST: COMPLETE` (without adding `ready-for-release`).
