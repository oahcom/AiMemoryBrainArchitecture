# Session Evidence — AID-2027-1026

- Work item: `AID-2027-1026`
- Related issue(s): NONE (`no-issue-required`)
implementing_ai_session: 96aab6ee-cc48-4fe1-98ea-e3e2c9dd431a
- Prompt v1 (initial scope — AID-2027-1054): `14-ai-development/work-items/AID-2027-1026/prompt-v1.md` (`849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes, preserved verbatim)
- Prompt v2 (expanded scope — AID-2027-1054 + AID-2027-1066 + governance remediation): `14-ai-development/work-items/AID-2027-1026/prompt-v2.md` (`edd6bce021535d8c1722ae1b63f93d29cd56a63e02b1144789a0cf93fac93273`, 1451 bytes)

## Session role / use case
Worker session for PR #3989 (`AID-2027-1026`) pinning ruleset-28372909 immutable orphan claim refs `AID-2027-1054` and `AID-2027-1066` to their exact observed tip SHAs in `scripts/ci/baselines/aid-claim-orphan-refs.txt` and adding fail-closed and production-baseline unit tests in `scripts/ci/test_work_item_uniqueness.py`.

## Actual AI input
**Prompt v1 (initial scope — preserved verbatim):**

```markdown
# Prompt v1 — Pin Immutable Orphan Claim Ref AID-2027-1054

Pin the immutable orphan claim ref `refs/heads/aid-claims/AID-2027-1054` (locked under ruleset 28372909, tip `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`, carrying neither `records/` nor `attestations/`) in `scripts/ci/baselines/aid-claim-orphan-refs.txt` using an exact 40-character SHA pin.

Add a unit test in `scripts/ci/test_work_item_uniqueness.py` verifying that an exact-SHA pin passes while any different SHA on `AID-2027-1054` still fails closed with `CLAIM_INVALID`.

Constraints:
- Target `release/2026-12-12`.
- Do not modify `crates/**`.
- Preserve invariants 1 through 24 only and fail-closed claim uniqueness verification.
```

**Prompt v2 (scope expansion to AID-2027-1066 & governance remediation):**

```markdown
# Prompt v2 — Scope Expansion & Governance Remediation for PR #3989 (AID-2027-1026)

Retain the original Prompt v1 scope for `refs/heads/aid-claims/AID-2027-1054` (tip `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) and expand PR #3989 to also pin the second immutable orphan claim ref `refs/heads/aid-claims/AID-2027-1066` (locked under ruleset 28372909, tip `c72d25639571977d978ce85e9683b10e2ee5b4bd`, carrying neither `records/` nor `attestations/`) in `scripts/ci/baselines/aid-claim-orphan-refs.txt` using exact 40-character SHA pins.

Add deterministic unit tests in `scripts/ci/test_work_item_uniqueness.py` verifying that exact-SHA pins pass while any different SHA on `AID-2027-1054` or `AID-2027-1066` fails closed with `CLAIM_INVALID`, and asserting that the live production baseline pins both exact SHAs.

Remediation requirements:
- Fix `Session identity preflight` by declaring the exact standalone line `implementing_ai_session: 96aab6ee-cc48-4fe1-98ea-e3e2c9dd431a` in `session-evidence.md`.
- Remove unrelated `#1868` references from `manifest.yaml`, `session-evidence.md`, and the PR #3989 body (`issue_refs: []` / `Related issue(s): NONE` under `no-issue-required`).
- Preserve `prompt-v1.md` verbatim (`849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes) and record this scope expansion as `prompt-v2.md`.
- Target `release/2026-12-12`; zero edits to `crates/**` or `14-ai-development/work-items/INDEX.md`.
```

## AI-visible output
- Appended exact `(AID-2027-1054, 6981b9e68e08f44008cd4b823d2a2f4e0d14cde4)` and `(AID-2027-1066, c72d25639571977d978ce85e9683b10e2ee5b4bd)` pins to `scripts/ci/baselines/aid-claim-orphan-refs.txt` (blob `cd445bdc279284521fc142c822a9acd158887a88`).
- Added `test_aid_2027_1054_exact_sha_pin_passes_and_wrong_sha_fails_closed`, `test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed`, and `test_production_orphan_baseline_pins_aid_2027_1054_and_1066` to `scripts/ci/test_work_item_uniqueness.py` (blob `04085aabdf1fb804e8638dcf2506278947415efe`).
- Preserved `14-ai-development/work-items/AID-2027-1026/prompt-v1.md` verbatim (`849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes) and added `14-ai-development/work-items/AID-2027-1026/prompt-v2.md` (`edd6bce021535d8c1722ae1b63f93d29cd56a63e02b1144789a0cf93fac93273`, 1451 bytes) documenting the scope expansion to `AID-2027-1066` and governance remediation.

## Verification
- `PYTHONPATH=scripts/ci python3 -m unittest test_work_item_uniqueness.OrphanClaimRefBaselineTests -v`
- `python3 scripts/ci/check_session_identity.py --preflight --base-ref origin/release/2026-12-12`
- `python3 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`
- `python3 scripts/ci/check_work_item_registry.py --tree HEAD --root .`
- `python3 scripts/ci/check_work_item_placeholders.py`
- `python3 scripts/ci/check_manifest_base_pointers.py --commit HEAD`
- `python3 scripts/ci/check_test_reachability.py`
- `python3 scripts/ci/check_repository_hygiene.py --base f94672bc821368861de3e97bbacef293c9b67efd --head HEAD`
