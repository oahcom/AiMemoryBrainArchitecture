# Execution Prompt Snapshot (`AID-2027-1023` / Issue `#3334`)

Implement `SEC12-06` (`#3334`) on `origin/release/2026-12-12`:
1. Add `trusted-roots/approval-signers.json` and `scripts/ci/check_approval_dsse.py` (+ unit tests) for offline DSSE/in-toto/Sigstore v2 APR verification while preserving zero historical mutation on `APR-2026-0001..0043.yaml`.
2. Add `scripts/ci/check_cve_redteam_gate.py` (+ unit tests) and `.github/workflows/security-redteam-gate.yml` covering all 9 `RT-CVE-*` vectors.
3. Update `09-security-governance/threat-model-and-adversarial-test-plan.md` (+ `docs/{en,zh-CN}/`) and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (+ `.en.md`) with bilingual parity.
