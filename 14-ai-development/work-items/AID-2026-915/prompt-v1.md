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

# AID-2026-915 — E2E fail-closed assertion strengthening

## Repository

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base: `origin/main` = `1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c`
- Branch: `fix/e2e-vs-01-stderr-assertions`
- Work Item ID: `AID-2026-915`
- Claim reference: `refs/heads/aid-claims/AID-2026-915`

## Objective

Strengthen two fail-closed assertions in:

`crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`

The target file has 627 lines and 4 `#[test]` functions.

The existing assertions only verify that the CLI exits unsuccessfully. All CLI error paths share the same error handling at `crates/brain-cli/src/main.rs:95-96`:

```rust
eprintln!("brain: {error}");
std::process::exit(1);
```

Consequently, a nonzero exit does not establish that the intended regression fence or stale projection gate was actually evaluated.

## Required insertion point 1 — test ③

Immediately after the existing assertion at `:494-497`:

Original assertion:

```rust
    assert!(
        !regression_output.status.success(),
        "regressed fence must fail closed"
    );
```

Insert:

```rust
    assert!(
        String::from_utf8_lossy(&regression_output.stderr).contains("StaleVersion"),
        "regression must report StaleVersion; nonzero exit alone also accepts argument and lookup errors without proving the fence rejected the regression"
    );
```

Expected real stderr:

```text
brain: authoritative forget failed: StaleVersion
```

## Required insertion point 2 — test ④

Immediately after the existing assertion at `:582`:

Original assertion:

```rust
    assert!(!stale.status.success(), "stale gate must fail closed");
```

Insert:

```rust
    assert!(
        String::from_utf8_lossy(&stale.stderr).contains("StaleProjection"),
        "stale gate must report StaleProjection; nonzero exit alone also accepts argument parsing errors without proving the gate was evaluated"
    );
```

Expected real stderr:

```text
brain: StaleProjection("namespace projection does not cover required D snapshot")
```

## Empirically confirmed counterexamples

Both counterexamples were executed against the base implementation. Both still produced `4 passed`.

### Counterexample 1 — missing target

In test ③, replace:

```text
--forget m-public
```

with:

```text
--forget m-does-not-exist
```

Observed result: `4 passed`.

The CLI follows the NotFound path without exercising the regression fence.

### Counterexample 2 — invalid integer argument

In test ④, replace:

```text
--required-d-generation 6
```

with:

```text
--required-d-generation not-a-number
```

Observed result: `4 passed`.

Running the binary directly produces:

```text
brain: ParseIntError { kind: InvalidDigit }
```

The process exits with code 1, but the gate is never evaluated.

## Scope and red lines

1. Only add the two stderr assertions.
2. Do not modify any files under `crates/*/src/`.
3. Do not change the names of the four test functions.
4. Do not modify `e2e_vs_01_five_layer_vertical_slice.rs`.
5. Preserve both original exit-status assertions.
6. Expected diff shape: assertions only, no deletions.
7. Only one test file may be modified.

## Acceptance commands

Run:

```bash
cargo test -p brain-cli --test e2e_vs_01_vertical_slice
```

Also run:

```bash
cargo fmt --all --check
cargo clippy -p brain-cli --all-targets -- -D warnings
```

Inspect the final diff and verify that it contains exactly the two requested assertion insertions, with no deletions and no production source changes.

## Acceptance criteria

- Test ③ additionally requires stderr to contain `StaleVersion`.
- Test ④ additionally requires stderr to contain `StaleProjection`.
- Both original nonzero-exit assertions remain intact.
- The two empirically confirmed counterexamples must no longer satisfy the strengthened assertions.
- No production source files are modified.
- No test function names are changed.
- No changes are made to `e2e_vs_01_five_layer_vertical_slice.rs`.
