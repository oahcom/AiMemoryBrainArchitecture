Role: Domain-model specification remediation and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3207 / PR #3208 / Work Item AID-2027-091):
1. Remediate Owner B Batch-6 REJECT on PR #3085 across `02-domain-model/scope-and-permission-model.md` and its `docs/en/` and `docs/zh-CN/` bilingual mirrors by scoping §5.1 strictly to Owner B domain-side Scope binding, Memory ownership, and applicability semantics.
2. Add informative-only cross-reference pointers delegating Principal security identity and fail-closed authorization to Owner I (`09-security-governance/principal-actor-and-authorization-contract.md`) and transport-authenticated caller identity and unauthenticated-caller rejection to Owner H (`08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`) without asserting or upgrading their approval, canonical, or normative metadata status.
3. Replace unilateral authentication-denial rules in §5.1.8 and trailing DECIDED paragraph with domain-binding completeness semantics, remove contradictory cross-owner acceptance OPEN language, and synchronize EN/ZH mirrors and `Source revision` blob pins.
4. Register authoritative Work Item `AID-2027-091` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) with zero changes to `crates/**`.
