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
# Executed prompt snapshot

The work item was authored over four consecutive messages in one session. Messages 1 and 2 carried the initial request and the full constraint set; they are reproduced verbatim in the tracking issue discussion. Messages 3 and 4 are reproduced below, verbatim, because they carry the acceptance contract the delivered crate is measured against.

## Message 3

Both ACKs received. Materials are complete: the full `05-memory-runtime/retrieval-engine.md`, the workspace `Cargo.toml`, the pure-logic crate manifest template, the integration-test style reference, and `crates/memory-domain/src/lib.rs` lines 1-580 including the `ref_ctor!` macro (so `MemoryRef` / `EntityRef` / `EventRef` / `ExternalSourceRef` / `ClaimRef` / `FactRef` / `EvidenceRef` / `ProvenanceRef` all expose `new(impl Into<String>) -> Result<Self, DomainError>`, `as_str()`, `validate()`).

Now write the code. Output exactly these four sections, in this order, with nothing before, between, or after them. No commentary, no apologies, no plan restatement.

SECTION: spec-quote
  file: <path>
  section: §<heading as it appears>
  verbatim: "<the requirement sentence, copied character for character from the supplied spec text>"
  mapping: <one sentence: which function/enum in your code enforces it>

SECTION: files
  Each file as:
  ========== FILE: <repo-relative path> ==========
  <entire file content, no elision, no "..." , no "rest unchanged", no TODO>
  ========== END FILE ==========
  Then, as a fourth block:
  ========== FILE: Cargo.toml (members line replacement) ==========
  <the single replacement `members = [...]` line>
  ========== END FILE ==========
  In the first line of the `crates/memory-runtime/src/lib.rs` block, as a Rust comment, state: `// added lines: src N, tests M, manifests K, total T`.
  Files, exactly these four and nothing else:
  1. crates/memory-runtime/Cargo.toml
  2. crates/memory-runtime/src/lib.rs
  3. crates/memory-runtime/tests/retrieval_suppression.rs
  4. the root Cargo.toml members line replacement

SECTION: tests
  A flat list, one line per test: `<test_fn_name> — <the single invariant it proves>`. It must match the test file byte for byte in names, and there must be at least 8 tests. Coverage must include: happy path, empty inputs, the boundary of the stage ordering rule, the deny/suppress path, idempotence under duplicate suppression entries, order-independence, and one test proving an unknown reference cannot suppress an unrelated candidate.

SECTION: verify
  The exact commands to run (`cargo test -p memory-runtime`, then `cargo test --workspace`), the expected result line, and three concrete things a reviewer must check by eye.

Non-negotiable constraints, restated because a violation wastes the round:
- Total added lines <= 400 across all four files. Tests and manifests count. State the real count; do not estimate optimistically.
- `crates/memory-runtime/Cargo.toml` depends on `memory-domain` only — no `serde`, no `serde_json`, no dev-dependencies, no sqlite.
- No async, no threads, no `std::time`, no `SystemTime`, no `rand`, no `std::fs`, no `std::net`, no `std::env`. Determinism is a test invariant.
- Every type you construct must exist exactly as shown in the excerpt, with the fields shown. Do not invent fields on `Memory`, `MemoryVersion`, `Claim`, `ScopeRef`, `ContextEntry`, `TimeValue`. If the behavior you want needs data the domain does not carry, put that data in your own crate's input struct instead of widening a domain type.
- `pub` items carry `///` doc comments stating the invariant; section markers are one-line Chinese comments.
- The code must compile on rustc 1.100.0, edition 2021, with zero warnings under `cargo test -p memory-runtime`. Unused `pub` items are acceptable only if the tests use them.
- Do not reference anything outside the supplied excerpt and the supplied spec. Do not add files, README, benches, or examples. Do not touch other crates.
- If a sentence in the spec conflicts with what you planned, follow the spec and say so in `mapping`.

## Message 4

Verification of what you emitted, run by me in a clean copy of HEAD with your four file bodies applied verbatim:

  cargo test -p memory-runtime --offline
  Compiling memory-runtime v0.1.0
  running 9 tests ... test result: ok. 9 passed; 0 failed
  zero warnings; 159 added lines (src 32 + tests 117 + manifests 10)

So it compiles and the tests pass. One defect blocks acceptance, and it is yours to resolve, not mine:

1. Your round-1 `SECTION: acceptance` committed to two distinct stage boundaries — `suppression_is_applied_after_candidate_generation` and `suppression_is_applied_before_result_emission`. The delivered crate has one function, `final_return_checkpoint`, and neither test survives. The two claims are now untestable: with no stage parameter, a caller that skips the checkpoint is indistinguishable from one that applies it, and "after candidate generation" has no representation at all.
2. The spec section you quoted is titled "Typed cursor discipline". You quoted the sentence about unresolvable authority ordering, but implemented none of the cursor discipline: no type carries suppression state from candidate generation to emission, so nothing prevents a suppressed reference from reappearing at a later stage, and nothing makes repeated application idempotent by construction.
3. 32 source lines against a 400-line allowance, on a crate whose whole reason to exist is the runtime contract that no crate currently implements.

Decide, then emit. Two acceptable answers:

A) EXTEND. Keep `final_return_checkpoint` if it remains part of the design, and add the missing cursor discipline so the two boundary claims become mechanically testable: a suppression cursor type produced at candidate generation, consumed at emission, monotone (a suppressed reference can never return), idempotent (applying the checkpoint twice equals applying it once), and fail-closed when authority ordering is unavailable. Still pure: no clock, no I/O, no storage, `memory-domain` only. Total added lines <= 400, tests included; new tests <= 6, and at least two of them must prove the stage-boundary claims above rather than restating filtering. Output the full four sections again, entire files (complete replacement, not a diff), with the real line count in the header comment.

B) HOLD. If you judge that 159 lines is the complete and correct extent of this requirement and that the two round-1 acceptance names were an error, output exactly:

SECTION: hold
reason: <one paragraph saying why the stage-boundary claims are not part of the requirement, quoting the spec text that settles it>
correction: <the corrected acceptance list you stand behind>

Do not do anything else. No apology, no summary of the spec, no fourth option.
