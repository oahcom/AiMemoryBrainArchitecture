---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary); Owner D (Primary co-owner); Owner H / E / C (co-review)"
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
        - "14-ai-development/work-items/AID-2027-154/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate security contract for Issue #3409 (SEC14-06); Owner adjudication and runtime verification pending."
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
    canonical_status: Candidate
    canonical_scope: "closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_id: "security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_keywords:
      - "closed-world-producer-inventory"
      - "spiffe-pop-ghost-writer-defense"
      - "late-derivative-quarantine-fsm"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
---

# Closed-World Producer Inventory, SPIFFE Proof-of-Possession Ghost-Writer Defense, and Late-Derivative Quarantine Recovery Contract

- Source: [Normative source specification](../../../09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md)
- Source revision: 6728c3fb840f750a7668842c4be5fa04585a042b
- Owner: Owner I (Primary); Owner D (Primary co-owner); Owner H / E / C (co-review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3409` (`SEC14-06`); umbrella `#1872`; invariants `I-05`, `I-12`, `I-13`, `I-20`, `I-23`, `I-24`.
- Baseline anchor: `03-memory-brain/forget-fence-operation-and-publication-gate.md` (L125, L177, L239–240, L286–287).

## 1. Scope, Ownership, and Stage 1 Boundary

This Stage 1 contract closes the closed-world producer completeness, bearer-replay / Confused Deputy (CWE-441 / CVE-2026-27124 / CVE-2025-32711), and late-derivative resurrection gaps anchored in `03-memory-brain/forget-fence-operation-and-publication-gate.md`. Owner I governs the global producer registry and zero-trust workload identity; Owner D governs local registry reconciliation, synchronous Forget Fence binding, and quarantine execution; Owners H, E, and C co-review protocol and compiler boundaries. This contract introduces zero tenth Owner outside Owners A–I and zero new invariant identifiers beyond `I-05`, `I-12`, `I-13`, `I-20`, `I-23`, and `I-24`. Stage 2 back-pointers in `03-memory-brain/forget-fence-operation-and-publication-gate.md` and runtime Rust implementation (`crates/**`) are deferred (`rust-impl-out-of-scope`).

## 2. `GlobalProducerClassRegistry` and `DLocalRegistryReconciliationProof`

- **Global authoritative inventory (Owner I)**: Owner I MUST publish a cryptographically signed `GlobalProducerClassRegistry` enumerating every authorized producer class, its verification public keys or SPIFFE ID trust prefixes, a strictly monotonic `registry_epoch: u64`, a canonical `merkle_root`, and a hard expiration bound `expires_at <= 300s`.
- **Dual-signed local reconciliation (Owner D)**: Owner D MUST poll `GlobalProducerClassRegistry` at a heartbeat interval `<= 60s` and exchange a dual-signed `DLocalRegistryReconciliationProof` with Owner I binding `(registry_epoch, merkle_root, reconciled_at_utc, expires_at)`.
- **Fail-closed stale/drift freeze**: When Owner D's local registry cache exceeds `300s` (`now > expires_at`) or its local `merkle_root` diverges from Owner I's signed root, Owner D MUST immediately degrade to `BLOCKED_REGISTRY_INCOMPLETE`, MUST NOT issue `D_CANONICAL_SUPPRESSION_PROVEN`, and MUST block new publications from any unverified producer.

## 3. `AuthenticatedProducerIdentity` and Synchronous `ForgetFenceBinding`

- **Short-lived SPIFFE workload identity**: Every memory-writing producer MUST present a valid SPIFFE X.509-SVID or JWT-SVID whose TTL MUST NOT exceed `900s` (15 minutes) on online paths or `3600s` (1 hour) on batch paths (`I-05`).
- **Proof-of-Possession (PoP) anti-Confused-Deputy lock**: Every write request MUST carry `sender_proof_of_possession` binding the SVID to the mTLS client certificate thumbprint and a single-use anti-replay `nonce`; bearer-only tokens without matching PoP MUST NOT be accepted (`I-12`, `I-13`). Delegation chains MUST obey `delegation_depth <= 2`, and any request with `delegation_depth >= 3` MUST be rejected fail-closed.
- **Synchronous `ForgetFenceBinding`**: Before committing any write to canonical or derived memory, Owner D MUST synchronously verify `ForgetFenceBinding`, proving the producer belongs to the active `registry_epoch` and attests consumption of the latest `forget_fence_epoch` (`I-20`).

## 4. `LATE_DERIVATIVE` and `REGISTRY_GAP` 5-State Quarantine and Dual-Signed Recovery FSM

Any write emitted by an unregistered producer (`REGISTRY_GAP`) or arriving with a superseded `forget_fence_epoch` after Forget activation (`LATE_DERIVATIVE`) MUST NOT enter the readable primary index; Owner D MUST atomically divert the payload into a non-searchable quarantine zone governed by a strict 5-state FSM:

`DETECTED_QUARANTINED -> ROOT_CAUSE_TRIAGED -> DUAL_SIGNED_DISPOSITION -> PURGED_OR_REBOUND -> AUDIT_CLOSED`

- **`LATE_DERIVATIVE` irreversible purge**: Payloads classified as `LATE_DERIVATIVE` MUST transition exclusively to `PURGED` (irreversible destruction) and MUST NOT be rebound or exposed to primary retrieval (`I-20`).
- **`REGISTRY_GAP` dual-signed disposition**: Payloads classified as `REGISTRY_GAP` MAY transition to `REBOUND` only after both Owner I and Owner D co-sign `DUAL_SIGNED_DISPOSITION` retroactively registering the verified producer class and confirming zero Forget overlap and zero taint or scope violation (`I-12`, `I-13`); otherwise they MUST transition to `PURGED`. Unilateral single-owner unquarantine MUST NOT be permitted.

## 5. Fail-Closed Negative Assertions and Red-Team Gates (`GATE-SEC-GHOST-01..06`)

1. **No ghost-writer pass-through**: Unregistered producers MUST NEVER bypass `DETECTED_QUARANTINED`.
2. **No stale or drifted suppression claim**: Expired (`> 300s`) or Merkle-mismatched local caches MUST NOT certify `D_CANONICAL_SUPPRESSION_PROVEN`.
3. **No bearer replay or over-delegation**: Missing/mismatched mTLS PoP, replayed `nonce`, or `delegation_depth >= 3` MUST fail closed.
4. **No unilateral unquarantine or resurrection**: Single-signer `REGISTRY_GAP` release and any `LATE_DERIVATIVE` rebind MUST fail closed.

| Gate ID | Falsifiable Red-Team Assertion | Status |
| :--- | :--- | :--- |
| `GATE-SEC-GHOST-01` | Unregistered producer write is 100% blocked and routed to `DETECTED_QUARANTINED` (`REGISTRY_GAP`). | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-02` | Blocking heartbeat `> 300s` or mutating local `merkle_root` forces `BLOCKED_REGISTRY_INCOMPLETE` and blocks `D_CANONICAL_SUPPRESSION_PROVEN`. | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-03` | Replaying a stolen SVID without matching mTLS thumbprint/fresh `nonce`, or sending `delegation_depth == 3`, is 100% rejected. | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-04` | Delivering a stale `forget_fence_epoch` derivative routes to quarantine, allows only `PURGED`, and yields 0 primary-index hits. | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-05` | Attempting `REGISTRY_GAP` unquarantine with only Owner D or only Owner I signature is 100% rejected. | `SPECIFIED / NOT RUN` |
| `GATE-SEC-GHOST-06` | Root, `docs/en`, and `docs/zh-CN` match 100% on TTL bounds, 5-state FSM, and invariants `I-05`/`I-12`/`I-13`/`I-20` (`I-23`/`I-24`). | `SPECIFIED / NOT RUN` |

References: NIST SP 800-207 / 800-207A, SPIFFE/SPIRE Server Architecture, OWASP Top 10 for Agentic Applications (2026), CVE-2026-27124 (FastMCP OAuthProxy), CVE-2025-32711 (EchoLeak), arXiv:2503.03704v5.
