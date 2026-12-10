Role: Pure-architecture specification authoring and governance work-item registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-10).

Task (Issue #3338 / SR15-04 / Work Item AID-2027-140):
1. Author standalone zero-collision companion normative contract `05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md` and 1:1 bilingual mirrors (`docs/en/` and `docs/zh-CN/`) covering:
   - `ResourceBudgetCoordinator` unified 5-level priority classes (`P0_SAFETY_SYNC`..`BG_MAINT`) and repository-unique 3-tier hardware/CoDel profile table (`Edge-Mobile 48 MiB / 20ms / 150ms`, `Edge-Desktop 256 MiB / 15ms / 100ms`, `Server 1 GiB / 10ms / 100ms`);
   - Conditional edge `wal_autocheckpoint = 0` exemption bounded by idle `PASSIVE` checkpoints and `[SR15-06]` `64 MiB` soft / `256 MiB` hard WAL ceilings;
   - Four-state power/thermal/memory FSM (`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`) with `30s` recovery hysteresis, `sqlite3_soft_heap_limit64`/`sqlite3_interrupt` controls, and unconditional `P0_SAFETY_SYNC` exemption;
   - Scan-resistant working-set eviction (`S3-FIFO` / `W-TinyLFU`), `XFetch` probabilistic early refresh, and `tenant+key` Single-Flight coalescing;
   - Promoted normative `Cache Fill Publication Gate` and full bilingual parity for protected cache key/namespace binding (L98);
   - Falsifiable stress and chaos CI acceptance gates (`Gate-SR15-04-A`, `Gate-SR15-04-B`, `Gate-SR15-04-C`).
2. Claim independent 1-to-1 Work Item `AID-2027-140` via `scripts/ci/claim_work_item.py` and register `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md` (with `## AI-visible output`). Zero changes to `crates/**` or `14-ai-development/work-items/INDEX.md`.
3. Pass all 4 local governance and documentation validation suites with zero failures and zero violations before pushing and opening PR against `release/2026-12-10`.
