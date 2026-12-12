# Executed Prompt Snapshot — AID-2027-1071 (PR #3971)

- Work Item ID: `AID-2027-1071`
- Pull Request: `#3971`
- Related Issue(s): #1868 (cross-referenced: #3223, #3120, #3884)
- Base Branch: `release/2026-12-12` (`b215d378f9b45cf82b0e633b2b93dbe2ce55b84c`)

## Objective

Align PR `#3971` (Owner B/D/E/H 4-item Stage-1 P1 remediation) onto `release/2026-12-12` across canonical documents and `docs/en/` and `docs/zh-CN/` mirrors without modifying `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` or frozen `DM-14` historical-archive files, and register `AID-2027-1071` work-item provenance and session evidence:

1. **Owner B (Domain Model)**: Register canonical SemVer relationship `aimba.core.rel/supersedes_retraction` (`1.0.0`, range `>=1.0.0, <2.0.0`) in `02-domain-model/relationships-and-provenance.md` §2.1 and align `02-domain-model/epistemic-and-temporal-semantics.md` and `02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md` (+ EN/ZH mirrors).
2. **Owner D (Memory Brain)**: Add bilateral D/I Tombstone field-authority mapping in `03-memory-brain/canonical-memory-store.md` §§9, 18 (+ EN/ZH mirrors) per `AID-2026-001`.
3. **Owner E (Memory Compiler — P1-01 DM-14 Compliant)**: Preserve frozen `historical-archive` files `04-memory-compiler/phase-1-event-store-contract.md` and `04-memory-compiler/phase-1-event-store-contract-zh-CN.md` (and legacy mirrors) untouched under `DM-14`; record the authoritative supersession/redirect and `RECEIVED` boundary semantics (envelope schema validation prior to Scope authorization) in active `04-memory-compiler/event-store-contract.md` and `04-memory-compiler/README.md` (+ EN/ZH mirrors and updated `source Blob` pointers).
4. **Owner H (BMCP Protocol)**: Complete `#3223` requirements in `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` (+ EN/ZH mirrors) with registered wire-error/client-response mappings (`-32030`, `-32033`, `-32035`, `-32036` preserving `SIDE_EFFECT_UNKNOWN` `outcome_certainty` per crosswalk §4.2), `brain.sqlite` `fencing_token` serialization boundary, and global lock-order integration.

## Scoped Paths

- `02-domain-model/epistemic-and-temporal-semantics.md`
- `02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`
- `02-domain-model/relationships-and-provenance.md`
- `03-memory-brain/canonical-memory-store.md`
- `04-memory-compiler/README.md`
- `04-memory-compiler/event-store-contract.md`
- `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md`
- `docs/en/02-domain-model/epistemic-and-temporal-semantics.md`
- `docs/en/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`
- `docs/en/02-domain-model/relationships-and-provenance.md`
- `docs/en/03-memory-brain/canonical-memory-store.md`
- `docs/en/04-memory-compiler/README.md`
- `docs/en/04-memory-compiler/event-store-contract.md`
- `docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md`
- `docs/zh-CN/02-domain-model/epistemic-and-temporal-semantics.md`
- `docs/zh-CN/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md`
- `docs/zh-CN/02-domain-model/relationships-and-provenance.md`
- `docs/zh-CN/03-memory-brain/canonical-memory-store.md`
- `docs/zh-CN/04-memory-compiler/README.md`
- `docs/zh-CN/04-memory-compiler/event-store-contract.md`
- `docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md`
- `14-ai-development/work-items/AID-2027-1071/manifest.yaml`
- `14-ai-development/work-items/AID-2027-1071/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-1071/session-evidence.md`
