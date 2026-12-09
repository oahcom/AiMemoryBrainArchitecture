Split the exact-path CI hygiene allowlist change for `01-system-architecture/schemas/brain-bench-manifest.schema.json` out of PR #3211 (Issue #3202) into a dedicated minimal prerequisite PR against `release/2026-12-09` (Issue #3215 / AID-2027-090):

1. Base cleanly on latest `origin/release/2026-12-09` (`fc98208317c30dc2e1416e36141fbbb6b414864f`).
2. Add `BRAIN_BENCH_MANIFEST_SCHEMA_RE` (`01-system-architecture/schemas/brain-bench-manifest.schema.json`) and admit it in `is_allowed_new_path` in `scripts/ci/check_repository_hygiene.py`.
3. Register compliant work-item files under `14-ai-development/work-items/AID-2027-090/` using bare UUID `6b161711-fc50-83ec-8ed3-7d4c2155b9cc` and real existing bilingual documentation pair outside `work-items/` (`14-ai-development/ci-gates-and-ratchets.en.md` and `14-ai-development/ci-gates-and-ratchets.zh-CN.md`).
4. Do not touch `crates/**`, `14-ai-development/work-items/INDEX.md`, architecture specifications, or branch protection.
5. Pass all local CI and governance validators before pushing and opening the PR.
