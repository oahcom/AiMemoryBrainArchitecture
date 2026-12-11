Execute Batch-154 for reopened P0 issue #3323 on branch fix/issue-3323-bmcp-ssot-conformance targeting release/2026-12-12 using work-item AID-2027-1014.
Deliver Pure-Arch changes (zero crates/**, max 24 invariants I-01..I-24, all .py < 1000 lines):
1. Designate 08-bmcp-protocol/version-release-policy.yaml (v1.1.0) as machine-readable SSOT for 6 lifecycle states with per-artifact sha256, frozen_at_utc, lifecycle_state, and supersession_records triple evidence; update policy rules/checker and version-lifecycle-state-machine.md + bilingual mirrors.
2. Consolidate provider_outcome_validator*.py into 08-bmcp-protocol/validators/canonical_validator.py with --verify-coverage across all 22 message types (32 schemas) + 1.2.17 + breaking-change checks and zero-skip conformance tests.
3. Harden .github/workflows/bmcp-conformance.yml and .github/workflows/gates.yml (release/* push trigger, strict deps, --verify-coverage, zero-skip enforcement).
4. Add UnsupportedProtocolVersionError and PG1-04 delegation token anchor to 08-bmcp-protocol/mcp-transport-and-memory-read-contract.md and .en.md.
5. Register AID-2027-1014 work-item bundle, verify all local gates, push, and open PR targeting release/2026-12-12 with Closes #3323.
