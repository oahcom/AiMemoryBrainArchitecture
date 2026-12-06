# AID-2027-019 Authoring Prompt Snapshot

Perform the M03 documentation-only work in `oahcom/AiMemoryBrainArchitecture` on branch `docs/pure-arch-m03-docs-04-compiler`, based on `40afc35eb83761aa0f64dac893198bb064542a49`, tracked by Issue #2877 and Work Item AID-2027-019.

## Objective

Converge the English and Simplified Chinese mirrors of the Memory Compiler reading guide and Accepted Receipt / Idempotency contract. Correct source pointers against the exact base tree, remove stale approval claims from modified mirrors, preserve the distinction between the informative reading guide and the normative Accepted Receipt specification, and register truthful session/work-item evidence.

## Authorized scope

May modify only:
- `docs/en/04-memory-compiler/README.md`
- `docs/zh-CN/04-memory-compiler/README.md`
- `docs/en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`
- `docs/zh-CN/04-memory-compiler/accepted-receipt-and-idempotency-contract.md`
- `14-ai-development/work-items/AID-2027-019/manifest.yaml`
- `14-ai-development/work-items/AID-2027-019/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-019/session-evidence.md`
- generated `14-ai-development/work-items/INDEX.md`

Do not modify governance policy, scripts, workflows, Rust crates, benchmarks, Cargo files, root `04-memory-compiler/**`, or `docs/{en,zh-CN}/{00-governance,14-ai-development}/**`. Do not alter any baseline or the Issue #2877 body.

## Required factual corrections

At the base commit, the canonical normative source exists at `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (blob `4076c72a26906f0d44395fc80103a4e519f76699`). Its metadata declares Canonical and Normative. Therefore both language mirrors must stop claiming that this source path is absent or dereferenced. The root reading guide exists at `04-memory-compiler/README.md` (blob `ae40a320a491bf7bd4056830eec8fad769c367d8`); it is Canonical / Informative. Its language mirrors are Non-Canonical / Informative. Do not conflate these two authority scopes.

For all four modified mirrors, set `decision_status: Draft`, `approver: null`, `decision_date: null`, `approved_version.value: null`, and `modification_status: Modified`. Draft is not approval and must not be represented as provenance passing. Keep the real steward and canonical-scope classification. Set evidence verification to Unverified until independent review and local gates have actually run.

## Authoring and validation rules

Preserve existing technical substance, tables, deviation registers, links and bilingual meaning except for the minimum factual source-pointer and metadata corrections. Do not rewrite or omit long technical sections merely to shorten the files. Update the accepted-receipt source statements to point to the root canonical normative source, and cite its exact base Blob only as a base-tree observation. Retain CANDIDATE E contract wording and all open Storage, D, H and I decisions.

Create the AID manifest using the repository's current work-item schema, including scope, evidence, documentation, session_evidence, implementation, tests and review. The immutable prompt snapshot must be hashed and byte-counted from its exact committed bytes; do not invent a Git blob SHA before the blob exists. Session identity must be recorded only if the actual session identifier is available; otherwise mark it NOT_RECORDED and leave review pending.

Run the required local checks on the frozen head. Report exact command, exit code and output. Do not claim CI, conformance, owner approval, semantic review, or implementation evidence that was not actually observed. Keep BILINGUAL-MANIFEST PENDING unless the repository's actual PR manifest semantics are satisfied.

## Deliverables

Provide the four corrected bilingual documents, AID-2027-019 manifest/prompt/session evidence, generated INDEX row, validation transcript, and PR body linked to Issue #2877. Keep all out-of-scope work registered as open rather than falsely closed.
