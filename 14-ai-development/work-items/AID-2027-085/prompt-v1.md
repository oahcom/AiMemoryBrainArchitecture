Role: Domain-model specification authoring and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3198 / PR #3209 / Work Item AID-2027-085):
1. Freeze Rejected/Consolidated lifecycle semantics, two-tier relation vocabulary, and exact lineage compaction across `02-domain-model/lifecycle-model.md`, `02-domain-model/relationships-and-provenance.md`, and their `docs/en/` and `docs/zh-CN/` bilingual mirrors.
2. Align `EvidenceStrengthTier` GRADE enum to `HIGH | MODERATE | LOW | INSUFFICIENT` matching `epistemic-and-temporal-semantics.md` §4.1.
3. Re-pin `14-ai-development/work-items/AID-2026-345/carrier-data.yaml` Storage.evidence[1] line reference to line 219 in `lifecycle-model.md`.
4. Register authoritative Work Item `AID-2027-085` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) and synchronize `14-ai-development/work-items/INDEX.md` with zero changes to `crates/**`.
