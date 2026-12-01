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

# AID-2026-917 — Session Evidence

## Work item identification

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base: `origin/main` = `1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c`
- Branch: `fix/e2e-vs-01-stderr-assertions`
- Work Item ID: `AID-2026-917`
- Claim reference: `refs/heads/aid-claims/AID-2026-917`
- Target: `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`

## Session output

### Assertion 1

Added a stderr assertion immediately after the existing regression exit-status assertion.

Required error class:

`StaleVersion`

Failure rationale:

A nonzero exit also accepts argument and lookup errors without proving that the regression fence rejected the regression.

### Assertion 2

Added a stderr assertion immediately after the existing stale-gate exit-status assertion.

Required error class:

`StaleProjection`

Failure rationale:

A nonzero exit also accepts argument parsing errors without proving that the stale projection gate was evaluated.

### Manifest values

Produced the manifest values for:

- `title`
- `scope.objective`
- `scope.in_scope`
- `scope.out_of_scope`
- `implementation.summary`
- `risk_rationale`

The manifest describes the two error-class assertions and the test-only scope.

### PR body

Produced the Chinese PR description for AID-2026-917, including:

- Required four-line work-item metadata.
- Per-issue evidence table.
- Explanation of the two empirically confirmed false-positive cases.
- Blocking surface.
- Four anti-pattern self-checks.
- Verification placeholder.
- Declared diff shape.

## Baseline counterexample evidence

Both counterexamples were executed against the base implementation.

### Counterexample 1

Changed test ③ from:

`--forget m-public`

to:

`--forget m-does-not-exist`

Observed result:

`4 passed`

The missing-target NotFound path produces a nonzero exit without exercising the regression fence.

### Counterexample 2

Changed test ④ from:

`--required-d-generation 6`

to:

`--required-d-generation not-a-number`

Observed result:

`4 passed`

Direct binary output:

```text
brain: ParseIntError { kind: InvalidDigit }
```

The CLI exits with code 1 without evaluating the intended gate.

## Real stderr evidence

Regression fence:

```text
brain: authoritative forget failed: StaleVersion
```

Stale projection gate:

```text
brain: StaleProjection("namespace projection does not cover required D snapshot")
```

## Post-fix counterexample acceptance criterion

The two new assertions make the expected error class part of the test contract.

The acceptance criterion for the counterexamples is that:

1. `m-does-not-exist` does not satisfy the `StaleVersion` assertion.
2. `not-a-number` does not satisfy the `StaleProjection` assertion.
3. Both counterexamples therefore turn red rather than being accepted merely because the CLI exits unsuccessfully.

## Verification commands

```bash
cargo test -p brain-cli --test e2e_vs_01_vertical_slice
cargo test --workspace --no-fail-fast
cargo clippy -p brain-cli --all-targets -- -D warnings
cargo fmt --all --check
```

### Verification output

```text
Target test, after both error-class assertions landed in #2118
(squash merge `6a16abfbd5201c4b4e88b7bd8fd764806bcb98ca`):

  cargo test -p brain-cli --test e2e_vs_01_vertical_slice
  4 passed

Both counterexamples re-run against the strengthened assertions:

  test ③  --forget m-public            -> --forget m-does-not-exist
          panic at crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs:498
  test ④  --required-d-generation 6    -> --required-d-generation not-a-number
          panic at crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs:587

  cargo test -p brain-cli --test e2e_vs_01_vertical_slice
  2 passed / 2 failed

Both counterexamples restored:

  cargo test -p brain-cli --test e2e_vs_01_vertical_slice
  4 passed

Workspace:

  cargo test --workspace --no-fail-fast
  80 suites / 1105 passed / 0 failed

Lints and formatting:

  cargo clippy -p brain-cli --all-targets -- -D warnings
  clean

  cargo fmt --all --check
  exit 0
```

## Diff constraints

Expected diff shape: assertions only, no deletions.

- Only one test file is modified.
- Only assertions are added.
- No changes under `crates/*/src/`.
- No test function names are changed.
- `e2e_vs_01_five_layer_vertical_slice.rs` remains untouched.

## Session identifier

implementing_ai_session: 6b0f12e5-619c-83ee-8e9c-7fc5c0d7e71a
