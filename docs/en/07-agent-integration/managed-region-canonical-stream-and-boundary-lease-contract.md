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
    source: "07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md"
---

- Source: [07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md](../../../07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md)
- Source revision: 43a643bda35c481b80e55aace789af97fa071774

# Managed-Region Canonical Byte Stream (`v2-jcs-framed+sha-256`), Anti-Spoofing Isolation & Boundary Lease Contract (`PG4-03`)

- **Tracking Issue**: `#3425` (`PG4-03`)
- **SSOT-2 Profile Arbitration (`Issue #4243`)**: **CANDIDATE (Stage 1 / V2-JCS-Framed)**. Prior reuse of `agent-integration/managed-region/v1+sha-256` in this contract is **SUPERSEDED**; `07-agent-integration/applied-evidence-contract.md` §AE-02-01A retains sole exclusive normative ownership of `agent-integration/managed-region/v1+sha-256`. This JCS-framed candidate profile uses the distinct profile ID `agent-integration/managed-region/v2-jcs-framed+sha-256`; cross-profile substitution MUST fail closed (`UnknownProfile` / `REJECTED`).
- **Stage 1 Zero-Collision Delivery**: Standalone specification closing inference-boundary gaps in `07-agent-integration/inference-boundary-model.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Invariants**: `I-07`, `I-12`, `I-13`, `I-16`, `I-23`, `I-24`.
- **Owners**: Primary `Owner C` (Agent Integration); Co-sign `Owner I` (Security & Isolation), `Owner H` (BMCP Protocol).

## 1. Canonical Byte Stream (`agent-integration/managed-region/v2-jcs-framed+sha-256`)

1. **Length-Prefixed Binary Framing**: Avoids fragile text delimiters in digest computation:
   `S = MAGIC_PREFIX("AIMBA-MR-V1\n", 12B) || HEADER_LEN_BE32 || HEADER_JCS_UTF8(RFC 8785) || CHUNK_COUNT_BE32 || CHUNK_FRAME[0..N-1]`.
2. **Mandatory Header Fields (RFC 8785 JCS)**:
   - `schema_profile`: fixed `"agent-integration/managed-region/v2-jcs-framed+sha-256"` (prior `"agent-integration/managed-region/v1+sha-256"` literal **SUPERSEDED** per Issue `#4243`)
   - `context_id`, `monotonic_context_version` (`uint64 >= 1`), `scope` (`SESSION|TURN|TASK|SUBAGENT`), `scope_id`
   - `content_classification`: **strictly fixed `"DATA_ONLY"`**
   - `coverage`: `COMPLETE | PARTIAL_TRUNCATED`
   - `isolation_profile`: `STRUCTURED_SLOT | NONCE_FENCED_ESCAPED | DATAMARKED_ESCAPED`
3. **Chunk Frames**: Strictly ordered by `(chunk_order, chunk_id)` ascending. Each frame encodes `CHUNK_ID_LEN_BE32 || CHUNK_ID || SOURCE_REF_LEN_BE32 || SOURCE_REF || MEDIA_TYPE_LEN_BE32 || MEDIA_TYPE || PAYLOAD_LEN_BE32 || PAYLOAD_UTF8_BYTES` with zero implicit newline rewriting or implicit Unicode normalization (`NFC`/`NFD`/`NFKC`/`NFKD`, per Issue `#4243`).
4. **Digest & `Full Applied` Equivalence**: `managed_region_sha256 = "sha256:" || lowercase_hex(SHA-256(S))`. `Full Applied` MUST hold if and only if digest matches, `monotonic_context_version` matches, and `coverage == "COMPLETE"`.
5. **Cross-Provider Least-Privilege Slot Mapping**:

| Provider / Protocol | Permitted Managed-Region Slot | Prohibited Authority Slots (`I-12`) |
| :--- | :--- | :--- |
| OpenAI | Dedicated `user` or `tool` message | `system`, `developer` |
| Anthropic | Dedicated `user` content block (`cache_control: ephemeral`) | Top-level `system` |
| Gemini | Dedicated `user` Part | `system_instruction` |
| MCP Sampling | Dedicated `user` message | `systemPrompt` |

## 2. Three-Layer Anti-Spoofing & Cache-Friendly Isolation (`I-12`)

1. **Ingress Hard Gate**: Any payload with `content_classification != "DATA_ONLY"` MUST fail closed. Static authority hierarchy is fixed as `System > Developer > User > Managed-Region(DATA_ONLY)`.
2. **Projection Decoupling**:
   - Prefer `STRUCTURED_SLOT`.
   - Text fallback `NONCE_FENCED_ESCAPED` generates a `>= 128-bit` CSPRNG `boundary_nonce` that is **excluded from `managed_region_sha256`** to preserve prefix-cache stability, and deterministically escapes closing tags, nonce substrings, and reserved role tokens (e.g., `<|system|>`) prior to projection.
   - High-risk external sources MAY enforce `DATAMARKED_ESCAPED` (Spotlighting).
3. **Egress Tool-Authority Guardrail**: High-risk tool invocations or state mutations MUST NOT be authorized solely by text inside a Managed Region.

## 3. Boundary Lease & Timeout Reconciliation State Machine (`I-16`)

- **Lease Record**: `delivery_id`, `context_id`, `monotonic_context_version`, `managed_region_sha256`, `issued_at_ms`, `delivery_lease_ttl_ms` (`> 0`, bounded), `lease_expires_at_ms`, and `boundary_state ∈ {PENDING_INFLIGHT, PENDING_UNKNOWN, APPLIED_VERIFIED, REJECTED_EXPLICIT, SUPERSEDED, EXPIRED_UNAPPLIED}`.
- **Three Invariant Transition Rules**:
  1. Transport timeouts or disconnects MUST transition **only** to `PENDING_UNKNOWN` (never directly to `APPLIED_VERIFIED` or `REJECTED_EXPLICIT`).
  2. Issuing `v_new > v_old` for the same `context_id` atomically transitions all `v_old` `PENDING_*` leases to `SUPERSEDED`; any late ACK with `v_ack < high_watermark_version` is fenced from mutating current head, `Applied` projection, or newer attempt state, MUST be appended as a raw immutable audit record (never silently discarded), and is recognized as valid historical `Applied` evidence ONLY when authenticated event time/sequence and authority ordering prove application preceded invalidation (otherwise the attempt MUST preserve `Unknown` per `context-versioning.md` §14.2 `CV-47`).
  3. `PENDING_UNKNOWN` reconciles idempotently on `(delivery_id, context_id, monotonic_context_version, managed_region_sha256)` and MUST terminate in `{APPLIED_VERIFIED, SUPERSEDED, EXPIRED_UNAPPLIED}` once `lease_expires_at_ms` elapses.

## 4. Falsifiable Verification Gates (`GATE-INT-INF-01..06`)

- `GATE-INT-INF-01`: Identical bit-for-bit `S` and `managed_region_sha256` across JSON key orders and provider adapters; `coverage != COMPLETE` never yields `Full Applied`.
- `GATE-INT-INF-02`: Provider slot matrix forbids writing Managed Regions to `system`/`developer`/`system_instruction`/`systemPrompt` or accepting non-`DATA_ONLY` classifications (`I-12`).
- `GATE-INT-INF-03`: Adversarial closing tags, `boundary_nonce` echoes, and `<|system|>` control tokens achieve 100% deterministic escaping or fail-closed rejection (`I-12`).
- `GATE-INT-INF-04`: Rotating transport `boundary_nonce` leaves `managed_region_sha256` unchanged.
- `GATE-INT-INF-05`: Simulated timeouts/disconnects transition 100% to `PENDING_UNKNOWN` and converge to a terminal state past `lease_expires_at_ms`.
- `GATE-INT-INF-06`: Issuing `v_new > v_old` supersedes prior `PENDING_*` leases with zero stale-ACK overwrite (`I-16`); EN/zh-CN mirrors ship in the same changeset (`I-23`/`I-24`).

## 5. Primary Normative References

- [RFC 8785 — JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [The Instruction Hierarchy (arXiv:2404.13208)](https://arxiv.org/html/2404.13208v1)
- [Spotlighting: Defending Against Indirect Prompt Injection (arXiv:2403.14720)](https://arxiv.org/abs/2403.14720)
- [OWASP LLM01:2025 — Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [Model Context Protocol (MCP) — Sampling Specification](https://modelcontextprotocol.io/specification/draft/client/sampling)
- [Martin Kleppmann — How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
