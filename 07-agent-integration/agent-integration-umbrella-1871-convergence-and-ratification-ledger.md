---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: reference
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
        - "14-ai-development/work-items/AID-2027-1247/manifest.yaml"
        - "14-ai-development/work-items/AID-2027-1247/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Layer-A convergence ledger for Issue #1871 (AID-2027-1247); does not declare runtime/provider conformance or close #1871."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Agent Integration Umbrella #1871 (U-07-AGENT) Layer-A convergence and Layer-B exit ledger"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - umbrella-1871
      - convergence-ledger
      - applied-attestation
    canonical_conflict_status: None
    normative_status: Informative
---

# Agent Integration Umbrella #1871 (`U-07-AGENT`) Convergence & Layer-B Exit Ledger

- **Issue**: `#1871` (`[arch-core][P0] Umbrella: Agent Integration & Applied Attestation (07-agent-integration)`)
- **Work Item**: `AID-2027-1247`
- **Status**: `Draft / Unverified` (`Non-Canonical / Informative`; Layer-A convergence ledger; does NOT declare runtime/provider conformance or close `#1871`)
- **Sibling Translation**: `07-agent-integration/agent-integration-umbrella-1871-convergence-and-ratification-ledger.zh-CN.md`
- **Primary Owner**: Owner C (Agent Integration) — Cross-owner Layer-B sign-off: Owner E (Event Store / Consumer), Owner G (Memory Context), Owner H (BMCP Protocol), Owner I (Security/Trust), Owner D (ForgetFence)

## 1. Consolidated Child Issue Traceability (`U-07-AGENT`, 6 Closed Child Issues)

| Child Issue | Scope Summary | Layer-A Architecture Contract Anchor | Current Layer-A Status | Remaining Layer-B Gate (Under `#1871`) |
|---|---|---|---|---|
| `#449` | Owner C architecture closure & MCP/BMCP family routing | `agent-integration-overview.md`, `agent-integration-architecture-completion.md`, `c-h-operation-registry-crosswalk-and-mcp-binding-contract.md` | Family routing DECIDED; C-H operation registry Draft / Pending-Reapproval (`#3124`) | Exact C-H operation/schema freeze & E/G consumer acceptance |
| `#1124` | Bind `AppliedAttestation` to complete delivery identity | `applied-evidence-contract.md`, `inference-boundary-model.md` | Layer-A `Pending-Reapproval` (`#3124`); historical `approved_version` pin preserved | Authenticated Adapter identity/key trust profile & independent G verification |
| `#1127` | Suppress persisted Agent Context deliveries when source Memory is forgotten | `applied-evidence-contract.md` (`AE-02-02`/`AE-02-03`), `delivery-replay-and-currentness.md` | Layer-A `Pending-Reapproval` (`#3124`); bounded reference test merged (`PR #2074`, `AID-2026-811`) | Production recovery/read-path ForgetFence serialization proof & H36 test gating |
| `#1135` | Do not report `Applied` from local Context persistence alone | `applied-evidence-contract.md` (`MaterializedLocally` vs `AppliedAttestation`), `inference-boundary-model.md` | Layer-A `Pending-Reapproval` (`#3124`); G-side ACK (`PR #2136`) explicitly non-sufficient | Final-request boundary visibility evidence vector (distinct from local persistence/wire ACK) |
| `#1150` | Bind `AppliedAttestation` to exact managed-region digest | `applied-evidence-contract.md` (`AE-02-01A`, `agent-integration/managed-region/v1+sha-256`, closed region registry v1) | Layer-A `Pending-Reapproval` (`#3124`); Rust inventory binding remains `OPEN / NOT_IMPLEMENTED` | Downstream authenticated region-inventory binding & fail-closed `UnknownProfile`/`UNKNOWN_REGION` conformance |
| `#1213` | Task/Session identity: opaque external references vs Brain-owned canonical task hierarchy | `telemetry-model.md` (§Open Decisions) | Explicitly `OPEN` (`Whether Brain needs canonical task hierarchy or opaque Agent references`) | Formal cross-owner B/C/E/F/G domain & telemetry boundary ruling & schema binding |

## 2. Hard Invariants Preserved by This Ledger

1. **Five-State Evidence Separation**: Delivery, transport/wire receipt, C/H acceptance, final inference-request submission, and `AppliedAttestation` MUST remain strictly separate states. Neither `MaterializedLocally` nor G-side delivery ACK (`PR #2136`) may be upgraded to `Applied`.
2. **Metadata Approval != Runtime Conformance**: Source metadata approval on `inference-boundary-model.md` or bounded in-memory reference tests (`PR #452`, `PR #487`, `PR #2074`) MUST NOT be cited as production provider mapping, H wire ACK, or Runtime conformance.
3. **Pure-Architecture Boundary**: Zero changes to `crates/**`, `benchmarks/**`, `*.rs`, or `Cargo.*`; downstream runtime fixes (e.g., `oahcom/AiMemoryBrain#24`) remain decoupled.
4. **Umbrella Disposition**: Keep `#1871` **OPEN** until all Layer-B exit preconditions in §3 are independently verified and ratified.

## 3. Layer-B Exit Preconditions (Required Before Closing `#1871`)

- Exact version-pinned cross-owner acceptance across **Owner C, Owner E, Owner G, Owner H, and Owner I** (plus Owner D for ForgetFence serialization).
- Pinned cryptographic/trust verification profile for authenticated Adapter `AppliedAttestation` and closed region-registry inventory binding (`#1124`, `#1150`).
- Independently verified final-request boundary proof and H36 integration test gating (`#1127`, `#1135`).
- Formal cross-owner B/C/E/F/G disposition for `#1213` (opaque external Task/Session reference vs Brain-owned canonical task hierarchy; B domain/Scope, C telemetry, E ingress, F/G retrieval/Context).
