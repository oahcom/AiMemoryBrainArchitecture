---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md"
---

# Cognitive Memory Six-Dimension Evaluation Benchmark, Dual-Domain Snapshot Hash, and Quality Authority Closure Contract (CM13-06)

- Source: [Source specification](../../../01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md)
- Source revision: fcb0bca8ab3837355948c462e2386da86748d4bb
- Chinese counterpart: [Cognitive Memory Six-Dimension Evaluation Benchmark, Dual-Domain Snapshot Hash, and Quality Authority Closure Contract](../../zh-CN/01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md)

- **Scope & Non-Claims**: Candidate pure-architecture specification (`Under-Review`) for Issue `#3346` (`CM13-06` on `release/2026-12-11`, Stage 1 standalone contract under `01-system-architecture` umbrella `#1865`). Covers cognitive memory evaluation benchmarks, dual-domain snapshot hash canonicalization, and top-level quality/authority closure rules. Runtime Rust/eval implementation is migrated out to `oahcom/AiMemoryBrain#25`; this specification MUST NOT modify runtime code crates or CI scripts, and does not claim Owner ratification.
- **Authoritative Owners & Invariants**: Lead `Owner A` (System Architecture, quality attributes & governance), co-owners `Owner F` (six-dimension eval runner), `Owner G` (`AID-2027-067` V1 hash & draft archival), and `META_GOV` (bilingual & metadata). Anchors `I-05`, `I-06`, `I-08`, `I-14`, `I-15`, `I-19`, `I-20`, `I-22`, `I-23`, and `I-24`. Zero overlap with `PG1-06` (`#3328`) and `SR15-05` (`#3339`, cross-referenced for `QA-02` latency SLO); consumes `[CM13-04]` `AbstentionEnvelope` as the abstention evaluation target.

## 1. External Primary Benchmarks & Statistical Protocol

- **Benchmarks**: Grounded in LoCoMo (Maharana et al., ACL '24, `arXiv:2402.17753`, 32–35 sessions / 5 QA types, human F1 = 87.9), LongMemEval (Wu et al., ICLR '25, `arXiv:2410.10813`, 500 questions including 30 `_abs` abstention items at S ~115K / M ~1.5M tokens), MemoryAgentBench (Hu et al., 2025, `arXiv:2507.05257`, Selective Forgetting & test-time revision), MemBench (Tan et al., ACL '25 Findings, `arXiv:2506.21605`, Effectiveness x Efficiency x Capacity), BEIR (`arXiv:2104.08663`) & MTEB (`arXiv:2210.07316`, BM25 zero-shot baseline & bilingual generalization), and IETF RFC 8785 (JSON Canonicalization Scheme, JCS).
- **Evaluation Protocol (Closing `QA-01/04/05/06`)**: Every release evaluation MUST run a pinned Judge model with item-level paired percentile Bootstrap 95% CI ($N \ge 200$ items, $B \ge 1000$ resamples) across four mandatory baselines (`no-memory`, `bm25-retrieval`, `brain-retrieval-only`, `brain-full-stack`) evaluated on identical item sets within the `QA-05` 12–16 GB VRAM hardware envelope (`HW-LOCAL-12G`, `HW-LOCAL-16G`, `HW-LOCAL-UMA-24G`). Percentage-point regression for bounded `[0, 1]` metrics is defined as $\Delta = (\mu_{\text{base}} - \mu_{\text{cand}}) \times 100$. For cross-language bit-exact paired-bootstrap reproducibility, implementations MUST initialize an **RFC 8439 ChaCha20** (20-round) stream cipher with 32-byte key `SHA-256(UTF8(dataset_version || ":" || baseline_id || ":" || dimension))` (eight 32-bit little-endian words per RFC 8439 §2.3), 12-byte all-zero nonce (`0x00 * 12`), and initial 32-bit block counter `0`, consuming sequential 64-byte zero-plaintext keystream blocks as unsigned 32-bit little-endian integers (`u32_le`). For each replicate $b \in \{1,\dots,B\}$ continuously without resetting the counter, draw $N$ indices uniformly with replacement from $\{0,\dots,N-1\}$ via unbiased rejection sampling (`limit = floor(2^32 / N) * N`; accept `r < limit` and emit `r mod N`), evaluate baseline and candidate on the exact same sampled index vector to compute $\Delta_b$, and derive `[delta_pp_lower, delta_pp_upper]` as the 2.5th and 97.5th percentiles of sorted $\{\Delta_b\}_{b=1}^B$ via Hyndman & Fan Type 7 linear interpolation ($h = p(B-1)$ for $p \in \{0.025, 0.975\}$). For each of the four regression-gated dimensions ($m = 4$: `recall`, `temporal`, `knowledge_update`, `abstention`), compute the centered two-sided bootstrap p-value $p_i = (1 + \sum_{b=1}^{B} \mathbb{I}(|\Delta_b - \bar{\Delta}| \ge |\hat{\Delta}|)) / (B + 1)$ (where $\hat{\Delta}$ is the full-set observed regression and $\bar{\Delta} = \frac{1}{B}\sum_{b=1}^B \Delta_b$), apply Holm-Bonferroni step-down adjustment ($p_{\text{adj},(k)} = \min(1, \max_{j \le k}((m - j + 1) \cdot p_{(j)}))$ on sorted $p_{(1)} \le \dots \le p_{(m)}$), and persist `holm_p_adj`. Hard CI regression failure is strictly governed by `delta_pp_upper` exceeding the Section 2 non-inferiority limit (`> 1.5` for Recall; `> 2.0` for Temporal/Update/Abstention), while `holm_p_adj < 0.05` with $\hat{\Delta} > 0$ emits a diagnostic significance warning. The `benchmarks/cognitive-eval/` runner and fixture implementation is owned downstream by `oahcom/AiMemoryBrain#25` against this contract.

## 2. Six-Dimension Cognitive Memory Evaluation Matrix

All six dimensions MUST be evaluated and signed with an `aimba-eval-snapshot/jcs-v1` digest. Any hard-gate violation (`> 0%`) or 95% CI regression exceeding the allowed threshold MUST fail CI.

| # | Dimension | Benchmarks / Fixtures | Hard Gate (Zero Tolerance) | Regression & Release Target |
|---|---|---|---|---|
| 1 | **Long-Term Multi-Session Recall** | LoCoMo + LongMemEval_S + BEIR | None (`>= BM25` required) | CI regression `<= 1.5%`; Release `Recall@5 >= 0.85`, `NDCG@10 >= 0.78` |
| 2 | **Temporal Reasoning** | LoCoMo + LongMemEval_S + 3-Tense Fixture | 3-tense confusion `= 0%` | CI regression `<= 2.0%`; Release accuracy `>= 0.72` |
| 3 | **Knowledge Update & Conflict Resolution** | MemoryAgentBench + LongMemEval | Silent conflict overwrite `= 0%`; Plan->Fact mis-promotion (`D1-01`) `= 0%` | CI regression `<= 2.0%`; Release `Update Acc >= 0.80` |
| 4 | **Abstention & Anti-Hallucination** | LongMemEval_S `_abs` + LoCoMo adversarial (`AbstentionEnvelope`) | Ungrounded claim rate `= 0%` | CI regression `<= 2.0%`; Release `Abstention Acc >= 0.85` |
| 5 | **Selective Forgetting Completeness** | MemoryAgentBench Selective Forgetting + `ForgetFence` | Post-Forget leak `= 0%`; cross-scope leak `= 0%`; Context Remove mutating Canonical `= 0` | 100% zero-residual erasure |
| 6 | **Token-Accuracy Pareto Efficiency** | LongMemEval_S/M + MemBench | Compression provenance retention `< 100%` forbidden | Prompt tokens `<= 25%` Full-Context at equal or better accuracy |

- **Operational Hard-Gate Definitions**: (a) **3-tense confusion** = fraction of temporal fixture items misclassifying past/present/future across valid-time vs transaction-time queries (denominator: all temporal fixture items); (b) **Silent conflict overwrite** = fraction of conflicting update items mutating an existing Fact without writing a conflict or supersession record (denominator: all conflicting update items); (c) **Plan->Fact mis-promotion (`D1-01`)** = fraction of Plan-typed or unverified-intent fixture items promoted into Canonical Fact storage without explicit confirmation/evidence (denominator: all Plan-typed or unverified-intent fixture items; hard gate `= 0%`, violation count `= 0`); (d) **Ungrounded claim rate** = fraction of `_abs`/adversarial items asserting claims unsupported by retrieved evidence instead of emitting `AbstentionEnvelope` (denominator: all `_abs`/adversarial items); (e) **Zero-residual erasure** = 0 post-`ForgetFence` hits across active indices, caches, and working sets (and 0 cross-scope leaks or Context-Remove mutations of Canonical storage; denominators: all post-forget, cross-scope, and context-remove probes respectively); (f) **Compression provenance retention** = fraction of compressed summaries preserving valid parent memory IDs (denominator: all emitted compressed summaries).

## 3. Dual-Domain Separated Snapshot Hash Contract

- **Domain 1 — Internal Context Snapshot (`ContextSnapshotCanonicalization-V1`)**: Binary SHA-256 canonicalization owned by `Owner G` (`06-memory-context`, `AID-2027-067`). V1 byte layout MUST remain strictly frozen with zero breaking byte changes (future evolution uses an explicit V2 slot). Draft files `06-memory-context/zz-draft-snapshot-hash-canonicalization.{en,zh-CN}.md` are designated for formal archival/supersession and MUST NOT be cited by any normative specification.
- **Domain 2 — Cross-Language Evaluation & Conformance (`aimba-eval-snapshot/jcs-v1`)**: Cross-language deterministic JSON hashing for Rust, Python, and Node evaluation artifacts and `08-bmcp-protocol/tests/conformance/` MUST use `RFC8785-JCS-1.0` (IETF RFC 8785 JCS + SHA-256). Every evaluation snapshot artifact MUST be a closed top-level JSON object (`additionalProperties: false` at top level and every nested object; unknown keys and IEEE 754 `NaN`/`Infinity` MUST be rejected fail-closed) declaring exactly these nine typed fields:
  - `schema_id` (`"aimba-eval-snapshot/jcs-v1"`), `canonicalization` (`"RFC8785-JCS-1.0"`), `hash_algorithm` (`"SHA-256"`), `judge_model_id` (non-empty string), `dataset_version` (non-empty string), `baseline_id` (enum `"no-memory" | "bm25-retrieval" | "brain-retrieval-only" | "brain-full-stack"`), `digest_hex` (64-character lowercase hex string matching `^[0-9a-f]{64}$`);
  - `metrics`: closed object with exactly three closed sub-objects: `scores` (`{ "recall_at_5": [0,1], "ndcg_at_10": [0,1], "temporal_acc": [0,1], "update_acc": [0,1], "abstention_acc": [0,1], "forgetting_erasure_rate": [0,1], "pareto_prompt_token_ratio": [0,1] }`, all finite numbers), `hard_gate_violations` (`{ "tense_confusion_count", "silent_conflict_overwrite_count", "plan_to_fact_mispromotion_count", "ungrounded_claim_count", "post_forget_leak_count", "cross_scope_leak_count", "context_remove_canonical_mutation_count", "compression_provenance_loss_count" }`, all integers `>= 0`), and `hard_gate_denominators` (`{ "temporal_items_count", "conflicting_update_items_count", "plan_or_unverified_intent_items_count", "abs_or_adversarial_items_count", "post_forget_probe_count", "cross_scope_probe_count", "context_remove_probe_count", "compressed_summary_count" }`, all integers `>= 1`);
  - `ci_95_bounds`: closed object mapping each of the four regression-gated dimensions (`recall`, `temporal`, `knowledge_update`, `abstention`) to a closed object `{ "delta_pp_lower": number in [-100,100], "delta_pp_upper": number in [-100,100], "holm_p_adj": number in [0,1], "n_items": int >= 200, "resamples": int >= 1000 }` with `delta_pp_lower <= delta_pp_upper` (95% paired-bootstrap CI of percentage-point regression $\Delta$ and Holm-Bonferroni adjusted two-sided p-value).
- **Exact Digest Preimage Construction**: `digest_hex` MUST be computed as `lowercase_hex(SHA-256(JCS_UTF8(artifact_without_digest_hex)))`, where `artifact_without_digest_hex` is the closed JSON object with the `digest_hex` key removed prior to RFC 8785 JCS canonicalization and UTF-8 encoding. Verifiers MUST strip `digest_hex`, recompute the JCS SHA-256 digest over the remaining 8-field canonical payload, and fail closed on any mismatch.
- **Strict Domain Isolation**: Consumers and CI verifiers MUST NOT cross-substitute Domain 1 binary hashes for Domain 2 JCS digests or vice versa; any cross-domain mismatch or missing `aimba-eval-snapshot/jcs-v1` digest MUST fail closed.

## 4. Top-Level Authority & Bilingual Parity Closure Rules

To maintain zero file overlap with in-flight PRs in Stage 1 (and avoid line-number citation drift on existing root documents), this contract fixes the authoritative reconciliation rules to be applied cleanly to existing root documents in conflict-free Stage 2 commits tracked under Issue `#3346` (accepted when each listed root document passes `GOV-DOC-001`, `GOV-DOC-002`, and `check_source_revision_pointers.py` with zero conflicts):
- **`01-system-architecture/system-quality-attributes.md`**: Metadata `authority` MUST resolve to `Canonical` + `Normative` (eliminating the `Non-Canonical` + `Normative` contradiction), with the `evidence_verification` note reconciled against `Approved` status and EN/zh-CN mirrors synchronized.
- **`01-system-architecture/system-overview.md`**: Duplicate trailing sections MUST be merged, `docs/en` §4.1 duplicate paragraph removed, and `docs/zh-CN` §2 `Owner D/I` division restored.
- **`ARCHITECTURE_ROADMAP.md`**: Chinese section MUST include translated §1.4 `A1-1 Fail-closed authority rules (FC-1..FC-4)` matching English numbering 1-to-1.
- **`00-governance/architecture-invariants.md` & `context-implementation-coverage.zh-CN.md`**: Reconcile the `evidence_verification` note vs `Approved`, resolve the mirror-only `AID-2026-014` section, and restore non-null `bilingual_counterpart` pointers.

## 5. Falsifiable CI Gates

1. **`Gate-CM13-06-A` (Six-Dimension Cognitive Regression Gate)**: Any non-zero rate (`> 0%`) or violation count (`> 0`) in 3-tense confusion, silent conflict overwrite, Plan->Fact mis-promotion (`D1-01`), ungrounded claims, Post-Forget/cross-scope leak, Context Remove mutating Canonical storage, or compression provenance loss, OR primary dimension regression exceeding the Section 2 95% CI limit (`delta_pp_upper > 1.5` for Recall; `delta_pp_upper > 2.0` for Temporal/Update/Abstention), OR missing/mismatched `aimba-eval-snapshot/jcs-v1` digest MUST fail CI.
2. **`Gate-CM13-06-B` (Dual-Domain Hash Separation Gate)**: Any normative citation of `zz-draft-*`, unauthorized mutation of frozen V1 binary layout, unknown field or schema violation in `aimba-eval-snapshot/jcs-v1`, or cross-domain substitution between V1 binary SHA-256 and `RFC8785-JCS-1.0` MUST fail CI.
3. **`Gate-CM13-06-C` (Authority & Bilingual Section Parity Gate)**: Any root document declaring `Non-Canonical + Normative`, missing bilingual heading parity (e.g., `ROADMAP` §1.4), or stale mirror `Source revision` blob SHA MUST fail CI (`I-23`/`I-24`).
