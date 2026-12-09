Role: Domain-model specification authoring and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3197 / PR #3210 / Work Item AID-2027-084):
1. Converge the normative epistemic and temporal semantics contract across `02-domain-model/epistemic-and-temporal-semantics.md` and its `docs/en/` and `docs/zh-CN/` bilingual mirrors: GRADE four-level `strength_tier` enum (`HIGH | MODERATE | LOW | INSUFFICIENT`) without duplicate `EvidenceAssessment.role`, normalized four-endpoint `TimeValue` and symbolic `evaluate_temporal_overlap`, irreversible `Retracted` with append-only `ReinstatementLink` (`OWNER-DECISION-FACT-RETRACTION-001`), four-axis `ConfidenceRecord` calibration contract, and CI gates `GATE-EPI-01..03`.
2. Synchronize the bilingual `Source revision` / `源版本` blob SHA pointer (`601213f4d6b4c81f66654a4c682653e775d9d9ed`).
3. Register authoritative Work Item `AID-2027-084` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) and synchronize `14-ai-development/work-items/INDEX.md` with zero changes to `crates/**`.
