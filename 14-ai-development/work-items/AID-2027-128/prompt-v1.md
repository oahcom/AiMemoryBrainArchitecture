# Executed Prompt Snapshot (AID-2027-128 / Issue #3404)

Deliver a Stage 1 pure-architecture specification PR targeting `release/2026-12-10` for P0 Issue `#3404` (`[Security][SEC14-01]`, Domain `09-security-governance`, umbrella `#1872`) with strictly 6 exclusive new files (`<= +495` net lines):

1. `09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` and synchronized `docs/en/` + `docs/zh-CN/` mirrors pinning the exact root blob SHA and 1:1:1 RFC 2119 verbs.
2. Specify `Phase1KeyAlgorithmRegistry` (`phase_scope`, monotonic `registry_version`, `min_key_version`, `max_grace_window_seconds <= 604800`, strict `kid` regex, `1 key = 1 bound_alg` allowlist `EdDSA`/`ES256`/`PS256`, `forbidden_header_params`), one-way irreversible grace-revocation state machine, strict 7-step pre-signature validation order with uniform `401 AUTH_REJECTED`, and `GATE-SEC-KEY-01..06`.
3. Register `AID-2027-128` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), pass all local governance/CI validators with `EXIT=0`, backfill `pull_request`, and do not merge or label.
