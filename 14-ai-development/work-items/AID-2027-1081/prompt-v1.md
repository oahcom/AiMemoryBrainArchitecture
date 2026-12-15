Execute follow-up doc-reference update split from PR #3982 for issue #3323 on branch docs/issue-3323-bmcp-validator-doc-refs targeting release/2026-12-12 using work-item AID-2027-1081 (Depends on #3982).
Deliver Pure-Arch documentation-only changes (8 files total, zero crates/**):
1. Update legacy provider_outcome validator references to 08-bmcp-protocol/validators/canonical_validator.py across 08-bmcp-protocol/historical-schema-retirement-and-validator-governance.md (and docs/{en,zh-CN} mirrors) and docs/{en,zh-CN}/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md.
2. Align the canonical_validator.py Blob SHA in docs/{en,zh-CN}/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md to 0e829b510cfbcecbcd2ec761806b00578047e933 from PR #3982.
3. Register AID-2027-1081 work-item bundle bound to PR #4011 and issue #3323, verify all local governance gates, and push.
