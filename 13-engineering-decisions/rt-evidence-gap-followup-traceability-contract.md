---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Pure-Arch standalone contract for Issue #2620; runtime conformance remains OPEN/Unverified."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Candidate
    canonical_scope: "Engineering Decisions: RT-01..RT-20 per-gap follow-up traceability and anti-vacuous-pass closure addendum"
    canonical_scope_id: "architecture/rt-evidence-gap-followup-traceability-contract"
    canonical_scope_keywords:
      - rt-evidence-ledger
      - issue-2620
      - gap-traceability
      - umbrella-mapping
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md"
---

# RT-01–RT-20 Non-PROVEN Gap Follow-Up Traceability Contract (`#2620`)

- Document ID: DEC-RT-GAP-TRACE-001
- Status: `DRAFT / CANDIDATE` (Issue `#2620`; pending independent Owner review)
- Owner: A — Architecture Authority + Layer-12 Verification Governance
- Pinned release baseline: `origin/release/2026-12-10` (`acf223d174a5894b200f029751b61f0e90e15177`)
- English mirror: [docs/en/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md](../docs/en/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md)
- Chinese mirror: [docs/zh-CN/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md](../docs/zh-CN/13-engineering-decisions/rt-evidence-gap-followup-traceability-contract.md)

## 1. Purpose and Zero-Collision Boundary

Merged PR `#3161` (`9d81638ecac5920e8da727368d603fe0273b8f14`) established `13-engineering-decisions/rt-evidence-ledger.md` and `.en.md` with the honest `1 PROVEN` (`RT-04`) / `18 PARTIAL` / `1 UNVERIFIED` (`RT-08`) aggregate against `5dd3778303cdde9f59add7840b835cb4f4d0170d`. This standalone addendum closes the remaining acceptance gap of Issue `#2620` by splitting all 19 non-`PROVEN` runtime gates (`RT-01`–`RT-03`, `RT-05`–`RT-20`) into explicit per-gap follow-up workstreams linked to existing Architecture & Umbrella Issues (`#1865`–`#1874`) and Phase-1/Engineering-Phase tracks.

To maintain strict zero file collision with concurrent OPEN PR `#3512` (`13-engineering-decisions/rt-evidence-ledger.md` and `.en.md`) and respect `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`, this contract modifies `0` files under `crates/**` and defers mechanical table cross-linking into `rt-evidence-ledger.md` until after `#3512` merges.

## 2. Fail-Closed Non-PROVEN Retention Invariants

1. **Honest Aggregate Pin**: `RT-04` (`BR-02`, `#1866`) remains the sole `PROVEN` (`coverage_complete: true`) gate. The remaining 19 gates (`18 PARTIAL` + `1 UNVERIFIED` `RT-08`) MUST remain `coverage_complete: false` in `13-engineering-decisions/rt-evidence-ledger.md` and `scripts/ci/rt_verdict_v2.py` until their Rust/runtime proof items below are implemented and re-verified on a fresh commit SHA.
2. **Anti-Tautology & Anti-False-Green**: `RT-08` (`rt_08_history_ordering` clone-equals tautology) MUST stay `UNVERIFIED`; `RT-18` (`rt_18_catalog_parity` over-broad stdout marker) MUST NOT be counted as `PROVEN` without runtime `OutputTaintPolicy` and `EffectParity` proofs.
3. **No Silent Closure**: Closing `#2620` closes the Pure-Arch audit and follow-up decomposition obligation only; it MUST NOT mark any Umbrella (`#1865`–`#1873`) checkbox or Rust implementation debt as resolved.

## 3. Per-Gap Follow-Up Decomposition Matrix (`RT-01`–`RT-20`)

| Gate | Verdict | Umbrella | Linked Track / Follow-Up Issue(s) | Explicit Unresolved Gap & Closure Requirement |
|---|---|---|---|---|
| `RT-01` | `PARTIAL` | `#1867` | `#2914`, `#3112` | Implement `AdmissionLedgerPort` (replacing `with_immediate_tx`) and separate 7th Port from `SqliteVectorIndex::set_watermark`. |
| `RT-02` | `PARTIAL` | `#1867` | `#2914`, `#3112` | Close production raw FTS write paths under D Authority gate in engineering phase. |
| `RT-03` | `PARTIAL` | `#1867` | `#2914`, `#3112` | Wire `bmcp-server` production read path to `VerifiedReadAuthority` (remove hardcoded `signature_status: Unchecked`). |
| `RT-04` | `PROVEN` | `#1866` | N/A (Closed by `#3161`) | Complete (`coverage_complete: true`); retain regression protection only. |
| `RT-05` | `PARTIAL` | `#1866`, `#1869` | `#2915`, `#3112` | Route `bmcp-server` production reads through `VerifiedReadAuthority` for 4-domain cursor/epoch enforcement. |
| `RT-06` | `PARTIAL` | `#1872`, `#1869` | `#3368`, `#3381`, `#3112` | Bind `bmcp-server` production reads to `VerifiedReadAuthority` and monotonic `PermissionEpoch` cascade checks. |
| `RT-07` | `PARTIAL` | `#1869` | `#3112`, `#3428` | Add zero-generation `unknown` retention and multi-partition watermark boundary assertions. |
| `RT-08` | `UNVERIFIED` | `#1870` | `#3112`, `#3428` | Replace `rt_08_history_ordering.rs` clone-equals tautology with real production Stage transformation test. |
| `RT-09` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | Add production rendering/projection end-to-end binding proof for `ThinkingView` isolation. |
| `RT-10` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | Add mixed-taint (`clean` + `untrusted`) batch differential equivalence and runtime E2E assembly proof. |
| `RT-11` | `PARTIAL` | `#1870`, `#1871` | `#3112`, `#3428` | Add runtime prompt assembly and Provider Wire E2E proof for whole-turn `ConversationTurn` rotation. |
| `RT-12` | `PARTIAL` | `#1867` | `#3383`, `#3112` | Wire `bmcp-server`/runtime end-to-end online T1 Forget without waiting on `VACUUM` or global disconnect. |
| `RT-13` | `PARTIAL` | `#1867` | `#3147`, `#3112` | Implement non-`unsupported` long-reader journal-compaction and T2 physical purge latency benchmarks in the NT-10 conformance suite. |
| `RT-14` | `PARTIAL` | `#1867`, `#1872` | `#3380`, `#3383`, `#3112` | Add cross-process OS crash-during-purge audit proving zero residue and idempotent recovery on restart. |
| `RT-15` | `PARTIAL` | `#1872`, `#1873` | `#2915`, `#3112` | Eliminate `bmcp-server` production `Unchecked` read bypass; bind `TransportContext` end-to-end. |
| `RT-16` | `PARTIAL` | `#1872`, `#1873` | `#2915`, `#3368`, `#3112` | Route cross-tenant `bmcp-server` production storage reads through `VerifiedReadAuthority`. |
| `RT-17` | `PARTIAL` | `#1869`, `#1866` | `#2915`, `#3112` | Route production reads through `VerifiedReadAuthority` and wire end-to-end compaction taint propagation. |
| `RT-18` | `PARTIAL` | `#1873` | `#3112`, `#3428` | Remove over-broad `RT18_EIGHT_PARITY_DIMENSIONS_PASS` marker; add runtime `OutputTaintPolicy` and `EffectParity` proofs. |
| `RT-19` | `PARTIAL` | `#1868`, `#1865` | `#3043`, `#3112` | Re-verify full workspace compile and `memory-compiler` dependency ratchet upon Rust unfreeze. |
| `RT-20` | `PARTIAL` | `#1865`, `#1874` | `#3147`, `#3634`, `#3112` | Replace 3 `ScenarioOutcome::unsupported` stubs in `nt10.rs` and enable mandatory full CI stress gate. |

## 4. Acceptance Gates (`GATE-RT-TRACE-01..04`)

- `GATE-RT-TRACE-01`: All 20 `RT-01`–`RT-20` rows are present with exact verdict parity against `13-engineering-decisions/rt-evidence-ledger.md` (`1 PROVEN / 18 PARTIAL / 1 UNVERIFIED`).
- `GATE-RT-TRACE-02`: All 19 non-`PROVEN` rows map to explicit Umbrella IDs (`#1865`–`#1874`) and verified follow-up Issue IDs.
- `GATE-RT-TRACE-03`: Zero modifications to `crates/**`, `scripts/ci/rt_verdict_v2.py`, or `rt-evidence-ledger.md` (zero overlap with `#3512`).
- `GATE-RT-TRACE-04`: Canonical root and `docs/en/` / `docs/zh-CN/` mirrors pass bilingual, source-revision-pointer, document-management, and link-integrity checks with 0 new violations.
