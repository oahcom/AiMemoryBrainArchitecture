# Prompt Snapshot — AID-2027-1223 (Issue #3119)

Objective: Close the remaining pure-architecture contract gap for Issue #3119 (`[P0][Pure-Arch] Close B/E/H/I idempotency namespace SSOT and receipt verification ordering`) on `release/2026-12-12` (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`), aligned with Owner ruling `#3324` (`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` `Normative` §3.1 & §3.5 as sole authoritative owner of the 6-field `HIdempotencyIdentity`).

Scope:
- Converge `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (normatively aligned with Layer-08 §3.5 Owner ruling `#3324`) and its bilingual mirrors (`docs/en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`, `docs/zh-CN/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`) with:
  1. 6-field `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` B/E/H/I mapping table and `h2e-op:v2:` Event Store projection;
  2. Strict 4-stage serial pre-ledger execution order (Stages 1-3 zero ledger writes);
  3. 22..128-byte `[A-Za-z0-9._-]` CSPRNG >=128-bit entropy key threshold and legacy 16..21-byte fail-closed boundary;
  4. Layer-09 `crypto_profile_id` and `ACTIVE`/`GRACE` (verify-only in `LIVE_CREDENTIAL`, new signing forbidden)/`RETIRED`/`REVOKED` verification matrix aligned with `#2915`/`#3220`/`#3324`;
  5. `aimba:idempotency-request-digest:v1` covered/excluded field inventory, H/E dual-coordinate retention reconciliation, and post-Forget keyed `HMAC-SHA256` `tombstone_lookup_token` / `FORGOTTEN_TOMBSTONE` precedence aligned with `#3120`/`#3324`;
  6. Machine-checkable `N-01`..`N-09` fail-closed negative vectors and closure of `OPEN`/`pending` markers at `04:292` / `OPEN-REC-02` / `OPEN-REC-03`.
- Zero edits to `crates/**`, `scripts/ci/**`, `.github/workflows/**`, `08-bmcp-protocol/**`, `09-security-governance/**`, or any files touched by PR #3930 / #3918 / #3944 / #3945.
