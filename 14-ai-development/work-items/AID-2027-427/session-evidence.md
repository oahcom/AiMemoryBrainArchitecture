---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-427/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records pre-governance AID-2027-427 Work Item registration and P1/P2 remediation for PR #3607 (Issue #3424); not Owner ratification or independent acceptance."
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
    canonical_scope: "Informative worker-session provenance for PR #3607 and AID-2027-427."
    canonical_scope_id: "ai-development/AID-2027-427-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "pr-3607"
      - "issue-3424"
      - "AID-2027-427"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence
## Work item
AID-2027-427 — Pre-governance 1-to-1 Work Item registration, bundle backfill, and R1/R2 P1/P2 remediation for PR #3607 (Issue #3424) targeting `release/2026-12-10`.
## Session role / use case
AI-assisted pre-governance remediation and review convergence: align PR #3607 (`e08-3424-idempotency-key-profile-contract`) onto `origin/release/2026-12-10`, maintain the compliant 3-file Work Item bundle (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), close R1/R2 P1-01..P1-03 and P2 traceability findings across Canonical/EN/zh-CN specifications for Issue #3424, and pass all local governance and bilingual checks. This record does not claim independent review, Owner ratification, or `AIMBA_REVIEW_EVIDENCE`.
## Session identity
implementing_ai_session: NOT_AVAILABLE
- `session_reference_status`: `NOT_AVAILABLE`.; Neither the original PR branch nor the initial pre-governance backfill runtime exposed a verified ChatGPT conversation UUID for PR #3607. The previously recorded candidate identifier could not be verified through Session Ops and is not claimed as session identity; no unrelated session or conversation UUID is substituted.; Provenance distinction: `prompt_provenance: VERIFIED` in `manifest.yaml` verifies that `prompt-v1.md` matches its recorded SHA-256 (`12d479127ca40aaea865d8ffddc45056390aa6d107dcc5b2e38394349aaa3e3e`), byte length (`1362`), and git blob SHA (`ef23af6f6aee9d9d9402bd1c4e6c2c2fe14c7a8f`), whereas `executed_prompt_provenance: NOT_AVAILABLE` transparently records that the historical initial branch did not capture a durable upstream session transcript.
## Actual AI input
The initial pre-governance backfill task prompt is archived verbatim in `14-ai-development/work-items/AID-2027-427/prompt-v1.md` (SHA-256 `12d479127ca40aaea865d8ffddc45056390aa6d107dcc5b2e38394349aaa3e3e`, 1362 bytes) and remains unmodified.
## AI-visible output
- Aligned PR #3607 (`e08-3424-idempotency-key-profile-contract`) onto `origin/release/2026-12-10` (`behind_by == 0`, 0 conflicts).; Closed **P1-01**: Aligned with the authoritative six-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (`protocol_domain = "bmcp/write/v1"` and `key_profile` as encoding/validation metadata), versioned length-prefixed encoding and `idempotency_tuple_hash`, RFC 8785 JCS canonical declaration boundary, full 11-field persistent receipt schema with mutability and Owner H/G/D field authority, complete replay/conflict disposition matrix (same-tuple/same-digest terminal `DUPLICATE` and in-flight `PENDING_RECONCILIATION + Retry-After`; same-tuple/different-digest `IDEMPOTENCY_CONFLICT` across all states), bounded pending reconciliation branches (including unexpired non-commit staying Pending and unreachable Storage/`ForgetFence` staying `PENDING_RECONCILIATION` with `reconciliation_status: DEGRADED_UNRESOLVED`), and the N-replay single-side-effect + terminal `DUPLICATE` gate.
- Closed **P1-02**: Restored asynchronous 7-day (`604_800 s`) retention from `MUST` to Issue #3424 §4.4 `SHOULD` recommendation while preserving synchronous 24h (`86_400 s`) `MUST` minimum, and decoupled receipt payload TTL (`expires_at`) from anti-replay tombstone horizon.; Closed **P1-03**: Separated client CSPRNG generation obligation from deterministic server-side pre-ledger checks (UUID/Base64URL syntax, length/version/Nil/Max, all-zero/same-byte and exact period-1..4 byte repetition, RFC 3339 UTC timestamp and 12-character base-36 monotonic-run rejection, whole-value email/phone checks, and exact whole-value authenticated-identifier equality). Substring-only PII matches do not reject; `GATE-BMCP-IDEM-01` makes no unverifiable claim to prove client RNG provenance or entropy from output.
- Closed **P2**: Corrected erroneous legacy umbrella issue references to `#3424` across `manifest.yaml`, `session-evidence.md`, and PR #3607 body, and updated EN/zh-CN `Source revision` pointers to the new Canonical blob SHA `708bfd9b4a522442ff6af8c8875ad77da89f71ca`.; Maintained strict 6-file Pure-Arch scope (`0 crates/**`, `0` changes to `14-ai-development/work-items/INDEX.md` or `main`, all files `< 1,000` lines).
## Verification boundary
This Work Item covers the 3 Pure-Arch documentation files of PR #3607 and the 3 `AID-2027-427` Work Item files. It does not modify `crates/**`, `scripts/**`, `14-ai-development/work-items/INDEX.md`, or `main`.
## Acceptance and authority
Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent review, or merge authorization.
## Final disposition
- Disposition: IN_PROGRESS (P1/P2 remediation applied for Issue #3424).; Reviewer identity: `NOT_ASSIGNED`.; Owner approval: `NOT_RECORDED`.; Residual gate: platform CI checks and independent cold-start re-reviews remain to be completed on the pushed HEAD SHA.

- Rollup PR #3915 P1-01 alignment: synchronized `08-bmcp-protocol/idempotency-key-profile-conflict-and-pending-reconciliation-contract.md` (and EN/zh-CN mirrors + `Source revision`) to the authoritative six-field `HIdempotencyIdentity`.
