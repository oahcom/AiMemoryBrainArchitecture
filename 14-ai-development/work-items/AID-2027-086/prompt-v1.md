Role: Architecture evaluation-contract authoring and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3202 / PR #3211 / Work Item AID-2027-086):
1. Close the architecture evaluation contract for QA-01, QA-04, QA-06, and invariant I-22 across `01-system-architecture/system-quality-attributes.md` and its `docs/en/` and `docs/zh-CN/` bilingual mirrors, defining public benchmarks, six deterministic `AIMBA-AF` adversarial suites (`AF-01..AF-06`, binding `AF-04 -> GATE-COMP-01` and `AF-05 -> I-20`), cross-family multi-judge adjudication, statistical validity / `B0..B4` ablations, and non-compensable release-blocking gates `G-01..G-06`.
2. Add `01-system-architecture/schemas/brain-bench-manifest.schema.json` with exact-path admission in `scripts/ci/check_repository_hygiene.py` and re-pin `14-ai-development/work-items/AID-2026-345/carrier-data.yaml` line citations.
3. Register authoritative Work Item `AID-2027-086` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) and synchronize `14-ai-development/work-items/INDEX.md` with zero changes to `crates/**`.
