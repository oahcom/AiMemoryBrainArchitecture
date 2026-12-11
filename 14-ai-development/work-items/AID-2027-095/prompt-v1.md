# AID-2027-095 Task Prompt Snapshot (PR #3231 / Closes #3152)

Author the trilingual business architecture security contract for Issue #3152
(Refs #1873, #1872; related #3145, #3100, #3104) based on `origin/release/2026-12-09`:
- `08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md`
- `docs/en/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md`
- `docs/zh-CN/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md`

Constraints:
- Freeze stateless MCP 2026-07-28 AEAD Handle (`mbh1`), multi-hop attenuating capability token (IETF AAT / Eclipse Biscuit v3.3) x Cedar dual-engine gate, A2ABreak 11-vulnerability immunity matrix, and MCP 2026-07-28 to A2A v1.0.0 boundary mapping.
- Do not modify existing `08-bmcp-protocol/`, `09-security-governance/`, `INDEX.md`, CI scripts, or `crates/**`; keep total PR net additions <= 480 lines.
- Record bare UUID session `6b161711-fc50-83ec-8ed3-7d4c2155b9cc` and pass all 7 local validators plus remote CI.
