Author and remediate the standalone zero-collision Pure-Arch governance contract for Issue #3105 (CF-001, CF-002, CF-003, CF-004, CF-015) targeting release/2026-12-10:
1. Maintain 00-governance/canonical-path-map-and-bilingual-parity-contract.md as the single authoritative English root document (6 headings, MUST=2) with 1:1:1 heading tree and RFC 2119 parity across docs/en/ and docs/zh-CN/ mirrors.
2. Pin Source revision / 源版本 and last_verification_note in both mirrors to the exact root blob SHA.
3. Register AID-2027-186 provenance bundle (manifest.yaml, prompt-v1.md, session-evidence.md) with pull_request: 3520 and legacy umbrella #1865 without modifying crates/** or introducing new canonical invariants.
