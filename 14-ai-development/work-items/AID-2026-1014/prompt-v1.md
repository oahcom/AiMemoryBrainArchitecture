# AID-2026-1014 Execution Prompt Snapshot (v1)

Upgrade Owner A–I session prompts (`v2`/`v3`) under the version-immutability rule, prepend Global ChatGPT Session Contract v2 in `scripts/ci/release_approval.py`, update `scripts/ci/generate_baseline_digest.py`, add `.ai/BASELINE_PROMPT.md` with its `GOV-DOC-001` / `GOV-DOC-002` exclusion registration, and resolve the dangling `AID-2026-1013` prompt sentinel following the `AID-2026-261` precedent.

## Constraints
- Never merge directly into `main`; submit PR #2799 on `feat/release-train-owner-prompts-v2-v3` for daily 22:00 CST release-train promotion.
- Leave all historical Owner `v1`/`v2` prompt files untouched and immutable.
- Keep all 9 new Owner prompt headers marked `PROPOSED — becomes ACTIVE upon release-train promotion to main; prior version remains immutable`.
- Pass all 6 Required Contexts, `Session Evidence`, `Repository hygiene (hard gate)`, and 2/2 independent cold-start ChatGPT reviews before applying `ready-for-release`.
