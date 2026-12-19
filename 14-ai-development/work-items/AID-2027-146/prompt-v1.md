# Executed Prompt Snapshot (AID-2027-146 / Issue #3406)

Deliver a Stage 1 pure-architecture specification PR targeting `release/2026-12-10` for P0 Issue `#3406` (`[Security][SEC14-03]`, Domain `03-memory-brain`, umbrella `#1872`) with strictly 6 exclusive new files (`<= +495` net lines):

1. `03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md` and synchronized `docs/en/` + `docs/zh-CN/` mirrors pinning the exact root blob SHA and 1:1:1 RFC 2119 verbs.
2. Close all 7 `UNRESOLVED — E/D/I` gaps in `phase-3.8.1` (L322–380): monotonic `lease_fence_token: u64` and bounded renewal (`lease_ttl_ms = 30_000`, `max_renewals = 3`, `max_total_lease_duration_ms = 120_000`), 2xN error matrix (`ERR_FORGET_FENCE_SUPERSEDED` -> `SupersededByForget`, never DLQ) and Full Jitter backoff (`base = 1s`, `cap = 60s`, `max_attempts = 5`, 10% retry token bucket), `SqliteUnitOfWork` `BEGIN IMMEDIATE` 5-step atomic commit eliminating `$C_1..C_5$` and enforcing `$T_{forget}/T_{pub}$` barrier with Draft 2020-12 `PublicationCompletionEvidence`, authoritative `CompileOutboxReplayOperator` DLQ replay with Owner I + Owner D real-time dual checks, and `GATE-SEC-OBX-01..06`.
3. Register `AID-2027-146` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`), pass all 12 local governance validators with `EXIT=0`, backfill `pull_request`, and do not merge or label.
