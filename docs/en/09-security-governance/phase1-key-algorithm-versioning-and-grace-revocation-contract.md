---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-128/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate security contract for Issue #3404; Owner adjudication and runtime verification pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "phase1-key-algorithm-versioning-and-grace-revocation-contract"
    canonical_scope_id: "security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract"
    canonical_scope_keywords:
      - "signing-key-registry"
      - "algorithm-binding"
      - "grace-revocation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md"
---

# Phase 1 Static Signing Key Registry, Algorithm Binding, 7-Step Pre-Signature Validation, and Irreversible Grace-Revocation Contract

- Source: [Normative source specification](../../../09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md)
- Source revision: 7d116c24d7def59e716fd1b316931420f17fba07
- Owner: Owner I (Primary); Owner H (BMCP auth header co-review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3404` (`SEC14-01`); umbrella `#1872`; invariants `I-13`, `I-16`, `I-23`, `I-24`.
- Baseline anchor: `09-security-governance/principal-actor-and-authorization-contract.md` (lines 58, 274, 343, 353).

## 1. Scope and Phase 1 boundary

This contract defines the Phase 1 normative boundary for static signing key registration, single-algorithm binding, deterministic pre-signature validation ordering, bounded grace verification, and irreversible revocation. It does not freeze runtime Rust types, storage engines, or Phase 2 automated KMS/JWKS rotation orchestration (`rust-impl-out-of-scope`).

## 2. `Phase1KeyAlgorithmRegistry` contract

Every Phase 1 verifier MUST load an explicit local static `Phase1KeyAlgorithmRegistry` and MUST NOT perform implicit remote JWKS fetches or dynamic network trust discovery.

| Field | Contract & fail-closed rule |
|---|---|
| `phase_scope` | Fixed enum `"PHASE_1_LOCAL_STATIC"`; any other value MUST be rejected fail-closed. |
| `registry_version` | Authoritative monotonic unsigned integer (`u64`) sequence propagated atomically across registry updates; verifiers MUST validate sequence continuity and authoritative revocation freshness before trusting local `key_state`, and any rollback (`incoming_version < active_version`), sequence mismatch, or stale/unvalidated registry snapshot MUST be rejected fail-closed. |
| `min_key_version` | Global minimum acceptable key version (`u64`); MUST be strictly monotonically non-decreasing across registry updates (`incoming_min_key_version >= active_min_key_version`) to prevent key-version downgrade, and any downgrade attempt or key with `key_version < min_key_version` MUST be rejected fail-closed. |
| `max_grace_window_seconds` | Hard ceiling `<= 604800` (7 days); unbounded or exceeding grace windows MUST NOT be accepted. |
| `keys[].kid` | Strict regex `^[A-Za-z0-9_-]{8,64}$`; `/`, `..`, `?`, `#`, whitespace, and control characters MUST NOT be permitted. |
| `keys[].key_version` | Authoritative registry-entry `u64` version bound 1:1 to `kid` (never sourced from untrusted token claims); missing, malformed, or `< min_key_version` entries MUST be rejected fail-closed. |
| `keys[].bound_alg` | Strict `1 key = 1 bound_alg`; sole Phase 1 allowlist ONLY `{Ed25519, ECDSA-P256-SHA256}` (`Ed25519` default; prior `EdDSA`/`ES256`/`PS256` list **SUPERSEDED** per Issue `#4243` SSOT-2 arbitration). `PS256`, `RS256`, `none`, `MD5`, `SHA-1`, `RSA-PKCS1v15-SHA1`, and `HS256`/`HS384`/`HS512` MUST NOT be allowed. |
| `keys[].forbidden_header_params` | Tokens carrying `jwk`, `jku`, `x5u`, `x5c`, or unrecognized `crit` extensions MUST be rejected immediately. |
| `keys[].key_state` | Sole Phase 1 one-way state machine enum `{ACTIVE, GRACE, RETIRED, REVOKED}` (`ACTIVE -> GRACE -> RETIRED \| REVOKED` and direct `ACTIVE -> REVOKED`; prior aliases `GRACE_VERIFY_ONLY` and `EMERGENCY_REVOKED` **SUPERSEDED** per Issue `#4243` SSOT-2 arbitration). Immediate compromise revocation takes precedence without waiting for grace; terminal states MUST NOT transition backward. |
| `keys[].originator_cutoff_utc` | Frozen upon entering `GRACE` as the offline-historical-replay grace start anchor paired with `grace_window_seconds <= max_grace_window_seconds`; online live protected requests MUST reject `GRACE` fail-closed (`#4243` / `V6`), and offline historical replay tokens with `iat > originator_cutoff_utc` or `now_utc > originator_cutoff_utc + grace_window_seconds` MUST be rejected immediately. |

## 3. Irreversible grace-revocation state machine

1. `ACTIVE` MAY sign new tokens and verify online live tokens (`LIVE_CREDENTIAL`) while `key_version >= min_key_version`, and MAY transition either to `GRACE` (planned rotation) or directly to `REVOKED` (immediate compromise revocation, aligned with `principal-actor-and-authorization-contract.md`: revocation takes precedence immediately).
2. `GRACE` (superseding `GRACE_VERIFY_ONLY` per Issue `#4243`) freezes `originator_cutoff_utc` (grace start anchor) with `0 < grace_window_seconds <= max_grace_window_seconds <= 604800`, MUST synchronously anchor an authenticated, anti-rollback-protected pre-GRACE independent Witness checkpoint (`audit-and-exception-governance.md` §1.1) recording `grace_entered_at_utc == checkpoint_payload.signed_at_utc` (`<= not_after`), `grace_entered_at_checkpoint_seq == checkpoint_payload.checkpoint_seq`, and `grace_entered_at_ledger_sequence == checkpoint_payload.covered_ledger_sequence`, MUST NOT mint new tokens, and **MUST NOT verify online live protected requests** (`LIVE_CREDENTIAL` MUST reject `GRACE` fail-closed per `di-authority-proof-envelope-and-key-rotation-contract.md` §5 `V6`; prior live-`GRACE` allowance is **SUPERSEDED**). `GRACE` MAY verify ONLY offline read-only historical archive/recovery replay satisfying ALL four `V7` conditions: (1) verification inside the registered grace boundary (`iat <= originator_cutoff_utc` and `now_utc <= originator_cutoff_utc + grace_window_seconds`), (2) an authenticated integrity-bound historical operation timestamp signed inside the archived record or proof envelope payload (never caller-supplied), (3) the credential's signed `not_before`/`not_after` interval covering that authenticated historical timestamp within `[not_before, grace_entered_at_utc)`, and (4) an independent Witness pre-GRACE existence proof (`audit-and-exception-governance.md` §1.1: `checkpoint_seq <= grace_entered_at_checkpoint_seq` and `sequence_number <= grace_entered_at_ledger_sequence` at/before `grace_entered_at_utc`, preventing backdated forging by an unrevoked `GRACE` key); any missing timestamp, unavailable trusted clock, or missing/post-cutover independent Witness pre-GRACE existence proof (including backdated `GRACE`-key records) MUST fail closed.
3. `RETIRED` and `REVOKED` (superseding `EMERGENCY_REVOKED` per Issue `#4243`) are irreversible terminal states (reachable via `GRACE -> RETIRED | REVOKED` or direct `ACTIVE -> REVOKED`); any attempt to reactivate, roll back `registry_version`, or lower `min_key_version` MUST fail closed. Revocation transitions MUST propagate atomically with a strictly advancing authoritative `registry_version` sequence; verifiers MUST NOT rely on unvalidated local `key_state` and MUST reject stale or unverified registry snapshots fail-closed. Repeated revocation updates for an already-revoked key MUST remain idempotent (`I-16`).

## 4. Strict 7-step pre-signature validation order

Verifiers MUST execute the following steps in strict order before trusting any credential:

1. **Structural and header boundary check**: Reject malformed token encodings or oversized headers before parsing claims.
2. **Forbidden header parameter scan**: Reject any token containing `jwk`, `jku`, `x5u`, `x5c`, unrecognized `crit`, `alg == "none"`, `HS*`, `RS256`, `PS256`, `MD5`, `SHA-1`, `RSA-PKCS1v15-SHA1`, or any algorithm outside `{Ed25519, ECDSA-P256-SHA256}` (`#4243`).
3. **Static `kid` regex and in-memory lookup**: Validate `kid` against `^[A-Za-z0-9_-]{8,64}$` and resolve strictly in memory against `Phase1KeyAlgorithmRegistry` with zero outbound network I/O or filesystem path concatenation.
4. **State machine and algorithm binding pre-check**: First validate authoritative revocation freshness and `registry_version` sequence validity (failing closed on any stale or unvalidated local registry snapshot rather than relying on unvalidated local `key_state`), then verify `header.alg === key.bound_alg` (within `{Ed25519, ECDSA-P256-SHA256}`) and `keys[].key_version >= min_key_version`. For online live protected requests (`LIVE_CREDENTIAL`), require `key_state == ACTIVE` strictly and reject `GRACE`, `RETIRED`, and `REVOKED` fail-closed (`#4243` / `V6`). For offline read-only historical archive/recovery replay ONLY, `key_state == GRACE` MAY proceed iff ALL four `V7` conditions hold: (1) `0 < grace_window_seconds <= max_grace_window_seconds <= 604800`, `iat <= originator_cutoff_utc`, and `now_utc <= originator_cutoff_utc + grace_window_seconds`, (2) the historical operation timestamp is signed inside and cryptographically integrity-bound to the archived record or proof envelope payload, (3) that authenticated historical timestamp falls within signed `not_before`/`not_after` and `[not_before, grace_entered_at_utc)`, and (4) an independent Witness pre-GRACE existence proof anchored at `GRACE` entry (`audit-and-exception-governance.md` §1.1: `checkpoint_seq <= grace_entered_at_checkpoint_seq` and `sequence_number <= grace_entered_at_ledger_sequence` at/before `grace_entered_at_utc`) is verified; failing closed if any timestamp, trusted clock, or independent Witness pre-GRACE existence proof is missing, invalid, or post-cutover (including backdated `GRACE`-key records).
5. **Cryptographic signature verification**: Execute signature verification ONLY after Steps 1–4 all pass.
6. **Claims time-window and audience validation**: Validate `exp`, `nbf`, `iss`, and `aud` against trusted clock and scope boundaries (`I-13`).
7. **Anti-Oracle uniform external error**: Any failure across Steps 1–6 MUST return a uniform external `401 AUTH_REJECTED` response; fine-grained failure reasons MUST NOT leak externally and MAY be written only to controlled internal audit logs.

## 5. Red-team acceptance gates (`GATE-SEC-KEY-01..06`)

| Gate ID | Falsifiable assertion |
|---|---|
| `GATE-SEC-KEY-01` | Algorithm confusion (`alg: "none"`, public key as `HS256`, `PS256`/`RS256`/non-canonical alias, or `ECDSA-P256-SHA256` key with `Ed25519` header) is blocked 100% at Step 2/4 with `401 AUTH_REJECTED`. |
| `GATE-SEC-KEY-02` | Header injection (`jwk`/`jku`/`x5u`/`x5c`) and traversal `kid` (`../../admin?x=1`) are rejected 100% at Step 2/3 with zero network or filesystem access. |
| `GATE-SEC-KEY-03` | In `GRACE`, all online live protected requests (`LIVE_CREDENTIAL`) are rejected 100% (`#4243` / `V6`); on offline historical archive/recovery replay, `iat = originator_cutoff_utc + 1s`, `now_utc = originator_cutoff_utc + grace_window_seconds + 1s`, missing authenticated historical timestamp, missing clock, or missing/post-cutover independent Witness pre-GRACE existence proof (`checkpoint_seq > grace_entered_at_checkpoint_seq`, `sequence_number > grace_entered_at_ledger_sequence`, or backdated `GRACE`-key record) are rejected 100% fail-closed, while records satisfying all four `V7` conditions (including verified pre-GRACE Witness existence proof) pass. |
| `GATE-SEC-KEY-04` | `REVOKED`/`RETIRED` -> `ACTIVE` reactivation, `registry_version` rollback, `min_key_version` downgrade, or stale/unvalidated registry snapshot is rejected fail-closed 100%. |
| `GATE-SEC-KEY-05` | Invalid `kid`, wrong `alg`, expired token, and revoked key produce byte-identical external `401 AUTH_REJECTED` responses. |
| `GATE-SEC-KEY-06` | `docs/en` and `docs/zh-CN` mirrors keep 100% parity on enums, regex, 7-step order, RFC 2119 verbs, and gate IDs (`I-23`/`I-24`). |

## 6. Authoritative references and verification boundary

References: [RFC 8725](https://datatracker.ietf.org/doc/html/rfc8725), [draft-ietf-oauth-rfc8725bis](https://datatracker.ietf.org/doc/draft-ietf-oauth-rfc8725bis/), [RFC 7515](https://www.rfc-editor.org/info/rfc7515/), [RFC 7518](https://datatracker.ietf.org/doc/html/rfc7518), [NIST SP 800-57 Pt 1 Rev 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final), [CVE-2026-81829](https://access.redhat.com/security/cve/cve-2026-81829), [CVE-2024-54150](https://nvd.nist.gov/vuln/detail/cve-2024-54150), [CVE-2024-33663](https://nvd.nist.gov/vuln/detail/cve-2024-33663), [CVE-2022-23540](https://nvd.nist.gov/vuln/detail/cve-2022-23540), [CVE-2022-29217](https://nvd.nist.gov/vuln/detail/cve-2022-29217), [CVE-2018-0114](https://nvd.nist.gov/vuln/detail/cve-2018-0114), [CVE-2016-10555](https://nvd.nist.gov/vuln/detail/cve-2016-10555). Runtime enforcement tests: `NOT RUN` (`rust-impl-out-of-scope`).
