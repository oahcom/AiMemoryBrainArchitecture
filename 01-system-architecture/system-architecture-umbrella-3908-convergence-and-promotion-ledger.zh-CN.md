---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
        - "14-ai-development/work-items/AID-2027-1248/manifest.yaml"
        - "14-ai-development/work-items/AID-2027-1248/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3908（AID-2027-1248）纯架构收敛与晋升台账；不声明 Owner 批准，也不关闭 #3908。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "System Architecture Umbrella #3908 (01-system-architecture) convergence and promotion ledger (zh-CN)"
    canonical_scope_id: null
    canonical_scope_keywords:
      - architecture
      - umbrella-3908
      - convergence-ledger
      - promotion-ledger
    canonical_conflict_status: None
    normative_status: Informative
---

# 系统架构伞状议题 #3908（`01-system-architecture`）收敛与晋升台账

- **关联议题**：`#3908`（`[Umbrella][01-system-architecture] Consolidate 20 pure-arch PRs & 23 open sub-issues (release/2026-12-11)`）
- **Work Item**：`AID-2027-1248`
- **文档状态**：`Draft / Unverified`（`Non-Canonical / Informative`；`release/2026-12-13` 纯架构收敛台账，不构成 Owner 批准声明，亦不关闭 `#3908`）
- **姊妹英文主本**：`01-system-architecture/system-architecture-umbrella-3908-convergence-and-promotion-ledger.md`
- **主责 Owner**：Owner A（System Architecture）——晋升门禁要求合入 `main` 并通过 Phase 0 `AIMBA_REVIEW_EVID` 校验

## 1. 归并契约全量追溯矩阵（20 个纯架构 PR / 24 个子议题）

| 子议题 | 原 PR / AID | 已落地 `01-system-architecture/` 契约锚点 |
|---|---|---|
| `#3202` | `#3211` / `AID-2027-086` | `system-quality-attributes.md`（`AIMBA-AF` / `QA-01,04,06` / `I-22`） |
| `#3116` | `#3359` / `AID-2027-193` | `system-architecture-specification.md`、`governance/TYPE_OWNERSHIP.md`（`#3116 SSOT`） |
| `#3230` | `#3371` / `AID-2027-117` | `forget-fence-and-completion-contract.md`（D/I 双层 `ForgetOperation`） |
| `#3093`、`#3097`、`#3141` | `#3379` / `AID-2027-992` | `system-overview.md`、`governance/TYPE_CONFLICT_FREEZE.md`、`governance/MODULE_DOC_MAP.md` |
| `#3377` | `#3464` / `AID-2027-425` | `data-flows-sync-tombstone-isolation-addendum.md`（`SR16-05`） |
| `#3114` | `#3545` / `AID-2027-518` | `cross-layer-concurrency-causality-cut-contract.md` |
| `#3394`、`#3395` | `#3563` / `AID-2027-164` | `environment-ingress-telemetry-and-attention-cost-contract.md`（`CM14-05/06`） |
| `#3147` | `#3589` / `AID-2027-554` | `nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md` |
| `#3277` | `#3590` / `AID-2027-984` | `adr-ssot-vocabulary-and-production-storage-guardrails-contract.md`（`SR11-06`） |
| `#3439` | `#3593` / `AID-2027-985` | `dual-plane-backpressure-and-latency-isolation-contract.md`（`SR18-01`） |
| `#3455` | `#3608` / `AID-2027-932` | `event-ordering-out-of-order-and-delta-retention-contract.md`（`SR19-01`） |
| `#3289` | `#3621` / `AID-2027-399` | `cognitive-eval-and-procedural-memory-boundary-contract.md`（`CM11-06` / `TC-13`） |
| `#3346` | `#3625` / `AID-2027-180` | `cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md`（`CM13-06`） |
| `#3250`（已关闭）、`#3287` | `#3641` / `AID-2027-520` | `ATTENTION-COST-001.en.md` / `.zh-CN.md`、`data-flows.md`（`CM11-04` / `Abstained`） |
| `#3494` | `#3669` / `AID-2027-710` | `proactive-preactivation-and-sync-preflight-risk-class-contract.md`（`CM16-05`） |
| `#3495` | `#3671` / `AID-2027-802` | `agent-memory-workload-corpus-and-adjudication-methodology-contract.md`（`CM16-06`） |
| `#3515` | `#3688` / `AID-2027-808` | `delta-retention-horizon-and-snapshot-fallback-compaction-contract.md`（`SR21-02`） |
| `#3528` | `#3692` / `AID-2027-632` | `ingress-recall-queue-isolation-and-cross-flow-retry-contract.md`（`SR22-05`） |
| `#3661` | `#3759` / `AID-2027-864` | `attention-cost-observability-audit-and-slo-envelope-contract.md`（`CM18-06`） |
| `#3766` | `#3824` / `AID-2027-461` | `cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`（`CM19-06`） |

## 2. 硬不变量与晋升退出前提

1. **打回溯源（`PR #3945` / `Issue #3908`）**：汇总单 `PR #3945`（`5a90c237461a029f376342a98040eaf6b5ee104d`）已于 `2026-12-11T13:42:31Z` 合入 `release/2026-12-11`；真正于 `2026-12-12T16:54:09Z` 因 Phase 0 证据审计缺失 `AIMBA_REVIEW_EVID` 被标记 `release-ejected` 的实体为 **Issue `#3908`**。20 份底层纯架构契约已落地 `release/2026-12-13`，但在正式晋升 `main` 前，`#3908` 必须保持 **OPEN**。
2. **纯架构仓边界**：零修改 `crates/**`、`benchmarks/**`、`*.rs`、`Cargo.*` 与 `14-ai-development/work-items/INDEX.md`；不新增 `I-01..I-24` 之外的顶层不变量。
3. **关闭 `#3908` 退出前提**：
   - `release/2026-12-13`（携带全部 20 份契约、有效 `AIMBA_REVIEW_EVID` 与 `AID-2027-1248` 溯源）通过发布列车合入 `main`。
   - `pure_arch_policy`、`GOV-DOC-002` 与 `check_repository_hygiene.py` 门禁零回归。
