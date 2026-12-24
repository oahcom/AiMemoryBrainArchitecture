# Prompt Snapshot (v1) — Issue #4763

Create a clean, standalone, zero-overlap CI unit-test PR targeting `release/2026-12-24` in `oahcom/AiMemoryBrainArchitecture` that adds `scripts/ci/test_pure_arch_policy.py` testing `scripts/ci/pure_arch_policy.py`:

1. Work in an isolated temporary clone on `vm-43-ubuntu` based on fresh `origin/release/2026-12-24` and clean up `/tmp/...` before finishing.
2. Create 1 brand-new GitHub Issue (`#4763`: `test(ci): add unit tests for scripts/ci/pure_arch_policy.py`) and link it with `Refs #4763` and `Related issue(s): #4763` in the commit and PR body.
3. Read `scripts/ci/pure_arch_policy.py` in full and write comprehensive, non-trivial real-behavior unit tests in `scripts/ci/test_pure_arch_policy.py` covering policy constants, allowed and forbidden path classification, normalization, case-insensitivity, boundary cases, and fail-closed input validation without modifying any other existing source or workflow files.
4. Atomically claim `AID-2028-018`, create `14-ai-development/work-items/AID-2028-018/manifest.yaml`, `14-ai-development/work-items/AID-2028-018/prompt-v1.md`, and `14-ai-development/work-items/AID-2028-018/session-evidence.md`, open the PR targeting `release/2026-12-24`, and immediately bind and project `AID-2028-018` to the opened PR number.
5. Verify all local unit tests, manifest/schema/claim/uniqueness checks, PR body path claims, and `git diff --check origin/release/2026-12-24` exit 0.
