## 1. Task identity / 任务标识

- **Work Item ID:** `AID-2027-117`
- **Prompt ID / version:** `AID-2027-117-PROMPT` / `v1`
- **Accountable Owner:** NOT_ASSIGNED (Owner D / Owner I / Owner C cross-layer architecture convergence; no Owner acceptance claimed)
- **Implementer:** User-delegated AI remediation session (`NOT_EXPOSED_BY_PLATFORM`); independent reviewers: separate cold-start sessions, pending assignment
- **Repository / branch:** `oahcom/AiMemoryBrainArchitecture` / `docs/3230-forget-operation-two-layer-orthogonality`
- **Task class / risk:** `DOC` / `R1`
- **Owning carrier:** Issue `#3230`; PR `#3371`

## 2. Goal and boundaries / 目标与边界

**What:** Converge PR #3371 (Issue #3230) targeting `release/2026-12-10` — unifying the authoritative two-layer D/I `ForgetOperation` state machine mapping (`01-system-architecture/forget-fence-and-completion-contract.md` §7.1 with `FG-MAP-NEG-01..04`), aligning `MemoryLifecycle`/`ForgetOperation` orthogonality wording (`03-memory-brain/memory-lifecycle-manager.md` §6), and adding cross-layer alignment notes (`09-security-governance/forget-retention-backup-and-erasure-policy.md` §3 and §21) across canonical and bilingual (`docs/en/`, `docs/zh-CN/`) mirrors — and register the dedicated Work Item `AID-2027-117` session evidence bundle so all governance and Session Evidence gates pass.

**Why:** Eliminate cross-document D/I `ForgetOperation` state-machine drift while preserving D's fence-first order (`Requested -> FenceEstablished -> InventoryOpen`), strict orthogonality between `MemoryLifecycle` and `ForgetOperation`, bilingual parity, and verifiable AI session provenance.

**Out of scope:** `crates/**`, `*.rs`, `Cargo.*`, `14-ai-development/work-items/INDEX.md`, `/home/ubuntu/AiMemoryBrainArchitecture` main worktree, GitHub Issue `#3230` body edits, branch protection changes, and any Owner acceptance or merge authorization.

## 3. Context and dependencies / 上下文与依赖

- **Target base:** `release/2026-12-10` (`origin/release/2026-12-10`).
- **Changed architecture specifications (9 files):**
  - `01-system-architecture/forget-fence-and-completion-contract.md` (and `docs/en/`, `docs/zh-CN/` mirrors)
  - `03-memory-brain/memory-lifecycle-manager.md` (and `docs/en/`, `docs/zh-CN/` mirrors)
  - `09-security-governance/forget-retention-backup-and-erasure-policy.md` (and `docs/en/`, `docs/zh-CN/` mirrors)
- **Work Item claim:** `AID-2027-117` claimed atomically via `scripts/ci/claim_work_item.py` (A authority `refs/heads/aid-claims/AID-2027-117` + B projection `origin/work-item-claims`) bound to PR `#3371`.

## 4. Constraints and execution guidance / 约束与执行指导

- Work exclusively inside `/tmp/amba-wt-3230`; never touch `/home/ubuntu/AiMemoryBrainArchitecture`.
- Never modify `crates/**`, `*.rs`, `Cargo.*`, or `14-ai-development/work-items/INDEX.md`.
- Validate locally with `scripts/governance/session_evidence/validate.py`, `scripts/ci/check_session_identity.py --preflight`, `scripts/ci/check_work_item_manifest_schema.py`, `scripts/ci/check_work_item_documentation_links.py`, `scripts/ci/check_repository_hygiene.py`, `scripts/ci/pure_arch_policy.py`, `scripts/check_bilingual_docs.py`, and `scripts/check_source_revision_pointers.py`.
- Do not fabricate reviewer UUIDs, approvals, or unverified test results.

## 5. Acceptance and deliverables / 验收与交付物

- `14-ai-development/work-items/AID-2027-117/manifest.yaml`
- `14-ai-development/work-items/AID-2027-117/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-117/session-evidence.md`
- Updated PR `#3371` description referencing `AID-2027-117` and `14-ai-development/work-items/AID-2027-117/session-evidence.md`.
- 100% PASS on `scripts/governance/session_evidence/validate.py` and all required platform CI checks on the frozen HEAD SHA.
