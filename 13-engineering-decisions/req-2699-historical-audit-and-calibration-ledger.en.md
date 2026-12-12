---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# REQ-2699 Historical 12 Top-Level REQ Pure-Arch Audit & `[待实测校准]` Calibration Ledger

- **Related Issue**: `#2699` (umbrella `#2633`, `#2656`)
- **Work Item ID**: `AID-2027-1226`
- **Baseline Commit**: `release/2026-12-12` (`a3dffbc7792b001b4d7f2f97be9fbf50d4b1666e`)
- **Pure-Architecture Scope Boundary**: Strictly compliant with `scripts/ci/pure_arch_policy.py`. This ledger delivers the pure-architecture governance audit for the 12 historical REQs and the tiered inventory of `[待实测校准]` placeholders without modifying `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.toml`, or `Cargo.lock` (prior code-bearing PRs `#4050`/`#4051` were closed unmerged due to pure-arch boundary enforcement).

## 1. Structured Audit Ledger for the 12 Historical Top-Level REQs (For Owner Decision)

Live GitHub REST metadata captured at `2026-12-12T18:00Z` cross-checked against `release/2026-12-12` partition specifications. None of the 12 issues currently carries `owner-verified`; `#266` remains `open`.

| Issue | REQ | Live State / Closed At (UTC) | Current Pure-Arch Spec Coverage | Owner Triage Recommendation |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09T02:00:26Z` | `01-system-architecture/` (33 docs) + `13-engineering-decisions/` (48 docs) V3 freeze contract | **Close with evidence** (add `owner-verified`) |
| `#263` | `REQ-02` | `closed` / `2026-11-24T04:21:36Z` | `13-engineering-decisions/technology-research/` & `req02-fts5-vs-like-decision.md` | **Close with evidence** (add `owner-verified`) |
| `#264` | `REQ-03` | `closed` / `2026-11-30T20:04:26Z` | `14-ai-development/` governance & CI hard gates (hygiene / manifest / claim) | **Close with evidence** (add `owner-verified`) |
| `#265` | `REQ-04` | `closed` / `2026-11-30T17:29:56Z` | `01–10` pure-arch blueprint complete; minimal runnable closure belongs to external impl repo (`#2690`) | **Archive** (handoff runtime closure to impl repo) |
| `#266` | `REQ-05` | `open` (`needs-owner-triage`) | `adr-bilingual-ssot-001` & bilingual mirrors active; awaiting Owner closure on residual doc debt | **Keep Open / Converge** (Owner triage required) |
| `#346` | `REQ-06` | `closed` / `2026-11-30T20:04:29Z` | `12-testing-and-acceptance/` & `layer-12` contract complete; empirical effectiveness gated on `#2690` + LLM budget | **Reopen / Converge** (anchor to `#2690` gate) |
| `#347` | `REQ-07` | `closed` / `2026-11-30T20:04:29Z` | `02-domain-model/` (33), `03-memory-brain/` (25), `04-memory-compiler/` (67) complete | **Close with evidence** (add `owner-verified`) |
| `#348` | `REQ-08` | `closed` / `2026-11-30T20:04:31Z` | `07-agent-integration/` (22) & `08-bmcp-protocol/` (43) tracked by open umbrellas `#1871`/`#1873` | **Archive** (superseded by `#1871`/`#1873`) |
| `#349` | `REQ-09` | `closed` / `2026-11-30T20:04:33Z` | `09-security-governance/` (66) & `10-storage-consistency/` (25) complete | **Close with evidence** (add `owner-verified`) |
| `#350` | `REQ-10` | `closed` / `2026-11-30T20:04:33Z` | `05-memory-runtime/` (43), `06-memory-context/` (36), `layer-11` complete; quantitative caps remain `[待实测校准]` | **Reopen / Converge** (gated on `#2184` suite) |
| `#351` | `REQ-11` | `closed` / `2026-11-30T20:04:34Z` | Deployment/productization specs complete; runtime delivery belongs to external impl/release-train repos | **Archive** (handoff runtime delivery to impl repo) |
| `#345` | `REQ-12` | `closed` / `2026-11-30T20:04:29Z` | `14-ai-development/` (250 docs) & governed autonomous development workflow active | **Close with evidence** (add `owner-verified`) |

**Summary**: **6** recommended for close-with-evidence (`#262`, `#263`, `#264`, `#347`, `#349`, `#345`), **3** for archive (`#265`, `#348`, `#351`), and **3** for reopen/keep-open convergence (`#266`, `#346`, `#350`).

## 2. Live `[待实测校准]` Placeholder Inventory & Governance Tiers (118 Hits / 24 Files)

Full-repository scan on `origin/release/2026-12-12` (`a3dffbc779`) identifies **118** `[待实测校准]` occurrences across 24 files, classified into 5 governance tiers:

| Tier | Files | Hits | Paths & Parameter Scope | Governance Disposition |
| --- | --- | --- | --- | --- |
| **T1 Active Normative Contract (Pure-Arch Backlog)** | 1 | 14 | `13-engineering-decisions/architecture-freeze-v3-contract.md` (OD-02 Forget T1/T2 SLA, OD-03 CachePolicy/ThinkingWindow/ProjectionThresholds/ModelProfile, Lock/WAL retry caps, Provider cache thresholds) | **Retain `[待实测校准]`** until external impl repo completes `#2690` real-disk E2E, `#2184` Calibration Suite, and Owner real LLM API budget authorization |
| **T2 Historical Owner ADRs** | 2 | 9 | `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` (8), `OWNER-RULING-architecture-baseline-2026-12-01.md` (1) | **Read-only frozen** historical rulings |
| **T3 Historical Work-Item Archives** | 12 | 58 | `AID-2026-846/952/988/1000/1003`, `AID-2027-018` | **Read-only frozen** audit evidence |
| **T4 Pure-Arch Forbidden Code/Bench Paths** | 7 | 33 | `benchmarks/brain-bench/` (24), `crates/memory-context/` (8), `crates/brain-cli/recall-limits.defaults.conf` (1) | **External impl-repo handoff**; modifications forbidden in AMBA by `pure_arch_policy.py` |
| **T5 CI Contract Validators & Tests** | 2 | 4 | `scripts/ci/check_rt_contract.py` (3), `scripts/ci/test_check_rt_contract.py` (1) | **Keep intact**; validator patterns and fixtures |

## 3. Release Gates for Empirical Calibration (Explicitly Non-Substituted Here)

1. **Owner Sign-Off**: Adjudicate each of the 12 historical REQs in Section 1 and apply `owner-verified` where approved.
2. **Empirical Calibration Preconditions**: Populate the 14 T1 parameters only in a dedicated calibration PR after external implementation repo `#2690` E2E + `#2184` Calibration Suite evidence and Owner LLM API budget approval are recorded.
