---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Candidate
    canonical_scope: "Memory Compiler: deterministic extraction and incremental consolidation contract"
    canonical_scope_id: "memory-compiler/deterministic-extraction-and-incremental-consolidation-contract"
    canonical_scope_keywords:
      - memory-compiler
      - constrained-decoding
      - temporal-anchoring
      - incremental-consolidation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md"
---
# Deterministic Extraction, Temporal Anchoring, and Incremental Consolidation Contract
- Document ID: E-EXTRACTION-CONSOLIDATION-001
- Status: `DRAFT / CANDIDATE` (Issue `#3342`, Wave `CM13-02`; pending independent Owner review); Owner: E — Memory Compiler (coordinated with B, D, A)
- English mirror: [docs/en/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md](../docs/en/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md)
- Chinese mirror: [docs/zh-CN/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md](../docs/zh-CN/04-memory-compiler/deterministic-extraction-and-incremental-consolidation-contract.md)
## 1. Scope, Invariants, and Upstream Folding Registry
This companion specification closes the `CM13-02` pure-architecture contract gaps for Issue `#3342` (`04-memory-compiler/`), covering online extraction routing, two-stage constrained decoding (`C-DEC-002`), strongly typed entity/coreference and relative-time anchoring, online incremental merge algebra, and governance/bilingual parity. It aligns strictly with existing canonical invariants `I-03`, `I-04`, `I-05`, `I-06`, `I-12`, `I-14`, `I-15`, `I-22`, `I-23`, and `I-24`, introduces zero new invariants, and binds zero physical runtime crates. Offline episodic-to-semantic batch consolidation remains outside scope (`CM13-04`); multimodal source-span encoding remains outside scope (`CM13-05`).
To guarantee zero file collision with concurrent open pull requests (including `#3060`, `#3511`, and `#3513`), mechanical folding into the following upstream files is explicitly tracked here for post-merge alignment:
- `04-memory-compiler/extraction-and-normalization.md` (and `docs/{en,zh-CN}/`): §7 L149–L150 routing reversal fix, §6.3 typed models, `verification_status: Unverified` alignment, and ZH-CN `T18` restoration of `UNKNOWN 必须保持非最终状态。`.
- `docs/{en,zh-CN}/04-memory-compiler/consolidation-and-conflict-resolution.md` (source-less EN/ZH pair; canonical root `04-memory-compiler/consolidation-and-conflict-resolution.md` not yet materialized): canonical root materialization and deprecation of Phase 1 `relation = reinstate`.
- `04-memory-compiler/compiler-overview.md` and `04-memory-compiler/README.md` (and `docs/{en,zh-CN}/`): fix `MC-AT-19/20` typo to `MC-AT-09/10` and remove ghost root references.
## 2. Rules-First Routing Fix and Two-Stage Constrained Decoding (`C-DEC-002`)
### 2.1 Normative Extraction Routing Correction
The reversed branches in `extraction-and-normalization.md` §7 (L149–L150) are normatively superseded as follows to preserve the rules-first redline:
```mermaid
flowchart TD
  A[Normalized Source Event] --> B{Deterministic Rule Extractor}
  B -->|sufficient| C[Schema / Span / Scope Validation]
  B -->|uncertain| D[Optional Model-Assisted Extraction]
  D --> C
  C -->|valid| E[Validated ExtractionIR]
  C -->|repairable retry <= 2| D
  C -->|budget exhausted / fatal| F[PARTIAL or QUARANTINED]
```
### 2.2 Two-Stage Decoupled Extraction and Five Deterministic Post-Validators
Because strict format constraints during free reasoning degrade complex extraction quality (Tam et al., arXiv:2408.02442) and grammar-constrained decoding alone guarantees syntax rather than source truthfulness (XGrammar, arXiv:2411.15100; Outlines, arXiv:2307.09702), model-assisted extraction MUST execute as a two-stage pipeline:
1. **Pass 1 (Rules-First + Optional Free Draft)**: Run deterministic rule extractors first; invoke unconstrained reasoning draft only on `uncertain` spans within budget.
2. **Pass 2 (CFG / JSON-Schema Constrained Projection)**: Project Pass 1 candidates into the closed `ExtractionIR` grammar with zero free-form escape fields.
Every `ExtractionIR` output MUST pass all five deterministic post-validators before leaving the compiler stage:
| Validator | Normative Requirement | On Violation |
| --- | --- | --- |
| `SCHEMA_CONFORMANCE` | Strict JSON-Schema / closed-enum compliance with zero unknown required fields | Reject; bounded repair |
| `SPAN_BYTE_GROUNDING` | Every `source_span` MUST align to valid UTF-8 byte offsets and match verbatim source bytes (`I-05`) | Reject forged span; bounded repair |
| `MODALITY_NON_PROMOTION` | `plan`, `intent`, `prediction`, or `pending_action` MUST NOT be promoted to `outcome` or verified fact (`I-06`) | Reject promotion; clamp or quarantine |
| `SCOPE_IMMUTABILITY` | Model-emitted `scope`, `principal`, or `environment` fields MUST be ignored; bind strictly from authenticated ingress context (`I-12`, `I-13`) | Strip/reject cross-scope injection |
| `BOUNDED_REPAIR_POLICY` | Bounded repair retries MUST NOT exceed `2` (`retry_count <= 2`); exhaustion degrades to `PARTIAL` or `QUARANTINED`; `UNKNOWN` MUST remain non-final | Fail-closed degradation |
## 3. Typed `EntityMention`, `CoreferenceLink`, and `TimeMention` Anchoring
### 3.1 Entity Mention and Local Coreference Contract
```text
EntityMention {
  mention_id: OpaqueId
  surface_text: String
  source_span: Utf8ByteSpan
  coref_cluster_local_id: OpaqueId
  coref_resolution_status: resolved_local | ambiguous | unresolved_coref | cross_turn_deferred
  entity_ref: TypedObjectRef?   # Reserved backfill slot; canonical identity owned exclusively by D
}
CoreferenceLink {
  anaphor_mention_id: OpaqueId
  antecedent_mention_id: OpaqueId?
  resolution_status: resolved_local | ambiguous | unresolved_coref | cross_turn_deferred
  evidence_span: Utf8ByteSpan
}
```
Ambiguous pronouns or cross-turn references MUST emit `ambiguous`, `unresolved_coref`, or `cross_turn_deferred`; the compiler MUST NOT guess canonical Entity merges (D Entity Manager authority).
### 3.2 Relative-Time Anchoring Precedence (`I-15`)
Following rules-first TIMEX3 normalization (SUTime, ACL L12-1122), every `TimeMention` resolves relative expressions into half-open absolute intervals `[valid_interval_start, valid_interval_end)` using strict anchor precedence:
1. `in_text_explicit_date` (highest priority)
2. `utterance_event_time`
3. `document_recorded_time` (lowest priority)
```text
TimeMention {
  mention_id: OpaqueId
  raw_expression: String
  source_span: Utf8ByteSpan
  anchor_source: in_text_explicit_date | utterance_event_time | document_recorded_time | none
  resolution_status: resolved_interval | unresolved_time
  valid_interval_start: Instant?
  valid_interval_end: Instant?
}
```
If no valid anchor or timezone is available, `resolution_status` MUST be `unresolved_time`. Models MUST NOT guess the current wall-clock date and MUST NOT overwrite `event_time` or `recorded_time` (`I-15`).
## 4. Online Incremental Merge Action Algebra and `reinstate` Deprecation
Incremental extraction actions (`NOOP`, `ADD`, `UPDATE`, `DELETE` as in Mem0/LightRAG) MUST map exclusively to non-destructive, append-only canonical proposals preserving `I-14`:
| Incremental Action | Normative Append-Only Proposal | Semantic & Invariant Constraint |
| --- | --- | --- |
| `NOOP` | `NOOP_ATTACH_EVIDENCE` | Idempotent evidence linkage; zero claim mutation |
| `ADD` | `PROPOSE_CREATE_OR_APPEND_CLAIM` | Creates or appends candidate claim with full provenance (`I-05`) |
| `UPDATE` (disjoint temporal evolution) | `PROPOSE_SUPERSEDE` | Closes prior `valid_interval_end` and appends successor claim; zero in-place overwrite |
| `UPDATE` (overlapping valid-time conflict) | `PROPOSE_CONFLICT_SET` | Opens/extends auditable `ConflictSetProposal` (`I-14`); never silently overwrites |
| `DELETE` | `PROPOSE_RETRACT` | Append-only retraction preserving lineage; physical deletion prohibited |
**Phase 1 `reinstate` Deprecation (`C-DEC-010`)**: The `relation = reinstate` enum variant in `ClaimRevisionProposal` is deprecated and statically rejected in Phase 1 to enforce `C-DEC-010` (prohibiting silent resurrection of retracted or forgotten claims).
## 5. Governance Parity and Falsifiable CI Gates
- **Governance & Bilingual Parity**: Canonical compiler blocker IDs are `MC-AT-09` and `MC-AT-10` (superseding the `MC-AT-19/20` typo in `compiler-overview.md`); `T18` MUST preserve `UNKNOWN MUST remain non-final.` / `UNKNOWN 必须保持非最终状态。`; unverified documents MUST carry `verification_status: Unverified`.
- **`Gate-CM13-02-A` (Schema & Span Anti-Hallucination)**: 20 malformed output classes rejected at 100% with `retry_count <= 2`; 100% interception of forged UTF-8 spans, `plan/intent` modality promotion, and cross-scope injection.
- **`Gate-CM13-02-B` (Temporal Anchoring & Coreference)**: EN/ZH relative-time fixtures achieve `>= 95%` precision with `0%` hallucinated anchor completion on missing-anchor/ambiguous inputs; ambiguous pronouns emit `ambiguous` or `unresolved_coref` at 100%.
- **`Gate-CM13-02-C` (Action Algebra & Bilingual Parity)**: Property tests prove `0` in-place overwrites on `UPDATE`/`DELETE`, `0` false conflicts across disjoint valid-time windows, static rejection of Phase 1 `reinstate`, and valid canonical root + `MC-AT-*` references.
