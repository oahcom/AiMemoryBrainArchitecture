# Session Evidence

## Work item

AID-2027-1314 — Converge P0 pure-architecture Issue `#4245` (`SSOT-4`: Phase 1 SQLite Intent/Lease SSOT unification, Rank 0 anti-lock-hold fix, Bug-03 Fact persistence port addendum, and 06/08/10 concurrency & lock-order convergence) on `release/2026-12-16`.

## Session role / use case

Pure-architecture RMC delivery worker for Issue `#4245` targeting `release/2026-12-16` (`e2cd91d1ce05f711bf53331c5aec23bdcd14e73e`) on branch `arch/iss-4245-phase1-sqlite-intent-lease-ssot4`. Claimed Issue `#4245` via `scripts/ci/claim_issue.py` and Work Item ID `AID-2027-1314` via `refs/heads/aid-claims/AID-2027-1314`.

## 6-Question Engineering Gate Self-Check

1. **Scope & Redlines**: Strictly scoped to 8 canonical architecture specs across domains `02`/`03`/`06`/`08`/`10`, their 16 `docs/{en,zh-CN}/` mirrors, `14-ai-development/work-items/INDEX.md`, and `14-ai-development/work-items/AID-2027-1314/`. Zero edits to `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.*`, or `.github/**`; every modified/created file is strictly `< 1,000` lines.
2. **Root-Cause Closure (AC-1..AC-4)**:
   - AC-1: Merged `#3472` (`SR20-05`) and `#3118` into `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` as the sole Phase 1 Intent/Lease SSOT, replacing UTC wall-clock expiry (`now_utc > lease_expires_at_utc`) with monotonic `lease_deadline_mono_ms + clock_skew_grace_ms`, unifying the 5-state machine `{PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}` and canonical error codes (`LEASE_EPOCH_STALE`), and downgrading `#3472`'s unauthorized `Canonical`/`Normative` frontmatter under `approver: null` into an aligned non-canonical shim.
   - AC-2: Fixed `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md` (`SEC14-03` §4) to split publication into Txn 1 (Prepare Hidden Intent) -> Rank 0 Lock-Free Owner I `permission_attestation` -> Txn 2 (`AtomicWriteUnitOfWork` local validation with zero outbound RPCs inside `BEGIN IMMEDIATE`), aligned with `forget-fence-operation-and-publication-gate.md` §7.1 and Phase 1 Mode A.
   - AC-3: Created normative addendum `02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md` (+ EN/ZH mirrors) for the DM-14 historical-archive content-frozen `phase-1-storage-trait-contract.md` and `phase-1-sqlite-adapter-contract.md`, incorporating Bug-03 mutable `Fact` aggregate, `aggregate_revision`, `fencing_generation`, joint serializable read-set validation, and two-stage withdrawal propagation ports, while explicitly marking `crates/memory-storage/**` implementation as `NOT RUN`.
   - AC-4: Adjudicated `06-memory-context` concurrency commit semantics (`STRICT_CAS_REJECT` `max_retries = 0` default & Phase 1 mandatory vs explicit opt-in `EXPLICIT_DISJOINT_RECONCILE` `max_retries > 0`), clarified `08-bmcp-protocol` Phase 1 Mode A read-only WAL snapshot chunk/batch revalidation (zero per-chunk `BEGIN IMMEDIATE` write locks) vs Mode B cross-store boundary, and corrected `10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md` (`SR19-05`) to ascending `D4 -> D1` two-phase takeover (`ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE`), mandatory Crash-Skip, and authoritative-decision-only terminal abort.
3. **Invariant & Fail-Closed Preservation**: Strictly binds to existing invariants `I-01`–`I-24` (zero new top-level invariants). Every conflict, stale epoch, missing authoritative abort decision, or lock-hold I/O violation fails closed with zero partial visibility.
4. **Bilingual Parity & Provenance**: All 8 canonical documents and their 16 `docs/en/` and `docs/zh-CN/` mirrors share 1:1 semantic parity and exact `Source revision` / `源版本` git blob SHAs; previously `Approved` `06-memory-context/context-versioning.md` (+ mirrors) is cleanly transitioned to `Under-Review` / `Pending-Reapproval` without forging approval records; DM-14 frozen `02-domain-model/phase-1-*.md` files remain untouched.
5. **Local Gate Verification**: Verified locally with `scripts/ci/run_gov_doc_001_step.sh`, `check_work_item_manifest_schema.py`, `check_work_item_registry.py`, `check_manifest_blob_pins.py`, `check_manifest_base_pointers.py`, `check_prompt_commit_trace.py`, `check_approved_status_provenance.py`, `check_document_management.py --require-changed origin/release/2026-12-16`, and `check_repository_hygiene.py`.
6. **Blast Radius & Residual Gates**: Pure documentation + work-item convergence targeting `release/2026-12-16`; zero runtime/build impact. Downstream remote `app_id=15368` CI, independent cold-start review, and Owner ratification remain required before promotion.

## R1/R2 P1 Defect Closure & Baseline Sync (`2026-12-16`)

- **Baseline Sync**: Merged `origin/release/2026-12-16` (`769f3729220cf515cbfcede7e0375395c79b7a28`, `behind_by == 0`).
- **P1-1 (Owner I Authorization Freshness Linearization)**: Updated `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md` §4, `03-memory-brain/forget-fence-operation-and-publication-gate.md` Phase 3.6 (§2 & §4), and `09-security-governance/principal-actor-and-authorization-contract.md` (§5 & §12) (+ all EN/ZH mirrors & `Source revision` pointers) to establish that local `PermissionEpoch` high-water alone cannot prove Owner I's latest authoritative state at Txn 2; Txn 2 MUST consume verifiable freshness evidence (gap-free contiguous `revocation_seq_watermark` within bounded freshness window or Rank 0 synchronous authoritative revalidation) and fail closed keeping artifacts hidden whenever freshness cannot be proven.
- **P1-2 (BMCP Mode A WAL Snapshot vs. Final Disclosure Linearization Boundary)**: Updated `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` §3 & §6.1 `T-RP-04` (+ EN/ZH mirrors) to explicitly separate: (a) read-only WAL snapshots for consistent pre-check/staging data only; (b) independent cross-process atomic `fencing_token` verification before first-byte and every chunk/batch disclosure; (c) authoritative mapping `fencing_token == storage_fencing_clock.highest_fencing_token == persisted_max`; and (d) zero-byte fail-closed abort on mismatch or coordinator outage while preserving Rank 0 lock-free I/O and zero `BEGIN IMMEDIATE` reader contention.
- **P1-3 (Complete Legacy / Visibility-Projection State Mapping)**: Updated `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2 (+ EN/ZH mirrors) to classify `PREPARED_HIDDEN`, `COMMITTED_VISIBLE`, and `ABORTED_HIDDEN` as derived publication-gate visibility-projection labels mapped by a deterministic total function from the sole physical 5-state enum `{PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}` (`{PENDING, LEASED, EXPIRED} -> PREPARED_HIDDEN`, `COMMITTED -> COMMITTED_VISIBLE`, `ABORTED -> ABORTED_HIDDEN`) with unique legal projection transitions.

## Dual-Review Cross-Hit P1 Closure & Mirror Pointer Hygiene (`2026-12-16`)

- **P1-01 (Owner I Revocation vs Txn 2 Closed Linearization & Zero-TOCTOU CAS)**: Updated `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§7.1, Phase 3.6 §2/§4/§7), `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md` (§4), and `09-security-governance/principal-actor-and-authorization-contract.md` (§5 & §12) (+ all EN/ZH mirrors including split parts 2 & 3) to close Phase 1 Mode A linearization on the shared `brain.sqlite` `authz_revocation_fence(policy_domain_id PK, current_revocation_epoch, current_authz_fence_token)` row. Eliminated dangling Phase 1 `I/Storage OPEN` wording and the branch contradiction by defining two mutually explicit attestation modes (`CONTIGUOUS_WATERMARK` and short-lived Rank 0 `SYNC_REVALIDATION_CREDENTIAL`) both bound to `intent_id`, `attested_revocation_epoch`, `authz_fence_token`, and monotonic `expires_at_mono_ms`, with Txn 2 atomically asserting `current_revocation_epoch <= attested_revocation_epoch` and `current_authz_fence_token == authz_fence_token` inside `BEGIN IMMEDIATE` (zero outbound RPC, zero TOCTOU, fail-closed hidden on mismatch; Phase 2+ distributed ordering remains `PHASE2_DEFERRED`, runtime tests `NOT RUN`).
- **P1-02 (SQLite Persisted Monotonic Lease Cross-Restart Clock Domain)**: Updated `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` (§2, §4, §5) (+ EN/ZH mirrors) to add persisted `(boot_id, clock_epoch)` to `storage_write_intents` and `storage_clock_domain(domain_key PK, current_boot_id, clock_epoch)`, prohibit raw cross-restart `lease_deadline_mono_ms` comparison (`ERR_CLOCK_DOMAIN_MISMATCH`), mandate immediate Fail-Closed restart fencing (`LEASED -> EXPIRED` + `storage_fencing_clock` advance; `PENDING -> ABORTED | EXPIRED`) whenever `persisted.boot_id != current_boot_id` or `persisted.clock_epoch != current_clock_epoch`, and require explicit clock-domain rebasing on `EXPIRED -> LEASED`.
- **P2 (Mirror `Source:` / `Source revision:` Hygiene)**: Added missing standard `- Source:` / `- Source revision:` (and `- 源规范：` / `- 源版本：`) pointers to PR-touched EN/ZH mirrors (`02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md`, `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md`, `06-memory-context/context-version-contract-convergence.md`, `10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md`) and synchronized all updated `Source revision:` / `源版本：` git blob SHAs.

## Session identity

implementing_ai_session: NOT_AVAILABLE

- `session_reference_status`: `NOT_RECORDED`.
- The pure-RMC worker execution interface did not expose a `so-mcp` session UUID; no unrelated identifier is substituted.
- Per `14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md` §2.3, distinct `so-mcp` UUIDs (`worker_session`, `reviewer_1`, `reviewer_2`) and the `AIMBA_REVIEW_EVIDENCE` PR comment are bound during independent cold-start PR review dispatch prior to promotion.

## Actual AI input

The exact task prompt supplied for this worker session is preserved verbatim in `14-ai-development/work-items/AID-2027-1314/prompt-v1.md` (SHA-256 `278d188fb1e1556c22437a46ed8e25a832c0ee13ae3718c6f149c27e1026d01d`, 2075 bytes) and below.

```text
Converge P0 pure-architecture Issue #4245 ([P0][Pure-Arch][SSOT-4] Phase 1 SQLite 持久化 Intent/Lease 双契约分裂（消除挂钟漏洞）、反持锁冲突与并发提交语义统一（02/03/06/08/10）) against origin/release/2026-12-15 (7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22) on branch arch/iss-4245-phase1-sqlite-intent-lease-ssot4 with strict 0 crates/**, 0 benchmarks/**, 0 *.rs, 0 Cargo.*, <1000 lines per file, and EN/ZH bilingual parity. 1) Consolidate #3472 (SR20-05) and #3118 into sqlite-durability-profile-v1-intent-lease-fencing-contract.md as the sole Phase 1 Intent/Lease SSOT with monotonic lease_deadline_mono_ms + clock_skew_grace_ms (eliminating UTC wall-clock expiry), unified 5-state machine {PENDING, LEASED, COMMITTED, ABORTED, EXPIRED}, and unified error codes (LEASE_EPOCH_STALE, ALREADY_COMMITTED, STORAGE_BUSY_RETRYABLE, ERR_LOCK_HOLD_VIOLATION). 2) Fix SEC14-03 §4 (03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md) to eliminate synchronous external Owner I authz RPCs inside SQLite BEGIN IMMEDIATE exclusive write transactions, aligning with Rank 0 lock-free I/O and Phase 1 Mode A Intent/Lease split. 3) Upgrade 02-domain-model/phase-1-storage-trait-contract.md and phase-1-sqlite-adapter-contract.md to incorporate Bug-03 mutable Fact aggregate, aggregate_revision, fencing_generation, joint serializable read-set validation, and two-stage withdrawal propagation ports. 4) Adjudicate 06-memory-context concurrency commit semantics (STRICT_CAS_REJECT default max_retries=0 vs explicit opt-in EXPLICIT_DISJOINT_RECONCILE), specify 08-bmcp-protocol Phase 1 Mode A read-only WAL snapshot chunk/batch revalidation vs Mode B cross-store boundary, and fix SR19-05 §3/§5.2 lock order to ascending D4 -> D1 with Crash-Skip and authoritative-decision-only terminal abort. Claim #4245 and AID-2027-1314, archive prompt-v1.md/manifest.yaml/session-evidence.md, run local GOV-DOC-001 and manifest/hygiene checks until PASS, and open a non-Draft PR targeting release/2026-12-15 with Closes #4245 and exact base/head SHAs.
```

## AI-visible output

- Converged the Phase 1 SQLite Intent/Lease SSOT, Owner I `permission_attestation` `(boot_id, clock_epoch, lease_epoch)` clock-domain binding, Bug-03 `Fact` persistence port addendum, and `06`/`08`/`10` concurrency & lock-order contracts across the canonical architecture documents and their `docs/en/` and `docs/zh-CN/` mirrors, with exact canonical blob SHA `Source revision` / `源版本` pins.
- Synchronized `storage_write_intents` `(boot_id, clock_epoch)` alignment in `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md` (+ EN/ZH mirrors) and fixed the dangling Work Item relative link in `docs/en/06-memory-context/context-versioning.md`.
- Claimed Issue `#4245` and `AID-2027-1314` (`refs/heads/aid-claims/AID-2027-1314`), maintained `14-ai-development/work-items/AID-2027-1314/{manifest.yaml,prompt-v1.md,session-evidence.md}`, and verified every modified/created file is strictly `< 1,000` lines with `0 crates/**`, `0 benchmarks/**`, `0 *.rs`, and `0 Cargo.*`.

## Verification boundary

Covers only the pure-architecture documents, their EN/ZH mirrors, and the `AID-2027-1314` work-item package targeting `release/2026-12-16`. Does not modify `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.*`, `main`, or `oahcom/aimba-release-train`.

## Acceptance and authority

Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent cold-start review, or merge authorization.

## Final disposition

- Tracking issue: `Closes #4245`.
- Work item: `AID-2027-1314`.
- Reviewer identity: `NOT_ASSIGNED` (independent cold-start `worker_session`, `reviewer_1`, and `reviewer_2` distinct `so-mcp` UUIDs and `AIMBA_REVIEW_EVIDENCE` PR comment assigned at downstream PR review dispatch per `chatgpt-session-contract-v2.en.md` §2.3).
- Owner approval: `NOT_RECORDED`.
