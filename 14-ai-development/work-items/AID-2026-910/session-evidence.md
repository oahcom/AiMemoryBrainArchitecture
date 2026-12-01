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

Authoring session for AID-2026-910, tracking GitHub issue #2093. The session selected the work item,
quoted the governing requirement from `05-memory-runtime/retrieval-engine.md` §Phase 3.5, and produced
the crate bodies and the test list; the coordinator applied the output mechanically and ran the
commands.

implementing_ai_session: 6b0edaaa-39c0-83e8-a91f-f59b6444fbe5

## Actual AI input

`prompt-v1.md` in this directory, delivered as four consecutive messages: the initial request (spec
quote, constraints, output contract), the follow-up on the stage-boundary defects, and the round-3 and
round-4 corrections.

The session's stated rationale: the spec requires that unestablishable authority ordering suppress the
affected content, and that suppression survive from candidate generation to emission; a single
`final_return_checkpoint` function cannot express either property, so the crate carries suppression
state in types (`CandidateCursor` -> `EmissionCursor`) and `emit_results` accepts only the latter.

## AI-visible output

`crates/memory-runtime/Cargo.toml`, `crates/memory-runtime/src/lib.rs`,
`crates/memory-runtime/tests/retrieval_suppression.rs`, and the one-line workspace members change.

## Coordinator verification (measured, not asserted)

- `cargo test -p memory-runtime`: 13 passed; 0 failed; 0 ignored; 1 compile_fail doctest.
- `cargo clippy -p memory-runtime --all-targets -- -D warnings`: success, no warnings.
- `cargo fmt -p memory-runtime --check`: clean.
- `git diff --stat`: 5 files changed, 284 insertions, 1 deletion.

## Not verified

- The prompt digest is recorded from the executed snapshot; the relay used to deliver it does not
  prove model identity, so provenance is `NOT_VERIFIED`.
- Exact-Head CI, independent review and Owner acceptance are not asserted here.

## Rebase adjudication: superseded implementation

### Decision

AID-2026-910 is retained as an evidence and convergence record.
Its proposed implementation is superseded by the already merged
AID-2026-818 implementation in PR #2108.

The authoritative implementation is the one on main:

- PR: #2108
- Work item: AID-2026-818
- Crate: `crates/memory-runtime`
- Main SHA at adjudication: `a2339e036ea186c6f1c8819870d0d0fc752f4d7a`

### Technical finding

PR #2109 proposed a second implementation of the retrieval suppression
cursor contract in the same crate.

Both implementations define the same three public operation names:

- `candidate_generation`
- `apply_suppression_checkpoint`
- `emit_results`

Their signatures and state models are incompatible.

The #2108 implementation uses typed cursor values, index watermarks,
retrieval scope filters, suppression checkpoints, and checked batches.

The #2109 implementation uses `MemoryRef`-based candidate and emission
cursors, with a type-state transition between candidate generation and
final emission.

These implementations cannot be merged as independent crate-root
implementations without changing their public API or introducing a
separate module and namespace.

### Resolution

The existing #2108 implementation is authoritative.

The following files are restored to `origin/main`:

- `Cargo.toml`
- `Cargo.lock`
- `crates/memory-runtime/Cargo.toml`
- `crates/memory-runtime/src/lib.rs`
- `crates/memory-runtime/tests/retrieval_suppression.rs`

No implementation from #2109 replaces or removes the already merged
#2108 implementation.

The AID-2026-910 work-item files and index entry are retained as
historical evidence of the alternative implementation and the
rebase convergence decision.

### Compatibility and scope

This resolution does not authorize:

- Reverting PR #2108.
- Introducing a second crate-root implementation of the same API.
- Renaming or relocating the #2108 public API.
- Modifying `.github/workflows/`.
- Modifying `aid-claims/*`.
- Modifying `crates/bmcp-*`.

### Verification

The resulting branch must satisfy:

1. `cargo test -p memory-runtime --all-targets`
2. `cargo clippy -p memory-runtime --all-targets -- -D warnings`
3. `python -X utf8 scripts\check_fmt.py --expect a2339e036ea186c6f1c8819870d0d0fc752f4d7a`

The implementation delta for AID-2026-910 is zero.
