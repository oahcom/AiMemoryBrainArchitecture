# Session role

Implementation lane M07-E of the memory-domain hardening batch. ChatGPT (`acct2`, conversation
`6b0eaf8b-2584-83ec-a13e-935cdddffd26`) was the logic owner: it chose the RFC 3339 leap-second
tie-break, wrote the replacement block, the seven tests and the PR body. This session was the
execution lane: it read the repository, applied the block verbatim, ran the gates, performed the
mutation check, opened the pull request and recorded the measurements below.

Work Item ID: **AID-2026-XXX — not yet allocated.** No AID on `main` declares a `memory-domain`
scope, and the batch instruction forbids opening a new claim from a lane session.

# Actual AI input

Prompt file: `D:\code\chatgpt-session-ops\prompts\m07e-rfc3339-leap-second.md`
Size: 10299 bytes · SHA-256: `f30d89fb92c4b2bc7df7e69f3187eb876d652a43aaf90f98c0b0d424ea612261`

The input stated the measured baseline and constrained the answer:

```text
- 仓库 `D:\code\AiMemoryBrainArchitecture` ... 本车道只允许改 `crates/memory-domain/src/canonical_commit.rs`
- base sha（已实测）：`f299f8221c7482af39edb6077bd115cbba80603c`
- 既有测试现状（实测 `cargo test -p memory-domain`，exit 0）：lib 93 passed / `tests/phase2_acceptance.rs` 22 passed / doctests 3 passed
**缺陷**：`second == 60` 在任何 `hour`/`minute` 下都被放行。RFC 3339 §5.7 的闰秒只出现在 `23:59:60Z` ...
1. **只收紧 `second == 60` 时的 hour/minute 位置** ... `second <= 59` 的行为必须与现在**完全一致**
2. **禁止按日期收紧**（不得要求 6 月 30 日或 12 月 31 日）。原因：`canonical_commit.rs:404` 的既有断言是
   `assert!(is_rfc3339_utc("2024-02-29T23:59:60.123Z"));` ... **改既有测试是明令禁止的**
```

It also asked for a verbatim minimal replacement block, at least six new tests with a
"which wrong implementation turns this red" mapping, a mutation script, and a PR body carrying
`## 反自证核对` (P1-P7) and `## 范围声明`.

# AI-visible output

ChatGPT returned four fenced blocks. The applied ones, verbatim:

```rust
    // Constrain leap-second position, not its date, because the existing 2024-02-29T23:59:60.123Z assertion must remain valid.
    fraction_ok
        && (1..=12).contains(&month)
        && day >= 1
        && day <= days_in_month(year, month)
        && hour <= 23
        && minute <= 59
        && (second <= 59 || (second == 60 && hour == 23 && minute == 59))
```

Seven tests in `crates/memory-domain/tests/canonical_commit_rfc3339.rs`
(`rfc3339_leap_second_accepts_utc_day_end`, `..._accepts_fractional_utc_day_end`,
`..._rejects_nonterminal_hour_minute`, `..._rejects_midnight`, `..._rejects_nonterminal_minute`,
`..._preserves_normal_final_second`, `..._preserves_existing_february_assertion`), plus the
per-test mutation matrix and the PR body used in this pull request.

Measured after applying: `cargo test -p memory-domain` exit 0 (lib 93 / new file 7 /
`phase2_acceptance` 22 / doctests 3); mutation back to `second <= 60` exit 101 with
3 red (`...T13:45:60Z`, `...T00:00:60Z`, `...T23:58:60Z` invalid assertions); restored exit 0.
Full command output is in `D:\code\_lcs\evidence\M07E_rfc3339_leap_second.md`.
