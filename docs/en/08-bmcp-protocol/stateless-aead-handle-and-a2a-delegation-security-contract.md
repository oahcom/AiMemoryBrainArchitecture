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
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
---
# Stateless AEAD Handle, Multi-Hop Capability Token, and A2A Delegation Security Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)
- Source revision: b870adfb33f8339a153817a495c4360e88eb8552
- Chinese counterpart: [无状态 AEAD Handle、多跳能力令牌与 A2A 委派安全契约](../../zh-CN/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)

**Authority & Scope:** Informative protocol security contract under `08-bmcp-protocol/` for Issue #3152 (parent umbrellas: `#1873`, `#1872`; related: `#3145`, `#3100`, `#3104`). It defines the stateless MCP 2026-07-28 AEAD handle envelope, the multi-hop attenuating capability token × pluggable Policy Enforcement Point (PEP) authorization gate (IETF AAT / Eclipse Biscuit v3.3 × Cedar dual-engine gate without silent downgrade), the A2ABreak (`arXiv:2609.10871`) 11-vulnerability immunity matrix, and the MCP 2026-07-28 ↔ A2A v1.0.0 boundary mapping.

## 1. Stateless AEAD Handle Contract (`mbh1`)

1. **Unified Wire Format:** All stateless handles (`cur` cursor, `snap` working-set snapshot, `rcpt` Ed25519-signed delivery receipt, `task` per SEP-2663 with `tasks/list` removed, and `mrtr` multi round-trip request state (`InputRequiredResult` / `requestState`) per SEP-2322) MUST encode as `mbh1.Base64URL_unpadded(u16_be(len(Header)) || Header || Nonce || Ciphertext || Tag)` (strict RFC 4648 §5 without `=` padding) using AEAD (`AES-256-GCM`: 12-byte nonce, 16-byte tag; `XChaCha20-Poly1305`: 24-byte nonce, 16-byte tag) with a unique per-issuance nonce. `Header` MUST be a deterministic CBOR (RFC 8949 §4.2) map (`<= 512` bytes) containing exactly `(kid, key_version, algorithm_id, algorithm_version)` with no duplicate or unknown keys; verifiers MUST reject non-canonical Base64URL/CBOR, invalid lengths, or trailing bytes fail-closed, enforce registered key/algorithm allowlists, rotation grace-period checks, and strict no-downgrade validation per `09-security-governance/principal-actor-and-authorization-contract.md`, and validate byte-exact cross-implementation test vectors for both ciphers.
2. **Real-Time AAD Reconstruction:** On every verification, the server MUST reconstruct `AAD` as the domain-separated deterministic CBOR (RFC 8949 §4.2) byte encoding of `("mbh1.aad.v1", Header, tenant_id, memory_space_id, scope_digest, policy_epoch, principal_binding, mcp_name)` from the authenticated request context and MUST NOT trust AAD fields carried inside the handle payload. Here `policy_epoch` MUST be a strongly typed reference to `PermissionEpoch` (`09-security-governance/scope-and-revocation-policy.md`) binding `(policy_domain, issuer, generation, policy_version, effective_time, revocation_event_sequence)` with continuous authenticated high-water mark validation; verifiers MUST NOT compare epochs across domains or issuers, and any cross-tenant, cross-space, cross-tool, cross-principal mismatch, `policy_epoch` advancement, gap, stale state, or unverifiable mapping MUST fail AEAD verification closed.
3. **Tiered Anti-Replay:** Read-only handles (`cur`, `snap`, read-only `mrtr`) MUST enforce short TTL plus `policy_epoch` checks. Side-effecting or single-use handles (`rcpt`, mutating `task` or `mrtr`) MUST atomically burn `hid` via cross-instance CAS before executing any effect.

## 2. Multi-Hop Attenuating Capability Token × Pluggable PEP Gate

1. **Authorization Predicate:** Every protected memory or delegation call MUST satisfy:
   $$\text{Permit} \iff \text{VerifyChain}(\text{CapToken}, \text{PoP}) \land \text{NotRevoked}(\text{Root/Node/Epoch}) \land \text{PolicyEval}(\text{Principal}, \text{Action}, \text{MemoryResource}, \text{Context})$$
2. **Token Profiles:** Entry IdPs MUST issue short-lived root tokens using IETF AAT (`draft-niyikiza-oauth-attenuating-agent-tokens-02`) for MCP tool ecosystems or Eclipse Biscuit v3.3 when rich Datalog predicates are required. RFC 8693 nested `act` claims are informative only and MUST NOT serve as a multi-hop delegation proof.
3. **Offline Monotonic Attenuation & PoP:** Each delegation hop MUST monotonically attenuate rights (non-expanding), bind the downstream key via `cnf.jwk`, require `aat-pop+jwt` or DPoP proof-of-possession (pure Bearer tokens MUST be rejected), and enforce `del_max_depth <= 4`.
4. **Subtree Revocation & PEP Precedence:** Revoking any node `jti` or `revocation_id` MUST invalidate its entire downstream subtree without disrupting sibling branches. The configured PEP adapter MUST enforce dynamic ABAC (`PII`, `legal_hold`), fail closed on authorization error, and give `forbid` absolute precedence over `permit`. The IETF AAT / Eclipse Biscuit v3.3 × Cedar dual-engine gate MUST evaluate every protected call fail-closed with zero silent downgrade.

## 3. A2ABreak (`arXiv:2609.10871`) 11-Vulnerability Protocol Immunity Matrix

| ID | A2ABreak Threat Vector | Mandatory Protocol Mitigation |
| --- | --- | --- |
| `#1` | Self-asserted / spoofed `AgentCard` | Require third-party CA/PKI endorsement certificate; self-declared `AgentCard` MUST be rejected. |
| `#2` | Post-revocation SSE / subscription push | Stream gateways MUST watch `policy_epoch` and node revocation and terminate streams immediately. |
| `#3` | Cross-client `contextId` injection | Abolish raw `contextId` admission; require Capability-Bound Context Handle + `context_acl_proof: {context_id_exact, issuer_id, creator_cnf_jwk_thumbprint, acl_epoch, jti, exp, detached_sig}` with fail-closed verification (`detached_sig` against `creator_cnf_jwk_thumbprint`, `context_id_exact == contextId`, `acl_epoch >= policy_epoch`, `exp > now`, single-use `jti`). |
| `#4` | Artifact chunk tampering / substitution | Verify Merkle hash chain across all artifact chunks bound to task handle and issuer key. |
| `#5` | Concurrent task state race / rollback | Enforce optimistic CAS version lock on every task state transition. |
| `#6` | Webhook SSRF / endpoint hijacking | Require domain allowlist, cryptographic ownership challenge, and egress SSRF isolation. |
| `#7` | Delegation cycle / amplification loop | Enforce cryptographic hop-chain cycle detection (`del_max_depth <= 4`, unique hop IDs). |
| `#8` | Multi-hop delegation identity loss | Mandate the AMBA custom A2A Extension `delegation_envelope` (`urn:amba:a2a:ext:delegation-envelope:v1`) carrying the complete signed cryptographic delegation chain end-to-end. |
| `#9` | Credential harvesting on `TASK_STATE_AUTH_REQUIRED` | Require downstream private-key signed challenge; bind new credentials to target `cnf.jwk` (or JWE-encrypt to target key). |
| `#10` | Unbounded interrupted-task retention | Enforce bounded TTL on interrupted/pending states with automatic expiry and handle invalidation. |
| `#11` | Cross-protocol ambient authority leakage | Require explicit per-request AEAD handle + PoP capability token across MCP↔A2A; ambient session state MUST NOT cross boundaries. |

## 4. MCP 2026-07-28 ↔ A2A v1.0.0 Boundary Mapping

| Protocol / SEP | Scope | Normative Boundary Contract |
| --- | --- | --- |
| MCP `SEP-2567` / `SEP-2575` | Stateless transport | `Mcp-Session-Id` and `initialize` handshake are abolished; every call carries `mbh1` + PoP capability token. |
| MCP `SEP-2663` | Async tasks | `tasks/list` is removed; task access MUST present an AEAD `task` handle bound to `AAD` and `hid` CAS on mutations. |
| MCP `SEP-2322` | Multi Round-Trip Requests (`InputRequiredResult` / `requestState`) | Encapsulated as `mbh1` `mrtr` handle carrying encrypted `requestState` across round trips; single-use or mutating continuation steps burn `hid` atomically. |
| MCP `SEP-2468` | OAuth `iss` parameter validation | MUST bind authenticated `iss` into issuer/key-allowlist verification and MUST NOT weaken `AAD` reconstruction, `cnf.jwk` PoP binding, or PEP `forbid` precedence. |
| MCP `SEP-2243` | Streamable HTTP routing headers | Routing metadata MUST NOT substitute for authenticated `AAD` fields (`tenant_id`, `memory_space_id`, `mcp_name`) or bypass `cnf.jwk` PoP or PEP `forbid` enforcement. |
| MCP `SEP-414` | W3C Trace Context propagation | Trace propagation headers are observability-only and MUST NOT carry ambient authority, mutate `AAD` bindings, or weaken Cedar `forbid` precedence. |
| A2A v1.0.0 | Multi-agent delegation (via AMBA Extension) | MUST encapsulate MCP calls inside the AMBA custom A2A Extension `delegation_envelope` (`urn:amba:a2a:ext:delegation-envelope:v1`, not a core A2A v1.0.0 standard field), enforce `AgentCard` PKI endorsement, and preserve `policy_epoch` propagation. |

**AMBA Custom A2A Extension Contract (`delegation_envelope`):** `delegation_envelope` is an AMBA-defined A2A Extension—not a standard A2A v1.0.0 core field—governed by the following normative rules:
1. **Extension URI & Version:** `urn:amba:a2a:ext:delegation-envelope:v1` (`version: "1.0"`), advertised in `AgentCard.capabilities.extensions` with `required: true` on AMBA-protected A2A endpoints.
2. **Carrier Location:** Carried authoritatively in A2A v1.0.0 `Message.metadata["urn:amba:a2a:ext:delegation-envelope:v1"]` and `Task.metadata["urn:amba:a2a:ext:delegation-envelope:v1"]`; any transport-level header mirror is routing-only and MUST NOT override signed metadata.
3. **Canonical Schema:** Deterministic CBOR (RFC 8949 §4.2) or canonical JSON (RFC 8785) object containing exact core fields `(version, root_token_profile, delegation_chain, pop_proof, policy_epoch, hop_ids, del_max_depth, mcp_handle, context_acl_proof)` with no unknown core keys.
4. **Detached Signature:** Signed by the current hop's `cnf.jwk` private key (detached JWS `EdDSA`/`ES256` or `COSE_Sign1`) over canonicalized envelope bytes bound to `(taskId, contextId)`, verified against the attenuated `delegation_chain`, CA/PKI-endorsed `AgentCard`, and `context_acl_proof.detached_sig` (`creator_cnf_jwk_thumbprint`) fail-closed.
5. **Compatibility & Fail-Closed Rules:** Missing extension on protected endpoints, unsupported major versions, or unknown security-critical core fields MUST fail closed; minor non-breaking metadata extensions MAY be ignored only outside the signed core schema; peers not advertising `urn:amba:a2a:ext:delegation-envelope:v1` MUST NOT receive attenuated capability tokens or cross-boundary `mbh1` handles.
