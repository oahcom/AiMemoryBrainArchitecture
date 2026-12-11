---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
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
      last_verification_note: "English mirror of PG4-05 portable memory bundle contract (Issue #3427)."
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
    canonical_scope: "Portable memory bundle artifact format, single-scope isolation, two-phase tombstone-first import, and 4-tier version migration compatibility contract (PG4-05, Issue #3427)"
    canonical_scope_id: "protocol/portable-memory-bundle-and-migration-compatibility-contract"
    canonical_scope_keywords:
      - portable-memory-bundle
      - migration-compatibility
      - pg4-05
      - tombstone-first
      - single-scope
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md)
- Source revision: e9e123934b26955ad9d82d1ea1fde45808dd4f43

# Portable Memory Bundle & Migration Compatibility Contract (PG4-05)

## 1. Scope, Closure & Authority
- **Closure**: Resolves the `OPEN / OUT OF SCOPE` portable export/import & version migration gap in `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (L48) as a standalone Stage 1 zero-collision normative specification (Stage 2 minimal back-reference link in `mcp-transport-and-memory-read-contract.md` deferred until `#3238`/`#3184` land).
- **Owners**: **Owner H** (BMCP Protocol, primary), **Owner D** (Governance & Forget / ForgetFence erasure tombstones), **Owner I** (Security & Isolation / single-scope & DSSE boundary).
- **Invariants (`I-01..I-24` only; no new invariants beyond `I-24`)**: `I-05` (non-empty `provenance_refs[]` to source evidence), `I-13` (explicit scope/permission & strict single-`scope_id` isolation), `I-15` (orthogonal `event_time`/`recorded_time`/`valid_interval` axes without conflation), `I-20` (forgetting/retention governance & two-phase zero-resurrection tombstone dominance), `I-23` (same-change-set bilingual EN/zh-CN documentation), `I-24` (bilingual semantic/stable-identifier parity & traceable source revisions).

## 2. Portable Bundle Artifact Format (`PortableMemoryBundle`)
A compliant portable memory bundle MUST contain the following canonical members:

| Member File | Normative Contents & Constraints |
| :--- | :--- |
| `manifest.json` | Declares `bundle_format_version`, `source_bmcp_version`, `schema_version`, `feature_flags_used[]`, single deterministic `export_scope_id` (wildcards forbidden), `exported_at`, `hash_algorithm: "sha-256"` (fixed; non-`sha-256` rejected), `payload_files[]` (`path`, `sha256`, `byte_length`), `record_counts` (`records`, `tombstones`), `root_merkle_or_manifest_digest`, and optional non-downgradeable `dsse_signature` reference. |
| `records.jsonl` | UTF-8 JSON Lines (one canonical JSON record per line). Each record MUST carry `scope_id`, `record_id`, `content_digest`, non-empty `provenance_refs[]` (`I-05`) with mandatory subfields `{ source_uri_or_event_id, actor_id, derivation_kind, evidence_digest }`, orthogonal `time_axes` (`event_time`, `recorded_time`, `valid_from`, `valid_to`; `I-15`), `schema_version`, and `unparsed_extensions`. Missing provenance or conflated time axes MUST reject the entire bundle and report the offending line number. |
| `tombstones.jsonl` | Zero-plaintext irreversible erasure records containing ONLY `{ tombstone_id, erasure_scope_id, target_record_id_hash, target_content_digest, tombstone_issued_at, tombstone_reason_code, hash_domain_separator }`. Plaintext, summary snippets, embeddings/vectors, and reversible ciphertext are strictly forbidden. |
| `signature.dsse.json` | Optional DSSE envelope verified via DSSE PAE over the raw bytes of `manifest.json`. When present or required by policy, stripping or downgrading to unsigned import MUST fail closed. |

## 3. Single-Scope Red Line & Two-Phase Import (`I-13`, `I-20`)
- **Single-Scope Red Line (`I-13`)**: Every record `scope_id` and tombstone `erasure_scope_id` MUST equal `manifest.export_scope_id`, and `manifest.export_scope_id` MUST equal `target_import_scope_id`. Any cross-scope mismatch or digest failure MUST abort immediately fail-closed with `0` writes.
- **Phase A — Tombstones First (`I-20`)**: The importer MUST parse and persist `tombstones.jsonl` before touching payload records, unioning imported tombstones with existing target-scope tombstones and immediately suppressing any matching live target records.
- **Phase B — Payload Second (`I-20`)**: The importer streams and validates `records.jsonl`, deterministically dropping any record matching the unioned tombstone set (by salted ID hash or content digest), recording `suppressed_by_tombstone_count`, never writing suppressed records to active storage or indexes, and guaranteeing `0` resurrections.
- **Pre-Validation & Atomic Rollback Protocol**: Before any durable Phase A/B write, the importer MUST pre-validate `manifest.json` integrity/DSSE PAE signature, `hash_algorithm == "sha-256"`, all `payload_files[]` SHA-256 digests and byte lengths, `export_scope_id == target_import_scope_id`, and every line of `tombstones.jsonl` and `records.jsonl` (reporting line numbers on violation). Phase A persistence and Phase B ingestion MUST execute in a single atomic transaction or staged commit with deterministic rollback on Phase B failure, guaranteeing `0` writes on validation failure and `0` resurrections after Forget.

## 4. 4-Tier Version Migration Compatibility Matrix
Determined jointly by `(source_bmcp_version -> target_bmcp_version)` and `feature_flags_used[]`:

| Source -> Target | Condition | Migration Mode | Required Behavior / Error |
| :--- | :--- | :--- | :--- |
| `1.2.17 -> 1.2.17` | Same minor/patch | `LOSSLESS_DIRECT` | Direct verified import with zero schema rewrite; undeclared unknown fields MUST be rejected. |
| `1.2.17 -> 1.3.0` | Forward minor upgrade | `LOSSLESS_TRANSFORM` | Deterministic reversible up-conversion preserving original `content_digest` and `provenance_refs[]`; MUST record `migration_transform_id`. |
| `1.3.0 -> 1.2.17` | No `1.3.0`-only `feature_flags_used` | `LOSSLESS_TRANSFORM` | Deterministic down-conversion preserving unknown extensions in `unparsed_extensions` and recording `migration_transform_id`. |
| `1.3.0 -> 1.2.17` | Enables `1.3.0`-only `feature_flags_used` | `LOSSY_REQUIRES_EXPLICIT_ACK` | Reject by default; allow whitelisted downgrade ONLY when caller explicitly supplies `ack_lossy_fields[]` and valid `lossy_migration_ack_token` (silent dropping forbidden). |
| `1.x <-> 2.0+` | Major version crossing | `INCOMPATIBLE_FAIL_CLOSED` | Reject before any write with `ERR_BMCP_MIGRATION_INCOMPATIBLE` (`0` writes). |

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-BMCP-PORT-01` | 1-byte tampering of `manifest.json` or payload, SHA-256 mismatch, non-`sha-256` `hash_algorithm`, or stripped/invalid `signature.dsse.json` (DSSE PAE) aborts 100% fail-closed with `0` writes. |
| `GATE-BMCP-PORT-02` | Any record missing `provenance_refs[]` (or required provenance subfields) or conflating orthogonal `time_axes` (`event_time`/`recorded_time`/`valid_from`/`valid_to`) rejects 100% of the bundle and reports the offending line number (`I-05`, `I-15`). |
| `GATE-BMCP-PORT-03` | Mixed `scope_id` in one bundle or `export_scope_id != target_import_scope_id` aborts immediately fail-closed with `0` writes (`I-13`). |
| `GATE-BMCP-PORT-04` | After forgetting record `R`, importing a legacy backup containing `R` yields `0` resurrections with `suppressed_by_tombstone_count == 1`, and `tombstones.jsonl` carries only the 7 mandatory fields (including `hash_domain_separator`) with zero plaintext, snippet, vector, or reversible-ciphertext leakage (`I-20`). |
| `GATE-BMCP-PORT-05` | All 4 tiers / 5 transitions of the version migration matrix are enforced: undeclared unknown fields rejected in `LOSSLESS_DIRECT`, `content_digest`/`provenance_refs[]` + `migration_transform_id` preserved in `LOSSLESS_TRANSFORM`, unacknowledged exclusive fields 100% rejected in `LOSSY_REQUIRES_EXPLICIT_ACK`, and `1.x <-> 2.0+` returns `ERR_BMCP_MIGRATION_INCOMPATIBLE` with `0` writes. |
| `GATE-BMCP-PORT-06` | Stage 1 canonical contract and `docs/{en,zh-CN}/` mirrors remain 100% aligned in the same change set (`I-23`, `I-24`), with zero `crates/**`, code, or CI script edits and zero new invariants beyond `I-24`. |
