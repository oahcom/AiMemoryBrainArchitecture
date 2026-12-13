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

- **Issue**: `#2699` (umbrellas `#2633`, `#2656`); **Work Item**: `AID-2027-1226`
- **Baseline**: `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`)
- **Pure-Arch Boundary**: Compliant with `scripts/ci/pure_arch_policy.py`; audit/triage only with zero edits to `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.toml`, or `Cargo.lock` (`#4050`/`#4051` closed unmerged).

## 1. Audit Ledger for the 12 Historical Top-Level REQs (For Owner Decision)

Captured from `2026-12-12T18:00Z` GitHub Issue metadata and aligned with the `2026-12-05` Owner ruling (historically kept `#346`/`#350` closed without reopening top-level REQs, while reopening `#262` and `#266` at that time; current live state: `#262` has since been `closed` on `2026-12-09T02:00:26Z`, and only `#266` remains `open`). None of the 12 issues carries `owner-verified`.

| Issue | REQ | State / Closed At (UTC) | Pure-Arch Spec Coverage | Owner Recommendation |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09T02:00:26Z` | `01-system-architecture/`(33)+`13-engineering-decisions/`(48) V3 contract | **Close with evidence** (`owner-verified`) |
| `#263` | `REQ-02` | `closed` / `2026-11-24T04:21:36Z` | `13-engineering-decisions/technology-research/` & FTS5 decision | **Close with evidence** (`owner-verified`) |
| `#264` | `REQ-03` | `closed` / `2026-11-30T20:04:26Z` | `14-ai-development/` governance & CI hard gates active | **Close with evidence** (`owner-verified`) |
| `#265` | `REQ-04` | `closed` / `2026-11-30T17:29:56Z` | `01–10` pure-arch blueprint complete; runtime tracked in separate impl repo (in-repo `#2690` closed) | **Archive** (runtime handoff) |
| `#266` | `REQ-05` | `open` (`needs-owner-triage`) | Bilingual SSOT active; residual doc debt awaits Owner triage | **Keep Open / Converge** |
| `#346` | `REQ-06` | `closed` / `2026-11-30T20:04:29Z` | `12-testing-and-acceptance/` complete; empirical proof awaits new impl-repo tracker + LLM budget (in-repo `#2690` closed) | **Keep Closed** (per 2026-12-05 Owner ruling) |
| `#347` | `REQ-07` | `closed` / `2026-11-30T20:04:29Z` | `02-domain-model/`(33), `03-memory-brain/`(25), `04-memory-compiler/`(67) | **Close with evidence** (`owner-verified`) |
| `#348` | `REQ-08` | `closed` / `2026-11-30T20:04:31Z` | `07-agent-integration/`(22) & `08-bmcp-protocol/`(43) under `#1871`/`#1873` | **Archive** (superseded by `#1871`/`#1873`) |
| `#349` | `REQ-09` | `closed` / `2026-11-30T20:04:33Z` | `09-security-governance/`(66) & `10-storage-consistency/`(25) | **Close with evidence** (`owner-verified`) |
| `#350` | `REQ-10` | `closed` / `2026-11-30T20:04:33Z` | `05-memory-runtime/`(43), `06-memory-context/`(36); caps pending calibration (in-repo `#2184` closed) | **Keep Closed** (per 2026-12-05 Owner ruling) |
| `#351` | `REQ-11` | `closed` / `2026-11-30T20:04:34Z` | Deployment specs complete; runtime delivery in separate impl/release repo | **Archive** (runtime handoff) |
| `#345` | `REQ-12` | `closed` / `2026-11-30T20:04:29Z` | `14-ai-development/`(250) & governed autonomous workflow active | **Close with evidence** (`owner-verified`) |

**Summary**: **8** keep-closed/close-with-evidence (`#262`, `#263`, `#264`, `#346`, `#347`, `#349`, `#350`, `#345`; `#346`/`#350` kept closed per 2026-12-05 Owner ruling), **3** archive (`#265`, `#348`, `#351`), and **1** keep-open (`#266`).

## 2. `[待实测校准]` Placeholder Inventory & Governance Tiers (118 Hits / 24 Files)

Repository scan identifies **118** `[待实测校准]` hits across 24 files in 5 tiers. Per Owner Issue `#2699` rulings (`2026-12-04` `issuecomment-7413035098` and `2026-12-05` `issuecomment-7430747299`), **50 active calibration items** remain confirmed (**24** benchmarks + **9** crates + **17** architecture docs; **0/50** completed), and this 50-item active scope MUST NOT be narrowed without explicit Owner re-authorization:

| Tier | Files | Hits | Paths & Scope | Disposition |
| --- | --- | --- | --- | --- |
| **T1 Active Normative Contract** | 1 | 14 | Canonical `13-engineering-decisions/architecture-freeze-v3-contract.en.md` (and non-canonical zh-CN counterpart `13-engineering-decisions/architecture-freeze-v3-contract.md`, holding the 14 zh-CN `[待实测校准]` hits: OD-02/03, Lock/WAL, Provider cache caps) | **Retain** as part of the Owner-confirmed 50 active calibration items (17 architecture-doc items including T1's 14; 0/50 completed) until new impl-repo E2E/calibration trackers (in-repo `#2690`/`#2184` closed) & Owner LLM budget approval |
| **T2 Historical Owner ADRs** | 2 | 9 | `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`(8), `OWNER-RULING-architecture-baseline-2026-12-01.md`(1) | **Read-only frozen** |
| **T3 Historical Work-Item Archives** | 12 | 58 | `AID-2026-846/952/988/1000/1003`, `AID-2027-018` | **Read-only frozen** |
| **T4 Active Calibration Items (Code/Benchmark Paths — In-Repo Read-Only)** | 7 | 33 | Owner-confirmed active calibration items: `benchmarks/brain-bench/`(24), `crates/memory-context/`(8), `crates/brain-cli/recall-limits.defaults.conf`(1) (**33** of the **50** active calibration items; **0/50** completed) | **Retain as Owner-confirmed active calibration items** (MUST NOT be downgraded to frozen legacy paths or narrowed from the 50-item active scope without explicit Owner re-authorization). Execution boundary: this pure-architecture repo keeps `crates/**` and `benchmarks/**` strictly read-only (`pure_arch_policy.py`), so actual code verification and empirical calibration for these 33 active items MUST run in the separate implementation repo |
| **T5 CI Validators & Tests** | 2 | 4 | `scripts/ci/check_rt_contract.py`(3), `scripts/ci/test_check_rt_contract.py`(1) | **Keep intact** |

## 3. Preconditions for Empirical Calibration

1. **Owner Sign-Off**: Adjudicate Section 1 and apply `owner-verified` (keeping `#346`/`#350` closed).
2. **Empirical Gate**: Open fresh E2E/calibration trackers in the separate implementation repo (not reusing closed in-repo `#2690`/`#2184`) and record Owner LLM API budget approval before executing the **50** Owner-confirmed active calibration items (24 benchmarks + 9 crates + 17 architecture docs; 0/50 completed) and backfilling T1's 14 parameters.
