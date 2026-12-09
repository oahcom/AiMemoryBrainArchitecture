Role: GOV-DOC-002 approved-status provenance cleanup and companion governance remediation for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3039 / Work Item AID-2027-107):
1. Retire all 113 GOV-DOC-002 blocking APPROVED_WITHOUT_PROVENANCE items (12 NEW + 101 CHANGED) to `Under-Review`, including retiring the 4 Issue #3107 files (`14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.{en,zh-CN}.md` and `14-ai-development/prompts/global/chatgpt-session-contract-v2.{en,zh-CN}.md`) to `Under-Review` with `approval_applicability: "Not-Applicable-To-Current-Version"` and zero AI-forged `APR-*` records (strictly adhering to #2633 C22).
2. Absorb companion changes cleanly:
   - #3055 DM-14 narrow historical-archive status-retirement exemption (`00-governance/architecture-document-management-policy.md`, `scripts/check_document_management.py`, `scripts/test_check_document_management.py`);
   - #3054 test assertion update in `scripts/test_check_document_management.py` (`"Approved"` -> `"Under-Review"`);
   - #3051 `.governance/supersession-index.json` regeneration (`python3 scripts/supersession_index.py --write`);
   - Bilingual mirror parity sync for `docs/{en,zh-CN}/09-security-governance/principal-actor-and-authorization-contract.md`.
3. Register authoritative Work Item `AID-2027-107` via `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md` (A authority `refs/heads/aid-claims/AID-2027-107` + B ledger projection `refs/heads/work-item-claims`), with zero Rust touches (`crates/**`, `*.rs`, `Cargo.*`) and zero unauthorized merges.
