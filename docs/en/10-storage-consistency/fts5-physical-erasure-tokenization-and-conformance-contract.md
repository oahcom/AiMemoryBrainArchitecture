---
document_metadata:
  domain: "consistency-recovery"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3460 (SR19-06): English mirror of FTS5 physical erasure, tokenization version lock, and conformance contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3460 (SR19-06); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "SQLite FTS5 external-content mode, two-stage physical erasure, SQLite >= 3.54.0 floor, tokenizer version lock, and SC-04..SC-18 / TAB-G1..G5 closure"
    canonical_scope_id: "consistency-recovery/fts5-physical-erasure-tokenization-conformance"
    canonical_scope_keywords:
      - "fts5"
      - "physical-erasure"
      - "tokenizer-version-lock"
      - "sqlite-3-54-0"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner F (Memory Runtime), Owner D (Memory Brain / ForgetFence), Owner I (Security / Governance)"
---

# FTS5 Physical Erasure, Tokenization Version Lock, and Conformance Contract (`SR19-06`)

- Source: [Canonical root contract](../../../10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md)
- Source revision: a19a0995471763c650d3ac89806e6807579afb11
- Chinese counterpart: [FTS5 物理擦除、分词版本锁与合规闭环契约](../../zh-CN/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3460` / `SR19-06`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce new top-level invariants beyond `I-24`).

## 1. External-Content Mode & `SQLite >= 3.54.0` Floor

- Phase-1 FTS5 MUST use External Content (`content='<base_table>'`) with same-transaction triggers (`I-16`); `contentless_delete=1` combined with `'secure-delete'` is forbidden.
- Minimum runtime floor is `SQLite >= 3.54.0` (mitigating `CVE-2026-119374` CWE-787 in `fts5DoSecureDelete()`); WAL + FTS5 initialization runs serially on a single connection at startup.

## 2. Two-Stage Physical Erasure & Tokenizer Version Lock

- **Stage 1**: Advance `authoritative_forget_fence_generation`, enable `'secure-delete' = 1` + `PRAGMA secure_delete = ON`, and execute base + FTS5 `DELETE` in one ACID transaction.
- **Stage 2**: Run `'integrity-check'` pre-guard -> `'merge'`/`'optimize'` -> `SR18-04` (`#3442`) WAL `TRUNCATE` checkpoint -> verify `fts5vocab` canary term count `= 0` (`I-20`).
- Persist a 5-tuple `tokenizer_version` in `fts5_index_meta` (name, version, Unicode norm, case-folding, stopwords/stemming), default CJK `trigram` + 1–2 char CJK fallback (`I-13`), and enforce index bloat `<= 10.0x` (forbidding raw JSON/Base64, `I-22`).

## 3. Closure Matrix & Acceptance Gates (`GATE-SR19-06-01`..`06`)

- Closes `SC-04..SC-18` (sync/atomicity, physical erasure/isolation, tokenization/bloat) and `TAB-G1..G5` (runtime floor, serial init, integrity pre-guard).
- `GATE-SR19-06-01..06` verify: runtime floor & forbidden-mode rejection, single-connection serial init, zero `fts5vocab`/WAL canary residuals, 5-tuple mismatch fail-closed rebuild, CJK 1–2 char fallback + `<= 10.0x` bloat cap, and `GOV-DOC-001`/`002` parity.
