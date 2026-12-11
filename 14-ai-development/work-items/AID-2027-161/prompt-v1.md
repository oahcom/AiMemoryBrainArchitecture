Complete the compliant 1-to-1 Work Item 3-piece bundle for oahcom/AiMemoryBrainArchitecture PR #3110 (Issue #3043: guard Rust workflows and crate-topology tests for workspace retirement) targeting release/2026-12-11:

1. Sync PR #3110 (arch/3043-stage2-workflow-topology-decouple) cleanly with latest origin/release/2026-12-11 in an isolated worktree without modifying crates/** or 14-ai-development/work-items/INDEX.md.
2. Claim an independent 1-to-1 Work Item ID via scripts/ci/claim_work_item.py (AID-2027-161) bound to PR #3110 and add its 3-file bundle:
   - 14-ai-development/work-items/AID-2027-161/manifest.yaml
   - 14-ai-development/work-items/AID-2027-161/prompt-v1.md
   - 14-ai-development/work-items/AID-2027-161/session-evidence.md
3. Preserve the exact 3 workflow/test guard files (.github/workflows/api-golden-refresh.yml, .github/workflows/bench.yml, scripts/ci/test_roadmap_crate_topology.py), update the PR #3110 body with explicit per-line changed paths and AID-2027-161 session evidence bindings, and verify check_work_item_documentation_links.py --tree HEAD passes with 0 violations on AID-2027-161.
