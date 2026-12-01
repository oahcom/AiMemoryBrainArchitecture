---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# Task: author the exact Markdown text for Owner Ruling 1 and Ruling 4 (repo `oahcom/AiMemoryBrainArchitecture`)

You are the author. I am only the courier: I will copy your fenced blocks byte for byte into the repository, run the gates, and open one PR. Nothing you write will be paraphrased, reformatted, or "improved" by me. Write the final text.

## 1. Authority (verbatim from `OWNER_RULING_20261201.md`, status OWNER DECIDED, effective immediately)

### Ruling 1 — Crate topology alignment (4 logical pillars → 13 physical crates)

> Keep the 13 physical crates already in `Cargo.toml` without destructive merging (zero code rework). Formally fix the authoritative mapping **4 logical pillars → 13 physical crates** in `ARCHITECTURE_ROADMAP.md`:
> - `brain-ingress` → `crates/bmcp-protocol` + `crates/bmcp-server` + `crates/memory-authorization`
> - `brain-storage` → `crates/memory-storage` + `crates/memory-storage-sqlite` + `crates/memory-event-store` + `crates/memory-event-store-sqlite` + `crates/memory-store`
> - `brain-context` → `crates/memory-domain` + `crates/memory-compiler` + `crates/memory-context`
> - `brain-adapter-sdk` → `crates/agent-integration`
> - **Vertical-slice assembly entry point**: `crates/brain-cli` (carries `E2E-VS-01` end-to-end executable closure).
>
> And annotate: "ruling date 2026-12-01, OWNER DECIDED, zero code rework" (裁决日期 2026-12-01，OWNER DECIDED，零代码返工).

### Ruling 4 — Storage single authority and FTS5 admission (`10-storage-consistency/`)

> - **Logical Fence/Cursor authority**: D is formally ruled the sole logical Fence/Cursor issuer (`DECIDED`); local SQLite auto-increment sequence divergence is prohibited.
> - **FTS5**: remains `TO_VALIDATE`; may be merged as an external-content index with concurrent tests, and is automatically upgraded to `DECIDED` once `SC-04..18`, `TAB-G1..G5` and Forget-erasure consistency all pass.

## 2. Repository state you must fit into

### 2a. `ARCHITECTURE_ROADMAP.md` (current full content, 56 lines, no front matter, no `docs/en` or `docs/zh-CN` mirror)

```markdown
# Architecture Roadmap

## 1. Architecture-First Principle

Architecture is the single source of truth. Implementation, CI gates, migration plans, and evidence must conform to accepted architecture contracts. Code completion or green CI does not independently establish architectural acceptance.

## 2. Three Strategic Pillars

### Pillar A — Specification Baseline Convergence

Consolidate and fold `phase-3.6` through `3.8.x` and BMCP `1.2.0` through `1.2.16` into the `1.2.17` candidate baseline. Preserve provenance, resolve contradictions explicitly, and distinguish accepted requirements from proposals.

### Pillar B — Phase 1 Vertical Slice

Deliver `E2E-VS-01` across four crates:

- `brain-ingress`
- `brain-storage`
- `brain-context`
- `brain-adapter-sdk`

Prove an executable end-to-end path. Eliminate locally generated SQLite Fence sequence divergence; D remains the sole logical Fence/Cursor issuer. Close `SC-04..18` and `TAB-G1..G5` through reproducible evidence. FTS5 remains `CANDIDATE` until explicitly validated and accepted.

### Pillar C — Minimal CI Governance

Reduce CI governance to three non-negotiable gates:

1. Architecture consistency.
2. Protocol consistency.
3. Code and regression tests.

Each gate must enforce a defined contract and produce reviewable failure evidence. Do not duplicate governance through overlapping checks.

## 3. Normalized Specification Queue

Maintain one indexed queue covering `#1865`–`#1875`, organized into four buckets:

1. **Baseline:** accepted architecture and protocol requirements.
2. **Implementation:** required changes and migration dependencies.
3. **Validation:** executable tests and evidence closure.
4. **Governance:** ownership, acceptance, supersession, and unresolved decisions.

Every item must have a stable identifier, owner, status, dependencies, and evidence reference.

## 4. Status Vocabulary

- `DECIDED`: explicitly accepted and authoritative.
- `CANDIDATE`: proposed; not yet accepted as normative.
- `TO_VALIDATE`: specified but awaiting reproducible validation evidence.
- `OPEN`: unresolved; no authoritative decision exists.

No status may be upgraded by implementation claims alone.

## 5. Change Control

Architecture changes require explicit ownership, traceable decisions, impact analysis, and corresponding implementation and evidence updates. This roadmap is the authoritative index of strategic direction; detailed contracts remain authoritative for their respective technical requirements.
```

Note: the current Pillar B wording ("across four crates", and "FTS5 remains `CANDIDATE`") is the defect Ruling 1 and Ruling 4 correct. Your output must leave no contradictory statement behind.

### 2b. `10-storage-consistency/storage-physical-consistency-contract.md` — three synchronized copies

| Copy | Path |
| --- | --- |
| canonical | `10-storage-consistency/storage-physical-consistency-contract.md` |
| EN mirror | `docs/en/10-storage-consistency/storage-physical-consistency-contract.md` |
| ZH-CN mirror | `docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md` |

All three already carry `document_metadata` front matter and are structurally identical: sections 1–9, then an addendum "Atomic Producer-Admission, Fence & Publication Addendum — Candidate Contract (2026-11-30)". The EN copy is the English body; the ZH copy is a Chinese translation of the same body. Both end with this final line:

```
**Acceptance Boundary:** This addendum becomes normative only after explicit D, E, I, and Storage acceptance. Until then, it is a candidate contract; implementation claims and all eight evidence gates retain their existing verification status.
```

```
**验收边界：** 本补充条款仅在 D、E、I 和 Storage 明确接受后成为规范性契约。在此之前，它始终属于候选契约；实现声明和全部八项证据门禁均保持现有验证状态。
```

Existing content that already says the right thing (section 6.1 "D is the sole logical issuer", SC-11, and the addendum's "D is the sole logical Fence and Cursor issuer"): the new ruling section must add the *ruling* status and the FTS5 admission terms, not restate them at length.

## 3. Hard constraints

1. Only these four paths change: `ARCHITECTURE_ROADMAP.md`, and the three storage copies above. No `09-security-governance`, no `08-bmcp-protocol`, no `02-domain-model`, no `crates/**`.
2. Total added lines across all four files must stay at or under 120 lines. One PR, no expansion of scope.
3. Every `.md` keeps (or, for the roadmap, gains) a `document_metadata` front matter block. The roadmap currently has none: give it one that satisfies the repo's schema shape used by the storage contract (`document_metadata.domain / role / steward / lifecycle{approval,evidence_verification,usage_status,modification_status,supersession,archival} / authority{canonical_status,canonical_scope,canonical_scope_id,canonical_scope_keywords,canonical_conflict_status,canonical_conflict_resolution,normative_status} / bilingual_counterpart{source,en,zh-CN}`), with `role: architecture-roadmap`, `domain: system-architecture`, `canonical_status: Canonical`, `normative_status: Normative`, `decision_status: Decided`, `approver: "account owner (OWNER DECIDED)"`, `decision_date: "2026-12-01"`, `bilingual_counterpart` all `null`, and `lifecycle.evidence_verification.last_verified_date: "2026-12-01"`.
4. The three storage copies must stay semantically identical: same section number, same table rows, same status tokens. English body for the EN copy; Chinese body for the ZH copy and the canonical copy (the canonical copy is English-bodied today — keep the canonical copy English-bodied and let the ZH copy carry Chinese, matching what is already there).
5. Preserve `DECIDED` / `TO_VALIDATE` exactly as uppercase tokens. Keep the FTS5 promotion condition explicit and machine-checkable: `SC-04..18`, `TAB-G1..G5`, Forget-erasure consistency.
6. No hedging, no "proposed", no "we recommend". These are owner decisions.

## 4. Deliverable format — four fenced blocks, nothing else

Output exactly four fenced blocks in this order, each introduced by its marker line. Put no prose outside the blocks.

```
<<<ROADMAP-FULL>>>
```
The complete new `ARCHITECTURE_ROADMAP.md` (front matter + body). It must contain the authoritative mapping table (one row per logical pillar, columns: logical pillar | physical crates | note), the `crates/brain-cli` assembly entry row for `E2E-VS-01`, the annotation "ruling date 2026-12-01, OWNER DECIDED, zero code rework", and it must not leave the old "across four crates" or "FTS5 remains `CANDIDATE`" statements in force.

```
<<<STORAGE-EN-SECTION>>>
```
The exact Markdown to append at the end of the EN storage contract (a new top-level section, continuing the numbering after the addendum, e.g. `## 10. …`). Covers: D as sole logical Fence/Cursor issuer (`DECIDED`), prohibition of local SQLite auto-increment sequence divergence, and FTS5 `TO_VALIDATE` with its exact admission/promotion conditions.

```
<<<STORAGE-ZH-SECTION>>>
```
The same section in Chinese, to append at the end of `docs/zh-CN/...`.

```
<<<PR-BODY>>>
```
The complete GitHub PR body in Markdown. It must start with these literal lines, in this order:

```
Work Item ID: AID-2026-905
AI-assisted work: YES
Related issue(s): NONE
Session evidence reference(s): 14-ai-development/work-items/AID-2026-905/session-evidence.md

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| NONE | YES | 14-ai-development/work-items/AID-2026-905/session-evidence.md |
```

then a short summary of what changed and why (ruling 1 + ruling 4), the file list with per-file line counts you expect, the gate list that will be run (`python scripts/check_bilingual_docs.py`, `python scripts/ci/check_document_management.py --require-changed origin/main`, link check), and the line `BILINGUAL-MANIFEST: COMPLETE`. Use `<PR_NUMBER>` and `<HEAD_SHA>` as the only placeholders (I fill them mechanically after the PR exists).

If any instruction above is impossible, say so in one line before the blocks and still emit all four blocks with your best compliant text.
