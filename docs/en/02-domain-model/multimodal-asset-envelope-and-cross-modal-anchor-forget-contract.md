---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3337"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror of CM13-05 Multimodal Asset Envelope & Cross-Modal Anchor Cascade-Forget Contract (#3345, Root blob 6d5242864ad4381081ec21535287417f3e34e771)."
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
    source: "02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md"
---

# Multimodal Asset Envelope & Cross-Modal Anchor Cascade-Forget Contract

- Source: [Normative source specification](../../../02-domain-model/multimodal-asset-envelope-and-cross-modal-anchor-forget-contract.md)
- Source revision: 6d5242864ad4381081ec21535287417f3e34e771

- **Issue:** `#3345` (`CM13-05`)
- **Parent Umbrella:** `#1865`
- **Status:** Active Normative Contract (Pure Architecture)
- **Scope & DM-14 Boundary:** Active companion normative contract extending the frozen historical baseline `02-domain-model/phase-2-domain-extension.md` (DM-14 content-frozen) and aligning with `04-memory-compiler/extraction-and-normalization.md` (§6.4 `CanonicalSourceSpan`, `GATE-COMP-03`), `13-engineering-decisions/adr/ADR-TEC-005.en.md`, and `13-engineering-decisions/adr/ADR-TEC-006.en.md`. Strictly governed within the frozen 24 invariants (`I-01`–`I-24`, especially `I-04`, `I-07`, `I-20`, `I-21`).

## 1. Purpose & Boundary

This contract closes `CM13-05` (`#3345`) by defining:
1. The canonical `MultimodalAssetEnvelope` for unified multimodal payload ingestion and content-addressed storage.
2. The `CrossModalAnchor` binding model aligned with `CanonicalSourceSpan` (`Text | Image | Media | Stream`).
3. The `I-20` cross-modal cascade-forget contract ensuring B4 zero-exposure across raw blobs, derived transcripts/OCR/embeddings, and graph edges.
4. Cross-references to converged local inference backend ADRs (`ADR-TEC-005` and `ADR-TEC-006`) and Phase-2 domain acceptance gates (`B-P2-CDZ-02`, `B-P2-CDZ-03`).

## 2. Unified `MultimodalAssetEnvelope` Contract

All non-text and mixed-modality artifacts entering Memory Compiler or Memory Brain MUST be wrapped in a `MultimodalAssetEnvelope`:

| Field | Type | Normative Requirement |
| --- | --- | --- |
| `asset_id` | `AssetId` (UUIDv7) | Globally unique identifier for the logical multimodal asset. |
| `modality` | `enum { Image, Audio, Video, DocumentPdf, StructuredBinary }` | Closed Phase-2 modality discriminant; unknown modalities fail closed at ingestion. |
| `mime_type` | `String` | Canonical IANA MIME type verified against magic bytes (not file extension). |
| `content_sha256` | `[u8; 32]` | Content-addressed digest used for deduplication, tamper detection, and blob store addressing. |
| `byte_size` | `u64` | Exact payload byte length; must respect tenant/scope size quota before staging. |
| `storage_tier` | `enum { InlineCanonical, ContentAddressedBlobStore }` | Payloads exceeding inline threshold MUST reside in encrypted content-addressed blob storage; canonical DB stores only metadata + `content_sha256` + `blob_ref`. |
| `encryption_key_ref` | `KeyId` | Reference to the scope-bound envelope encryption key (supports cryptographic erasure under `I-20`). |
| `provenance_span` | `CanonicalSourceSpan` | Must match `04-memory-compiler/extraction-and-normalization.md` §6.4 (`Text \| Image \| Media \| Stream`). |
| `retention_class` | `RetentionClass` | Governs TTL, tombstone eligibility, and forget-fence cascade priority. |
| `forget_fence_epoch` | `u64` | Monotonic fence epoch (`I-07` / `I-20`); assets with `forget_fence_epoch > 0` are permanently non-recallable. |

### 2.1 Fail-Closed Ingestion & Parity Rules
- **No Raw Binary in Canonical SQLite Rows:** Large media blobs MUST NOT be embedded in canonical transactional rows; `storage_tier = ContentAddressedBlobStore` is mandatory above the inline threshold, preserving WAL throughput and backup determinism.
- **Immutable Digest Verification:** Read-path hydration MUST verify `content_sha256` before returning bytes or passing to local inference (`ADR-TEC-005` / `ADR-TEC-006`). Mismatch triggers fail-closed `IntegrityMismatch` and quarantine.
- **No Silent Fallback on Unsupported Modality:** Unsupported `mime_type` or corrupted containers MUST reject with typed `UnsupportedModalityError` rather than silently dropping non-text payloads.

## 3. `CrossModalAnchor` & `I-20` Cascade-Forget Contract

Derived textual or vector memories (OCR text, ASR transcripts, VLM captions, keyframes, CLIP/multimodal embeddings) MUST maintain an explicit, non-nullable `CrossModalAnchor` back to their parent `MultimodalAssetEnvelope`:

| Field | Type | Normative Requirement |
| --- | --- | --- |
| `anchor_id` | `AnchorId` (UUIDv7) | Unique identifier for the cross-modal provenance link. |
| `asset_id` | `AssetId` | Foreign reference to the source `MultimodalAssetEnvelope`. |
| `derived_memory_id` | `MemoryId` | Derived `MemoryRecord`, `FactClaim`, or `VectorEntry` generated from the asset. |
| `source_span` | `CanonicalSourceSpan` | Exact modality-specific coordinates (bounding box for `Image`, `[start_ms, end_ms]` for `Media`, page/region for `DocumentPdf`, byte/char range for `Text`). |
| `extractor_profile` | `String` | Model/engine identifier and digest (e.g., `whisper.cpp`, `llama.cpp` VLM, OCR engine per `ADR-TEC-005`/`006`). |
| `cascade_policy` | `enum { StrictCascadeForget }` | Phase-2 normative default: forgetting the parent asset MUST cascade-forget all anchored derivatives. |

### 3.1 `I-20` B4 Zero-Exposure Cascade-Forget Sequence
When a forget request targets an `asset_id` (or a scope/principal owning that `asset_id`), execution MUST satisfy the following atomic visibility and physical reclamation contract:
1. **Fence Publication (Synchronous, Before Ack):** Advance `forget_fence_epoch` on the `MultimodalAssetEnvelope` and all `CrossModalAnchor`-linked `derived_memory_id` records in a single canonical transaction. Immediately upon commit, **B4 zero-exposure** holds: no lexical, vector, graph, or blob read path may return the raw asset, any thumbnail/keyframe, or any derived transcript/caption/claim.
2. **Cryptographic & Physical Blob Erasure:** Schedule blob tombstone and key-version revocation (or physical blob unlink + overwrite where required by tenant compliance profile) under the durable outbox; blob reads check `forget_fence_epoch` before decryption (fail-closed).
3. **Derived Index & Cache Purging:** Propagate tombstones to FTS5 lexical indexes, ANN vector indexes, cross-modal embedding caches, and local inference KV/media caches.
4. **Restore Fence Invariant:** If a restore operation is ever attempted, restored state MUST NOT resurrect any `CrossModalAnchor` derivative whose parent `asset_id` is fenced (`I-07`, `I-20`).

## 4. Alignment with Local Inference ADRs & Phase-2 Gates

- **Local LLM / VLM Execution (`ADR-TEC-005`):** Local multimodal inference backends (`llama.cpp` / GGUF / ONNX Runtime) consume `MultimodalAssetEnvelope` strictly through verified read-only descriptors; inference engines never write directly to canonical memory or bypass `forget_fence_epoch`.
- **Local Embedding & Reranking (`ADR-TEC-006`):** Multimodal and text embedding backends produce versioned vectors tagged with `(model_id, dim, asset_id, anchor_id)` so `I-20` cascade-forget and zero-downtime migration remain deterministic.
- **Phase-2 Acceptance Gates:**
  - `B-P2-CDZ-02`: Verified `MultimodalAssetEnvelope` round-trip with `CanonicalSourceSpan` parity across `Image`, `Audio`, `Video`, and `DocumentPdf`.
  - `B-P2-CDZ-03`: Verified `I-20` cascade-forget B4 zero-exposure test — after forgetting parent `asset_id`, 0% recall of raw blob, OCR/ASR text, VLM caption, and derived vectors across all read paths.
