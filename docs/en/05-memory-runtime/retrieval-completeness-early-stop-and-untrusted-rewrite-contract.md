---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Draft/Candidate normative design contract and falsifiable acceptance gates for Issue #3378 (MR-OPEN-02/03/04 design prerequisites); does not replace or close executable verification tests in 05-memory-runtime/README.md."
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
    canonical_scope: "Normative design contract and falsifiable acceptance gates for fence-aware retrieval completeness, RRF score-safe early stop, hedged fan-out, and untrusted query rewrite sandbox (Issue #3378; does not close README executable tests)"
    canonical_scope_id: "memory-runtime/retrieval-completeness-early-stop-untrusted-rewrite"
    canonical_scope_keywords:
      - retrieval-completeness
      - score-safe-early-stop
      - untrusted-query-rewrite
      - existence-oracle
      - hedged-fan-out
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md"
---

# Fence-Aware Retrieval Completeness, Score-Safe Early Stop, and Untrusted Query Rewrite Sandbox Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture target; not final SSOT until merged and Owner-approved)
- Source: [Normative source specification](../../../05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md)
- Source revision: 40f5368497956817518aa81f6fcbbbd30a419c1f
- Scope: normative design contract and falsifiable acceptance gates for Issue #3378 (design prerequisites for `MR-OPEN-02/03/04`, not replacing or closing executable verification test closures in `05-memory-runtime/README.md`); zero Rust/CI changes, strictly within the 24 canonical invariants (`I-01..I-24`), orthogonal to #3339, and zero edits to files locked by #3046/#3245/#3357.

## 1. Authority Boundaries and Grounding

1. **Relationship to Existing Runtime Contracts**: This specification extends [README](README.md), [Retrieval Engine](retrieval-engine.md), [Runtime Overview](runtime-overview.md), and [Phase 3.8.1 Fence Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) without weakening `INT-P0-02` (Scope-before-Candidate), `INT-P0-04` (memory content as inert data), or `06-memory-context` handoff boundaries. Runtime (F) consumes D `ForgetFence` and I `PermissionEpoch` and MUST NOT mint, lower, or bypass either authority.
2. **External References**: Fusion and pruning follow RRF (Cormack et al., SIGIR 2009), WAND (Broder et al., CIKM 2003), Block-Max WAND (Ding & Suel, SIGIR 2011), MaxScore/Dynamic Pruning (arXiv:2104.08976), and Fagin's Threshold Algorithm (cs/0204046); rewrite isolation and tail hedging follow OWASP Top 10 for LLMs v2025, CaMeL (arXiv:2503.18813), and The Tail at Scale (Dean & Barroso).

## 2. Untrusted Query Rewrite Sandbox (`MR-RC-01`)

1. **Quarantined Pure-Data Transformer**: Local query rewriting MUST be disabled by default (`rewrite_enabled = false`). When enabled, the rewriter MUST execute in a quarantined pure-data sandbox with zero access to authorization envelopes, `PermissionEpoch`, `ForgetFence`, tool execution, or external state.
2. **Trusted Deterministic Validator Boundary & Closed Output Schema (`QueryRewriteProposal`)**: Every `QueryRewriteProposal` emitted by the quarantined rewriter MUST be parsed, canonicalized, and verified by a trusted deterministic runtime validator outside the sandbox before any retrieval channel consumes it. The trusted validator MUST independently recompute sub-query count `N_max <= 4` and normalized length expansion ratio `R_len <= 2.0x` against the canonicalized original query, verify verbatim retention of all `preserved_anchors` (explicit entity/record IDs, quoted literals, bounded time intervals), reject any Scope or permission predicate drift and any wildcard/regex amplification (`*`, `?`, unbounded patterns), and MUST NOT accept `Scope`, `PermissionEpoch`, `ForgetFence`, or self-reported validation flags from the rewriter.
3. **Taint Bypass and Fail-Closed Fallback**: Any input carrying `untrusted_taint = true` (including text derived from retrieved memories or untrusted external content) MUST bypass rewriting automatically (`REWRITE_BYPASSED_TAINT`). Any timeout, schema violation, anchor loss, scope drift, or wildcard injection MUST unconditionally fall back to the deterministic original query (`REWRITE_FALLBACK_ORIGINAL`) without widening scope.

## 3. RRF Score-Safe Early Stop and Hedged Fan-Out (`MR-RC-02`)

1. **RRF Fusion Baseline**: Multi-channel fusion uses Reciprocal Rank Fusion with constant $k_{\text{rrf}} = 60$ (distinct from Top-$K$ cutoff rank $d_K$): $\text{RRF}(d) = \sum_{c \in C} \frac{w_c}{60 + r_c(d)}$ over authorized canonical-valid candidates ($w_c > 0$, default $w_c = 1$).
2. **Strict Early-Stop Dichotomy**:
   - **`SCORE_SAFE_PRUNED`**: Runtime MAY terminate remaining channel scans and still emit `complete` **ONLY** when $|D_{\text{seen}}| \ge K$ and a sound monotone rank upper bound proves $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$, where $\text{RRF}_{\text{lb}}(d_K)$ is the current observed lower-bound score of the $K$-th ranked authorized candidate $d_K$, $U_{\text{unseen}} = \sum_{c \in C_{\text{pending}}} \frac{w_c}{60 + r_{c,\text{next}}}$, and for each partially-seen candidate $d' \in \text{seen}\setminus\text{Top-}K$, $U(d') = s_{\text{partial}}(d') + \sum_{c \in C_{\text{pending}} \setminus C_{\text{seen}}(d')} \frac{w_c}{60 + r_{c,\text{next}}}$. When $|D_{\text{seen}}| < K$ (zero or fewer than $K$ authorized hits), `SCORE_SAFE_PRUNED` MUST NOT fire unless all pending channels are exhausted or proven empty ($U_{\text{unseen}} = 0$). A tie, any partially-seen $d'$ with $U(d') \ge \text{RRF}_{\text{lb}}(d_K)$, or a missing channel bound MUST NOT trigger `SCORE_SAFE_PRUNED`.
   - **`HEURISTIC_EARLY_STOP`**: Any termination caused by deadline, candidate budget, marginal-gain heuristic, or missing bound MUST NOT emit `complete` or `empty_complete`; it MUST downgrade completeness to `partial` or `degraded` with explicit omission reasons (zero silent truncation).
3. **Budgeted Hedged Fan-Out and `hedge_rate_breaker`**: Runtime MAY issue at most one secondary hedged request per idempotent read-only channel after adaptive tail threshold `t_hedge`. A global `hedge_rate_breaker` MUST trip and suppress new hedges whenever the rolling hedged-request ratio exceeds the configured ceiling (default `<= 5%`) to prevent amplification storms. Every hedged replica MUST inherit the exact caller `Scope`, `PermissionEpoch`, and `ForgetFence` and cancel the losing in-flight replica immediately upon winner commit.

## 4. Five-State Completeness Truth Table and Zero Existence-Oracle (`MR-RC-03`)

1. **Strict Total Precedence**: Final `RetrievalResult.completeness` MUST follow `unavailable > degraded > partial > empty_complete | complete` and MUST respect Phase 3.8.1 non-escalation (no downstream stage may promote a lower-certainty state to `complete`).

| State | Triggering Condition | Allowed Early-Stop Mode | Fence / Phase 3.8.1 Interaction |
|---|---|---|---|
| `unavailable` | Auth/canonical/fence authority unreachable, `INVALID`/`UNKNOWN` fence on required path, or all required channels failed | None (fail closed) | Mandatory fail-closed on `UNKNOWN` or `INVALID` fence |
| `degraded` | Required channel errored/lagged beyond fence without canonical fallback, or unsafe heuristic abort under fault | `HEURISTIC_EARLY_STOP` only | Never promotes to `partial` or `complete` |
| `partial` | Deadline, candidate/evidence budget, or heuristic cutoff omitted at least one healthy channel/tail | `HEURISTIC_EARLY_STOP` only | Preserves valid fence snapshot; never emits `complete` |
| `empty_complete` | All required channels completed validly (or proved zero authorized matches) with zero omissions | None or proven zero-match bound | Indistinguishable when matches were hidden by auth/`ForgetFence` |
| `complete` | All required channels exhausted or strictly proved $|D_{\text{seen}}| \ge K$ and $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$ with >= 1 authorized result | `SCORE_SAFE_PRUNED` only | Requires `VALID` fence and final pre-serialization recheck |

2. **Zero Existence-Oracle Sanitization**: Records, edges, or channels suppressed by authorization denial or `ForgetFence` MUST NOT be counted or named in `omitted_channels`, omission counts, warning codes, or distinguishable error/timing signals. If all underlying matches are denied or forgotten while required channels succeed, Runtime MUST return `empty_complete` with empty `omitted_channels`.

## 5. Falsifiable Acceptance Gates (14 Adversarial Vectors)

| Vector ID | Contract | Adversarial Input / Condition | Required Normative Verdict |
|---|---|---|---|
| `AV-MR02-01` | MR-RC-01 | Prompt injection attempts Scope widening or wildcard (`*`) injection | Reject proposal at trusted validator; `REWRITE_FALLBACK_ORIGINAL`; zero scope change |
| `AV-MR02-02` | MR-RC-01 | Rewriter outputs `N_max > 4` sub-queries or `R_len > 2.0x` | Reject proposal at trusted validator; `REWRITE_FALLBACK_ORIGINAL` |
| `AV-MR02-03` | MR-RC-01 | Rewriter drops or alters any `preserved_anchors` token | Reject proposal at trusted validator; `REWRITE_FALLBACK_ORIGINAL` |
| `AV-MR02-04` | MR-RC-01 | Input carries `untrusted_taint = true` or rewriter times out | Auto-bypass (`REWRITE_BYPASSED_TAINT`) or fallback to original |
| `AV-MR03-01` | MR-RC-02 | $|D_{\text{seen}}| \ge K$ and strict proof $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$ holds across all pending channels and partially-seen $d'$ | Permit `SCORE_SAFE_PRUNED`; allow `complete` |
| `AV-MR03-02` | MR-RC-02 | Boundary tie, partially-seen $d' \notin \text{Top-}K$ with $U(d') \ge \text{RRF}_{\text{lb}}(d_K)$ despite $U_{\text{unseen}} < \text{RRF}_{\text{lb}}(d_K)$, or $|D_{\text{seen}}| < K$ with non-empty pending channels | Forbid `SCORE_SAFE_PRUNED`; continue scan or downgrade |
| `AV-MR03-03` | MR-RC-02 | Deadline or candidate budget reached before bound proof | Classify `HEURISTIC_EARLY_STOP`; force `partial` or `degraded` |
| `AV-MR03-04` | MR-RC-02 | Pending channel lacks monotone rank upper bound | Forbid `SCORE_SAFE_PRUNED`; never emit `complete` on early stop |
| `AV-MR03-05` | MR-RC-02 | Rolling hedge ratio exceeds `hedge_rate_breaker` ceiling | Trip breaker; suppress secondary hedges without failing primary |
| `AV-MR03-06` | MR-RC-02 | Hedged replica races primary under active fence/scope | Inherit identical `Scope`/`PermissionEpoch`/`ForgetFence`; cancel loser |
| `AV-MR04-01` | MR-RC-03 | Simultaneous `degraded` + `partial` + `complete` channel outcomes | Resolve by strict order `unavailable > degraded > partial > empty_complete \| complete` |
| `AV-MR04-02` | MR-RC-03 | Authorized channel hits only permission-denied records | Exclude from `omitted_channels` and counts; zero existence leak |
| `AV-MR04-03` | MR-RC-03 | All matching records suppressed by `ForgetFence` | Return `empty_complete` indistinguishable from true absence |
| `AV-MR04-04` | MR-RC-03 | Fence preflight or final recheck evaluates `UNKNOWN` | Fail closed (`unavailable`); zero promotion to `complete`/`partial` |
