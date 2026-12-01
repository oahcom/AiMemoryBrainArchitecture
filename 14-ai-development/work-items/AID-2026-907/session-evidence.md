---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Owner-ruling execution session for AID-2026-907, covering Owner Architecture Ruling 2026-12-01 decision 2 (BMCP 1.2.17 Phase 1 baseline lock) and decision 3 (security, identity and revocation semantics freeze) inside `08-bmcp-protocol/`, `09-security-governance/` and `02-domain-model/`.

implementing_ai_session: ChatGPT conversation `6b0eddd3-fd78-83ec-a5b3-4110adc05c0f` (account acct3, new conversation, one instruction, one reply).

## Actual AI input

The executed prompt snapshot is `14-ai-development/work-items/AID-2026-907/prompt-v1.md`: the ruling text verbatim, the three Owner amendments (closed `ScopeKind` with tenant carried by the Environment Scope tenant field; required dimensions declared, never derived; binding provenance and validity with DENY on unauthenticated scope claims), and an explicit block-by-block output contract.

## AI-visible output

The reply returned every requested block verbatim between `<<<BLOCK <ID>>>` and `<<<END>>>` markers (B1-EN, B2-ZH, B3-EN, B4-EN, B5-EN, B6-EN, B7-EN, B8-EN, B9-EN, B10-EN, B11-EN, B12-EN, B13-EN, B14-EN, Z1..Z7). Every block was applied byte-for-byte to its target file; no prose in the diff was authored by the coordinating operator.

## Applied result

- `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`: Phase 1 DECIDED protocol baseline recorded as BMCP 1.2.17 (`#2062`, `#1999`); the 1.3.0 revisions reclassified as `CANDIDATE (Phase-2)` in both language halves.
- `09-security-governance/principal-actor-and-authorization-contract.md`: `ActorRef` / `ScopeRef` / monotonic `PermissionEpoch` upgraded to `DECIDED (Phase 1)`; external federation and key rotation marked `CANDIDATE (Phase-2)`; required dimensions declared-not-derived; binding provenance and validity; unauthenticated scope claims DENY.
- `09-security-governance/scope-and-revocation-policy.md`: `DECIDED (Phase 1)` revocation semantics plus new section 4.3 prohibiting silent reinstatement (append-only successor with new provenance and new epoch).
- `09-security-governance/security-and-identity-overview.md`: decision-status table realigned to the same rulings, with a `CANDIDATE (Phase-2)` row for external federation and key rotation.
- `02-domain-model/scope-and-permission-model.md`: closed eight-kind `ScopeKind`, tenant carried by the Environment Scope tenant field, declared required dimensions, binding provenance and validity.
- `02-domain-model/lifecycle-model.md`: reinstatement append-only rule and `Forgotten` terminality recorded as `DECIDED (Phase 1)`.
- `02-domain-model/core-entities.md`: the three Phase 3.6 / 3.8 constraint sections that issue #1988 (squash `8492044f7`) delivered into the mirrors only are backfilled into the normative source, which now declares `canonical_status: Canonical` while both mirrors stay `Non-Canonical` translations.

## Evidence

- `python -X utf8 scripts/check_document_management.py --require-changed origin/main` (see PR checks).
- `python -X utf8 scripts/check_bilingual_docs.py` with `BASE_SHA`/`HEAD_SHA`/`PR_BODY` (see PR checks).
- `python -X utf8 scripts/check_markdown_link_integrity.py` (see PR checks).
