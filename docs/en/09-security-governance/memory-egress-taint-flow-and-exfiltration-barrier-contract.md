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
    source: "09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md"
---

- Source: [Normative source specification](../../../09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md)
- Source revision: d4e6f08bd58e804b63890d45de5b7b16812e46c0

# Memory Egress Taint-Flow Lattice, Tool-Argument Exfiltration Barrier & Cross-Scope Write-Back Firewall Contract (SEC16-03)

## 1. Scope, Authority & Zero-Overlap Boundaries
- **Closure**: Stage 1 zero-collision normative contract closing `SEC16-03` (`#3486`) by defining a deterministic memory egress taint-flow lattice, a fail-closed tool-argument exfiltration barrier, a Markdown/URL rendering sanitizer, and a monotonic cross-scope write-back firewall.
- **Deferred Stage 2 Backlink**: Post-merge index backlink will connect `09-security-governance/security-and-identity-overview.md`.
- **Zero-Overlap Boundaries**: Does not overlap with `SEC13-06` (`#3385`, write-time taint envelope / MCP TOFU schema digest) or `SEC15-03` (`#3448`, write/retrieval poisoning defense & Spotlighting).
- **Owners**: **Owner I** (Security / Isolation, primary); **Owner C** (Agent Integration), **Owner H** (Protocol / Egress Gateway), **Owner G** (Governance / Policy Engine).
- **Invariants Bound**: `I-10`, `I-12`, `I-13`, `I-18`, `I-23`, `I-24`.

## 2. MemoryTaintLatticeAndLabel
- **Single Taint Lattice SSOT Projection (`#4462`):** `SEC12-03` (`09-security-governance/memory-poisoning-taint-lattice-and-i12-isolation-contract.md`) is the sole normative SSOT for the 5-level ascending-risk `taint_class` lattice (`verified_internal < user_direct < tool_untrusted < external_untrusted < quarantined`), while `SEC13-06` `taint_origin` carries orthogonal provenance metadata. This contract's 3-level `integrity_trust_class` (`UNTRUSTED_MEMORY_DATA < USER_DIRECT_INPUT < SYSTEM_POLICY`) is a **lossless egress projection** of `SEC12-03` (`{tool_untrusted, external_untrusted, quarantined}` -> `UNTRUSTED_MEMORY_DATA`, `user_direct` -> `USER_DIRECT_INPUT`, `verified_internal` -> `SYSTEM_POLICY`) and MUST NOT redefine or invert `SEC12-03`.
- Every retrieved memory item and derived turn artifact carries a two-dimensional label `(confidentiality_scope_set, integrity_trust_class)` where `integrity_trust_class` forms the strict total order `UNTRUSTED_MEMORY_DATA < USER_DIRECT_INPUT < SYSTEM_POLICY`.
- **Join Semantics**: For any turn output or tool invocation `T` derived from inputs `{x_1, ..., x_n}`, the combined label MUST be computed as `L(T) = (Union(C(x_i)), min(I(x_i)))`.
- **Non-Self-Attestation (`I-12`, `I-18`)**: Self-declared safety tags, trust claims, or declassification markers emitted inside LLM output MUST be ignored by the runtime policy engine.

## 3. EgressToolArgumentPolicyGate
- Every tool sink MUST be registered in one of four closed `sink_risk_class` tiers: `READ_ONLY_LOCAL`, `SCOPED_MEMORY_WRITE`, `EXTERNAL_NETWORK_EGRESS`, `PRIVILEGED_EXECUTION`. Any unregistered sink defaults fail-closed to `PRIVILEGED_EXECUTION`.
- **Fail-Closed Rule**: When `L(T)` contains `UNTRUSTED_MEMORY_DATA` or restricted confidentiality scopes targeting `EXTERNAL_NETWORK_EGRESS` or `PRIVILEGED_EXECUTION`, the gate MUST return `DENY_FAIL_CLOSED` unless either:
  1. A signed static policy allowlist authorizes the exact sink and scope transfer; or
  2. A fresh Principal confirmation is bound cryptographically to `argument_digest_sha256` (any 1-byte argument mutation invalidates the confirmation and aborts execution).

## 4. MarkdownAndUrlExfiltrationSanitizerContract
- Before rendering or transmitting model outputs that contain memory-tainted data, the egress sanitizer MUST strip or neutralize:
  - External Markdown images `![...](...)` and Markdown reference-style link definitions;
  - Raw HTML media or active fetch tags (`<img>`, `<audio>`, `<video>`, `<iframe>`, `<link>`);
  - Non-allowlisted URLs, unanchored query-string exfiltration parameters, open-redirect chains, and client auto-prefetch hints.

## 5. CrossScopeWriteBackFirewall
- Any memory write-back, distillation, or summary generated from a tainted turn MUST satisfy `target_scope_ref subseteq Intersection(AuthorizedOriginScopes)`.
- Confidentiality labels MUST be monotonically non-decreasing on write-back, and `UNTRUSTED_MEMORY_DATA` integrity taint MUST be preserved across summarization and derived memory artifacts unless explicitly re-verified by an authorized trust root.

## 6. Falsifiable Verification Gates
- `GATE-SEC16-03-01`: Verify `L(T) = (Union(C(x_i)), min(I(x_i)))` ignores LLM self-declared safe labels.
- `GATE-SEC16-03-02`: Verify unregistered tool sinks default to `PRIVILEGED_EXECUTION` and return `DENY_FAIL_CLOSED` under tainted inputs.
- `GATE-SEC16-03-03`: Verify a 1-byte mutation to tool arguments invalidates `argument_digest_sha256`-bound Principal confirmation and aborts execution.
- `GATE-SEC16-03-04`: Verify external Markdown images, reference links, and HTML media tags (`<img>`/`<audio>`/`<video>`/`<iframe>`/`<link>`) are blocked/stripped.
- `GATE-SEC16-03-05`: Verify non-allowlisted URLs, unanchored query parameters, open redirects, and auto-prefetch hints are neutralized.
- `GATE-SEC16-03-06`: Verify cross-scope write-back rejects targets outside `Intersection(AuthorizedOriginScopes)` and preserves `UNTRUSTED_MEMORY_DATA` across summaries.
