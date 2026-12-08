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

- **Status**: `PROPOSED` (Candidate 2026 selection baseline pending independent Owner review and freeze sign-off; authoring this record does not constitute approval or runtime implementation)
- **Related Issue**: `#3142` (Refs `#1865`, `13-engineering-decisions/decision-register.en.md` §6)

## Context

Phase 1 needs zero extra processes and strict transactional alignment with ForgetFence and canonical commits; larger corpora or advanced tokenization require a pure-Rust native upgrade path.

## Decision

Phase 1 locks SQLite FTS5 (same-DB transactional consistency); high-throughput or complex multilingual tokenization evolves to Tantivy (Rust).

## Considered Options

- **Selected (Phase 1):** SQLite FTS5 (same-DB transactional consistency).
- **Selected (Evolution):** Tantivy (native Rust full-text search engine).
- **Rejected:** Elasticsearch/OpenSearch as Phase 1 default (JVM footprint and operational overhead contradict Local-First goals).

## Consequences

Phase 1 eliminates canonical-to-lexical drift; evolving to Tantivy requires `IndexWatermark` and `ForgetFence` serving gates to prevent stale-result leakage.

## Assumptions

Phase 1 CJK/multilingual tokenization quality is acceptable within FTS5 tokenizer bounds; Tantivy migration preserves the `RetrievalChannel` port contract.
