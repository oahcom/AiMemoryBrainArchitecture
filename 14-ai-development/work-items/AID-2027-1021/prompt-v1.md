# Prompt Snapshot — AID-2027-1018 (Issue #3119)

Objective: Close the remaining pure-architecture contract gap for Issue #3119 (`[P0][Pure-Arch] Close B/E/H/I idempotency namespace SSOT (04 normative / 08 informative sync) and receipt verification ordering`) on `release/2026-12-11` (`5a90c237461a029f376342a98040eaf6b5ee104d`).

Scope:
- Converge `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (sole Normative SSOT) and its bilingual mirrors (`docs/en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`, `docs/zh-CN/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`) with:
  1. 6-field `HIdempotencyIdentity` B/E/H/I mapping table and `h2e-op:v2:` Event Store projection;
  2. Strict 4-stage serial pre-ledger execution order (Stages 1-3 zero ledger writes);
  3. 22..128-byte `[A-Za-z0-9._-]` CSPRNG >=128-bit entropy key threshold and legacy 16..21-byte fail-closed boundary;
  4. Layer-09 `crypto_profile_id` and `ACTIVE`/`RETIRING`(`GRACE`)/`RETIRED`/`REVOKED` verification matrix aligned with #2915/#3220;
  5. `aimba:idempotency-request-digest:v1` covered/excluded field inventory, H/E dual-coordinate retention reconciliation, and post-Forget `FORGOTTEN_TOMBSTONE` precedence aligned with #3120;
  6. Machine-checkable `N-01`..`N-08` fail-closed negative vectors and closure of `OPEN`/`pending` markers at `04:292` / `OPEN-REC-02` / `OPEN-REC-03`.
- Zero edits to `crates/**`, `scripts/ci/**`, `.github/workflows/**`, `08-bmcp-protocol/**`, `09-security-governance/**`, or any files touched by PR #3930 / #3918 / #3944 / #3945.
