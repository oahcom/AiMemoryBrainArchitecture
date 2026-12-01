---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Landing session for AID-2026-911: ship one pull request that (a) adds a conformance
test file for the applied-delivery-evidence schema artifact that already exists on
`main`, and (b) removes a false-green assertion from the `e2e_vs_01` vertical slice.
Test-only change: no change under any `crates/*/src/`.

implementing_ai_session: 6b0ef7b0-080c-83e8-b969-9f8672daf261

## Actual AI input

Three prompts were dispatched to the same ChatGPT conversation (account `acct10`,
local relay `127.0.0.1:7000`). All three are landed verbatim in `prompt-v1.md`:

1. `b-prompt.md` — request for the `old -> new` assertion replacement in
   `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`, carrying the measured API
   signatures (`DeliveryPayload::content()`, `apply(..)` consuming the payload by
   value, `applied_snapshot(..)`, `ContextSnapshot::serialize()`).
2. `b-prompt2.md` — rejection of the first reply as tautological. The measured fact
   that forced the revision: `DeliveryPayload::from_snapshot` is implemented as
   `content = snapshot.serialize()`, so comparing the payload against the snapshot
   re-tests the library against itself and leaves the adapter free to store anything.
   The follow-up required the assertion to read the payload the adapter actually kept.
3. `pr-prompt.md` — pull request body, with the measured verification numbers and the
   `CANDIDATE` / `canonical current version: NOT DECLARED` boundary.

The AI session produced the assertion and the pull request body. The operator session
copied both verbatim and ran the workspace commands.

## Actual work performed by the operator session

- Source artifact for the new test file was recovered from
  `D:\code\.tmp-crates\out\applied_delivery_evidence_conformance.rs` (16,035 bytes) and
  copied unchanged, then adjusted only as far as compilation and schema truth required:
  - `#![recursion_limit = "512"]` added at file top: the fixture is a single 49-key
    `json!` literal and the default limit of 128 macro expansions is not enough
    (`error: recursion limit reached while expanding json_internal!`).
  - `Map` dropped from the `serde_json` import list (unused; `-D warnings` would fail).
  - In the enum test, `evidence_tier` is set to `TIER_2` for the non-`COMPLETE`
    `managed_region_coverage` values. Without it the test failed against the real
    schema: `allOf` rule 1 pins `managed_region_coverage` to `COMPLETE` when the tier
    is `TIER_1`, so `PARTIAL`/`BYPASSED`/`UNKNOWN` were unreachable from the fixture's
    tier. Measured failure before the fix:
    `managed_region_coverage must accept PARTIAL: Err("managed_region_coverage: expected const \"COMPLETE\"")`.
  - `cargo fmt --all` applied afterwards; `cargo fmt --all --check` is clean.
- The `e2e_vs_01` assertion from ChatGPT reply 2 was landed with an ASCII assertion
  message (`delivered content must equal the source snapshot serialization`); the
  reply's Chinese literal arrived mojibake through the relay and was not copied.

## AI-visible output

- Reply 1 (`reply-6b0ef7b0-003716.md`, 663 bytes): a payload-vs-snapshot comparison
  placed before `apply(..)`. Rejected — tautological, see above.
- Reply 2 (`reply-6b0ef7b0-004536.md`, 595 bytes): the accepted assertion — reads
  `adapter.applied_snapshot("session-vs-01").expect("applied payload").content().as_bytes()`
  and compares it to `snapshot.serialize().expect("serialize snapshot").as_bytes()`.
- Reply 3 (`reply-6b0ef7b0-011507.md`, 3,395 bytes): the pull request body, landed with
  `Work Item ID: __AID__` and the session-evidence path as placeholders, then rewritten
  to this AID through the GraphQL API.

## Verification (re-run on the landing worktree, not copied from an earlier run)

- `cargo test -p bmcp-protocol --test applied_delivery_evidence_conformance` — 9 passed,
  0 failed, 0 ignored, exit 0.
- `cargo test -p brain-cli --test e2e_vs_01_vertical_slice` — 4 passed, 0 failed,
  0 ignored, exit 0.
- `cargo test --workspace --no-fail-fast` — 76 suites, 964 passed, 0 failed, 0 ignored,
  exit 0.
- `cargo clippy -p bmcp-protocol -p brain-cli --all-targets -- -D warnings` — exit 0.
- `cargo fmt --all --check` — empty diff, exit 0.

## Claims this record does not make

- It does not claim the 1.2.17 unified artifact is canonical or final. #2062's 1.2.17
  self-describes as `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`
  and `08-bmcp-protocol/protocol-index.md:114` states
  `canonical current version: NOT DECLARED`. This work is a conformance test over a
  schema artifact that already exists on `main`.
- It does not claim exact-head CI green, independent review, or Owner acceptance.
- It does not chase the pre-existing base-branch debts (`Base branch health`,
  `Required context drift`, `Claim authority drift`, `Repository hygiene`).
