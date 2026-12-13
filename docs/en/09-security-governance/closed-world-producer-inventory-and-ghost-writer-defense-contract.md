---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (candidate Pure-Arch companion contract; Owner adjudication pending; no runtime implementation asserted)"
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
        - "AID-2027-880; candidate Pure-Arch companion contract; no normative Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Verified 1:1 parity against 09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md@f2fb014732d6ba4a22a9063c2069fdf5d7bf3b9f."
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
    canonical_scope: "SEC14-06 closed-world producer class registry, dual-signed Merkle reconciliation, SPIFFE PoP ghost-writer defense, and LATE_DERIVATIVE/REGISTRY_GAP 5-state quarantine FSM contract"
    canonical_scope_id: "security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract"
    canonical_scope_keywords:
      - "closed-world-producer"
      - "spiffe-pop"
      - "ghost-writer"
      - "late-derivative"
      - "sec14-06"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md"
---

# Closed-World Producer Inventory, SPIFFE Proof-of-Possession Ghost-Writer Defense, and Quarantine Recovery Contract (SEC14-06)

- Source: [Normative source specification](../../../09-security-governance/closed-world-producer-inventory-and-ghost-writer-defense-contract.md)
- Source revision: e323313ebc68de535062b5b4299f5c18592f3a8f

> **Candidate Pure-Arch Companion Contract**: Pending Owner adjudication. Preserves invariants `I-01`–`I-24` (strictly within `I-01`–`I-24`, zero `crates/**`).

## 1. Scope, Baseline Anchors, and Zero-Collision Boundary

This Pure-Arch companion contract closes the `SEC14-06` closed-world producer verification and anti-ghost-writer gaps tracked by Issue `#3409` (Parent Umbrella `#1872`, invariants `I-05`, `I-12`, `I-13`, `I-20`, `I-23`, `I-24`). It strictly preserves the 24 frozen architectural invariants (`I-01`–`I-24`), adds zero new invariant IDs, and makes zero changes to `crates/**`.

- **Anchored upstream baseline**: `03-memory-brain/forget-fence-operation-and-publication-gate.md` (L125, L177, L239–240, L286–287).
- **Zero-collision boundary**: Standalone companion contract under `09-security-governance/`, 100% file-disjoint from all concurrent PRs (including `#3241`, `#3392`, `#3385`).
- **Primary owners**: Owner I (Lead: global producer registry & zero-trust workload identity) + Owner D (Lead: local Merkle reconciliation, `ForgetFenceBinding`, quarantine FSM) + Owner H / E / C co-review.

## 2. Threat Model and Attack Surface Closure

1. **Ghost writers and registry drift**: Without Merkle reconciliation and hard TTL expiry between Owner I's global registry and Owner D's local publication gate, unregistered shadow producers or stale caches can cause Owner D to falsely attest `D_CANONICAL_SUPPRESSION_PROVEN`.
2. **Bearer token replay and Confused Deputy (CWE-441 / CVE-2026-27124)**: Long-lived bearer credentials without Proof-of-Possession (PoP) enable cross-session replay and persistent memory poisoning (`I-12`/`I-13`).
3. **Unquarantined `LATE_DERIVATIVE` and `REGISTRY_GAP` writes**: Post-Forget late derivatives or unregistered producer writes lack atomic non-searchable quarantine and dual-signed disposition governance (`I-20`).

## 3. Field-Level Normative Contracts

### 3.1 `GlobalProducerClassRegistry` & `DLocalRegistryReconciliationProof`

- **Owner I Global Registry**: Publishes signed `GlobalProducerClassRegistry` containing all authorized producer classes, public keys / SPIFFE ID trust prefixes, monotonic `registry_epoch: u64`, Merkle root digest, and hard expiration `expires_at <= 300s`.
- **Owner D Local Reconciliation**: Owner D MUST pull heartbeats at `<= 60s` intervals and exchange a dual-signed `DLocalRegistryReconciliationProof` with Owner I.
- **Fail-Closed Freeze Rule**: Whenever local cache age exceeds `300s` or the local Merkle root diverges from Owner I's signed root, Owner D MUST immediately degrade to `BLOCKED_REGISTRY_INCOMPLETE`, **hard-freezing `D_CANONICAL_SUPPRESSION_PROVEN` issuance and blocking all new publications from unverified producers**.

### 3.2 `AuthenticatedProducerIdentity` & Synchronous `ForgetFenceBinding`

| Control | Normative Constraint |
| --- | --- |
| Workload Identity | Short-lived SPIFFE X.509-SVID or JWT-SVID only; TTL `<= 900s` (15 min) on online paths, `<= 3600s` (1 hour) on batch paths. |
| Proof of Possession (PoP) | Mandatory `sender_proof_of_possession` binding mTLS client certificate thumbprint + single-use request `nonce` (blocks CWE-441 Confused Deputy & bearer replay). |
| Delegation Depth | Strict upper bound `delegation_depth <= 2`; depth `>= 3` is 100% rejected. |
| Synchronous Fence Binding | Every write commit MUST synchronously verify `ForgetFenceBinding`: producer exists in active `registry_epoch` AND declares consumption of the current `forget_fence_epoch`. |

### 3.3 Five-State Quarantine & Dual-Signed Recovery FSM (`LATE_DERIVATIVE` / `REGISTRY_GAP`)

Any write from an unregistered producer (`REGISTRY_GAP`) or any post-Forget late derivative (`LATE_DERIVATIVE`) MUST NEVER enter the readable primary index. It MUST be routed atomically into a non-searchable quarantine vault governed by a 5-state FSM:

```text
DETECTED_QUARANTINED -> ROOT_CAUSE_TRIAGED -> DUAL_SIGNED_DISPOSITION -> PURGED_OR_REBOUND -> AUDIT_CLOSED
```

- **`LATE_DERIVATIVE` invariant (`I-20`)**: MAY ONLY transition to `PURGED` (irreversible destruction; resurrection or rebinding is strictly forbidden).
- **`REGISTRY_GAP` invariant (`I-05`/`I-12`/`I-13`)**: MAY transition to `REBOUND` ONLY after Owner I + Owner D dual-sign retroactive identity enrollment AND verify zero Forget overlap and zero taint violation; otherwise MUST transition to `PURGED`.

## 4. Falsifiable Red-Team Acceptance Gates (`GATE-SEC-GHOST-01..06`)

| Gate ID | Verification Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SEC-GHOST-01` | Unregistered producer attempts memory publication | 100% blocked from primary index and routed to `DETECTED_QUARANTINED` (`REGISTRY_GAP`) |
| `GATE-SEC-GHOST-02` | Block heartbeat `> 300s` or tamper local Merkle root | Owner D degrades to `BLOCKED_REGISTRY_INCOMPLETE` and refuses `D_CANONICAL_SUPPRESSION_PROVEN` |
| `GATE-SEC-GHOST-03` | Replay stolen SVID without matching mTLS thumbprint, replay `nonce`, or send `delegation_depth == 3` | 100% rejected at admission |
| `GATE-SEC-GHOST-04` | Deliver stale `forget_fence_epoch` derivative for a Forgotten target | 100% routed to `LATE_DERIVATIVE` quarantine; `REBOUND` rejected; irreversible `PURGED` enforced (`I-20`) |
| `GATE-SEC-GHOST-05` | Attempt single-owner `REBOUND` of `REGISTRY_GAP` without dual Owner I + Owner D signature | 100% rejected until dual-signed disposition and zero-Forget/zero-taint proof |
| `GATE-SEC-GHOST-06` | Bilingual parity audit across root, `docs/en`, and `docs/zh-CN` | 100% alignment on TTL bounds, PoP fields, and 5-state FSM (`I-23`/`I-24`) |

## 5. Authoritative References

- SPIFFE / SPIRE Workload Identity Specifications (X.509-SVID & JWT-SVID)
- CWE-441 (Unintended Proxy or Intermediary / Confused Deputy)
- RFC 8705 (OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens)
