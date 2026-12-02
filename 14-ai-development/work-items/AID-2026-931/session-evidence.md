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

# AID-2026-931 — Session evidence

## 1. Work identification

| Field | Value |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Base branch | `main` |
| Base commit | `818b700c93204d2b46ff1e95c2aea1269d21cfef` |
| Working branch | `fix/e2e-vs-01-five-layer-restore-error-class` |
| Work item | `AID-2026-931` |
| Related issue | NONE |
| Target file | `crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs` |
| Target test | `e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection` |
| implementing_ai_session | `6b0f9254-79d4-83e8-be80-170b5c974df2` |

## 2. Session roles

**AI role**

Sole content authority for the assertion correction and associated work-item documentation.

**Coordinator role**

Mechanical application of the approved code, compilation, test execution, verification, and push. No independent rewriting of the approved assertion.

**Scope**

One test assertion in one integration-test file. No production source modifications.

## 3. Actual task input

The work was supplied as a two-round task.

### Round 1 — Assertion strengthening

The input established:

- The repository and original baseline.
- The exact target test and original `.is_err()` assertion.
- The successful restore path that must remain unchanged.
- The `AuthoritativeFenceError` variants and rejection order.
- The actual baseline error.
- The mutation counterexample demonstrating that an unrelated invalid requirement still passed under `.is_err()`.
- The requirement to assert the concrete `StaleProjection` variant and exact message.
- The maximum diff size and formatting constraints.

The required semantic distinction was:

Expected:

```text
StaleProjection("namespace projection does not cover required D snapshot")
```

Unrelated invalid requirement:

```text
InvalidProjection("invalid D restore requirement")
```

### Round 1 — AI output

The approved assertion implementation uses:

1. `expect_err` to extract the actual error.
2. `matches!` to require the exact `StaleProjection` variant and message.
3. `{error:?}` to expose the actual error in the failure diagnostic.
4. The original `assert!(!restored_path.exists())` unchanged.

The final implementation uses the fully qualified error type:

```rust
memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError
```

This avoids modifying the import block.

### Round 1 — Import and compilation correction

A subsequent pre-landing review identified that `AuthoritativeFenceError` was not imported in the target file.

The final decision was to retain the existing imports and use the fully qualified type path in the assertion.

No import changes were required.

### Round 2 — Evidence and documentation

The second-round input supplied:

- The updated baseline commit.
- The exact landed diff.
- The actual diff statistics.
- The baseline and post-change targeted-test outputs.
- The negative mutation test output.
- The workspace test result.
- The Clippy result.
- The formatting result.
- The required PR metadata and evidence-document format.
- The manifest token substitution requirements.

The PR body, prompt, session evidence, and manifest are derived from those supplied facts.

## 4. Defect and counterexample

### Original behavior

The original assertion only checked:

```rust
.is_err()
```

The baseline test passed with the expected actual error:

```text
StaleProjection("namespace projection does not cover required D snapshot")
```

### Original negative mutation

The requirement cursor was changed from `100` to `0`.

The actual error became:

```text
InvalidProjection("invalid D restore requirement")
```

The original generic assertion still passed:

```text
test result: ok. 1 passed
```

This demonstrated that an unrelated invalid-input failure could masquerade as the expected authorization rejection.

### Corrected behavior

The strengthened assertion requires:

```text
StaleProjection("namespace projection does not cover required D snapshot")
```

After the correction, the same mutation fails:

```text
expected insufficient-authority StaleProjection, got: InvalidProjection("invalid D restore requirement")
```

The mutation was then reverted.

## 5. Actual implementation diff

The supplied diff was:

```diff
--- a/crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs
+++ b/crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs
@@ -387,7 +387,7 @@
-    assert!(fence
+    let error = fence
         .restore_backup_with_gate(
             &backup_path,
             &restored_path,
@@ -403,7 +403,17 @@
-        .is_err());
+        .expect_err("restore must reject insufficient authority");
+
+    assert!(
+        matches!(
+            error,
+            memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError::StaleProjection(
+                "namespace projection does not cover required D snapshot"
+            )
+        ),
+        "expected insufficient-authority StaleProjection, got: {error:?}"
+    );
 
     assert!(!restored_path.exists());
```

### Diff statistics

```text
1 file changed, 12 insertions(+), 2 deletions(-)
```

Only the target test file changed.

`Cargo.lock` build-time drift was reverted and is not part of the submitted change.

## 6. Verification evidence

### Verification command and output

```text
$ cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
# 基线（未改动）
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s

$ cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
# 落盘后
running 1 test
test e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection ... ok
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.23s

# 变异验证：把需求里的 d_commit_cursor 100 改成 0（换成无关错误 InvalidProjection）
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s
  panicked at crates\brain-cli\tests\e2e_vs_01_five_layer_vertical_slice.rs:408:5:
  expected insufficient-authority StaleProjection, got: InvalidProjection("invalid D restore requirement")
# 变异已还原，重新跑：1 passed

$ cargo test --workspace --no-fail-fast
102 suites，全部 "test result: ok"；合计 1264 passed；0 failed；exit 0

$ cargo clippy -p brain-cli --all-targets -- -D warnings
Finished `dev` profile [unoptimized + debuginfo] target(s) in 11.10s（exit 0，无告警）

$ cargo fmt --all --check
exit 0
```

The placeholder is reserved for the coordinator to insert the complete, verbatim local acceptance output.

Required evidence includes:

- Baseline targeted test.
- Post-change targeted test.
- Negative mutation failure.
- Mutation restoration and successful targeted rerun.
- Workspace test.
- Clippy.
- Rust formatting.

### Supplied verification facts

| Verification | Result |
|---|---|
| Baseline targeted test | 1 passed |
| Post-change targeted test | 1 passed |
| Negative mutation | Failed as expected |
| Actual mutation error | `InvalidProjection("invalid D restore requirement")` |
| Mutation reverted | Yes |
| Targeted test after restoration | 1 passed |
| Workspace test | 102 suites; 1264 passed; 0 failed |
| Clippy | Exit 0; no warnings |
| rustfmt check | Exit 0 |

### Exact commands

```bash
cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
cargo test --workspace --no-fail-fast
cargo clippy -p brain-cli --all-targets -- -D warnings
cargo fmt --all --check
```

## 7. Scope and invariants

The change is restricted to:

`crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs`

Verified scope facts:

- One test file changed.
- 12 insertions and 2 deletions.
- No production source changes.
- No dependency changes.
- No test function rename.
- No import-block modification.
- No successful restore-path modification.
- No committed `Cargo.lock` build drift.
- The destination non-existence assertion remains in place.

## 8. Acceptance interpretation

The strengthened test distinguishes the intended insufficient-authority rejection from invalid requirement input.

The mutation test is the negative evidence that establishes this distinction:

- Before correction, the unrelated `InvalidProjection` error passed.
- After correction, the same unrelated error failed the exact error assertion.
- After mutation restoration, the targeted test passed again.

The evidence supports the assertion-strengthening objective. It does not claim independent review approval or an assigned acceptance authority.

## 9. Session attribution

```yaml
implementing_ai_session: 6b0f9254-79d4-83e8-be80-170b5c974df2
```

## 10. Evidence status

- Local verification: supplied as completed.
- Verification output: pending mechanical insertion into ```text
$ cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
# 基线（未改动）
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s

$ cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
# 落盘后
running 1 test
test e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection ... ok
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.23s

# 变异验证：把需求里的 d_commit_cursor 100 改成 0（换成无关错误 InvalidProjection）
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.18s
  panicked at crates\brain-cli\tests\e2e_vs_01_five_layer_vertical_slice.rs:408:5:
  expected insufficient-authority StaleProjection, got: InvalidProjection("invalid D restore requirement")
# 变异已还原，重新跑：1 passed

$ cargo test --workspace --no-fail-fast
102 suites，全部 "test result: ok"；合计 1264 passed；0 failed；exit 0

$ cargo clippy -p brain-cli --all-targets -- -D warnings
Finished `dev` profile [unoptimized + debuginfo] target(s) in 11.10s（exit 0，无告警）

$ cargo fmt --all --check
exit 0
```.
- Prompt hash: pending coordinator calculation.
- Prompt blob SHA: pending coordinator calculation.
- Prompt byte count: pending coordinator calculation.
- Session reference: recorded.
- Independent review: pending.
