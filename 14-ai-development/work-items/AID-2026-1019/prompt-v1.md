# Authoring Prompt Snapshot — AID-2026-1019 (Issue #3469 / SR20-02 Stage 2)

## Role & Scope
Implement and open a clean, gate-verified PR for Issue #3469 (SR20-02 Stage 2 — minimal cross-reference pointer updates to `canonical-memory-store.md` and its bilingual mirrors) in `oahcom/AiMemoryBrainArchitecture`, targeting `release/2026-12-20`.

## Allowed Paths
- `03-memory-brain/canonical-memory-store.md`
- `docs/en/03-memory-brain/canonical-memory-store.md`
- `docs/zh-CN/03-memory-brain/canonical-memory-store.md`
- `14-ai-development/work-items/AID-2026-1019/manifest.yaml`
- `14-ai-development/work-items/AID-2026-1019/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-1019/session-evidence.md`

## Hard Boundaries
- Base branch: `origin/release/2026-12-20`, isolated worktree `/home/ubuntu/worktrees/amba-issue-3469-stage2` on branch `docs/issue-3469-sr20-02-stage2`.
- Do NOT modify `crates/**`, `00-governance/**`, `14-ai-development/work-items/INDEX.md`, any existing work item manifest, or Stage 1's 3 files (`*canonical-version-layout-cas-contention-and-asof-pagination-contract.md`).
- Keep `SR20-02` explicitly labeled `Under-Review` / `Unverified` / `Candidate` — do NOT promote it to `Approved` or `Canonical` SSOT.
- Maintain 100% bilingual parity (`I-23`/`I-24`, zero `I-25`) across root, `docs/en/`, and `docs/zh-CN/`.
- Apply minimal, fail-closed Stage 2 cross-reference pointer updates in §§11, 12, 14, and 18 across the 3 `canonical-memory-store.md` files.
- Verify all local governance gates before committing, pushing, and opening the PR against `release/2026-12-20`.
