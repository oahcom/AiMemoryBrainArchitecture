---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
    source: "09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
---

- Source: [09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md](../../../09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md)
- Source revision: ca15299ee89ec8979665277c62b795ea704a3d2d

# Delegation Bounds, 7-Dimensional Attenuation Lattice, Confused-Deputy Gate & Cascading Revocation Storm Contract (`SEC15-02`)

- **Tracking Issue**: `#3447` (`SEC15-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone security contract closing delegation and cascading revocation gaps in `09-security-governance/principal-actor-and-authorization-contract.md` and `09-security-governance/scope-and-revocation-policy.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Orthogonal to `#3381` (`JointEpochVector` & reinstatement), `#3382` (Phase-2 external federation), and `#3231` (BMCP transport AEAD handle).
- **Invariants**: `I-13`, `I-16`, `I-20`, `I-23`, `I-24`.
- **Owners**: Primary `Owner I`; Co-owners `Owner C`, `Owner E`, `Owner F`, `Owner D`, `Owner G`.

## 1. `DelegationGrant` & `DelegationChain` Hard Bounds

- **Required Fields**: `grant_id`, `root_grant_id` (for $O(1)$ root-revocation checks), `parent_grant_id`, `grantor_principal_id`, `grantee_principal_id` (CanonicalPrincipalId), `chain_depth`, `re_delegation_allowed` (monotonic `true -> false` only; forced `false` at max depth), `attenuation_vector`, `caller_context_binding { source_tenant_id, source_workspace_id, invoking_agent_ref, session_or_run_id, expected_audience }`, and `epoch_watermark`.
- **Hard Limits**:
  - `max_delegation_depth <= 4` (default `3`, interactive tool chain `1`); violations return `ERR_DELEGATION_DEPTH_EXCEEDED`.
  - Active descendants per `root_grant_id`: `max_fanout_descendants <= 64` (default `32`, direct children per hop `<= 16`); violations return `ERR_DELEGATION_FANOUT_EXCEEDED`.
  - Canonical `cycle_detection_set` cardinality MUST equal `k + 2`; any canonical alias repeat immediately returns `ERR_DELEGATION_CYCLE_DETECTED`.

## 2. 7-Dimensional Monotonic Attenuation Lattice

- **7-Tuple**: $A = (\text{actions}, \text{resource\_classes}, \text{ownership\_scope}, \text{applicability\_scopes}, \text{audience}, \text{purpose}, [t_{\text{nbf}}, t_{\text{exp}}])$.
- **Zero-Escalation Rules**:
  - For `chain_depth >= 1`, wildcard `audience = *` is strictly forbidden.
  - Any empty dimension intersection or inverted time interval collapses to $\bot$ (unconditional `DENY`).
  - Issuance violating $g_i.A \preceq g_{i-1}.A$ MUST reject with `ERR_ATTENUATION_VIOLATION` (silent truncation prohibited).
  - Verification computes inductive meet: $A_{\text{eff}}(C) = A_{\text{root}} \sqcap \bigsqcap_{i=0}^{k} g_i.A$.

## 3. Dual-Identity Confused-Deputy Gate (`I-13`)

- Cross-boundary calls across Agent (`C`), Compiler (`E`), Runtime (`F`), and Storage (`G`) MUST carry `(acting_principal, on_behalf_of_principal, invoking_agent_ref)` plus `caller_context_binding`.
- **Effective Authority**: $A_{\text{permitted}} = A_{\text{acting}} \sqcap A_{\text{eff}}(C_{\text{obo}}) \sqcap A_{\text{caller\_binding}}$.
- Missing `on_behalf_of_principal` returns `ERR_CONFUSED_DEPUTY_MISSING_OBO`; context mismatch returns `ERR_CALLER_CONTEXT_MISMATCH`.

## 4. Cascading Revocation Storm & Fail-Closed Circuit Breaker

- **Propagation SLA**: `revocation_propagation_sla_ms = 5000 ms` (cross-region cap `<= 15000 ms`, high-sensitivity/Forget domain `<= 1000 ms`). Unsynchronized PEP delegation caches expire fail-closed with `ERR_REVOCATION_EPOCH_STALE`.
- **Fanout Throttling & Coalescing**: Per-tenant `max_epoch_bumps_per_sec = 100`; excess bumps coalesce into coarse tenant/root epoch advances (never dropped or unboundedly queued).
- **`REVOCATION_STORM_QUARANTINE`**: Activates on SLA breach, queue high-watermark, or `> 5%` unreachable PEPs. While active, all `chain_depth >= 1` delegated writes/exports and new delegation grants fail closed with `ERR_REVOCATION_STORM_QUARANTINE` (preserving only non-delegated emergency Forget/revocation control paths per `I-20`).

## 5. Falsifiable Verification Gates (`GATE-SEC15-DEL-01..06`)

- `GATE-SEC15-DEL-01`: `max_delegation_depth <= 4`, `max_fanout_descendants <= 64`, monotonic `re_delegation_allowed`, and alias cycle ($A \to B \to A_{\text{alias}}$) deterministically return `ERR_DELEGATION_CYCLE_DETECTED`.
- `GATE-SEC15-DEL-02`: 7D lattice negative matrix—any dimension widening or `audience = *` at `depth >= 1` returns `ERR_ATTENUATION_VIOLATION` at 100% with zero silent truncation.
- `GATE-SEC15-DEL-03`: Confused-deputy red-team test across Agent B / Compiler E blocks ambient-authority escalation at 100%.
- `GATE-SEC15-DEL-04`: Cross-audience / cross-purpose token replay returns `ERR_CALLER_CONTEXT_MISMATCH`.
- `GATE-SEC15-DEL-05`: Revocation storm and stale-cache TOCTOU injection triggers `REVOCATION_STORM_QUARANTINE` at 100% with zero fail-open delegated execution.
- `GATE-SEC15-DEL-06`: Zero overlap with `#3381`/`#3382`/`#3231` and 100% EN/zh-CN mirror parity (`I-23`/`I-24`).

## 6. Primary Normative References

- [IETF RFC 8693 — OAuth 2.0 Token Exchange](https://datatracker.ietf.org/doc/html/rfc8693)
- [IETF RFC 9396 — OAuth 2.0 Rich Authorization Requests](https://www.rfc-editor.org/info/rfc9396/)
- [IETF RFC 8707 — Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/info/rfc8707/)
- [AWS IAM — The Confused Deputy Problem](https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html)
- [NIST SP 800-207 — Zero Trust Architecture](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf)
