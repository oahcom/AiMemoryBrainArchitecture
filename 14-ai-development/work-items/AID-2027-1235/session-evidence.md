# Session Evidence — AID-2027-1235 (Issue #1873)

- **Work Item ID**: `AID-2027-1235`
- **Related Issue**: `#1873` (`[protocol-baseline][P0] Umbrella: BMCP Protocol Canonical Baseline & Conformance`)
- **Base Branch / Commit**: `release/2026-12-13` (`32d2f0ca9365a3abc4030162829d4c4bade65dab`)
- **AI-assisted work**: `YES`
- **Implementing AI Session**: `NOT_EXPOSED_BY_PLATFORM`
- **Prompt Snapshot**: `14-ai-development/work-items/AID-2027-1235/prompt-v1.md` (`sha256=ffeabaa1d2c0878bf25f5386153c240c8d66bb0aaa45a9f6978b414ab8db0fce`, `bytes=1071`, `blob=25b6e52124f5d1a2c14acf31350f82a2c6b24020`)

## Verification & Pure-Architecture Compliance
- Verified via paginated REST across all 67 Open PRs that `#1873`, `#1871`, and `#3908` had `0` Open PR coverage.
- Reconciled the residual conflicting row in `08-bmcp-protocol/protocol-index.md` (`Formal 1.2.17 canonical-current declaration | Candidate ratification remains pending...`) to align with `BMCP-1.2.17-BASELINE-STATUS-01` and `docs/en/08-bmcp-protocol/protocol-index.md`, while preserving `canonical_current_declaration = NOT_DECLARED` and zero archival of prior versions.
- Added bilingual convergence & ratification exit ledger (`08-bmcp-protocol/bmcp-umbrella-1873-convergence-and-ratification-ledger.md` and `.en.md`) and wired pointers in `08-bmcp-protocol/protocol-index.md` and its `docs/en/` and `docs/zh-CN/` mirrors.
- Verified `08-bmcp-protocol/scripts/check_protocol_index.py` (`PASS`), `pure_arch_policy.is_forbidden_path`, `check_repository_hygiene.py`, `check_work_item_manifest_schema.py`, `check_manifest_base_pointers.py`, and `check_work_item_placeholders.py`.
