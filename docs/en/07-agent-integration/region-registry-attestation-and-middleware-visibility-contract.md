---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md"
---

- Source: [07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md](../../../07-agent-integration/region-registry-attestation-and-middleware-visibility-contract.md)
- Source revision: 2d1ef27789ea6aeabcb17e42bdc9dc3db996854f

# Authenticated Region-Registry Binding, Middleware Final-Request Visibility Tiers & Streaming Turn Correlation Contract (`PG5-03`)

- **Tracking Issue**: `#3477` (`PG5-03`)
- **Stage 1 Zero-Collision Delivery**: Standalone specification closing `OPEN / NOT_IMPLEMENTED` attestation and visibility gaps in `07-agent-integration/applied-evidence-contract.md` and `07-agent-integration/inference-boundary-model.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Orthogonal to `PG4-03` (`#3425` canonical byte stream & boundary lease) and `PG2-04` (`#3367` H-C-G joint submission outcome).
- **Invariants**: `I-10`, `I-11`, `I-12`, `I-18`, `I-23`, `I-24`.
- **Owners**: Primary `Owner C` (Agent Integration); Co-review `Owner H` (BMCP Protocol), `Owner I` (Security/Trust), `Owner G` (Context).

## 1. `AuthenticatedRegionInventoryEnvelope` & 7-Step `UNKNOWN_REGION` Verification

1. **Envelope Format**: in-toto Statement v1 wrapped in DSSE v1.0 PAE.
2. **Three-Level Mandatory Binding**: `region_registry_id: "agent-integration/context-region-registry"` and `region_registry_version: 1` MUST be repeated and cryptographically bound at (a) the top-level envelope, (b) every `logical_regions[]` entry, and (c) every `physical_fragments[]` entry.
3. **7-Step Fail-Closed Verification Algorithm**:
   1. Verify DSSE v1.0 PAE signature and signer identity.
   2. Validate top-level `region_registry_id` and `region_registry_version`.
   3. Verify every `logical_regions[]` item matches top-level registry ID and version.
   4. Verify every `physical_fragments[]` item matches top-level registry ID and version.
   5. Verify fragment byte/token spans are contiguous and within bounds.
   6. Verify closed-set registry enum membership for every logical region and fragment kind.
   7. On any missing field, mismatch, or failed step, return `UNKNOWN_REGION` (fail closed). **Silently patching or substituting the current latest registry version is strictly forbidden.**

## 2. Final-Request Visibility Proof Taxonomy (`I-10`, `I-18`)

| Visibility Tier | Required Cryptographic Proof | Maximum Allowed Protocol Claim |
| :--- | :--- | :--- |
| `VIS_TIER_1_PRE_DISPATCH_ADAPTER` | Trusted Adapter signs `AuthenticatedRegionInventoryEnvelope` after final inference payload assembly and before egress | Eligible for protocol-level Full `Applied` |
| `VIS_TIER_2_WIRE_EGRESS_MIDDLEWARE` | Egress middleware provides RFC 9421 HTTP Message Signature (covering payload digest & target path) + mTLS Peer SPKI identity binding | Independent Verifier receipt |
| `VIS_TIER_3_UNVERIFIED_PROXY` | None (unauthenticated proxy) | **Forbidden from silent upgrade to Full `Applied`**; capped at `OBSERVED_UNVERIFIED` |

- **`I-18` Semantic Guardrail**: All three tiers attest strictly to protocol-level payload delivery and NEVER claim LLM internal comprehension or adherence.

## 3. Post-Commit `Applied` Emission & Multi-Stage Streaming Turn Correlation

1. **Emission Timing**: Frozen at **Post-Materialization & Submission-Commit** (`submission_commit_receipt_ref` required). Emitting `Applied` during unmaterialized draft stages is prohibited.
2. **Multi-Request Turn Hash Chain**:
   - `turn_correlation_id`: W3C 16-byte `trace-id`.
   - `inference_request_seq`: strictly monotonic integer starting at `1` with no gaps.
   - `prior_request_receipt_ref`: cryptographic digest pointer chaining each request receipt to the preceding request in the same Turn.
3. **Four-State Streaming Abort Disposition**:
   `partial_stream_abort_disposition ∈ {COMPLETED_FULL, ABORTED_PRE_COMMIT, ABORTED_MID_STREAM_AFTER_COMMIT, UNKNOWN_TRANSPORT_DROP}`, explicitly distinguishing whether the submission-commit boundary was crossed.

## 4. Falsifiable Verification Gates (`GATE-PG5-03-01..06`)

- `GATE-PG5-03-01`: Three-level registry binding and the 7-step algorithm reject any omission/mismatch with `UNKNOWN_REGION` and forbid silent current-registry substitution.
- `GATE-PG5-03-02`: `VIS_TIER_3_UNVERIFIED_PROXY` is explicitly forbidden from mapping to Full `Applied`; `VIS_TIER_2` mandates RFC 9421 + mTLS SPKI.
- `GATE-PG5-03-03`: All visibility tier definitions explicitly enforce `I-18` (no model-comprehension claim).
- `GATE-PG5-03-04`: Emission timing requires final region materialization plus `submission_commit_receipt_ref`; draft-stage emission is prohibited.
- `GATE-PG5-03-05`: Multi-stage streaming correlation verifies `turn_correlation_id`, gapless `inference_request_seq`, `prior_request_receipt_ref` continuity, and all 4 abort dispositions.
- `GATE-PG5-03-06`: Pure-architecture boundary preserved with 100% EN/zh-CN mirror parity in the same changeset (`I-23`/`I-24`).

## 5. Primary Normative References

- [IETF RFC 9334 — Remote ATtestation procedureS (RATS) Architecture](https://www.rfc-editor.org/info/rfc9334/)
- [in-toto Attestation Framework v1 — Envelope Specification](https://github.com/in-toto/attestation/blob/main/spec/v1/envelope.md)
- [DSSE — Dead Simple Signing Envelope](https://github.com/secure-systems-lab/dsse)
- [SLSA Provenance v1](https://slsa.dev/provenance/v1)
- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/info/rfc9421/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
