---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-20"
      last_verification_note: "Reconstructed from the user-provided Issue #1175 task in this ChatGPT conversation; it is not represented as a platform-exported immutable prompt."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Prompt Snapshot — AID-2026-1175 (Issue #1175)

## Task

Implement Stage-2 cross-reference pointer updates for AMBA Issue #1175 in `oahcom/AiMemoryBrainArchitecture`, targeting `release/2026-12-20`.

Create the worktree `/home/ubuntu/worktrees/amba-issue-1175-stage2` from the latest fetched `origin/release/2026-12-20` on branch `docs/issue-1175-scope-algebra-stage2`. Keep `gh auth` active as `oahcom0831-design`. Read Issue #1175, the formal Scope composition algebra contract and its frontmatter/status, the Stage-2 backlink convention in `scope-and-permission-model.md`, and the canonical/English/Chinese `domain-extension-boundary.md` documents.

Make the smallest fail-closed pointer changes at the boundary document's ScopeRef statement and open-decisions list. Link to `02-domain-model/formal-scope-composition-algebra-contract.md` (and the corresponding sibling mirror in `docs/en/` and `docs/zh-CN/`). Preserve the formal contract's `Under-Review` / `Candidate` / `Unverified` state and the boundary documents' `Draft` / `Unverified` / `Non-Canonical` state. Keep `Scope algebra: OPEN`; do not imply canonical, approved or frozen promotion.

## Hard scope boundaries

- Pure architecture documentation and Work Item evidence only.
- Do not modify `crates/**`, `00-governance/**`, `14-ai-development/work-items/INDEX.md`, frozen DM-14 `phase-2-domain-extension*.md`, `02-domain-model/scope-and-permission-model.md`, or the formal algebra contract itself.
- Keep each production source file below 1,000 lines and preserve LF line endings.
- Do not weaken fail-closed semantics or silently change the underlying contract.

## Work Item and verification requirements

Claim a unique AID through `scripts/ci/claim_work_item_id.py` bound to Issue #1175. Create `manifest.yaml`, this `prompt-v1.md`, and `session-evidence.md` using Work Item manifest schema v2. Record exact prompt SHA-256, byte count and Git blob SHA. Use `NOT_EXPOSED_BY_PLATFORM` where the platform does not expose a session identifier; keep `review.status: PENDING`.

Run the requested local gates: document management (`--require-changed origin/release/2026-12-20`), source revision pointers, bilingual docs with a complete PR body declaration (`BILINGUAL-MANIFEST: COMPLETE`, semantic parity reviewer and pairs covered), Work Item documentation links, Work Item manifest schema against the pinned AC4 baseline, Markdown link integrity, line endings and Work Item uniqueness against the release base.

Commit and push the task branch, then open a PR targeting `release/2026-12-20` with `Closes #1175`, `AI-assisted work: YES`, session evidence references and `BILINGUAL-MANIFEST: COMPLETE`. Do not add `ready-for-release`. Report the PR number/URL, exact head SHA, Work Item ID, changed paths and local gate outcomes.

## Evidence integrity

This snapshot is a reconstruction of the user-supplied task text for traceability. It is not a platform prompt export, and it does not claim that a platform session UUID was exposed. Its SHA-256, byte count and Git blob SHA in the manifest must be computed from the exact committed bytes of this file.
