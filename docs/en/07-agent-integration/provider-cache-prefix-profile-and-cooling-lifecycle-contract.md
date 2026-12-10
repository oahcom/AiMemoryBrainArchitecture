---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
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
      last_verification_note: null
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
    source: "07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md"
---

- Source: [07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md](../../../07-agent-integration/provider-cache-prefix-profile-and-cooling-lifecycle-contract.md)
- Source revision: 2b53ac66ee0dac6c6e58853c8276722e520425eb

# Provider Cache Prefix Capability Profile, `PrefixIdentityDigest` & Cooling Lifecycle Contract (`PG5-02`)

- **Tracking Issue**: `#3476` (`PG5-02`)
- **Stage 1 Zero-Collision Delivery**: Standalone specification closing `OPEN`/`TO_VALIDATE` cache-policy gaps in `07-agent-integration/context-staging-and-cache-policy.md` and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (Stage 2 back-links deferred until overlapping open PRs land).
- **Non-Overlap Boundary**: Consumes (never duplicates) `PG3-05` `CanonicalDeclarationDigest`; does not touch `SR19-03` runtime working-set caches.
- **Invariants**: `I-03`, `I-07`, `I-08`, `I-09`, `I-19`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Owners**: Primary `Owner C` (Agent Integration); Co-review `Owner G` (Context), `Owner F` (Runtime), `Owner D` (ForgetFence).

## 1. Vendor-Neutral `ProviderCacheCapabilityProfile` & Ordering Invariant

- **Schema Fields**:
  - `caching_mode ∈ {IMPLICIT_PREFIX, EXPLICIT_BREAKPOINT, SERVER_MANAGED_HANDLE, NONE}`
  - `min_prefix_tokens`, `max_breakpoints`, `ttl_seconds`, `write_cost_multiplier` ($c_w$), `read_cost_multiplier` ($c_r$), `token_granularity`
- **Strict Ordering Invariant (`I-08`, `I-09`)**: Any breakpoint placement or prefix partitioning MUST strictly preserve `build_context` deterministic ordering (`tier asc -> priority desc -> entry_id asc`). Reordering semantic blocks to chase cache hits is strictly forbidden.

## 2. `PrefixIdentityDigest` & Invalidation Accounting Ledger

1. **`PrefixIdentityDigest`**: Formatted as `"pid:v1:" + lowercase_hex(SHA-256)` over length-prefixed frames consuming `PG3-05` `CanonicalDeclarationDigest` by reference, system prefix bytes, frozen memory tier bytes, and `authoritative_forget_fence_generation`. Defining a second tool-declaration hash is prohibited.
2. **`InvalidationAccountingRecord`**: Every prefix miss or eviction MUST emit an explicit root-cause enum: `DECLARATION_CHANGED | FORGET_FENCE_ADVANCED | PERMISSION_EPOCH_ADVANCED | PREFIX_BUDGET_EVICTION | TTL_EXPIRED | PROVIDER_ROUTING_MISS`.

## 3. Dual Hit-Rate Estimator & Break-Even Guard (`OD-03` / `I-22`)

- **Conservative Effective Hit Rate**: `H_eff = min(H_win, H_ewma)`.
- **Break-Even Threshold**: When write premium $c_w > 1$ and read discount $c_r < 1$, caching is cost-positive only above:
  $$R_{be} = rac{c_w - 1}{1 - c_r}$$
- **Hysteresis Modes (`{High-Cache, Balanced, Low-Cache}`)**: All concrete numeric hysteresis thresholds remain explicitly marked `TO_VALIDATE` calibration hooks gated by `OD-03` and `I-22` empirical benchmarks; hardcoding unmeasured magic numbers as `DECIDED` is prohibited.

## 4. Deterministic `RetrievalNotificationKey` & 5-State `CoolingLifecycle` FSM

1. **`RetrievalNotificationKey` (`rnk:v1:`)**: Computed over Unicode NFC normalized, ASCII-lowercased, deduplicated, lexicographically sorted tag sets—empty tag sets MUST encode the literal sentinel `"__EMPTY_TAG_SET__"`—bound to `authoritative_forget_fence_generation`.
2. **5-State FSM**: `ELIGIBLE -> NOTIFIED -> COOLING -> EXPIRED | RESET`.
3. **Safety Iron Rules (`I-07`, `I-20`)**:
   - `COOLING` suppresses only duplicate background proactive nudges; it MUST NEVER suppress `EXPLICIT_USER` retrieval.
   - Any advance of `authoritative_forget_fence_generation` or change in `i_permission_epoch` MUST trigger immediate transition to `RESET`.

## 5. Falsifiable Verification Gates (`GATE-PG5-02-01..06`)

- `GATE-PG5-02-01`: `ProviderCacheCapabilityProfile` covers all 4 `caching_mode` values and explicitly forbids reordering `tier asc -> priority desc -> entry_id asc`.
- `GATE-PG5-02-02`: `PrefixIdentityDigest` consumes `PG3-05` `CanonicalDeclarationDigest` by reference and binds `authoritative_forget_fence_generation` with zero duplicate declaration hashing.
- `GATE-PG5-02-03`: `H_eff` and hysteresis thresholds are explicitly marked `TO_VALIDATE` (`OD-03`/`I-22`) with the $R_{be}$ formula; no unmeasured thresholds are frozen as `DECIDED`.
- `GATE-PG5-02-04`: `RetrievalNotificationKey` mandates NFC, ASCII lowercase, sorted deduplication, and `"__EMPTY_TAG_SET__"` sentinel.
- `GATE-PG5-02-05`: The 5-state FSM forbids suppressing `EXPLICIT_USER` retrieval and mandates immediate `RESET` on fence or `i_permission_epoch` advance (`I-07`/`I-20`).
- `GATE-PG5-02-06`: Pure-architecture boundary preserved with 100% EN/zh-CN mirror parity in the same changeset (`I-23`/`I-24`).

## 6. Primary Normative References

- [Anthropic Claude Platform Docs — Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
- [OpenAI API Docs — Prompt Caching](https://developers.openai.com/api/docs/guides/prompt-caching)
- [OpenAI Developers Cookbook — Prompt Caching 201](https://developers.openai.com/cookbook/examples/prompt_caching_201)
- [Google Gemini API Docs — Context Caching](https://ai.google.dev/gemini-api/docs/caching)
- [vLLM Documentation — Automatic Prefix Caching](https://docs.vllm.ai/en/stable/design/prefix_caching/)
- [SGLang / RadixAttention Paper (arXiv:2312.07104)](https://arxiv.org/pdf/2312.07104)
