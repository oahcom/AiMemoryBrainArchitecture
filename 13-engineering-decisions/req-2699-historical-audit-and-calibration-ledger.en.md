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
- **Baseline**: `release/2026-12-13` (`4652786f5da32ca2d78e88fb3964d666e3dd2535`)
- **Pure-Arch Boundary**: Follows `scripts/ci/pure_arch_policy.py`; audit/triage only, zero edits to `crates/**`/`benchmarks/**`/`*.rs`/`Cargo.*` (`#4050`/`#4051` closed unmerged).

## 1. Audit Ledger for the 12 Historical Top-Level REQs (For Owner Decision)

Based on `2026-12-12T18:00Z` metadata & `2026-12-05` Owner ruling (kept `#346`/`#350` closed; reopened `#262`/`#266`, now `#262` closed `2026-12-09T02:00:26Z`, only `#266` `open`). **Evidence boundary**: verifies in-repo pure-arch specs & CI gates only, **not** runtime code/test completion; per-REQ code/test/commit verification & `owner-verified` sign-off remain gated on Owner + separate impl repo.

| Issue | REQ | State / Closed (UTC) | In-Repo Spec/Gate Coverage (Non-Runtime) | Owner Recommendation |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09` | `01-system-architecture/`(33)+`13-engineering-decisions/`(48) V3 contract | **Close with evidence** (`owner-verified`) |
| `#263` | `REQ-02` | `closed` / `2026-11-24` | `13-engineering-decisions/technology-research/` & FTS5 decision | **Close with evidence** (`owner-verified`) |
| `#264` | `REQ-03` | `closed` / `2026-11-30` | `14-ai-development/` & `scripts/ci/` hard gates active | **Close with evidence** (`owner-verified`) |
| `#265` | `REQ-04` | `closed` / `2026-11-30` | `01–10` pure-arch blueprint; runtime in separate impl repo (`#2690` closed) | **Archive** (runtime handoff) |
| `#266` | `REQ-05` | `open` (`needs-owner-triage`) | `scripts/check_bilingual_docs.py` SSOT active; residual debt awaits triage | **Keep Open / Converge** |
| `#346` | `REQ-06` | `closed` / `2026-11-30` | `12-testing-and-acceptance/` complete; empirical run awaits impl tracker+budget | **Keep Closed** (per 12-05 ruling) |
| `#347` | `REQ-07` | `closed` / `2026-11-30` | `02-domain-model/`(33), `03-memory-brain/`(25), `04-memory-compiler/`(67) | **Close with evidence** (`owner-verified`) |
| `#348` | `REQ-08` | `closed` / `2026-11-30` | `07-agent-integration/`(22), `08-bmcp-protocol/`(43) under `#1871`/`#1873` | **Archive** (superseded by `#1871`/`#1873`) |
| `#349` | `REQ-09` | `closed` / `2026-11-30` | `09-security-governance/`(66), `10-storage-consistency/`(25) | **Close with evidence** (`owner-verified`) |
| `#350` | `REQ-10` | `closed` / `2026-11-30` | `05-memory-runtime/`(43), `06-memory-context/`(36) (`#2184` closed) | **Keep Closed** (per 12-05 ruling) |
| `#351` | `REQ-11` | `closed` / `2026-11-30` | Deployment specs complete; runtime delivery in separate impl/release repo | **Archive** (runtime handoff) |
| `#345` | `REQ-12` | `closed` / `2026-11-30` | `14-ai-development/`(250) & governed autonomous workflow | **Close with evidence** (`owner-verified`) |

**Summary**: **8** keep-closed/close-with-evidence (`#262`/`#263`/`#264`/`#346`/`#347`/`#349`/`#350`/`#345`), **3** archive (`#265`/`#348`/`#351`), **1** keep-open (`#266`).

## 2. `[待实测校准]` Placeholder Inventory & Governance Tiers (118 Hits / 24 Files)

Reproducible scan on `4652786f` (`git grep -o '\[待实测校准\]' 4652786f5da32ca2d78e88fb3964d666e3dd2535 | wc -l`) yields **118 hits** (24 files), with **47** literal hits on active paths (14 T1 + 33 T4). Per Owner `#2699` rulings (`issuecomment-7413035098`/`7430747299`), **50 active calibration items** (**24** benchmarks + **9** crates + **17** arch docs, incl. 3 non-bracket items; **0/50** done) MUST NOT be narrowed without Owner re-authorization:

| Tier | Files | Hits | Paths & Scope | Disposition |
| --- | --- | --- | --- | --- |
| **T1 Active Contract** | 1 | 14 | Canonical `architecture-freeze-v3-contract.en.md` (zh-CN `.md` holds 14 hits: OD-02/03, Lock/WAL, Provider cache) | **Retain** (part of 17 arch-doc active items, 0/50); backfill after impl tracker & LLM budget approval |
| **T2 Historical ADRs** | 2 | 9 | `OWNER-RULING-2026-12-02-V3-APPROVED.md`(8), `OWNER-RULING-architecture-baseline-2026-12-01.md`(1) | **Read-only frozen** |
| **T3 Work-Item Archives** | 12 | 58 | `AID-2026-846/952/988/1000/1003`, `AID-2027-018` | **Read-only frozen** |
| **T4 Active Code/Bench (In-Repo Read-Only)** | 7 | 33 | `benchmarks/brain-bench/`(24), `crates/memory-context/`(8), `crates/brain-cli/recall-limits.defaults.conf`(1) (**33** of **50** active items, 0/50) | **Retain as active calibration items** (do not downgrade/narrow 50-item scope); in-repo read-only, execute code/bench proof in separate impl repo |
| **T5 CI Validators** | 2 | 4 | `scripts/ci/check_rt_contract.py`(3), `test_check_rt_contract.py`(1) | **Keep intact** |

## 3. Preconditions for Empirical Calibration

1. **Owner Sign-Off**: Adjudicate Section 1 and apply `owner-verified` after impl-repo code/test verification (keeping `#346`/`#350` closed).
2. **Empirical Gate**: Open fresh calibration trackers in the separate impl repo (not closed `#2690`/`#2184`) and record Owner LLM budget approval before executing all **50** active items (0/50) and backfilling T1.
