# Prompt Snapshot (AID-2027-127 / Issue #3410)

Author the Stage 1 pure architecture specification for Issue `#3410` (`[Storage/Runtime][SR17-01] 收口多 PolicyDomain JF-10 非阻塞确定性原子协议与 Storage Prepared-XID 崩溃恢复契约`, Domain `03-memory-brain`, pre-policy umbrella `#1867`) targeting `release/2026-12-10`:

1. Create exactly 6 exclusive new files (`<= +495` total net lines): root spec `03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md`, EN/ZH mirrors under `docs/en/03-memory-brain/` and `docs/zh-CN/03-memory-brain/` pinned to root's 40-char git blob SHA with 1:1:1 RFC 2119 verb parity, plus `AID-2027-127` Work Item files (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
2. Specify the five-phase non-blocking deterministic JF-10 protocol, `StoragePreparedXidRecoveryLedger` schema and backend mapping (`SQLITE_WAL`/`SQLITE_JOURNAL`/`POSTGRES_LEDGER`/`POSTGRES_NATIVE_2PC`), deterministic fail-closed negative assertions, and `GATE-SR-MPD-01`..`06` (`SPECIFIED / NOT RUN`) under invariants `I-13`/`I-16`/`I-20`/`I-23`/`I-24` and Owners D/I/A (strictly within the 24 canonical invariants `I-01`–`I-24`, no tenth Owner).
3. Do not modify `crates/**`, `14-ai-development/work-items/INDEX.md`, or any existing baseline file; pass all local governance, bilingual, source-revision, link, hygiene, manifest, and session-evidence validators with `EXIT=0`.
