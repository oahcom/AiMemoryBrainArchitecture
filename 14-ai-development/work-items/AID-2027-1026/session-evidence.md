# Session Evidence — AID-2027-1026

- Work item: `AID-2027-1026`
- Related issue(s): #1868 (`LEGACY_UNDECLARED | N/A`)
- Implementing AI session: `96aab6ee-cc48-4fe1-98ea-e3e2c9dd431a`
- Prompt file: `14-ai-development/work-items/AID-2027-1026/prompt-v1.md`
- Prompt SHA-256: `849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`
- Prompt bytes: `699`

## Summary of Changes
- Appended exact `(AID-2027-1054, 6981b9e68e08f44008cd4b823d2a2f4e0d14cde4)` pin to `scripts/ci/baselines/aid-claim-orphan-refs.txt`.
- Added fail-closed unit test in `scripts/ci/test_work_item_uniqueness.py` confirming exact-SHA pin passes and any different SHA fails closed with `CLAIM_INVALID`.

## Verification
- `python3 -m unittest scripts/ci/test_work_item_uniqueness.py`
- `python3 scripts/ci/check_work_item_uniqueness.py`
- `python3 scripts/ci/check_repository_hygiene.py`
- `python3 scripts/ci/check_bilingual_docs.py`
- `python3 scripts/ci/check_source_revision_pointers.py`
- `python3 scripts/ci/pure_arch_guard.py`
- `python3 scripts/ci/check_session_identity.py --preflight`

## Addendum — AID-2027-1066 Exact-SHA Pin & Production Baseline Assertion (R1 P1)
- Preserved `14-ai-development/work-items/AID-2027-1026/prompt-v1.md` verbatim (SHA-256 `849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes).
- Pinned second ruleset-28372909 immutable orphan claim ref `(AID-2027-1066, c72d25639571977d978ce85e9683b10e2ee5b4bd)` in `scripts/ci/baselines/aid-claim-orphan-refs.txt` (blob `cd445bdc279284521fc142c822a9acd158887a88`).
- Added `test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed` and `test_production_orphan_baseline_pins_aid_2027_1054_and_1066` in `scripts/ci/test_work_item_uniqueness.py` (blob `04085aabdf1fb804e8638dcf2506278947415efe`).
- Verified locally: `OrphanClaimRefBaselineTests`, `check_test_reachability.py`, `check_repository_hygiene.py`, `check_work_item_manifest_schema.py`, `check_work_item_placeholders.py`, and `scripts.governance.session_evidence.validate` all `RC=0`.
