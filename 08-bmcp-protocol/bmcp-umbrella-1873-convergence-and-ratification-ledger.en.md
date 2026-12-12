---
document_metadata:
  domain: protocol
  role: reference
  steward: "NOT_ASSERTED — no Owner act or delegated authorization"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# BMCP Protocol Umbrella `#1873` (`U-08-BMCP`) Convergence & Ratification Exit Ledger

- **Related Umbrella**: `#1873` (`[protocol-baseline][P0] Umbrella: BMCP Protocol Canonical Baseline & Conformance`)
- **Work Item ID**: `AID-2027-1243`
- **Baseline Branch / Commit**: `release/2026-12-13` (`32d2f0ca9365a3abc4030162829d4c4bade65dab`)
- **Hard Invariant Guardrail**: Strictly obeys `#1873` disposition and `scripts/ci/pure_arch_policy.py`. This ledger **MUST NOT** promote `1.2.17` to `canonical-current` or archive prior protocol versions based on artifact presence or reference tests; it resolves residual wording drift in `protocol-index.md` and records the exact dual-owner ratification exit gate.

## 1. Consolidated 4 Child-Issue Evidence Matrix (`U-08-BMCP`)

| Child Issue | Scope | Pure-Arch Specification Coverage (`release/2026-12-13`) | Remaining Blocker |
| --- | --- | --- | --- |
| `#348` | `REQ-08` Multi-Agent / Multi-Model Interoperability & Portability | `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` / `.en.md`, `mcp-streamable-http-security-and-memory-read-isolation-contract.md` | External impl-repo production interoperability proof pending |
| `#874` | `M05-E` Standard MCP Session Interoperability & JSON-RPC Parse Errors | `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md`, `idempotency-key-profile-conflict-and-pending-reconciliation-contract.md` | Runtime parse-error regression belongs to external impl repo |
| `#1203` | Normative BMCP Protocol (H) Source Specification Set | `08-bmcp-protocol/protocol-index.md` (`BMCP-1.2.17-BASELINE-STATUS-01`), `version-release-policy.yaml`, `version-lifecycle-state-machine.md` | `canonical-current` remains `NOT_DECLARED` pending dual sign-off |
| `#1849` | MA Engineering Memory Protocol Contract (`AID-2026-511`) | `08-bmcp-protocol/engineering-memory-data-contract.md` / `.en.md`, `engineering-memory-provenance-profile-and-canonical-vectors-contract.md` | Normative contract present; awaits H umbrella acceptance |

## 2. Authoritative Status Tuple & Dual Version-Axis Disambiguation (`BMCP-1.2.17-BASELINE-STATUS-01`)

| Axis | Measured Authoritative State | Sole Authority Source | Prohibited Conflation |
| --- | --- | --- | --- |
| **Schema Artifact Revision** | `schema_artifact_revision = 1.2.17` (Phase 1 baseline `DECIDED`) | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` + `OWNER-RULING-2026-12-02-V3-APPROVED.md` | Must not be read as `canonical-current` |
| **Envelope Wire Grammar Version** | `schema_version = 1.3.0` (unchanged since `1.2.9`) | Unified schema common envelope | Must not be conflated with release lifecycle version |
| **Canonical-Current Declaration** | **`NOT_DECLARED`** | Exclusively `08-bmcp-protocol/version-release-policy.yaml` & `version-lifecycle-state-machine.md` | Cannot be overridden by `protocol-index.md` or local PRs |

This PR also reconciles the residual conflicting row in `08-bmcp-protocol/protocol-index.md` (`"Formal 1.2.17 canonical-current declaration | Candidate ratification remains pending..."`) so it aligns cleanly with `docs/en/08-bmcp-protocol/protocol-index.md` and `BMCP-1.2.17-BASELINE-STATUS-01`.

## 3. 22-Type Conformance Gap Summary & Dual-Owner Exit Checklist

Measured via `python3 08-bmcp-protocol/scripts/check_protocol_index.py` (`schema_files=32`, `unique_message_types=22`, `missing=0`, `extra=0`):
- **Covered (3)**: `APPLIED_DELIVERY_EVIDENCE_RECORDED`, `C_PROVIDER_OUTCOME_RECORDED`, `RECOVERY_JOIN_PROOF` (regression baseline; no silent downgrade).
- **Tier A (12 — no dedicated validator, tests present)** & **Tier B (7 — no validator and no tests)**: **19 types** require authority-backed semantic validators and fail-closed negative vectors in the external implementation repo (per `protocol-index.md` `#3145` matrix).

### Preconditions to Close `#1873` (Keep `#1873` OPEN Until All Pass)
1. **Dual-Owner Ratification**: Distinct `H_OWNER` and `ARCHITECTURE_OWNER` sign-offs recorded in `version-release-policy.yaml` explicitly naming the version axis.
2. **Version Equivalence & Supersession**: Verified field/semantic equivalence matrix across `1.2.0..1.2.17` and authorized supersession/archival ruling.
3. **Production Conformance Evidence**: External implementation repo delivers semantic validators for the 19 uncovered message types, CSubmitOutcome / RecoveryJoin 1.0.2 conformance, and production interoperability proof.
