---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: index
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "01-system-architecture/README.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-15"
      last_verification_note: "Bilingual mirror (zh-CN) synchronized with 01-system-architecture/README.md under Issue #4242 (SSOT-1)."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Navigation index and Stage-2 folding ledger for 01-system-architecture"
    canonical_scope_id: "architecture/domain-index-ssot1"
    canonical_scope_keywords:
      - "system-architecture"
      - "stage-2-folding"
      - "ssot-1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "01-system-architecture/README.md"
---

- 源规范：[01-system-architecture/README.md](../../../01-system-architecture/README.md)
- 源版本：54501159565d25486f342b2da7f3ef6b68a13336

# 01-system-architecture — 域索引与 Stage-2 折叠完成台账（#4242 SSOT-1）

本索引列出 `01-system-architecture/` 全部 27 份生效架构规范与伴随契约，明确唯一主规范指针，并记录全仓 **Stage-2 规范折叠与宪法级仲裁完成台账（`#4242` / `SSOT-1`）**。

## 1. 全仓 Stage-2 折叠完成清单（`#4242` SSOT-1）

| 仲裁支柱 | 唯一权威 SSOT 文档 | Stage-2 折叠状态与仲裁结论 |
| --- | --- | --- |
| **错误码注册表 SSOT** | `01-system-architecture/system-architecture-specification.md` | **已仲裁（`#4242`）**：分层为 32 个 Tier-1 核心码 + 26 个 Tier-2 域作用域规范扩展码 + 7 条别名收口（`ERR_STALE_FORGET_FENCE`/`ERR_CTX_VER_FENCE_STALE` -> `STALE_FENCE`，`ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` -> `IDEMPOTENCY_CONFLICT`），消除未注册 Normative 错误码。 |
| **元数据兼容性矩阵** | `01-system-architecture/system-architecture-specification.md` | **已校准（`#4242`）**：根目录 Stage-1/评审中暂行规范契约（`Draft/Under-Review + Candidate/Non-Canonical + Normative`）判定为 `LEGAL`（批准前非 Canonical）；`forget-fence-and-completion-contract.md` 与 `forget-fence-operation-and-publication-gate.md` 的 `Canonical + Informative` 反向矛盾已校准为 `Normative`。 |
| **Layer-12 三轴验收与证据信封** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`（`PG2-06`）+ `three-axis-acceptance-provenance-and-adr-closure-contract.md`（`GOV-ACC-001`） | **已仲裁（`#4242`）**：`PG2-06` 为唯一规范治理入口（`Axis 3 = 证明深度`）；`GOV-ACC-001` 新鲜度（`EVIDENCE_FRESH_VERIFIED`）与 `VP-1..3` 折叠入 `AV-01..06` 发布门控；`aimba.acceptance-envelope.v1` 折叠为 `verification-evidence-envelope.schema.yaml`（`in-toto v1 + SLSA v1.0 + DSSE-v1`）内部谓词负载；全部过期 `#4131` De-Rust `rt_contract.json`/`rt_gates.json`/`check_rt_gates.py` 引用已替换为 `rt_verdict_v2.py` / `rt_verdict_v2.schema.json` / `rt_gates_provenance.py`。 |
| **域 README 索引与跨层回链** | `01`/`03`/`05`/`09`/`10` `README.md` 及 `docs/{en,zh-CN}/` 镜像 | **已刷新（`#4242`）**：`01`（27）、`03`（24）、`05`（41）、`09`（64）、`10`（24）全部生效根目录规范 100% 建索，明确各模块唯一主规范、伴随契约与废弃清单（含 `#1869`/`#1870` 遗留 `DEFERRED` 条款收口追踪）。 |

## 2. `01-system-architecture/` 完整规范索引（27 份生效文档）

- **主干权威规范（Primary Canonical）**：`system-architecture-specification.md`（元数据矩阵与分层错误码 SSOT）、`system-overview.md`、`system-boundaries.md`（`CanonicalCommitCursor` 5 元组权威）、`component-map.md`、`responsibility-matrix.md`（Owners `A–I`）、`forget-fence-and-completion-contract.md`。
- **已替代 / 废弃旧稿清单**：`01-system-architecture/` 根目录当前无废弃存根（全部 27 份根目录文档均为 `usage_status: Active`）。

| 文档 | 权威状态 | 规范状态 | Stage-2 定位 |
| --- | --- | --- | --- |
| [`ATTENTION-COST-001.en.md`](../../../01-system-architecture/ATTENTION-COST-001.en.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`adr-ssot-vocabulary-and-production-storage-guardrails-contract.md`](../../../01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`agent-memory-workload-corpus-and-adjudication-methodology-contract.md`](../../../01-system-architecture/agent-memory-workload-corpus-and-adjudication-methodology-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`attention-cost-observability-audit-and-slo-envelope-contract.md`](../../../01-system-architecture/attention-cost-observability-audit-and-slo-envelope-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`cognitive-eval-and-procedural-memory-boundary-contract.md`](../../../01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md`](../../../01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`component-interactions.md`](../../../01-system-architecture/component-interactions.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`component-map.md`](../../../01-system-architecture/component-map.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`cross-layer-concurrency-causality-cut-contract.md`](../../../01-system-architecture/cross-layer-concurrency-causality-cut-contract.md) | `Non-Canonical` | `Informative` | Stage-1/2 伴随契约 |
| [`data-flows-sync-tombstone-isolation-addendum.md`](../../../01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md) | `Non-Canonical` | `Informative` | Stage-1/2 伴随契约 |
| [`data-flows.md`](../../../01-system-architecture/data-flows.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`delta-retention-horizon-and-snapshot-fallback-compaction-contract.md`](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`dual-plane-backpressure-and-latency-isolation-contract.md`](../../../01-system-architecture/dual-plane-backpressure-and-latency-isolation-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`environment-ingress-telemetry-and-attention-cost-contract.md`](../../../01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md) | `Non-Canonical` | `Informative` | Stage-1/2 伴随契约 |
| [`event-ordering-out-of-order-and-delta-retention-contract.md`](../../../01-system-architecture/event-ordering-out-of-order-and-delta-retention-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`forget-fence-and-completion-contract.md`](../../../01-system-architecture/forget-fence-and-completion-contract.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`ingress-recall-queue-isolation-and-cross-flow-retry-contract.md`](../../../01-system-architecture/ingress-recall-queue-isolation-and-cross-flow-retry-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`model-first-metamodel-and-dst-verification-contract.md`](../../../01-system-architecture/model-first-metamodel-and-dst-verification-contract.md) | `Candidate` | `Normative` | Stage-1/2 伴随契约 |
| [`nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md`](../../../01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
| [`proactive-preactivation-and-sync-preflight-risk-class-contract.md`](../../../01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`responsibility-matrix.md`](../../../01-system-architecture/responsibility-matrix.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`system-architecture-specification.md`](../../../01-system-architecture/system-architecture-specification.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`system-architecture-umbrella-3908-convergence-and-promotion-ledger.md`](../../../01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.md) | `Non-Canonical` | `Informative` | 收敛台账（信息性） |
| [`system-boundaries.md`](../../../01-system-architecture/system-boundaries.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`system-overview.md`](../../../01-system-architecture/system-overview.md) | `Canonical` | `Normative` | 唯一主干规范（Canonical） |
| [`system-quality-attributes.md`](../../../01-system-architecture/system-quality-attributes.md) | `Non-Canonical` | `Normative` | Stage-1/2 伴随契约 |
