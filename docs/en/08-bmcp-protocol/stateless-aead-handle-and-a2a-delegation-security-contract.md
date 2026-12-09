---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3152"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of stateless AEAD handle, AAT/Biscuit x Cedar, and A2ABreak 11-item immunity contract (#3152)."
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
    source: "08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
---
# Stateless AEAD Handle, Multi-Hop Capability Token, and A2A Delegation Security Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)
- Source revision: 6cd1581cba57e563dc080c442e0e23f3cd1818ff
- Chinese counterpart: [无状态 AEAD Handle、多跳能力令牌与 A2A 委派安全契约](../../zh-CN/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)

**Authority & Scope:** Normative protocol security contract under `08-bmcp-protocol/` for Issue #3152 (parent umbrellas: `#1873`, `#1872`; related: `#3145`, `#3100`, `#3104`). It freezes the stateless MCP 2026-07-28 AEAD handle envelope, the multi-hop attenuating capability token × Cedar dual-engine authorization gate, the A2ABreak (`arXiv:2609.10871`) 11-vulnerability immunity matrix, and the MCP 2026-07-28 ↔ A2A v1.0.0 boundary mapping.

## 1. Stateless AEAD Handle Contract (`mbh1`)

1. **Unified Wire Format:** All stateless handles (`cur` cursor, `snap` working-set snapshot, `rcpt` Ed25519-signed delivery receipt, `task` per SEP-2663 with `tasks/list` removed, and `mrtr` per SEP-2322) MUST encode as `mbh1.Base64URL(Header || Nonce || Ciphertext || Tag)` using AEAD (AES-256-GCM or XChaCha20-Poly1305) with a unique per-issuance nonce and key identifier `kid` in `Header`.
2. **Real-Time AAD Reconstruction:** On every verification, the server MUST reconstruct `AAD = (tenant_id, memory_space_id, scope_digest, policy_epoch, principal_binding, mcp_name)` from the authenticated request context and MUST NOT trust AAD fields carried inside the handle payload. Any cross-tenant, cross-space, cross-tool, cross-principal mismatch, or `policy_epoch` advancement MUST fail AEAD verification closed.
3. **Tiered Anti-Replay:** Read-only handles (`cur`, `snap`, read-only `mrtr`) MUST enforce short TTL plus `policy_epoch` checks. Side-effecting or single-use handles (`rcpt`, mutating `task` or `mrtr`) MUST atomically burn `hid` via cross-instance CAS before executing any effect.

## 2. Multi-Hop Attenuating Capability Token × Cedar Dual-Engine Gate

1. **Authorization Predicate:** Every protected memory or delegation call MUST satisfy:
   $$\text{Permit} \iff \text{VerifyChain}(\text{CapToken}, \text{PoP}) \land \text{NotRevoked}(\text{Root/Node/Epoch}) \land \text{CedarEval}(\text{Principal}, \text{Action}, \text{MemoryResource}, \text{Context})$$
2. **Token Profiles:** Entry IdPs MUST issue short-lived root tokens using IETF AAT (`draft-niyikiza-oauth-attenuating-agent-tokens-02`) for MCP tool ecosystems or Eclipse Biscuit v3.3 when rich Datalog predicates are required. RFC 8693 nested `act` claims are informative only and MUST NOT serve as a multi-hop delegation proof.
3. **Offline Monotonic Attenuation & PoP:** Each delegation hop MUST monotonically attenuate rights (non-expanding), bind the downstream key via `cnf.jwk`, require `aat-pop+jwt` or DPoP proof-of-possession (pure Bearer tokens MUST be rejected), and enforce `del_max_depth <= 4`.
4. **Subtree Revocation & Cedar Precedence:** Revoking any node `jti` or `revocation_id` MUST invalidate its entire downstream subtree without disrupting sibling branches. Cedar PEP evaluation MUST enforce dynamic ABAC (`PII`, `legal_hold`), fail closed on error, and give `forbid` absolute precedence over `permit`.

## 3. A2ABreak (`arXiv:2609.10871`) 11-Vulnerability Protocol Immunity Matrix

| ID | A2ABreak Threat Vector | Mandatory Protocol Mitigation |
| --- | --- | --- |
| `#1` | Self-asserted / spoofed `AgentCard` | Require third-party CA/PKI endorsement certificate; self-declared `AgentCard` MUST be rejected. |
| `#2` | Post-revocation SSE / subscription push | Stream gateways MUST watch `policy_epoch` and node revocation and terminate streams immediately. |
| `#3` | Cross-client `contextId` injection | Abolish raw `contextId` admission; require Capability-Bound Context Handle + `ContextACL` and creator-signed `exact(contextId)` sub-token. |
| `#4` | Artifact chunk tampering / substitution | Verify Merkle hash chain across all artifact chunks bound to task handle and issuer key. |
| `#5` | Concurrent task state race / rollback | Enforce optimistic CAS version lock on every task state transition. |
| `#6` | Webhook SSRF / endpoint hijacking | Require domain allowlist, cryptographic ownership challenge, and egress SSRF isolation. |
| `#7` | Delegation cycle / amplification loop | Enforce cryptographic hop-chain cycle detection (`del_max_depth <= 4`, unique hop IDs). |
| `#8` | Multi-hop delegation identity loss | Mandate A2A `delegation_envelope` carrying the complete cryptographic delegation chain end-to-end. |
| `#9` | Credential harvesting on `TASK_STATE_AUTH_REQUIRED` | Require downstream private-key signed challenge; bind new credentials to target `cnf.jwk` (or JWE-encrypt to target key). |
| `#10` | Unbounded interrupted-task retention | Enforce bounded TTL on interrupted/pending states with automatic expiry and handle invalidation. |
| `#11` | Cross-protocol ambient authority leakage | Require explicit per-request AEAD handle + PoP capability token across MCP↔A2A; ambient session state MUST NOT cross boundaries. |

## 4. MCP 2026-07-28 ↔ A2A v1.0.0 Boundary Mapping

| Protocol / SEP | Scope | Normative Boundary Contract |
| --- | --- | --- |
| MCP `SEP-2567` / `SEP-2575` | Stateless transport | `Mcp-Session-Id` and `initialize` handshake are abolished; every call carries `mbh1` + PoP capability token. |
| MCP `SEP-2663` | Async tasks | `tasks/list` is removed; task access MUST present an AEAD `task` handle bound to `AAD` and `hid` CAS on mutations. |
| MCP `SEP-2322` | Memory transfer (`mrtr`) | Encapsulated as `mbh1` `mrtr` handle; single-use transfers burn `hid` atomically. |
| MCP `SEP-2468` / `SEP-2243` / `SEP-414` | Extensions, metadata & auth hooks | MUST NOT weaken `AAD` reconstruction, `cnf.jwk` PoP binding, or Cedar `forbid` precedence. |
| A2A v1.0.0 | Multi-agent delegation | MUST encapsulate MCP calls inside `delegation_envelope`, enforce `AgentCard` PKI endorsement, and preserve `policy_epoch` propagation. |
