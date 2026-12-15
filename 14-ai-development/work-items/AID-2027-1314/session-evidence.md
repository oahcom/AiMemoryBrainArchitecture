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

## Session identity

implementing_ai_session: NOT_AVAILABLE
