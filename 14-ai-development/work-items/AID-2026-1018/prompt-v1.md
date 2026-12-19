# Authoring Prompt Snapshot — AID-2026-1018 (Issue #3220 / PR #3437)

## Role & Scope
Author the pure-architecture D/I Authority Proof Envelope and Key Rotation Contract for Issue #3220 (atomic split from PR #3243, Track A1) in `oahcom/AiMemoryBrainArchitecture`.

## Allowed Paths
- `09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md`
- `09-security-governance/principal-actor-and-authorization-contract.md`
- `09-security-governance/scope-and-revocation-policy.md`
- `docs/en/09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md`
- `docs/en/09-security-governance/principal-actor-and-authorization-contract.md`
- `docs/en/09-security-governance/scope-and-revocation-policy.md`
- `docs/zh-CN/09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md`
- `docs/zh-CN/09-security-governance/principal-actor-and-authorization-contract.md`
- `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md`

## Hard Boundaries
- Pure architecture only: zero Rust source path/line bindings (`crates/**`, `*.rs`, `Cargo.*`) and zero physical storage/runtime primitives.
- Synchronize canonical root, English mirror (`docs/en/`), and Simplified Chinese mirror (`docs/zh-CN/`) with exact 40-char `Source revision` / `源版本` blob SHAs and 1:1 RFC 2119 parity.
- Align JWS protected header with canonical envelope, expand deterministic vectors V1-V14, synchronize canonical key-grace replay-only ruling, and harden nonce/time bounds.
- Do not touch `crates/**`, `*.rs`, `Cargo.*`, or `14-ai-development/work-items/INDEX.md`.
