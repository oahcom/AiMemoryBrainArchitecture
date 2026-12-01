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

# Session Evidence - AID-2026-602 (M03-B)

implementing_ai_session: 6b0eae44-6618-83ec-a445-f5a18cc23530

## Scope

Single file: `crates/memory-compiler/src/publication_authority.rs` (production adapter +
its in-file test module). No other source file, manifest or INDEX row is touched.

## Adjudication

All judgements — which divergences to fix, the function-level shape of each fix, and the
tests — were produced by the ChatGPT session above and applied verbatim.

Ruling summary: implement D1 (work-item-scoped dependency closure, set equality, scope,
lineage) and D3 (lease operation + generation binding taken from the staging record);
keep `publication_participant_admitted` / `protected_visibility_authorized` fail-closed and
correct the stale comment (D4); explicitly **not** fixed in this PR: D2 (ForgetFence has no
defined mapping from the opaque cursor to the observed generation and no shared
serialization domain), D5 (needs a read-only work-state getter in `admission.rs`, owned by
M03-A), D7 (no storage accessor for the preparation generation).

## Divergence evidence (measured before the fix)

```
FOREIGN: unscoped_complete=true scoped_entries=Err(ReceiptMismatch) proof.dependency_closure_complete=true
CONTENT: proof.dependency_closure_complete=true staged.dependency_ids=[Identity("event-1")]
SCOPE: proof.dependency_closure_complete=true
ECHO: lease.generation=99 proof.generation=99
FENCE: gen 0 -> 1, identical_proof=true fields=(true,true,true,false)
```

## Red before green

```
test result: FAILED. 10 passed; 6 failed; 0 ignored; 0 measured; 110 filtered out
```

## Green after the fix

```
test result: ok. 126 passed; 0 failed; 0 ignored   (lib)
test result: ok. 5 passed; 0 failed                (authorization_authority)
test result: ok. 1 passed; 0 failed                (event_store_digest_compat)
test result: ok. 24 passed; 0 failed               (evidence)
test result: ok. 4 passed; 0 failed                (feature_matrix)
```

`cargo clippy -p memory-compiler --all-targets -- -D warnings` → `Finished` with no warning.
