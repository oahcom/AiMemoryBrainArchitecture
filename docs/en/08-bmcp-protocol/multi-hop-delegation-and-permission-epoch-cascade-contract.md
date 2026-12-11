---
document_metadata:
  domain: protocol
  role: design-specification
  steward: "Owner I (Security & Policy); Owner H (BMCP Protocol)"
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
        - "14-ai-development/work-items/AID-2027-143/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture candidate specification for Issue #3368 (PG2-05); independent review and Owner I/H/C/F/G acceptance pending."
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
    canonical_scope: "multi-hop-delegation-and-permission-epoch-cascade-contract"
    canonical_scope_id: "protocol/multi-hop-delegation-and-permission-epoch-cascade-contract"
    canonical_scope_keywords:
      - "multi-hop-delegation"
      - "permission-epoch-cascade"
      - "h36-conformance"
      - "b-dec-012"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md"
---
# Multi-Hop Cross-Agent Delegation Attenuation Chain, PermissionEpoch Cascade Invalidation, and H36 C/F/G Joint Acceptance Contract
- Source: [Normative source specification](../../../08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md)
- Source revision: 912eb06cd6fcf150112440daf5254358d7a2280c
- Owner: Owner I (Security & Policy); Owner H (BMCP Protocol); Co-review: Owner C / Owner F / Owner G / Owner B; Status: **CANDIDATE (Stage 1 Pure-Architecture Contract)** — Tracks Issue `#3368` (`PG2-05`); umbrella `#1873`; invariants `I-07`, `I-12`, `I-18`, `I-20`; unblocks `B-DEC-012` and `H36` C/F/G protocol admission.; Baseline anchors: `07-agent-integration/agent-integration-architecture-completion.md` (§4.2, §7, §9), `docs/en/08-bmcp-protocol/phase-3.6-identity-binding-consumer-conformance-status.md` (§3, §4, §7), `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (§1), `13-engineering-decisions/decision-register.md` (`B-DEC-012`).
## 1. Scope and Pure-Architecture Boundary
This contract defines the normative protocol and security specification for multi-hop cross-agent delegation attenuation (`MultiHopDelegationChain`), three-layer `PermissionEpoch` cascade invalidation, the C/F/G `H36-01..18` joint protocol admission matrix, and the five unblocking admission rules for `B-DEC-012`.
- This specification strictly preserves the 24 frozen architectural invariants (`I-01`..`I-24`) and enforces `I-07` (least privilege and immediate revocation), `I-12` (cross-principal isolation and anti-escalation), `I-18` (monotonic unforgeable terminal truth), and `I-20` (fail-closed enforcement).; Runtime Rust implementations, storage schemas, and live test executions are out of scope (`rust-impl-out-of-scope`). No runtime test in `H36-01..18`, `H36-SR-01..12`, or `RT-01..20` is claimed `PASS` by this specification; execution status remains `NOT RUN` until verified on an identified build.; This contract reuses the runtime trust chain format `AIMBA-TRUST-CHAIN v1` and remains strictly orthogonal to `PG2-03` DSSE artifact signing.
## 2. `MultiHopDelegationChain` Contract
Every cross-agent delegation across two or more hops MUST be represented by a `MultiHopDelegationChain` envelope conforming to `AIMBA-TRUST-CHAIN v1`.
### 2.1 Normative Envelope Fields
| Field | Type / Constraint | Normative Rule |
|---|---|---|
| `chain_version`; `max_hop_limit`; `hop_index` | Fixed string `"AIMBA-TRUST-CHAIN/v1"`; Fixed integer `4` (`MAX_HOP_LIMIT = 4`); Unsigned integer `0..=3` | Any unknown or lower version MUST be rejected fail-closed.; Chains with hop count `> 4` MUST be rejected fail-closed.; MUST start at `0` for the root delegation and increment by exactly `1` per hop. |
| `principal_id`; `actor_ref`; `audience` | Typed `PrincipalRef`; Typed `ActorRef`; Single exact URI / service identifier | Authoritative subject identity bound by the protected verifier context, never self-asserted from payload.; Acting agent/workload identity at this hop; MUST match authenticated transport workload.; MUST bind exactly one downstream receiver; wildcards (`*`) or multi-audience arrays MUST be rejected. |
| `target_resource_uri`; `attenuated_actions`; `attenuated_scope_binding` | Exact `RFC 8707` resource URI; Non-empty set of typed action enums; Typed `ScopeRef` + `EnvironmentRef` set | MUST identify the exact protected memory/BMCP resource; cross-resource token reuse MUST be rejected.; MUST satisfy strict monotonic subset `child.attenuated_actions ⊆ parent.attenuated_actions`.; MUST satisfy strict monotonic subset `child.attenuated_scope_binding ⊆ parent.attenuated_scope_binding`; missing required scope dimensions MUST be denied, never wildcarded. |
| `expires_at`; `sender_constraint`; `parent_hop_digest` | UTC timestamp (RFC 3339); `RFC 9449 DPoP` JKT or `SPIFFE X.509-SVID`; Lowercase hex SHA-256 or `null` | MUST satisfy `child.expires_at <= parent.expires_at` and MUST NOT exceed the active session ceiling.; Every hop MUST carry cryptographic proof-of-possession bound to the sender; bearer passthrough MUST be rejected.; MUST be `null` only at `hop_index == 0`; for `hop_index >= 1`, MUST equal SHA-256 over the RFC 8785 JCS canonical encoding of hop `hop_index - 1`. |
| `act_claim_projection`; `aead_handle_ref` | Optional `RFC 8693` nested `act` object; Optional opaque handle reference | MUST be treated strictly as audit-display metadata and MUST NOT be used as an authorization decision input.; MAY reference a stateless AEAD handle (PR `#3231`) as a transport carrier optimization, but MUST NOT bypass full multi-hop attenuation, acyclicity, or sender-constraint verification. |
### 2.2 Mandatory Chain Verification Invariants
1. **Bounded Depth and Acyclicity**: Every verifier MUST enforce `hop_count <= 4` (`MAX_HOP_LIMIT = 4`). If the tuple `(principal_id, audience)` appears more than once anywhere in the chain, the verifier MUST reject the request fail-closed as a delegation cycle.
2. **Strict Monotonic Attenuation**: For every adjacent pair `(parent, child)`, the verifier MUST prove `child.attenuated_actions ⊆ parent.attenuated_actions`, `child.attenuated_scope_binding ⊆ parent.attenuated_scope_binding`, and `child.expires_at <= parent.expires_at`. Any privilege escalation, scope widening, or lifetime extension MUST be rejected fail-closed.
3. **Anti-Token-Passthrough (Confused Deputy Defense)**: Each hop MUST bind an exact `RFC 8707` `target_resource_uri` and a single `audience`, paired with sender-constrained `RFC 9449 DPoP` proof or `SPIFFE X.509-SVID` mTLS identity. Forwarding an upstream bearer token to a downstream service MUST be rejected fail-closed.
4. **Cryptographic Hash Continuity**: Every hop with `hop_index >= 1` MUST verify `parent_hop_digest` against the exact previous hop bytes. Any missing, malformed, or mismatched digest MUST invalidate the entire chain.
5. **Audit-Only `act` Projection and AEAD Non-Bypass**: `act_claim_projection` (`RFC 8693`) MUST only be emitted to audit/telemetry sinks and MUST NOT grant or widen authority. When `aead_handle_ref` (cooperating with PR `#3231`) is present, the verifier MUST still execute complete chain depth, cycle, monotonic attenuation, sender-constraint, and `PermissionEpoch` verification.
## 3. `PermissionEpoch` Three-Layer Cascade Invalidation
To guarantee immediate revocation (`I-07`) across multi-hop chains without stale intermediate authorization, `PermissionEpoch` invalidation MUST operate across three strictly ordered layers:
1. **Control Plane (`PolicyEpochInvalidationNotice`)**: Whenever Owner I mutates a grant, revokes a delegation, or rotates trust roots, the control plane MUST advance `permission_epoch` monotonically and publish a `PolicyEpochInvalidationNotice` containing `(policy_domain_id, permission_epoch, revoked_subjects, issued_at)`.
2. **Data Plane (`observed_permission_epoch` High-Watermark)**: Every hop request MUST carry a monotonic contiguous high-watermark `observed_permission_epoch`. If an incoming hop carries `observed_permission_epoch < receiver_high_watermark` or skips an unconfirmed epoch boundary required by the policy domain, the receiver MUST reject the request fail-closed.
3. **Phase 1 Online Linearized Re-Check (Zero Intermediate Caching)**: At the final execution or memory read boundary (Recall, Write, Forget, Context Publication), the verifier MUST perform a stateless online linearized re-check against the authoritative `PermissionEpoch` state. Intermediate hops MUST NOT cache `PolicyDecision` outcomes across requests or hops.
### 3.1 Fail-Closed Decision Matrix (Clock Skew, Out-of-Order, and Races)
| Condition | Authoritative Rule | Mandatory Disposition |
|---|---|---|
| `observed_permission_epoch == current_authoritative_epoch` and chain valid; `observed_permission_epoch < current_authoritative_epoch` | Linearized match confirmed at execution boundary; Stale authorization epoch detected | `ALLOW` (subject to scope and `ForgetFence` gates); `DENY_FAIL_CLOSED` (`STALE_PERMISSION_EPOCH`); require re-authorization |
| `observed_permission_epoch` regresses relative to session high-watermark; `observed_permission_epoch > current_authoritative_epoch` (unconfirmed future epoch) | Rollback or replay attempt; Unconfirmed watermark gap or forged epoch | `DENY_FAIL_CLOSED` (`EPOCH_ROLLBACK_DETECTED`); audit and invalidate session; `DENY_FAIL_CLOSED` (`UNCONFIRMED_EPOCH_WATERMARK`) |
| Clock skew where `verifier_now > expires_at` on any hop; Out-of-order hop arrival or revocation racing in-flight request | Local wall-clock cannot extend delegation validity; Linearized boundary check sees newer revocation epoch | `DENY_FAIL_CLOSED` (`DELEGATION_EXPIRED`); never fall back to caller clock; `DENY_FAIL_CLOSED` (`REVOKED_IN_FLIGHT`); abort before state mutation |
| Intermediate hop supplies cached `PolicyDecision` without fresh boundary check; Authoritative `PermissionEpoch` store unreachable or indeterminate | Intermediate caching is strictly forbidden; `I-20` Fail-Closed boundary | `DENY_FAIL_CLOSED` (`UNVERIFIED_CACHED_DECISION`); `DENY_FAIL_CLOSED` (`EPOCH_AUTHORITY_UNAVAILABLE`) |
## 4. C / F / G `H36` Joint Acceptance Matrix and `RT-01..20` Traceability
This section defines the protocol-level admission obligations for consumers **C** (Agent Integration / Adapter Ingress), **F** (Memory Runtime / Recall Boundary), and **G** (Context Manager / Applied Boundary) across all 18 `H36-01..18` cases and `H36-SR-01..12` security requirements. Design-level consumer admission is partitioned below; runtime execution remains `NOT RUN`.
| Test ID | Primary Consumer(s) | Protocol Admission Requirement | Mandatory Result | Status |
|---|---|---|---|---|
| `H36-01`; `H36-02`; `H36-03` | C | Protected verifier `PrincipalRef` overrides payload; reject mismatch; Reject caller-minted or mismatched `ActorRef` at ingress; Require authenticated workload mapped to registered Producer | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-04`; `H36-05`; `H36-06` | C; C, G; C | Reject unknown issuer before principal resolution; Reject revoked issuer/key; invalidate session and reconcile; Reject expired credential at reconnect and protected boundary | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-07`; `H36-08`; `H36-09` | F, C; F, G; F | Deny expired single-hop or multi-hop delegation; never act as grantor; Deny revoked delegation and enforce current linearized `PermissionEpoch`; Reject protected recall/operation on stale `PermissionEpoch` | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-10`; `H36-11`; `H36-12` | F; F; C, G | Deny cross-scope access absent explicit Owner I grant and subset proof; Deny cross-environment access absent exact bridge/grant; Reject/quarantine authenticated principal vs. payload `ActorRef` mismatch and audit | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-13`; `H36-14`; `H36-15` | G; G, C; G, F | Treat old-session ACK replay as historical only; zero new-session mutation; Block reconnect resume during revocation until fresh trust/epoch/fence reconciliation; Deny unauthorized `ForgetOperation` before target/fence mutation | `HISTORICAL_ONLY`; `DENY_FAIL_CLOSED`; `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-16`; `H36-17`; `H36-18` | G, C; F, C; C | Return `IDEMPOTENCY_CONFLICT` on ACK ID reuse with different digest; zero state change; Deny missing required `ScopeRef`/`EnvironmentRef`; never wildcard or default; Return `VERSION_UNSUPPORTED` on protocol major downgrade; no weakened auth | `IDEMPOTENCY_CONFLICT`; `DENY_FAIL_CLOSED`; `VERSION_UNSUPPORTED` | `NOT RUN` |
- **Mandatory `H36-SR-01..12` Preservation**: All twelve Section 10.6 additions recorded in `docs/en/08-bmcp-protocol/phase-3.6-identity-binding-consumer-conformance-status.md` (channel-binding mismatch, cross-session/audience replay, nonce reuse, canonicalization duplicate-key ambiguity, missing Operation Requiredness Registry profile, suppressed `EnvironmentRef`, cross-Adapter ACK ID collision, ACK ID digest mismatch, ACK/revocation/fence race, reconnect replay after Adapter replacement, capability downgrade with old session, and I sequencer/epoch race) MUST remain mandatory and MUST NOT be dropped.; **`RT-01..20` Traceability (`07-agent-integration/agent-integration-architecture-completion.md` §9)**: `RT-12` (authorization denied) binds `H36-01..07`, `H36-10..12`, `H36-17`; `RT-13` (`PermissionEpoch` change) binds `H36-08`, `H36-09`, `H36-14` and §3 linearized re-check; `RT-18` (cross-tenant/confused deputy) binds §2.2 single-audience + `RFC 8707` + sender-constraint rules; `RT-19`/`RT-20` (context publication and `Applied` truthfulness) bind `H36-13..16` and `G` audit projection without elevating `act_claim_projection` to authority.
## 5. `B-DEC-012` Five Protocol Unblocking Admission Rules
`B-DEC-012` (`13-engineering-decisions/decision-register.md`) MAY transition from `BLOCKED` to design-unblocked only when all five normative admission rules below are satisfied:
1. **`BDEC012-R1` (Bounded Acyclic Chain)**: Every delegation chain enforces `MAX_HOP_LIMIT = 4` and rejects any repeated `(principal_id, audience)` cycle.
2. **`BDEC012-R2` (Strict Monotonic Attenuation)**: Every hop enforces `child ⊆ parent` on `attenuated_actions`, `attenuated_scope_binding`, and `expires_at` (`child.expires_at <= parent.expires_at`).
3. **`BDEC012-R3` (Sender-Constrained Single-Audience Binding)**: Every hop binds a single `audience`, an exact `RFC 8707` `target_resource_uri`, and cryptographic proof-of-possession (`RFC 9449 DPoP` or `SPIFFE X.509-SVID`), with optional `#3231` AEAD handles strictly non-bypassing.
4. **`BDEC012-R4` (Zero Intermediate Caching & Online Linearized Epoch Re-Check)**: Intermediate hops MUST NOT cache `PolicyDecision`; the execution boundary MUST linearly re-verify `PermissionEpoch` against Owner I authority.
5. **`BDEC012-R5` (Universal Fail-Closed & Audit-Only `act`)**: Any missing field, hash-chain break, clock skew expiry, epoch mismatch, or authority outage fails closed (`I-20`), and `RFC 8693` `act` projections remain strictly audit-only.
## 6. Zero-Collision Deferred Baseline Cross-References
To preserve 100% zero file collision with concurrent in-flight PRs targeting `release/2026-12-10`, the following baseline cross-reference updates are explicitly deferred until their respective predecessor PRs merge:
| Deferred Baseline File | Predecessor Open PR | Planned Post-Merge Follow-Up |
|---|---|---|
| `07-agent-integration/agent-integration-architecture-completion.md`; `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` | PR `#3362`; PR `#3184` | Link §4.2 (`H36`), §7 (multi-hop delegation), and §9 (`RT-12`/`RT-13`/`RT-18`..`20`) to this contract; Replace §1 multi-agent delegation `OUT OF SCOPE` note with normative reference to this contract |
| `08-bmcp-protocol/protocol-index.md`; `13-engineering-decisions/decision-register.md` | PR `#3184`; PR `#3379` | Register this contract in the canonical BMCP protocol index; Update `B-DEC-012` status referencing `BDEC012-R1..R5` after Owner B/I/H sign-off |
Zero-collision coordination with PR `#3231` (stateless AEAD handle and A2A delegation security contract) is enforced directly by §2.1 and §2.2 without modifying PR `#3231` files.
## 7. External Authoritative Standards
- RFC 8693: OAuth 2.0 Token Exchange (`https://datatracker.ietf.org/doc/html/rfc8693`); RFC 8707: Resource Indicators for OAuth 2.0 (`https://www.rfc-editor.org/info/rfc8707/`); RFC 9396: OAuth 2.0 Rich Authorization Requests (`https://www.rfc-editor.org/info/rfc9396/`); RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP) (`https://datatracker.ietf.org/doc/html/rfc9449`)
- SPIFFE Standard Specification (`https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE.md`); Biscuit Authorization Specification (`https://doc.biscuitsec.org/reference/specifications.html`); MCP Authorization Specification 2025-11-25 (`https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization`); MCP Authorization Security Considerations 2026-07-28 (`https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations`)
