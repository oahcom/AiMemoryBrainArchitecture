# Prompt v2 — Scope Expansion & Governance Remediation for PR #3989 (AID-2027-1026)

Retain the original Prompt v1 scope for `refs/heads/aid-claims/AID-2027-1054` (tip `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) and expand PR #3989 to also pin the second immutable orphan claim ref `refs/heads/aid-claims/AID-2027-1066` (locked under ruleset 28372909, tip `c72d25639571977d978ce85e9683b10e2ee5b4bd`, carrying neither `records/` nor `attestations/`) in `scripts/ci/baselines/aid-claim-orphan-refs.txt` using exact 40-character SHA pins.

Add deterministic unit tests in `scripts/ci/test_work_item_uniqueness.py` verifying that exact-SHA pins pass while any different SHA on `AID-2027-1054` or `AID-2027-1066` fails closed with `CLAIM_INVALID`, and asserting that the live production baseline pins both exact SHAs.

Remediation requirements:
- Fix `Session identity preflight` by declaring the exact standalone line `implementing_ai_session: 96aab6ee-cc48-4fe1-98ea-e3e2c9dd431a` in `session-evidence.md`.
- Remove unrelated `#1868` references from `manifest.yaml`, `session-evidence.md`, and the PR #3989 body (`issue_refs: []` / `Related issue(s): NONE` under `no-issue-required`).
- Preserve `prompt-v1.md` verbatim (`849830cc817323c3ef5543d99bc801805a37ed697f8b9e50c954b2e4992b981c`, 699 bytes) and record this scope expansion as `prompt-v2.md`.
- Target `release/2026-12-12`; zero edits to `crates/**` or `14-ai-development/work-items/INDEX.md`.
