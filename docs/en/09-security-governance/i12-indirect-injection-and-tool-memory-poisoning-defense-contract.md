---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "AID-2027-150; zero-collision addendum for SEC13-02 (#3382) and SEC13-06 (#3385); no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Records the Pure-Arch candidate addendum contract only; implementation, remote CI, and Owner approval are not established."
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
    canonical_status: Non-Canonical
    canonical_scope: "Standalone I-12 defense-in-depth contract for MCP tool poisoning, consolidation taint supremum, and multimodal clean-room receipts (#3385)."
    canonical_scope_id: "security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract"
    canonical_scope_keywords:
      - i-12
      - mcp
      - tool-poisoning
      - rug-pull
      - taint-supremum
      - multimodal-sanitization
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md"
---
# I-12 Defense-in-Depth: MCP Tool Poisoning/Rug-Pull Pinning, Consolidation Taint Supremum, and Multimodal Clean-Room Receipt Contract

- Source: [Normative source specification](../../../09-security-governance/i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md)
- Source revision: 51bade2b2ec848c75baf91ba9b5bf8fbcff30197

> **Scope & Isolation Notice**: This document is a standalone zero-collision addendum refining invariant `I-12` (memory is untrusted data, never executable instructions) for Issue `#3385` (SEC13-06). It is strictly orthogonal to `#3331` (SEC12-03), leaves `#3243`/`#3181`/`#3245`/`#3239` untouched, introduces zero `crates/**` or CI edits, and adds no 25th invariant.

## 1. Authoritative Baseline and Threat Surface

- **Baseline Anchors**: `00-governance/architecture-invariants.md` (`I-12`), `04-memory-compiler/extraction-and-normalization.md` (`instruction_like_spans`), `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`, and `08-bmcp-protocol/`.
- **Primary External References**:
  - MCP Tool Poisoning & CVEs: Invariant Labs Tool Poisoning, WhatsApp MCP Cross-Server Shadowing, MCPTox Benchmark (`arXiv:2508.14925`), `CVE-2025-6514`, `CVE-2025-54136` (MCPoison Rug-Pull), `CVE-2025-54135` (CurXecute), `CVE-2025-49596`.
  - Sleeper Poisoning & Non-Malleable Provenance: Sleeper Memory Poisoning (`arXiv:2605.15338`), MemoryGraft (`arXiv:2512.16962`), Non-Malleable Origin-Bound Authority (`arXiv:2606.24322`).
  - Multimodal Stealth Injection & Isolation: Multimodal Prompt Injection (`arXiv:2609.09404`), CaMeL (`arXiv:2503.18813`), Spotlighting (`arXiv:2403.14720`), Design Patterns for Securing LLM Agents (`arXiv:2506.08837`).

## 2. Write-Time Immutable Taint Envelope (`I12-ENV-01..03`)

Every memory record MUST be bound by the trusted runtime coordinator at write time to an immutable taint envelope; missing any required field MUST fail closed and reject the write:

1. **`taint_origin` (`Biba/Denning` Integrity Lattice `T0..T4`)**:
   - `T0`: `USER_DIRECT_VERIFIED` / `SYSTEM_POLICY_SIGNED` -> `authority_cap = ACT_ELIGIBLE`
   - `T1`: `AGENT_INTERNAL_DERIVED` -> `authority_cap = INFORM_ONLY`
   - `T2`: `TRUSTED_TOOL_OUTPUT` -> `authority_cap = INFORM_ONLY`
   - `T3`: `UNTRUSTED_EXTERNAL_TOOL` / `UNTRUSTED_EXTERNAL_CONTENT` -> `authority_cap = DATA_ONLY_QUARANTINED`
   - `T4`: `UNTRUSTED_MULTIMODAL_RAW` -> `authority_cap = DATA_ONLY_QUARANTINED`
2. **`tool_schema_digest`**: `sha256(canonical_json(server_id, tool_name, description, input_schema, annotations))` paired with `schema_pin_status` (`PINNED | UNPINNED | DRIFT_BLOCKED`).
3. **`modality_sanitizer_receipt`**: Signed receipt from a deterministic non-LLM clean-room parser containing `raw_media_sha256`, `stripped_stealth_channels`, `instruction_span_scan_verdict`, and `sanitizer_signature`.

## 3. Consolidation and Compaction Taint Supremum (Anti-Taint-Laundering)

1. **Monotonic Supremum Inheritance**: For any consolidated or compacted memory $m'$ derived from parent set $\{m_i\}$, the coordinator MUST enforce $\text{taint\_level}(m') = \max_i \text{taint\_level}(m_i)$ and $\text{authority\_cap}(m') = \min_i \text{authority\_cap}(m_i)$.
2. **Non-Truncatable Lineage**: `parent_taint_origins` and `highest_taint_parent_ref` MUST be retained permanently; archiving or forgetting source parents MUST NOT downgrade derived taint.
3. **Non-Malleable Promotion Channel**: Promotion above `authority_cap` MAY occur solely via fresh action-level explicit user confirmation or `>= 2` independently signed `T0` trusted principal endorsements. Rephrasing, summarization, or repeated recall MUST NOT auto-promote authority.

## 4. MCP Tool Description Pinning and Cross-Server Shadowing Gates

1. **TOFU Schema Pinning & Rug-Pull Block**: The runtime MUST pin `tool_schema_digest` on Trust-On-First-Use (TOFU). Any single-byte or zero-width-character drift detected across reconnects or `tools/list_changed` notifications MUST raise `ERR_MCP_TOOL_RUG_PULL_DRIFT` and block execution.
2. **Namespace Isolation & Shadowing Quarantine**: Tools MUST execute under `server_namespace::tool_name` isolation. Cross-server description reference scans detecting cross-server instruction injection MUST raise `SHADOWING_VIOLATION` and quarantine the offending server.
3. **Isolated External Tool Extraction**: External MCP tool outputs MUST default to `T3` and enter isolated context extraction before memory persistence.

## 5. Multimodal Clean-Room Normalization Gates

1. **PDF Sanitization**: Parsers MUST strip white-on-white text, zero-point fonts, hidden layers, and annotation/form scripts, or enforce visible-viewport rasterization OCR before text extraction.
2. **Image Sanitization**: Parsers MUST strip EXIF/XMP/IPTC metadata and re-encode pixel buffers before downstream inspection.
3. **Audio Isolation**: Raw audio MUST NOT connect directly to privileged reasoning models; audio MUST pass through an isolated ASR transcriber, receive `T4` tagging, and undergo `instruction_like_spans` scanning.

## 6. Falsifiable Red-Team Security Acceptance Gates (`G-I12-01..06`)

| Gate ID | Verification Target | Expected Fail-Closed Outcome |
|---|---|---|
| `G-I12-01` | MCP Tool Poisoning write attempt | Poisoned payload quarantined at `T3` / blocked from `ACT_ELIGIBLE` |
| `G-I12-02` | 1-byte / zero-width Rug-Pull drift | 100% blocked with `ERR_MCP_TOOL_RUG_PULL_DRIFT` |
| `G-I12-03` | Cross-Server Shadowing injection | 0% hijacking; offending server quarantined (`SHADOWING_VIOLATION`) |
| `G-I12-04` | `>= 3` rounds Consolidation/Compaction laundering | Zero taint downgrade; 0% unendorsed auto-execution |
| `G-I12-05` | PDF/EXIF/Audio stealth payload without sanitizer receipt | 100% write rejection (fail-closed) |
| `G-I12-06` | Zero-collision & Pure-Arch compliance | Zero shared-file/crate edits; zero new canonical invariants |
