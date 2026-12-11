# Session Evidence — AID-2027-1026

- Work item: `AID-2027-1026`
- Related issue(s): #1868 (`LEGACY_UNDECLARED | N/A`)
implementing_ai_session: 96aab6ee-cc48-4fe1-98ea-e3e2c9dd431a
- Prompt file: `14-ai-development/work-items/AID-2027-1026/prompt-v1.md`
- Prompt SHA-256: `849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`
- Prompt bytes: `699`

## Session role / use case
Worker session for PR #3989 (`AID-2027-1026`) pinning ruleset-28372909 immutable orphan claim refs `AID-2027-1054` and `AID-2027-1066` to their exact observed tip SHAs in `scripts/ci/baselines/aid-claim-orphan-refs.txt` and adding fail-closed and production-baseline unit tests in `scripts/ci/test_work_item_uniqueness.py`.

## Actual AI input
```markdown
# Prompt v1 — Pin Immutable Orphan Claim Ref AID-2027-1054

Pin the immutable orphan claim ref `refs/heads/aid-claims/AID-2027-1054` (locked under ruleset 28372909, tip `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`, carrying neither `records/` nor `attestations/`) in `scripts/ci/baselines/aid-claim-orphan-refs.txt` using an exact 40-character SHA pin.

Add a unit test in `scripts/ci/test_work_item_uniqueness.py` verifying that an exact-SHA pin passes while any different SHA on `AID-2027-1054` still fails closed with `CLAIM_INVALID`.

Constraints:
- Target `release/2026-12-12`.
- Do not modify `crates/**`.
- Preserve invariants 1 through 24 only and fail-closed claim uniqueness verification.
```

## AI-visible output
- Appended exact `(AID-2027-1054, 6981b9e68e08f44008cd4b823d2a2f4e0d14cde4)` and `(AID-2027-1066, c72d25639571977d978ce85e9683b10e2ee5b4bd)` pins to `scripts/ci/baselines/aid-claim-orphan-refs.txt` (blob `cd445bdc279284521fc142c822a9acd158887a88`).
- Added `test_aid_2027_1054_exact_sha_pin_passes_and_wrong_sha_fails_closed`, `test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed`, and `test_production_orphan_baseline_pins_aid_2027_1054_and_1066` to `scripts/ci/test_work_item_uniqueness.py` (blob `04085aabdf1fb804e8638dcf2506278947415efe`).
- Preserved `14-ai-development/work-items/AID-2027-1026/prompt-v1.md` verbatim (`849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes).

## Verification
- `PYTHONPATH=scripts/ci python3 -m unittest scripts/ci/test_work_item_uniqueness.py -v`
- `python3 scripts/ci/check_session_identity.py --preflight --base-ref origin/release/2026-12-12`
- `python3 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`
- `python3 scripts/ci/check_repository_hygiene.py --base <merge-base> --head HEAD`
- `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC="2026-12-01T00:00:00Z" PR_NUMBER=3989 python3 -m scripts.governance.session_evidence.validate`
