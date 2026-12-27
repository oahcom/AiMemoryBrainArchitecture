---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    en: "docs/en/14-ai-development/reports/replay-parity-pr-3991-20261227.md"
    zh-CN: "docs/zh-CN/14-ai-development/reports/replay-parity-pr-3991-20261227.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/reports/replay-parity-pr-3991-20261227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-27"
      last_verification_note: "Replay-parity conflict census for PR #3991 (655baa6ab065) against origin/main under release/2026-12-27; 10 conflict paths recorded, no content rewrite."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Replay-parity conflict census record for PR #3991 against origin/main."
    canonical_scope_id: "ai-development/replay-parity-pr-3991-20261227"
    canonical_scope_keywords:
      - "replay-parity"
      - "pr-pr"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Replay-Parity Conflict Census - PR #3991 (2026-12-27)

- **Source Commit**: PR `#3991` (`655baa6ab065d59a6a4e0f69d5d74b3ae3578c43`, parent `2e26c1a4689af9983cf9b617dfe7c529530c7d16`)
- **Target Main Baseline**: `origin/main` (`c44baccb30642f1b17e3bf8bd81142e51f2e2375`)
- **Release Baseline**: `release/2026-12-27` (`23f8733e924451ce7f54b2dfbc985272b63ca115`)

## Verified Facts

- `git merge-tree --write-tree --merge-base=655baa6ab065d59a6a4e0f69d5d74b3ae3578c43^ origin/main 655baa6ab065d59a6a4e0f69d5d74b3ae3578c43` exits `1` with `10` conflicting paths: `7` content conflicts and `3` modify/delete conflicts.
- Content-conflict paths: `01-system-architecture/system-overview.md`, `docs/en/01-system-architecture/system-overview.md`, `docs/zh-CN/01-system-architecture/system-overview.md`, `docs/en/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md`, `docs/zh-CN/00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md`, `docs/en/02-domain-model/belief-revision-and-evidence-retraction-protocol.md`, `docs/zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md`.
- Modify/delete paths (`deleted in main`, modified by `#3991`): `01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md` and its `docs/en` / `docs/zh-CN` counterparts.
- Root cause: main and release independently advanced the same decision-metadata lines (`decision_status`, `steward`, `Source revision`, approval metadata). Main's values are newer on main; release still carries `#3991`'s `Under-Review` metadata plus later release content. Neither side's blob is a zero-drift superset at these paths.
- Because the 4 divergent bilingual mirror paths differ between `origin/main` and `release/2026-12-27`, a release-side combiner cannot satisfy the exact `(mode, blob_oid)` parity fallback for `#3991`; a content-only combine is not claimed.

## Required Follow-up

- Reconcile the metadata divergence on main/release first (adopt the authoritative status and pointer values), then record a new combine binding. This record intentionally makes no content edits.
