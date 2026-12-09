---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-003: Lexical Search Engine Selection

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`; register §6

## Context

Phase 1 needs zero extra processes and strict transactional alignment with ForgetFence and canonical commits; larger corpora or advanced tokenization require a pure-Rust native upgrade path.

## Decision

Proposes SQLite FTS5 for Phase 1 local lexical search (same-DB transactional consistency), preserving the blueprint qualification that the existing frozen status applies solely to the initial E2E-VS-01 prototype and does not mandate FTS5 for production or freeze the indexing architecture; Tantivy (Rust) remains a candidate evolution path for high-throughput or complex multilingual tokenization pending Owner evaluation and freeze sign-off.

## Considered Options

- **Rejected:** Elasticsearch/OpenSearch as Phase 1 default (JVM footprint and operational overhead contradict Local-First goals).

## Consequences

Tantivy must follow F’s one-way `IndexWatermark` dependency (`01-system-architecture/system-boundaries.md` §16.5); Forget suppression follows D’s canonical contract §§10.1–10.3. A watermark indicates index freshness, not Forget proof.

## Assumptions

Phase 1 CJK/multilingual tokenization quality is acceptable within FTS5 tokenizer bounds; Tantivy migration preserves the `RetrievalChannel` port contract.
