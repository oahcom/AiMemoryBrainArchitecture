---
title: Portable Memory Bundle & Migration Compatibility Contract
status: Active
owner: Owner H
version: 1.0.0
last_updated: 2026-12-10
domain: protocol
role: normative-standard
lifecycle:
  archival:
    archived_date: null
    archival_reason: null
    archival_reference: null
authority:
  canonical_status: Non-Canonical
  canonical_conflict_status: None
  normative_status: Normative
bilingual_counterpart:
  source: 08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
  en: docs/en/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
  zh-CN: docs/zh-CN/08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md
---

- Source: [Normative source specification](../../../08-bmcp-protocol/portable-memory-bundle-and-migration-compatibility-contract.md)
- Source revision: 8d9e089e500edc066a88774c65a7b42757fbab56

# Portable Memory Bundle & Migration Compatibility Contract (PG4-05)

## 1. Scope, Closure & Authority
- **Closure**: Resolves the `OPEN / OUT OF SCOPE` portable export/import & version migration gap in `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` as a standalone zero-collision normative specification.
- **Owners**: **Owner H** (primary), **Owner D** (ForgetFence & erasure tombstones), **Owner I** (scope isolation & authority).
- **Invariants**: `I-05` (non-empty provenance), `I-13` (fail-closed validation), `I-15` (orthogonal temporal axes), `I-20` (ForgetFence / zero-resurrection dominance), `I-23` (strict single-scope boundary), `I-24` (pure protocol layer; zero physical code bindings).

## 2. Portable Bundle Artifact Format
A compliant portable memory bundle MUST contain the following canonical members:

| Member File | Normative Contents & Constraints |
| :--- | :--- |
| `manifest.json` | Declares `bundle_format_version`, `schema_version`, `hash_algorithm: "sha-256"`, `created_at_utc`, `source_brain_instance_id`, `exporter_version`, single `export_scope_id`, `record_count`, `tombstone_count`, `feature_flags_used[]`, `payload_files[]` (per-file path, byte length, SHA-256), `root_merkle_or_manifest_digest`, and optional non-downgradeable `dsse_signature` reference. |
| `records.jsonl` | One canonical JSON record per line. Each record MUST carry `record_id`, `record_kind`, `scope_id`, `content_digest`, `schema_version`, non-empty `provenance_refs[]` (`I-05`) with mandatory `provenance` subfields `{ source_id, source_kind, producer_actor_ref, captured_at, trust_tier }`, orthogonal `time_axes` (`event_time`, `recorded_time`, `valid_from`, `valid_to`; `I-15`), and `unparsed_extensions`. |
| `tombstones.jsonl` | Zero-plaintext erasure records containing ONLY `{ tombstone_id, erasure_scope_id, target_record_id_hash, target_content_digest, tombstone_issued_at, tombstone_reason_code, hash_domain_separator }`. Plaintext payload fragments are strictly forbidden. |
| `signature.dsse.json` | Optional DSSE envelope over `manifest.json`. Once signed or required by policy, stripping or downgrading the signature MUST fail closed. |

## 3. Single-Scope Red Line & Two-Phase Import (`I-20`)
- **Single-Scope Red Line**: Every record and tombstone MUST match `manifest.export_scope_id`, and `manifest.export_scope_id` MUST equal `target_import_scope_id`. Any mismatch or digest failure MUST abort immediately with `0` writes (`I-13`, `I-23`).
- **Phase A — Tombstones First**: The importer MUST ingest `tombstones.jsonl` before touching payload records, unioning imported tombstones with target-scope tombstones and suppressing any matching live target records.
- **Phase B — Payload Second**: The importer ingests `records.jsonl`, dropping any record whose salted ID hash or content digest matches the unioned tombstone set, emitting `suppressed_by_tombstone_count` and guaranteeing `0` resurrections.
- **Pre-Validation & Atomic Rollback Protocol**: Before any durable Phase A/B write, the importer MUST pre-validate `manifest.json` digests/signature, all `payload_files[]` SHA-256 hashes, `export_scope_id == target_import_scope_id`, and every line of `tombstones.jsonl` and `records.jsonl` (including `provenance` subfields and `time_axes`). Phase A persistence and Phase B ingestion MUST execute in a single atomic transaction or staged commit with deterministic rollback on Phase B failure, guaranteeing `0` writes on digest/schema/summary failure and `0` resurrections after Forget.

## 4. 4-Tier Version Migration Compatibility Matrix
| Source -> Target | Condition | Migration Mode | Required Behavior / Error |
| :--- | :--- | :--- | :--- |
| `1.2.17 -> 1.2.17` | Same minor/patch | `LOSSLESS_DIRECT` | Direct verified import with zero schema rewrite. |
| `1.2.17 -> 1.3.0` | Forward minor upgrade | `LOSSLESS_TRANSFORM` | Deterministic up-conversion; MUST emit `migration_transform_id` in import audit. |
| `1.3.0 -> 1.2.17` | No `1.3.0`-only `feature_flags_used` | `LOSSLESS_TRANSFORM` | Deterministic down-conversion preserving `unparsed_extensions` and `migration_transform_id`. |
| `1.3.0 -> 1.2.17` | Contains `1.3.0`-only `feature_flags_used` | `LOSSY_REQUIRES_EXPLICIT_ACK` | Fail closed unless caller supplies exact `ack_lossy_fields[]` and valid `lossy_migration_ack_token`. |
| `1.x <-> 2.0+` | Major version crossing | `INCOMPATIBLE_FAIL_CLOSED` | Reject before any write with `ERR_BMCP_MIGRATION_INCOMPATIBLE`. |

## 5. Falsifiable Verification Gates
| Gate ID | Falsifiable Acceptance Criterion |
| :--- | :--- |
| `GATE-BMCP-PORT-01` | Manifest tampering, SHA-256 mismatch, or stripped/invalid `signature.dsse.json` aborts import with `0` writes. |
| `GATE-BMCP-PORT-02` | Any record lacking `provenance_refs[]` or conflating `time_axes` (`event_time`/`recorded_time`/`valid_from`/`valid_to`) is rejected (`I-05`, `I-15`). |
| `GATE-BMCP-PORT-03` | `tombstones.jsonl` contains zero plaintext fields and carries all 7 mandatory fields including `hash_domain_separator`. |
| `GATE-BMCP-PORT-04` | Cross-scope bundle (`scope_id != manifest.export_scope_id != target_import_scope_id`) aborts fail-closed with `0` writes. |
| `GATE-BMCP-PORT-05` | Two-phase import applies tombstones before records, suppresses forgotten items (`suppressed_by_tombstone_count > 0`), and achieves `0` resurrections. |
| `GATE-BMCP-PORT-06` | All 5 matrix transitions enforce exact modes (`LOSSLESS_DIRECT`, `LOSSLESS_TRANSFORM` + `migration_transform_id`, `LOSSY_REQUIRES_EXPLICIT_ACK` with `ack_lossy_fields[]` + `lossy_migration_ack_token`, and `ERR_BMCP_MIGRATION_INCOMPATIBLE` for `1.x <-> 2.0+`). |
