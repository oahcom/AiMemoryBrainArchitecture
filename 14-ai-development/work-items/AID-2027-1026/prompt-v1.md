# Prompt v1 — Pin Immutable Orphan Claim Ref AID-2027-1054

Pin the immutable orphan claim ref `refs/heads/aid-claims/AID-2027-1054` (locked under ruleset 28372909, tip `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`, carrying neither `records/` nor `attestations/`) in `scripts/ci/baselines/aid-claim-orphan-refs.txt` using an exact 40-character SHA pin.

Add a unit test in `scripts/ci/test_work_item_uniqueness.py` verifying that an exact-SHA pin passes while any different SHA on `AID-2027-1054` still fails closed with `CLAIM_INVALID`.

Constraints:
- Target `release/2026-12-12`.
- Do not modify `crates/**`.
- Preserve invariants 1 through 24 only and fail-closed claim uniqueness verification.
