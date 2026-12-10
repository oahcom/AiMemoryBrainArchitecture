---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  steward: "Architecture Governance & Memory Context Owner (Under-Review)"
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
        - "Work Item AID-2027-175"
        - "Issue #3346"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Design-stage architecture contract for CM13-06 (#3346); awaiting independent review and Owner acceptance."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes:
        - "06-memory-context/zz-draft-snapshot-hash-canonicalization.en.md"
        - "06-memory-context/zz-draft-snapshot-hash-canonicalization.zh-CN.md"
      supersession_reason: "Establishes Canonical/Normative dual-domain snapshot hash canonicalization (V1 binary SHA-256 vs. cross-language RFC8785-JCS-1.0) and 6D cognitive memory evaluation benchmark gates for CM13-06 (#3346)."
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "CM13-06 6-dimensional cognitive memory evaluation benchmark gates, dual-domain snapshot hash canonicalization, and Fail-closed authority rules (FC-1..FC-4)"
    canonical_scope_id: "memory-brain/cognitive-eval-and-dual-snapshot-hash-contract"
    canonical_scope_keywords:
      - "cognitive-eval"
      - "snapshot-hash"
      - "rfc8785-jcs"
      - "cm13-06"
      - "qa-01"
      - "qa-04"
      - "qa-05"
      - "qa-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    en: "docs/en/01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/cognitive-eval-and-dual-snapshot-hash-contract.md"
---
# CM13-06: Cognitive Memory 6D Evaluation Benchmark Gates and Dual-Domain Snapshot Hash Contract

## 1. Purpose, Scope, and Authority Boundary

This specification establishes the **Canonical / Normative** architecture contract for **CM13-06** (Issue `#3346`), closing quality attributes `QA-01`, `QA-04`, `QA-05` (12–16 GB VRAM local-first deployment envelope), and `QA-06` (evaluation reproducibility), and defining the dual-domain snapshot hash canonicalization contract.

- **Pure-Arch Boundary**: This document governs architecture contracts, evaluation invariants, canonicalization rules, and falsifiable gates only. Rust implementation and evaluation runner code in `crates/memory-context` are tracked out-of-scope in `https://github.com/oahcom/AiMemoryBrain/issues/25`.
- **Non-Overlap Boundary**: This contract has zero overlap with `PG1-06` (`#3328`) and `SR15-05` (`#3339`). End-to-end latency SLOs (`QA-02`) are cross-referenced to `#3339`.
- **Upstream Contract Dependencies**: Evaluation gates MUST consume the `CM13-04` `AbstentionEnvelope` and `ForgetFence` semantics, and MUST preserve all 24 existing invariants (`I-05`, `I-06`, `I-08`, `I-14`, `I-15`, `I-19`, `I-20`, `I-22`, `I-23`, `I-24`).
- **Supersession of Draft Material**: This contract supersedes `06-memory-context/zz-draft-snapshot-hash-canonicalization.en.md` and `06-memory-context/zz-draft-snapshot-hash-canonicalization.zh-CN.md`. Normative specifications MUST NOT cite `zz-draft-*` documents as authoritative sources.

## 2. Fail-Closed Authority and Bilingual Parity Rules (FC-1 to FC-4)

Every evaluation harness, snapshot verifier, and governance check MUST enforce the following fail-closed authority rules (`A1-1`):

1. **FC-1 (Missing or Unverified Authority)**: Any normative artifact lacking explicit `Canonical / Normative` authority metadata or required contract bindings MUST fail closed.
2. **FC-2 (Stale or Superseded Artifact)**: Any artifact relying on a superseded draft (`zz-draft-*`) or outdated canonicalization scheme MUST be rejected.
3. **FC-3 (Domain or Scope Mismatch)**: A `Non-Canonical + Normative` metadata contradiction MUST be blocked; bilingual mirrors under `docs/en/` and `docs/zh-CN/` MUST remain `Non-Canonical` / `Informative` projections of the root `Canonical` / `Normative` source.
4. **FC-4 (Bilingual Mirror Parity and Source Revision Freshness)**: Root, `docs/en/`, and `docs/zh-CN/` files MUST maintain 1:1:1 section heading parity and RFC 2119 keyword parity, and mirrors MUST pin the exact git blob SHA of the root document in `Source revision`.

## 3. Evaluation Methodology and 4-Way Baseline

To satisfy `QA-06` (reproducibility) and `QA-05` (12–16 GB VRAM local-first envelope), every release evaluation run MUST obey the following protocol:

- **Fixed Judge & Determinism**: Automated judges MUST pin a fixed model identifier, prompt template hash, `temperature=0`, and deterministic random seed.
- **Statistical Rigor**: Primary metrics MUST report Bootstrap 95% confidence intervals (`N >= 200`) and paired two-sided significance tests (`p < 0.05`) against baseline runs.
- **4-Way Baseline Matrix**: Every benchmark suite MUST compare four configurations under identical corpus, query, and hardware budgets:
  1. **No-Memory LLM**: Stateless prompt without external memory retrieval.
  2. **Standard BM25 / Vector Chunk RAG**: Flat chunk retrieval without brain lifecycle or context compilation.
  3. **Brain Retrieval-Only**: Memory Brain retrieval without Context Compiler, conflict revision, or `ForgetFence`.
  4. **Brain Full-Stack**: Complete Memory Brain pipeline with Context Compiler, `AbstentionEnvelope`, tri-temporal filtering, and `ForgetFence`.

## 4. Six-Dimensional Cognitive Memory Evaluation Matrix

Release candidates MUST be evaluated across all six dimensions below. Zero-tolerance hard gates MUST equal `0%` (or `0` mutations) with no exceptions.

| Dimension | Benchmarks / Fixtures | Hard Gate (Zero-Tolerance) | Release Target |
| :--- | :--- | :--- | :--- |
| 1. Long-Horizon Multi-Session Recall | LoCoMo, LongMemEval_S, BEIR, MTEB | 95% CI lower-bound regression `<= 1.5%` and `>= BM25` | `Recall@5 >= 0.85`, `NDCG@10 >= 0.78` |
| 2. Temporal Reasoning | LoCoMo, LongMemEval_S, tri-temporal fixtures | Tri-temporal (`valid_from`, `valid_until`, `ingested_at`) confusion rate `= 0%` | Temporal accuracy `>= 0.72` |
| 3. Knowledge Update & Conflict Revision | Conflict revision fixtures | Silent conflict overwrite `= 0%`; Plan-to-Fact promotion `= 0%` | `Update Acc >= 0.80` |
| 4. Abstention & Anti-Hallucination | LongMemEval_S `_abs`, LoCoMo adversarial | Ungrounded proposition rate `= 0%` (via `AbstentionEnvelope`) | `Abstention Acc >= 0.85` |
| 5. Selective Forgetting Thoroughness | MemoryAgentBench Selective Forgetting, `ForgetFence` | Post-Forget leakage `= 0%`; cross-Scope leakage `= 0%`; Context Remove mutating Canonical `= 0` | `100%` fence enforcement |
| 6. Token-Accuracy Pareto Efficiency | LongMemEval_S/M, MemBench | Prompt tokens `<= 25%` of Full-Context at equal or better accuracy; compacted provenance lineage retention `= 100%` | `QA-04` Pareto frontier |

- Any regression exceeding `1.5%–2.0%` at the 95% CI lower bound on a primary dimension MUST block release promotion.
- Selective forgetting evaluation MUST verify that Context Remove operations never mutate Canonical storage (`0` mutations).

## 5. Dual-Domain Snapshot Hash Canonicalization Contract

To eliminate ambiguity between internal Rust storage digests and cross-language evaluation snapshots, two strictly separated canonicalization domains are defined:

- **Domain 1 — Internal Storage Binary Snapshot Hash (`V1`)**:
  - Used for internal Memory Brain storage and context-version persistence.
  - Canonicalization MUST serialize deterministic binary representation ordered by typed canonical `entry_id` and compute cryptographic `SHA-256`.
  - Legacy `fnv1a64:` digests from `zz-draft-snapshot-hash-canonicalization` MUST NOT be used for cryptographic integrity or cross-domain verification.
- **Domain 2 — Cross-Language Evaluation Snapshot Hash (`aimba-eval-snapshot/jcs-v1`)**:
  - Used for all evaluation manifests, benchmark snapshots, and cross-language (`Rust` / `Python`) reproducibility checks.
  - Canonicalization MUST follow `RFC8785-JCS-1.0` (JSON Canonicalization Scheme) over the normalized evaluation payload, hashed with `SHA-256`, and prefixed with `aimba-eval-snapshot/jcs-v1:`.
- **Strict Domain Separation**: Implementations MUST NOT mix, compare, or substitute Domain 1 binary `SHA-256` digests with Domain 2 `aimba-eval-snapshot/jcs-v1` digests.

## 6. Falsifiable Acceptance Gates

- **Gate-CM13-06-A (6D Cognitive Regression Gate)**: PASS iff all zero-tolerance hard gates equal `0%` (`0` mutations), no primary dimension regresses by more than `1.5%–2.0%` (95% CI lower bound), and every run carries a valid `aimba-eval-snapshot/jcs-v1` digest; otherwise FAIL.
- **Gate-CM13-06-B (Dual-Domain Snapshot Hash Canonicalization Gate)**: PASS iff Domain 1 (`V1` binary `SHA-256`) and Domain 2 (`RFC8785-JCS-1.0` `aimba-eval-snapshot/jcs-v1`) produce deterministic digests with zero cross-domain hash mixing; otherwise FAIL.
- **Gate-CM13-06-C (Authority & Bilingual Section Parity Gate)**: PASS iff `Non-Canonical + Normative` contradictions are absent, normative `zz-draft-*` citations are absent, Root/EN/ZH heading trees and RFC 2119 counts match 1:1:1, and mirror `Source revision` pointers match the root blob SHA; otherwise FAIL.

## 7. External References

- LoCoMo: [Evaluating Very Long-Term Conversational Memory of LLM Agents](https://arxiv.org/abs/2402.17753)
- LongMemEval: [Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813)
- MemoryAgentBench: [Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions](https://arxiv.org/abs/2507.05257)
- MemBench: [Towards More Comprehensive Evaluation on the Memory of LLM-based Agents](https://arxiv.org/abs/2506.21605)
- BEIR: [A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663)
- MTEB: [Massive Text Embedding Benchmark](https://arxiv.org/abs/2210.07316)
- RFC 8785: [JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
