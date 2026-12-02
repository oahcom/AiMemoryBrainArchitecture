# AID-2026-944 Prompt Snapshot (v1)

Remediate Issue #2180 under Owner Ruling O-6 (DECIDED):

1. Update `ARCHITECTURE_ROADMAP.md` Section 3:
   - Assign `crates/memory-runtime` to `brain-context` (Runtime & Retrieval) (`Source: Owner Ruling 2026-12-01 §1; Owner Ruling O-6`).
   - Update `All 13 physical Crates` -> `All 14 physical Crates`.
   - Declare DDL ownership strictly restricted to `crates/memory-storage-sqlite` and `crates/memory-event-store-sqlite`; `crates/memory-runtime` owns runtime retrieval contracts only and holds no DDL.
2. Add `scripts/ci/test_roadmap_crate_topology.py` verifying `Cargo.toml` resolves to 14 physical crates and `ARCHITECTURE_ROADMAP.md` Section 3 covers all 14 crates and the DDL ownership boundary.
