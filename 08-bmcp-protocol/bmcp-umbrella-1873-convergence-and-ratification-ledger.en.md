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

# BMCP Umbrella `#1873` (`U-08-BMCP`) Convergence & Ratification Exit Ledger

- **Umbrella / Work Item**: `#1873` / `AID-2027-1243`; **Baseline**: `release/2026-12-13` (`32d2f0ca9365a3abc4030162829d4c4bade65dab`)
- **Hard Guardrail**: Per `#1873` and `scripts/ci/pure_arch_policy.py`, this ledger **MUST NOT** promote `1.2.17` to `canonical-current` or archive prior versions; it resolves `protocol-index.md` wording drift and records dual-owner exit preconditions.

## 1. Consolidated 4 Child-Issue Matrix (`U-08-BMCP`)

| Issue | Scope | Pure-Arch Coverage (`release/2026-12-13`) | Remaining Blocker |
| --- | --- | --- | --- |
| `#348` | `REQ-08` Multi-Agent/Model Interop | `mcp-transport-and-memory-read-contract.{md,en.md}`, `mcp-streamable-http-security-and-memory-read-isolation-contract.md` | External impl-repo production interop pending |
| `#874` | `M05-E` MCP Session & Parse Errors | `bmcp-operation-registry-and-error-crosswalk-contract.md`, `idempotency-key-profile-conflict-and-pending-reconciliation-contract.md` | Runtime parse regression belongs to external impl repo |
| `#1203` | Normative BMCP (H) Source Set | `protocol-index.md` (`BMCP-1.2.17-BASELINE-STATUS-01`), `version-release-policy.yaml`, `version-lifecycle-state-machine.md` | `canonical-current` remains `NOT_DECLARED` |
| `#1849` | MA Engineering Memory (`AID-2026-511`) | `engineering-memory-data-contract.{md,en.md}`, `engineering-memory-provenance-profile-and-canonical-vectors-contract.md` | Contract present; awaits H umbrella acceptance |

## 2. Authoritative Status Tuple & Dual Version Axes (`BMCP-1.2.17-BASELINE-STATUS-01`)

| Axis | Authoritative State | Sole Authority Source | Prohibited Conflation |
| --- | --- | --- | --- |
| **Schema Artifact Revision** | `schema_artifact_revision = 1.2.17` (Phase 1 `DECIDED`) | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` + `OWNER-RULING-2026-12-02-V3-APPROVED.md` | Not `canonical-current` |
| **Envelope Wire Version** | `schema_version = 1.3.0` (unchanged since `1.2.9`) | Unified schema common envelope | Not release lifecycle version |
| **Canonical-Current** | **`NOT_DECLARED`** | `version-release-policy.yaml` & `version-lifecycle-state-machine.md` | Cannot be overridden by `protocol-index.md` or local PRs |

This PR reconciles the residual conflicting row in `protocol-index.md` so it aligns with `docs/en/08-bmcp-protocol/protocol-index.md` and `BMCP-1.2.17-BASELINE-STATUS-01`.

## 3. 22-Type Conformance Gap & `#1873` Exit Checklist

`check_protocol_index.py`: `schema_files=32`, `unique_message_types=22`, `missing=0`, `extra=0`.
- **Covered (3)**: `APPLIED_DELIVERY_EVIDENCE_RECORDED`, `C_PROVIDER_OUTCOME_RECORDED`, `RECOVERY_JOIN_PROOF` (no silent downgrade).
- **Uncovered (19)**: Tier A (12 — tests, no dedicated validator) + Tier B (7 — neither); external impl repo must deliver semantic validators and fail-closed vectors (see `protocol-index.md` `#3145`).

### Preconditions to Close `#1873` (Keep OPEN Until All Pass)
1. **Dual-Owner Ratification**: Distinct `H_OWNER` and `ARCHITECTURE_OWNER` sign-offs in `version-release-policy.yaml` with date, evidence pointers, and explicit version axis.
2. **Version Equivalence & Supersession**: Verified `1.2.0..1.2.17` equivalence matrix and authorized supersession/archival ruling (no silent archival).
3. **Production Evidence**: External impl repo delivers validators for all 19 uncovered types, CSubmitOutcome / RecoveryJoin 1.0.2 conformance, and production interop proof.
