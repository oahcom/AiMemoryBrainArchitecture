PR #3972 (Issue #477) convergence on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-12:

1. Replace naive substring matching of "BILINGUAL-MANIFEST: COMPLETE" in scripts/check_bilingual_docs.py with line-anchored parse_complete_manifest(body), enforcing concrete non-placeholder "- Semantic parity reviewed by:" and "- Pairs covered:" attribution lines and rejecting duplicates, prose/negation mentions, unfilled template lines, and compound placeholders.
2. Add end-to-end regression tests in scripts/test_check_bilingual_docs.py (CompleteManifestDeclarationTests).
3. Codify the §6 structural-only manifest rule and mandatory attribution fields in .github/PULL_REQUEST_TEMPLATE.md and 14-ai-development/PR-GOVERNANCE-001.md.
4. Repair stale §9 test/dependency claims in docs/en/04-memory-compiler/compiler-stage-contract.md and docs/zh-CN/04-memory-compiler/compiler-stage-contract.md to match live crates/memory-compiler/Cargo.toml, and add GOV-DOC-002 frontmatter to both mirrors.
5. Rebase onto origin/release/2026-12-12 (c72d25639571977d978ce85e9683b10e2ee5b4bd), claim 1-to-1 Work Item AID-2027-1067, add the 3-file Work Item bundle, and preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
