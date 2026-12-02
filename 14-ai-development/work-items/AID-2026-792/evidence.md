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
      last_verified_date: "2026-12-01"
      last_verification_note: "Technical conclusions are transcribed from the supplied PR #1980 description. No independent repository execution or GitHub platform verification is claimed."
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

# Technical Evidence

## 1. Identification

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work Item ID: AID-2026-792
- Implementing PR: #1980
- PR title: `fix(domain): prevent unbound authorization decision references from masquerading as issued evidence`
- Base branch: `main`
- Base commit: `d448fd6f657c70e6748870745848e81989e65983`
- Head branch: `fix/decision-ref-integrity`
- Head commit: `9800fcd1f02feac00c896d8948adcf994a770778`

## 2. Changed paths

| Path | Reported change |
| --- | --- |
| `crates/memory-domain/src/authorization.rs` | +234 −22 |
| `crates/memory-compiler/tests/authorization_authority.rs` | +4 −4 |

No additional Rust changes are within this evidence-registration task.

## 3. Defect statement

The verified defect was that `AuthorizationDecisionRef::issued()` returned `Some(sentinel)`.

The sentinel passed through `from_issued_data`, allowing an attacker-selected decision ID to be treated as authorization decision evidence.

Consequently:

`hand_built == issued`

evaluated to `true`.

This was a domain-side state-modeling defect, not a defect in `memory-authorization`.

## 4. Corrected state model

The implementation distinguishes an ID-only/unbound reference from a genuinely issued authorization decision reference.

The reported correction establishes the following properties:

- An ID-only reference does not expose issued decision data.
- An unbound reference cannot be treated as authorization decision evidence.
- Invalid issued-data construction is rejected.
- Serialization and deserialization preserve the unbound state.
- An unbound reference does not compare equal to a successfully validated reference.

The existing wire representation is preserved.

No changes to `memory-authorization`, compiler production code, authorization policy, or unrelated governance/CI files are reported.

## 5. Negative cases

### 5.1 ID-only is not evidence

An ID-only `issued()` reference does not expose issued decision data and cannot be used as authorization evidence.

The supplied verification identifies:

`authorization::tests::id_only_issued_reference_is_not_decision_evidence`

### 5.2 Absent and pending are not evidence

Both absent and pending states remain non-evidence states and are rejected as missing decision evidence.

### 5.3 Invalid issued-data construction is rejected

`from_issued_data` rejects each of the four covered classes of invalid input.

The supplied PR description reports that the test asserts the corresponding error type for each class.

The four individual input classes are not enumerated in the supplied PR description and are not independently reconstructed here.

### 5.4 Serialization round trip does not manufacture issued evidence

An unbound reference remains unbound after serialization and deserialization.

The round trip does not manufacture issued evidence.

The supplied verification identifies:

`authorization::tests::unbound_reference_round_trip_preserves_non_evidence_state`

### 5.5 Unbound is not equivalent to a validated reference

An unbound reference is not an issued/validated reference.

`issued()` does not compare equal to any successfully validated reference.

The supplied verification identifies:

`authorization::tests::issued_reference_cannot_equal_a_successfully_validated_reference`

## 6. Mutation verification

The supplied PR description reports that, on the same Head, the defect was temporarily restored so that `data()` returned `Some(..)` for `Unbound`.

The following tests failed:

```text
test authorization::tests::id_only_issued_reference_is_not_decision_evidence ... FAILED
test authorization::tests::issued_reference_cannot_equal_a_successfully_validated_reference ... FAILED
test authorization::tests::unbound_reference_round_trip_preserves_non_evidence_state ... FAILED
test result: FAILED
```

After restoring the fix:

```text
$ # 复原
test result: ok. 106 passed; 0 failed; 0 ignored; 0 measured
```

This records the mutation verification reported by the operator. It is not an independently reproduced result in this evidence-registration task.

## 7. Local verification results

The supplied PR description reports that all seven listed checks passed.

### 7.1 Domain test compilation

Command:

```text
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --test -p memory-domain
```

Reported result:

```text
Finished `test` profile [unoptimized + debuginfo] target(s) in 9.49s
```

### 7.2 Domain tests

Command:

```text
cargo test -p memory-domain
```

Reported results:

```text
test result: ok. 106 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 22 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out   (doc-tests)
```

### 7.3 Domain Clippy

Command:

```text
cargo clippy -p memory-domain --all-targets -- -D warnings
```

Reported result:

```text
Finished `dev` profile [unoptimized + debuginfo] target(s) in 5.04s   (exit 0)
```

### 7.4 Domain formatting

Command:

```text
cargo fmt --check -p memory-domain
```

Reported result:

```text
(exit 0)
```

### 7.5 Authorization tests

Command:

```text
cargo test -p memory-authorization
```

Reported results:

```text
test result: ok. 22 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

### 7.6 Compiler tests

Command:

```text
cargo test -p memory-compiler
```

Reported results:

```text
test result: ok. 120 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 24 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

### 7.7 Compiler authority test

Command:

```text
cargo test -p memory-compiler --test authorization_authority
```

Reported result:

```text
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

## 8. Verification qualifications

The operator reports that the checks were run against the content at the parent of `9800fcd1f` and rerun with the same results after rebase.

The exact tested Head SHA recorded in the PR description is:

`9800fcd1f02feac00c896d8948adcf994a770778`

The PR description also reports that `cargo fmt -p memory-domain` mechanically corrected three rustfmt differences:

- One `&&` line break.
- Two `let x =` line breaks.

These formatting-only changes were reported as not altering semantics.

No workflow/run URLs were supplied.

No GitHub platform check records were supplied.

No additional checks are claimed beyond the seven listed checks.

## 9. Implementation boundaries

The change is reported as limited to the domain authorization decision reference state model and its associated compiler authority test.

The compiler test adjustment changes the expected result for an unbound reference from `RecordMissing` to `PendingReference`.

`RecordMissing` remains the expected result for a genuinely `Issued` reference whose durable row is absent.

No compiler production code is reported as changed.

## 10. Review and acceptance status

- Independent reviewer GitHub login: `NOT_ASSIGNED`
- Review state: `NOT_REVIEWED`
- Review commit SHA: Not supplied.
- Owner approval: Not supplied.
- Acceptance authority: Not assigned.
- Platform branch-protection/ruleset evidence: Not supplied.
- GitHub workflow/run URLs: Not supplied.
- Actual merge status: `NOT_MERGED / NOT_VERIFIED`

The supplied PR description does not establish independent review, owner approval, or platform enforcement.

These matters remain outstanding and must not be inferred from local green test results.
