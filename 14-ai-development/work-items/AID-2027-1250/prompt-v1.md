Combine PR #4073 (ci/compress-workflows-wave2-dual-emit) and AMBA Pure-Architecture De-Rust (chore/de-rust-pure-arch, GATE-GOV-RT-01) into one unified PR (#4073) targeting release/2026-12-13 under Work Item AID-2027-1250 and tracking Issue #4114 (continuing #4063).

Requirements:
1. Merge chore/de-rust-pure-arch cleanly into ci/compress-workflows-wave2-dual-emit, preserving Wave 2-A workflow compression (ci-docs-protocol-hygiene.yml, ci_segment_lib.sh, fail-closed dynamic required-context loading in serial_automerge_engine.py, gates.yml aggregate verdict) and all De-Rust pure-architecture removals/alignments (crates/, benchmarks/, Cargo.toml, Cargo.lock, pure-Rust workflows and scripts, 3 non-Rust required checks in PR-GOVERNANCE-001.md and main-required-contexts.json).
2. Replace AID-2027-1232 with claimed work item AID-2027-1250 (manifest.yaml, prompt-v1.md, session-evidence.md), updating 14-ai-development/work-items/INDEX.md and 00-governance/registry-migration/inventory.yaml.
3. Create one fresh unedited tracking Issue (#4114) and bind it in AID-2027-1250 evidence and PR #4073 body before pushing.
4. Fix dangling markdown links to removed benchmarks/req02/ files in docs/{en,zh-CN}/13-engineering-decisions/req02-fts5-vs-like-benchmark.md and remove stale baseline entry in scripts/ci/baselines/dangling-markdown-refs.txt.
5. Run full local verification suite, push to PR #4073, verify cloud CI checks, and run aimba-release-train preflight checks (do not merge PR #4073).
