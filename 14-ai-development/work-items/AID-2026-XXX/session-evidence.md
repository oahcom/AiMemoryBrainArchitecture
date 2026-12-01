document_metadata:
  domain: ai-development
  role: work-record
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-XXX/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring-session record; platform session identity and transmission provenance have not been independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-XXX"
      - "ClaimRevisionRegistry"
      - "M07-C"
      - "memory-domain"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID allocation status (read first)

`AID-2026-XXX` is an explicit **placeholder**. The work item id has not been
allocated and no claim ref has been opened for it.

Reason: this change is a pure `crates/` change (one 16-line method patch plus
one integration test file) in lane M07-C. M20 ordered that no new claim be
opened before its `--scope-work-item` checker change lands, and no existing
AID in the registry declares the `ClaimRevisionRegistry` invariants as scope.
The placeholder is recorded here so the evidence file exists in the head tree
while the identifier stays un-invented.

Request to M20 (either option, not both):
(a) allow one claim per `crates/` pull request, or
(b) designate one reusable AID plus an Issue binding for lane M07-C.

When M20 answers, rename this directory, this path and the PR field
`Session evidence reference(s)` in the same commit; do not keep both.

# Session role / use case

The ChatGPT session (account `acct2`, conversation
`6b0eacd6-a764-83ec-9c41-380007444078`) acted as the authoring engineer for
the `ClaimRevisionRegistry` invariant contract.

The operator session (lane M07-C) supplied the repository source, the
normative spec excerpts with file:line citations, and the independent review
findings. It then wrote the returned artifacts to disk, ran every command, and
carried out the mutations. The ChatGPT session produced the patch and the test
bodies verbatim; the operator did not rewrite their content.

# Actual AI input

Two prompts were delivered as files, not as inline text:

- `m07c-prompt.md` v1 — full source of `crates/memory-domain/src/claim_revision_registry.rs`,
  the public `ClaimRevision` / `DomainError` surface, the spec excerpts, the
  five pre-existing in-module tests and the phase-2 vectors that must not be
  duplicated, and the candidate invariant list.
- `m07c-prompt2.md` v1 — the independent review verdict (a draft test had
  locked a defect as a contract), the demand for a named-variant rollback
  rejection, and the P1–P7 anti-self-certification obligations.

Returned artifacts, verbatim in the head tree:

- the `accept()` patch in `crates/memory-domain/src/claim_revision_registry.rs`
  (stale-lineage → `DomainError::StaleVersion`, cross-Claim parent →
  `DomainError::InvalidParent`);
- `crates/memory-domain/tests/claim_revision_registry_contract.rs`
  (6 `#[test]`, 282 lines);
- the invariant tables, the anti-self-certification table and the mutation
  plan reproduced in the pull request body.

# Actual operator actions

- Read `claim_revision_registry.rs`, `claim_identity.rs`, the cited spec
  sections, and `git log --follow` for the module (single commit
  `5c50b910a`, "ClaimRevisionRegistry closes three stale phase-2 ignores",
  which motivated the registry and its uniqueness / append-only behaviour).
- Wrote both return artifacts to disk unchanged, then ran every gate.
- Performed the two mutations by short-circuiting one condition at a time
  (`if false && …`) and restoring the file afterwards; the restored tree is the
  committed Head.

# Evidence of execution

All commands run on Windows PowerShell (mingw toolchain) in
`D:\code\wt-m07c`, Head `f8967bcae2a9315cc5907d691a2e836f96b70f61`:

| Command | Exit | Result |
| --- | ---: | --- |
| `python oc_tools.py cargo-check --test -p memory-domain --worktree D:\code\wt-m07c` | 0 | `cargo test exit=0` |
| `cargo clippy -p memory-domain --all-targets -- -D warnings` | 0 | no diagnostics |
| `cargo fmt -p memory-domain -- --check` | 0 | clean |
| `cargo test -p memory-domain --no-fail-fast` | 0 | 93 unit + 6 contract + 22 phase-2 + 3 doctests, 0 failed |

Mutation evidence (each applied alone, then reverted):

- M1, stale check short-circuited:
  `thread 'stale_ancestor_successor_is_rejected_without_head_rollback' panicked at
  crates\memory-domain\tests\claim_revision_registry_contract.rs:178:5:
  left: Ok(()) right: Err(StaleVersion)`, `MUT1_EXIT=101`.
- M2, cross-Claim parent check short-circuited:
  `thread 'grafted_cross_claim_parent_is_rejected' panicked at
  crates\memory-domain\tests\claim_revision_registry_contract.rs:269:5:
  left: Ok(()) right: Err(InvalidParent)`, `MUT2_EXIT=101`.

Local logs: `D:\code\_lcs\evidence\M07C\{green-test.log,fmt.log,clippy.log,mut1.log,mut2.log}`.
ChatGPT replies: `chatgpt-session-ops/scripts/accounts/acct2/replies/reply-6b0eacd6-191923.md`
and `reply-6b0eacd6-192637.md`.

# What this record does NOT claim

- It does not claim the placeholder id is allocated or claimed.
- It does not claim any GitHub Actions context passed; none was read for this
  Head at authoring time.
- It does not claim Owner acceptance, integration approval or merge readiness.
