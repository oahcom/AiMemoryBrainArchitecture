---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of the Stage-1 contract; semantic parity requires independent review."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Release-train pre-merge owner acknowledgement, exact-SHA attestation and strict-review fast-track eligibility"
    canonical_scope_id: "security-governance/pre-release-owner-acknowledgement"
    canonical_scope_keywords:
      - required-owner-resolution
      - owner-acknowledgement
      - pre-release-attestation
      - release-train-fast-track
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/pre-release-owner-acknowledgement-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/pre-release-owner-acknowledgement-contract.md"
---

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [00-governance/pre-release-owner-acknowledgement-contract.md](../../../00-governance/pre-release-owner-acknowledgement-contract.md)
- Source revision: 70efd6c2ab8451588d678e6078b69d6a7128d381
- Schema: Embedded JSON Schema (see Appendix: Machine-Readable JSON Schema below)

# Pre-Release Owner Acknowledgement and Release-Train Fast-Track Contract

- Contract ID: GOV-OWNER-ACK-001
- Issue: [#3856](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856)
- Related governance: [#3401](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401), [#3423](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3423), [#2829](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2829)
- Status: **NORMATIVE — STAGE-1 CONTRACT; NON-CANONICAL pending independent ratification**
- Scope: pre-release owner resolution, owner acknowledgement, aggregation, and eligibility to use the controlled release-train fast-track.
- Schema: Embedded JSON Schema (see Appendix: Machine-Readable JSON Schema below)

## 1. Purpose, authority, and non-goals

This contract defines one fail-closed decision boundary for the sequence:

1. Resolve every required owner from the linked Issue, the complete pull-request diff, and mandatory high-risk overlays.
2. Obtain an independently attributable owner acknowledgement bound to the exact 40-character PR head SHA.
3. Aggregate the complete acknowledgement set and the required-check snapshot.
4. Permit the controlled merge engine and release train to omit only the otherwise-duplicated strict owner review when every predicate in §7 is true.

This contract does not authorize a person, worker, bot, or ordinary GitHub merge action to self-merge. It does not replace required CI, branch protection, release-train approval, independent cold-start review, security freeze controls, or the human ratification rules in GOV-DOC-002 / the related #3423 contract. It does not grant a free-text comment the status of an attestation.

The sole normative authority for Owner A–I path-to-Owner assignment and path-prefix precedence is `scripts/ci/config/release-owners.json` from the target release branch base commit; this configuration alone defines the mapping and the `longest-prefix-wins` rule. Every decision MUST bind the exact base commit SHA, the configuration's exact Git blob SHA, and the SHA-256 digest of the raw UTF-8 file bytes. The initial reference baseline when this contract was authored was base commit `88ec0983d2d39b085fe346dda07566c610d26a84`, Git blob `eae0b46a381549b10994f5dfdf0803dc393285df`, SHA-256 `697ab999028bac1b72aac96f5691848721443d78b83d4bf5153c09d69b3da87c`; at runtime, `base_commit_sha` MUST validate as a lowercase 40-hex Git commit SHA matching the live target release branch base commit, with the bound Git blob SHA and SHA-256 matching `scripts/ci/config/release-owners.json` at that base commit. The resolver MUST reject a missing file, base mismatch, blob-SHA mismatch, digest mismatch, unreadable or malformed JSON, duplicate/conflicting prefix declarations, and any path with no matching prefix. `01-system-architecture/responsibility-matrix.md` is informational, non-authoritative only: it is a capability-to-Owner crosswalk and MUST NOT be used to resolve, override, validate, or break ties in path ownership or precedence.

## 2. Terms and immutable inputs

- **Issue owner declarations**: valid `owner:*` labels and structured requirement-ownership metadata on the single linked Issue.
- **Path owner mapping**: the Owner A–I / META_GOV assignments returned for a repository-relative changed path by the pinned `scripts/ci/config/release-owners.json` configuration using its `longest-prefix-wins` rule; `responsibility-matrix.md` is not an input to this mapping.
- **High-risk overlay**: a mandatory additional owner rule for a sensitive change class, independent of ordinary path ownership.
- **PR head SHA**: the exact lowercase 40-hex Git commit SHA at the PR head when acknowledgement is issued.
- **Content diff digest**: SHA-256 over the canonical, sorted PR change manifest (path, change kind, and blob identity for each old/new side); it is not a substitute for the head SHA.
- **Controlled attestation channel**: an authenticated GitHub App / protected governance service that verifies actor identity, authority, signature, and immutable evidence. A Markdown comment, PR body, label, or worker-authored JSON alone is not this channel.
- **Baseline-only synchronization**: a release-base update whose resulting PR change manifest is byte-for-byte equivalent in path set, change kinds, and content diff digest, with no conflict-resolution edits.
- **Substantive change**: any changed path, changed blob, changed diff digest, added/removed owner, conflict resolution, or other PR content mutation.

A decision MUST be computed from one consistent snapshot containing: repository identity; PR number; linked Issue number and state; Issue labels and structured ownership metadata; PR author identity; execution-worker identity; complete changed-file manifest including rename old/new paths; target release branch; head SHA; merge-base SHA; authoritative `release-owners.json` configuration revision (Git blob SHA); high-risk classification; applicable expiry policy; and required-check configuration. Missing, unreadable, or mutually inconsistent inputs MUST produce `INELIGIBLE`, never an empty/default value.

## 3. Required-Owner Resolution

### 3.1 Deterministic set-union algorithm

For a PR (P), linked Issue (I), changed path set (F), pinned `release-owners.json` configuration (C), and high-risk classifier (H), compute:

`required_owners = issue_owners(I) UNION path_owners(F, C) UNION high_risk_owners(F, H)`

The union is monotonic: no source may remove an owner supplied by another source. The result MUST be sorted by the canonical owner identifier before it is serialized or hashed. Duplicate declarations collapse to one owner; conflicting or invalid declarations do not.

### 3.2 Issue ownership source

The resolver MUST require exactly one valid, open, same-repository linked Issue for the fast-track path. It MUST collect both:

- every valid `owner:<id>` label on that Issue; and
- every owner identifier in the Issue's structured requirement-ownership metadata.

The accepted identifiers are `A` through `I` and `META_GOV`. An unknown, malformed, duplicated-with-conflicting-value, or unsupported owner declaration MUST fail closed. If labels and structured metadata disagree, the resolver MUST retain their union for diagnostic purposes but mark the decision `INELIGIBLE_OWNER_DECLARATION_CONFLICT`; it MUST NOT silently choose one source. Missing Issue, closed Issue, cross-repository Issue, or absent owner declaration is ineligible.

### 3.3 Changed-path ownership source

The resolver MUST classify every path in the complete PR diff using only the pinned `scripts/ci/config/release-owners.json` path-prefix table and its `longest-prefix-wins` precedence rule. Normalize repository-relative paths to forward slashes before matching. Shorter ancestor prefixes are superseded; all owners attached to the exact longest matching prefix are unioned monotonically. Evaluate both old and new paths for renames, and each source/destination path for copies. A duplicate prefix with conflicting source records, malformed prefix, ambiguous normalization, or unmapped path is a hard failure. `responsibility-matrix.md` is informational and MUST NOT participate in path matching or precedence; never guess from it, a filename, or the nearest directory.

- Added or modified files contribute their new path.
- Deleted files contribute their old path.
- Renames contribute both old and new paths.
- Copies contribute both source and destination paths when the diff identifies both.
- Generated, binary, hidden, and non-Markdown files are not exempt from ownership resolution.
- Directory matching MUST use only the `longest-prefix-wins` rule defined by the pinned `release-owners.json` configuration. An ambiguous match, missing mapping, unreadable/malformed configuration, or unclassified path is a hard failure. The responsibility matrix MUST NOT supply a precedence rule.

The resolver MUST record the matched `release-owners.json` rule identifier, the configuration Git blob SHA (`matrix_revision_sha`), the matching rule, and the owner set for every path. `matrix_revision_sha` MUST equal the Git blob SHA of the exact configuration identified by `owner_mapping_source.config_path`; this is its sole meaning and forms a one-to-one traceable reference to that source. It MUST NOT identify or hash `responsibility-matrix.md`. The resolver MUST NOT infer an owner from a filename, PR title, worker prompt, prior PR, or a nearest-looking directory.

### 3.4 High-risk overlays

High-risk classification is additive and cannot be disabled by labels or path mapping:

| Change class | Mandatory overlay |
| --- | --- |
| Forget / erasure authority or lifecycle | Owner D AND Owner I |
| Fence / anti-resurrection / suppression authority | Owner D AND Owner I |
| Authentication / authorization / security boundary | Owner D AND Owner I |
| Release-train governance and acknowledgement control plane | Owner A AND META_GOV |

If a change belongs to more than one class, all overlays apply. If the classifier cannot determine whether a changed path or semantic change belongs to a high-risk class, the PR is ineligible for fast-track and MUST receive strict owner review.

For `META_GOV`, the authoritative identity and authorization record MUST exist in `release-owners.json` or the controlled master Owner registry and MUST bind the immutable owner identity, authorized stewards, and validity interval. The pinned base `release-owners.json` currently contains no `META_GOV` registration. Therefore any PR whose Issue declaration, path mapping, or high-risk overlay requires `META_GOV` MUST fail closed for fast-track until an approved registration is present and independently verified; it MUST return to the full strict release-train review. No label, inferred identity, `responsibility-matrix.md` row (which is informational and non-authoritative), or worker assertion can implicitly authorize `META_GOV`.

### 3.5 Resolution output and fail-closed cases

The `input_digest` MUST be SHA-256 over RFC 8785 canonical JSON of exactly these inputs: (1) the linked Issue metadata snapshot, including Issue number, state, labels, and structured ownership metadata; (2) `diff_manifest_digest`; (3) the fixed Owner mapping configuration identity consisting of target base commit SHA plus raw-file SHA-256 of `scripts/ci/config/release-owners.json`; and (4) the high-risk-domain rule-set identifier and immutable version. No timestamps, unordered collections, display names, or ambient defaults may enter the digest. Missing any input makes resolution ineligible.

The resolver MUST emit a deterministic resolution record containing the Issue owner set, per-path owner map, high-risk overlays, sorted final `required_owners`, `release-owners.json` configuration revision (`matrix_revision_sha`), input digest, and a verdict. The final set MUST be non-empty.

The following conditions MUST produce an ineligible verdict: no valid linked Issue; no valid owner declaration; empty final owner set; unknown owner identifier; missing, stale, or mismatched `release-owners.json` mapping configuration; any changed path without exactly resolvable ownership; unresolved path-mapping conflict; unavailable high-risk classifier; or an incomplete diff manifest. No caller may override these failures with an acknowledgement.

## 4. Single-owner acknowledgement: `AIMBA_OWNER_ACK`

### 4.1 Required payload

Each owner acknowledgement MUST conform to the `OwnerAck` definition in the companion JSON Schema and contain all of the following:

| Field | Meaning and constraint |
| --- | --- |
| `schema_version` | Contract schema version, exactly `1.0`. |
| `kind` | Exactly `AIMBA_OWNER_ACK`. |
| `ack_id` | Globally unique UUID for this acknowledgement. |
| `repository` | Canonical `owner/name` repository identity. |
| `pr_number` | Positive GitHub PR number. |
| `issue_number` | The single linked same-repository Issue number. |
| `head_sha` | Exact lowercase 40-hex PR head SHA; abbreviated SHAs are forbidden. |
| `content_diff_digest` | 64-hex SHA-256 digest of the canonical diff manifest. |
| `target_release_branch` | Exact existing `release/YYYY-MM-DD` target branch. |
| `owner_id` | One of `A`–`I` or `META_GOV`. |
| `ack_principal` | Authenticated human principal: GitHub login, immutable GitHub user ID, and session UUID. |
| `pr_author` | PR author identity snapshot used for anti-self-approval. |
| `execution_worker` | Authenticated execution-worker human principal with immutable GitHub user ID and session UUID; it MUST use the same `Principal` identity shape as `ack_principal`. |
| `issued_at`, `expires_at` | RFC 3339 timestamps; expiry MUST be later than issue time and within the centrally governed acknowledgement TTL. |
| `verdict` | Exactly `APPROVE`; other verdicts cannot satisfy completeness. |
| `evidence_ids` | One or more immutable evidence identifiers. |
| `authorization` | Controlled-channel issuer, key ID, signature algorithm, and signature bytes. |

### 4.2 Identity and authorization

An acknowledgement is valid only when the controlled channel authenticates the principal as an authorized steward for the named owner at issuance time and verifies the signature over the canonical payload. The verifier MUST compare immutable identities, not display names.

The acknowledgement principal MUST be distinct from both the PR author and the execution worker. The execution worker MUST be captured using the same immutable identity tuple (`github_user_id`, `session_uuid`) as `ack_principal`. The verifier MUST compare `ack_principal.github_user_id` with `pr_author.github_user_id`; it MUST compare both immutable `github_user_id` and `session_uuid` between the acknowledgement principal, `execution_worker`, and acknowledgements across Owner slots. `github_login` or display names MUST NOT be used as identity keys. It MUST reject a matching immutable human identity or session across different Owner slots, even when the `owner_id` labels differ. Changing worker identity after acknowledgement invalidates the acknowledgement. A single human, account, session, or worker MUST NOT satisfy two owner slots merely by changing the displayed owner label.

A free-text `AIMBA_OWNER_ACK` comment, PR-body declaration, label, unsigned JSON attachment, bot-generated approval, or worker-authored evidence is non-authoritative and MUST be rejected. A controlled channel MUST enforce role authorization, session identity ratcheting, anti-replay, and signature verification.

### 4.3 Expiry

The expiry timestamp MUST be evaluated against the repository's centrally ratified approval-expiry policy (including the applicable #3423 rules). This contract introduces no competing TTL constant. An absent, unreadable, expired, revoked, or policy-incompatible expiry rule makes the acknowledgement invalid. Clock uncertainty or inability to establish trusted UTC time MUST fail closed.

## 5. Aggregate attestation: `PRE_RELEASE_OWNER_COMPLETE`

The controlled governance service MUST create a signed aggregate only after it independently recomputes Required-Owner Resolution and validates every individual acknowledgement. The aggregate MUST conform to `PreReleaseOwnerComplete` and record:

- `attestation_id`, schema version, repository, PR number, linked Issue number, target release branch, exact `head_sha`, and `content_diff_digest`;
- exact sorted `required_owners` and `acked_owners` arrays;
- the acknowledgement IDs, owner IDs, signer immutable user IDs, signer `session_uuid` values, and exact SHA for every accepted acknowledgement;
- the pinned `release-owners.json` configuration Git blob SHA (`matrix_revision_sha`) and Required-Owner resolution digest;
- the required-check configuration digest and a per-check snapshot (name, conclusion, completion time, and checked head SHA);
- `required_checks_policy_ref` and `required_checks_policy_digest`: the immutable reference and SHA-256 of the exact authoritative required-check policy snapshot used for this decision; both are mandatory and the digest MUST equal `required_check_config_digest`.
- Each `RequiredCheck` MUST bind `check_run_id`, trusted `app_id` (GitHub Actions is `15368`), `status: COMPLETED`, `conclusion: SUCCESS`, completion time, and exact checked HEAD SHA. Any missing check, missing run ID, untrusted/mismatched app ID, non-COMPLETED status, or non-SUCCESS conclusion MUST fail closed. The authoritative source is the target branch's live GitHub branch-protection required-status-check configuration plus applicable active repository rulesets, read from GitHub's protection/ruleset APIs at decision time; canonicalize and hash the complete returned policy snapshot. A workflow inventory or check runs observed on a PR is not an authoritative required-check policy. If the API source is unavailable or cannot be pinned, fast-track is forbidden.
- a validation summary (PASS/FAIL, validated SHA, validator identity, policy digest, and unresolved-error list);
- `attestation_stage` and `merge_commit_sha` (null only before merge; mandatory after the controlled merge);
- issuance time, expiry time, issuer identity, key ID, signature algorithm, and signature.

Completeness requires exact set equality: `acked_owners == required_owners`. A superset containing an unauthorized owner does not repair a missing required owner. Duplicate owner entries, duplicate acknowledgement IDs, mismatched PR/Issue/repository/SHA, stale check snapshots, failed or pending required checks, unresolved validation errors, invalid signatures, or expired attestations MUST invalidate the aggregate.

The pre-merge stage MUST set `attestation_stage: READY_TO_MERGE` and `merge_commit_sha: null`. Only the controlled merge engine may advance it to `MERGED` and bind the resulting exact merge commit SHA. A post-merge certificate MUST identify the one PR and one merge commit it covers; it MUST NOT authorize adjacent or unlisted commits.

## 6. Invalidation, re-acknowledgement, and baseline synchronization

An acknowledgement or aggregate MUST be invalidated when any of the following occurs:

1. The PR head SHA changes, including a force-push or new commit.
2. The content diff digest or changed-path set changes.
3. A new path, rename endpoint, or semantic change adds an owner or high-risk overlay.
4. The linked Issue, owner labels, structured ownership metadata, or the pinned `release-owners.json` mapping configuration or its Git blob revision changes.
5. An acknowledgement expires, is revoked, loses authorization, or fails signature/identity verification.
6. A new `CHANGES_REQUESTED` review is submitted by an authorized reviewer.
7. The PR author, execution worker, target release branch, merge base, required-check configuration, or security/freeze state changes in a way that affects eligibility.
8. A conflict is resolved manually or a merge operation introduces content not represented by the acknowledged diff.

A new head SHA always requires a new SHA-bound acknowledgement payload. A baseline-only synchronization MAY use a reduced re-confirmation workflow only when the controlled verifier proves all of the following: no conflict occurred; the complete old/new path set is identical; the canonical content diff digest is identical; no owner or high-risk classification changed; the linked Issue and `release-owners.json` configuration revision (`matrix_revision_sha`) is unchanged; and the new exact head SHA is recorded. Each required owner MUST explicitly re-confirm the new SHA through the controlled channel. The old acknowledgement is evidence of the prior decision only; it MUST NOT be represented as an acknowledgement of the new SHA.

Any substantive change requires fresh acknowledgement from the entire recomputed required-owner set. A manual conflict resolution is substantive regardless of whether the resulting patch appears similar. If the verifier cannot prove baseline-only synchronization, the PR MUST follow the full strict-review path.

## 7. Fast-track eligibility: necessary and sufficient conditions

A PR is eligible to omit the duplicated strict Owner review only if **every** condition below is true at the same decision snapshot:

1. The target is a currently valid, remotely verified active `release/YYYY-MM-DD` branch; it is not a future or expired release branch.
2. Exactly one valid, open, same-repository linked Issue exists and its ownership declarations are valid.
3. The complete PR diff is available and every path is mapped by the pinned authoritative `release-owners.json` configuration using `longest-prefix-wins`.
4. The high-risk classifier completed and every mandatory overlay is present.
5. The recomputed `required_owners` is non-empty and exactly equals the aggregate's `acked_owners`.
6. Every owner acknowledgement is authorized, independently signed, unexpired, non-revoked, non-self-approved, and bound to the exact current 40-character `head_sha` and diff digest.
7. The aggregate signature is valid and its repository, PR, Issue, target branch, SHA, `release-owners.json` configuration blob SHA (`matrix_revision_sha`), and policy digest match the current snapshot.
8. Every required branch-protection / CI check in the current authoritative required-check configuration is `COMPLETED + SUCCESS` on the exact current head SHA; no stale or missing check is accepted.
9. The PR has no unresolved review request, authorized `CHANGES_REQUESTED`, `hold`, `do-not-merge`, security freeze, release freeze, or other blocking state.
10. The merge is performed only by the controlled merge engine with an atomic expected-head-SHA compare-and-swap. The engine records the exact merge commit SHA in the aggregate.
11. The release train independently verifies the post-merge certificate and proves that the covered merge commit is the only authorized PR contribution being fast-tracked.

These conditions are jointly necessary and sufficient; no partial score, owner-count threshold, manual override, label, or free-text declaration can substitute for one. If any condition is false, unknown, stale, or unavailable, the result MUST be `STRICT_OWNER_REVIEW_REQUIRED`. Fast-track waives only the duplicated strict Owner review explicitly covered here; it never waives required CI, release approval, independent review, branch rules, or security controls.

## 8. Mandatory Fail-Closed downgrade triggers

The following states MUST immediately remove fast-track eligibility and return the PR to strict Owner review:

- missing, malformed, unsigned, expired, revoked, or mismatched acknowledgement or aggregate;
- any missing or unresolved required owner;
- path not mapped by the authoritative `release-owners.json` configuration or an ambiguous owner mapping;
- manual conflict resolution or changed content after synchronization;
- SHA, diff digest, Issue, `release-owners.json` configuration revision, policy, merge-base, or required-check snapshot drift;
- `CHANGES_REQUESTED`, `hold`, `do-not-merge`, security freeze, or release freeze;
- required check absent, pending, cancelled, stale, or unsuccessful;
- direct push, manual merge, or merge commit not issued by the controlled merge engine;
- inability to verify the merge commit's exact PR coverage.

The downgrade MUST be monotonic for the affected snapshot: once invalidated, an old attestation cannot be revived by restoring a label or reverting bytes. A fresh resolution and new acknowledgements are required.

## 9. L-01 through L-07 adversarial matrix and acceptance vectors

| ID | Attack path | Mandatory defense | Positive / negative acceptance |
| --- | --- | --- | --- |
| L-01 | Under-report owners by declaring one Issue label while changing another domain or high-risk path. | Recompute the union of Issue declarations, every diff path, and overlays; unmapped path fails closed. | PASS: A + E + D + I all appear when independently required. FAIL: a missing path mapping or omitted I blocks fast-track. |
| L-02 | Worker writes a comment and impersonates an owner, or one principal fills multiple slots. | Controlled signature, authorization lookup, immutable `github_user_id` and `session_uuid` comparison, and author/worker separation. | PASS: distinct authorized principals and sessions sign. FAIL: worker self-ack, bot comment, matching immutable human ID or session across different Owner slots (even with different `owner_id` labels), or unsigned payload. |
| L-03 | Push a new commit after approval (TOCTOU). | Every ACK and aggregate bind the exact 40-hex head SHA; merge uses expected-SHA CAS. | PASS: unchanged exact SHA. FAIL: one-character SHA drift or force-push. |
| L-04 | Add an unauthorized commit directly to the release branch or hide a manual conflict edit. | One-PR/one-merge-commit coverage; controlled engine only; train verifies exact merge SHA. | PASS: certificate covers the exact PR merge commit. FAIL: adjacent commit, direct push, or unlisted conflict edit. |
| L-05 | Hide substantive edits inside a release-base synchronization. | Compare complete path set and canonical diff digest; require explicit current-SHA re-confirmation even for proven baseline-only sync. | PASS: conflict-free identical diff receives re-confirmation. FAIL: any conflict or changed blob requires full re-ack. |
| L-06 | Manually merge while a required check is red or bypass the controlled engine. | Current required-check snapshot plus controlled-engine-only merge authorization. | PASS: all configured required checks succeed on exact SHA. FAIL: missing/pending/failed check or manual merge. |
| L-07 | Replay an old approval across expiry or release branches. | Expiry policy, target release branch, exact SHA, and policy revision are all bound and revalidated. | PASS: current, unexpired, same-branch attestation. FAIL: expired, revoked, or cross-release replay. |

### 9.1 Minimum machine-readable test vectors

| Vector | Input | Expected result |
| --- | --- | --- |
| V-01 Complete coverage | Required owners `[A, D, I, META_GOV]`; four distinct valid acknowledgements on one exact SHA; checks all successful. | Eligible, subject to every §7 predicate. |
| V-02 Missing one owner | Required owners `[A, D, I]`; acknowledgements `[A, D]`. | Reject: incomplete owner set. |
| V-03 SHA drift | ACK head SHA differs from current PR head by one hex digit. | Reject: stale acknowledgement. |
| V-04 Self-approval / cross-slot identity collision | ACK principal's immutable `github_user_id` matches the PR author's immutable `github_user_id`, either immutable `github_user_id` or `session_uuid` matches the execution worker, or the same immutable human identity/session appears in acknowledgements for different Owner slots. | Reject: identity collision, including cross-Owner-slot reuse regardless of differing `owner_id` labels. |
| V-05 Scope expansion | New diff path maps to Owner E after A/D/I acknowledgements. | Recompute set; require E and fresh full acknowledgement after substantive change. |
| V-06 Unmapped path | One changed path has no unique Owner mapping under `release-owners.json`. | Reject: owner resolution incomplete. |
| V-07 Expiry / replay | Expired ACK or ACK issued for another release branch. | Reject: expired or wrong target. |
| V-08 Baseline-only sync | No conflicts; identical path set and diff digest; new head SHA; every owner re-confirms new SHA. | Eligible only after new-SHA acknowledgements and all §7 checks. |
| V-09 Conflict resolution | Manual resolution changes even one resulting blob. | Reject old ACKs; strict review and full re-ack. |
| V-10 Required check failure | One currently required check is pending, absent, or unsuccessful. | Reject: CI gate incomplete. |
| V-11 CHANGES_REQUESTED | New authorized change request after acknowledgement. | Immediately downgrade to strict review. |
| V-12 Forged aggregate | Aggregate owner set, PR number, signature, or merge SHA does not match recomputed evidence. | Reject: aggregate invalid. |

## 10. Downstream interface boundaries

- **#3857 — verifier**: consumes the linked Issue, full diff, the authoritative `release-owners.json` mapping configuration (not the informational `responsibility-matrix.md`), high-risk classifier, identity evidence, expiry policy, and current required-check configuration; emits deterministic resolution and validation results. It MUST NOT mint human owner signatures.
- **#3858 — controlled merge engine**: consumes a valid pre-merge aggregate, uses exact-head compare-and-swap, merges only the authorized PR, and binds the resulting merge commit SHA. It MUST reject stale SHA and bypass attempts.
- **#3859 — release-train verifier**: consumes the post-merge aggregate, checks one-PR/one-merge-commit coverage and current release policy, and skips strict Owner review only when §7 is fully satisfied. It MUST return to strict review on every unknown or invalid state.

These interfaces are contracts, not claims that the downstream implementations already exist. No implementation behavior is inferred from this document.

## 11. Invariant and repository boundary

This contract preserves the existing invariant set **I-01 through I-24**. It does not define, imply, or authorize any new invariant beyond I-24. It is documentation and schema only: no `crates/**`, Rust source, application implementation, CI script, generated work-item index, or unrelated governance anchor is part of this change. Changes to this contract and both language mirrors MUST be made in one change set and MUST preserve semantic parity under I-23 / I-24.

## 12. Normative references

- [Architecture document management policy](../../../00-governance/architecture-document-management-policy.md) and its metadata schema.
- [Issue #3856](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856): required scope and acceptance criteria.
- [Issue #3401](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401): release-train and high-risk Owner D / Owner I joint approval context.
- [Issue #3423](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3423): approval expiry and human attestation separation; this contract MUST NOT redefine its expiry policy.

## Appendix: Machine-Readable JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Pre-Release Owner Acknowledgement and Aggregate Attestation",
  "description": "Structural schema for AIMBA_OWNER_ACK and PRE_RELEASE_OWNER_COMPLETE. Identity authorization, signature verification, owner-set equality, expiry policy, and current GitHub state require semantic verification outside JSON Schema.",
  "oneOf": [
    {
      "$ref": "#/$defs/OwnerAck"
    },
    {
      "$ref": "#/$defs/PreReleaseOwnerComplete"
    }
  ],
  "$defs": {
    "OwnerId": {
      "type": "string",
      "enum": [
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "H",
        "I",
        "META_GOV"
      ]
    },
    "Sha1": {
      "type": "string",
      "pattern": "^[0-9a-f]{40}$",
      "description": "Exact lowercase 40-character Git commit SHA."
    },
    "Sha256": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$",
      "description": "Lowercase SHA-256 digest."
    },
    "Uuid": {
      "type": "string",
      "format": "uuid"
    },
    "Principal": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "github_login",
        "github_user_id",
        "session_uuid"
      ],
      "properties": {
        "github_login": {
          "type": "string",
          "minLength": 1
        },
        "github_user_id": {
          "type": "string",
          "pattern": "^[1-9][0-9]*$"
        },
        "session_uuid": {
          "$ref": "#/$defs/Uuid"
        }
      }
    },
    "Signature": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "channel",
        "issuer",
        "key_id",
        "algorithm",
        "value"
      ],
      "properties": {
        "channel": {
          "const": "controlled-github-attestation"
        },
        "issuer": {
          "type": "string",
          "minLength": 1
        },
        "key_id": {
          "type": "string",
          "minLength": 1
        },
        "algorithm": {
          "enum": [
            "Ed25519",
            "ECDSA-P256-SHA256",
            "RSA-PSS-SHA256"
          ]
        },
        "value": {
          "type": "string",
          "minLength": 32,
          "pattern": "^[A-Za-z0-9_+/=-]+$",
          "description": "Encoded signature bytes; verifier MUST verify against the canonical payload."
        }
      }
    },
    "OwnerAck": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "kind",
        "ack_id",
        "repository",
        "pr_number",
        "issue_number",
        "head_sha",
        "content_diff_digest",
        "target_release_branch",
        "owner_id",
        "ack_principal",
        "pr_author",
        "execution_worker",
        "issued_at",
        "expires_at",
        "verdict",
        "evidence_ids",
        "authorization"
      ],
      "properties": {
        "schema_version": {
          "const": "1.0"
        },
        "kind": {
          "const": "AIMBA_OWNER_ACK"
        },
        "ack_id": {
          "$ref": "#/$defs/Uuid"
        },
        "repository": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"
        },
        "pr_number": {
          "type": "integer",
          "minimum": 1
        },
        "issue_number": {
          "type": "integer",
          "minimum": 1
        },
        "head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "content_diff_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "target_release_branch": {
          "type": "string",
          "pattern": "^release/[0-9]{4}-[0-9]{2}-[0-9]{2}$"
        },
        "owner_id": {
          "$ref": "#/$defs/OwnerId"
        },
        "ack_principal": {
          "$ref": "#/$defs/Principal"
        },
        "pr_author": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "github_login",
            "github_user_id"
          ],
          "properties": {
            "github_login": {
              "type": "string",
              "minLength": 1
            },
            "github_user_id": {
              "type": "string",
              "pattern": "^[1-9][0-9]*$"
            }
          }
        },
        "execution_worker": {
          "$ref": "#/$defs/Principal"
        },
        "issued_at": {
          "type": "string",
          "format": "date-time"
        },
        "expires_at": {
          "type": "string",
          "format": "date-time"
        },
        "verdict": {
          "const": "APPROVE"
        },
        "evidence_ids": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/Uuid"
          }
        },
        "authorization": {
          "$ref": "#/$defs/Signature"
        }
      }
    },
    "PathOwnerEntry": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "path",
        "change_kind",
        "owner_ids",
        "matrix_rule_id"
      ],
      "properties": {
        "path": {
          "type": "string",
          "minLength": 1
        },
        "change_kind": {
          "enum": [
            "added",
            "modified",
            "deleted",
            "renamed-old",
            "renamed-new",
            "copied-source",
            "copied-destination"
          ]
        },
        "owner_ids": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "matrix_rule_id": {
          "type": "string",
          "minLength": 1,
          "description": "Identifier of the matched path-prefix rule from scripts/ci/config/release-owners.json; not an identifier from responsibility-matrix.md."
        }
      }
    },
    "OwnerResolution": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "issue_owner_ids",
        "path_owner_entries",
        "high_risk_overlays",
        "required_owners",
        "matrix_revision_sha",
        "diff_manifest_digest",
        "resolution_digest",
        "verdict",
        "input_digest",
        "owner_mapping_source"
      ],
      "properties": {
        "issue_owner_ids": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          },
          "minItems": 1
        },
        "path_owner_entries": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/PathOwnerEntry"
          }
        },
        "high_risk_overlays": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "enum": [
              "FORGET",
              "FENCE",
              "AUTH",
              "RELEASE_TRAIN_GOVERNANCE"
            ]
          }
        },
        "required_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "matrix_revision_sha": {
          "$ref": "#/$defs/Sha1",
          "const": "eae0b46a381549b10994f5dfdf0803dc393285df",
          "description": "Sole meaning: Git blob SHA of the exact scripts/ci/config/release-owners.json configuration version used for path-to-Owner mapping. MUST equal the blob SHA identified by owner_mapping_source.config_path at owner_mapping_source.base_commit_sha; it never identifies responsibility-matrix.md."
        },
        "diff_manifest_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "resolution_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "verdict": {
          "const": "PASS"
        },
        "input_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "owner_mapping_source": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "config_path",
            "base_commit_sha",
            "file_sha256"
          ],
          "properties": {
            "config_path": {
              "const": "scripts/ci/config/release-owners.json",
              "description": "The only normative path-to-Owner mapping and longest-prefix-wins precedence source."
            },
            "base_commit_sha": {
              "$ref": "#/$defs/Sha1",
              "description": "Exact lowercase 40-hex target release branch base commit SHA containing the authoritative release-owners.json configuration; MUST match the live target release branch base commit."
            },
            "file_sha256": {
              "const": "697ab999028bac1b72aac96f5691848721443d78b83d4bf5153c09d69b3da87c",
              "description": "SHA-256 of the raw UTF-8 bytes at config_path for base_commit_sha."
            }
          },
          "description": "One-to-one provenance for matrix_revision_sha: identifies the exact authoritative path-mapping configuration whose Git blob SHA is matrix_revision_sha. responsibility-matrix.md is informational/non-authoritative and is not a valid mapping source."
        }
      }
    },
    "RequiredCheck": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "check_name",
        "check_run_id",
        "app_id",
        "status",
        "conclusion",
        "completed_at",
        "checked_head_sha"
      ],
      "properties": {
        "check_name": {
          "type": "string",
          "minLength": 1
        },
        "conclusion": {
          "const": "SUCCESS"
        },
        "completed_at": {
          "type": "string",
          "format": "date-time"
        },
        "checked_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "check_run_id": {
          "type": "integer",
          "minimum": 1
        },
        "app_id": {
          "type": "integer",
          "const": 15368,
          "description": "Trusted GitHub Actions application identity."
        },
        "status": {
          "const": "COMPLETED"
        }
      }
    },
    "ValidationSummary": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "result",
        "validated_head_sha",
        "validated_at",
        "validator_id",
        "policy_digest",
        "unresolved_errors"
      ],
      "properties": {
        "result": {
          "enum": [
            "PASS",
            "FAIL"
          ]
        },
        "validated_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "validated_at": {
          "type": "string",
          "format": "date-time"
        },
        "validator_id": {
          "type": "string",
          "minLength": 1
        },
        "policy_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "unresolved_errors": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "result": {
                "const": "PASS"
              }
            },
            "required": [
              "result"
            ]
          },
          "then": {
            "properties": {
              "unresolved_errors": {
                "maxItems": 0
              }
            }
          }
        }
      ]
    },
    "OwnerAckReference": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "ack_id",
        "owner_id",
        "ack_head_sha",
        "principal_user_id",
        "ack_blob_digest",
        "session_uuid"
      ],
      "properties": {
        "ack_id": {
          "$ref": "#/$defs/Uuid"
        },
        "owner_id": {
          "$ref": "#/$defs/OwnerId"
        },
        "ack_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "principal_user_id": {
          "type": "string",
          "pattern": "^[1-9][0-9]*$"
        },
        "ack_blob_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "session_uuid": {
          "$ref": "#/$defs/Uuid"
        }
      }
    },
    "PreReleaseOwnerComplete": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "kind",
        "attestation_id",
        "repository",
        "pr_number",
        "issue_number",
        "target_release_branch",
        "head_sha",
        "content_diff_digest",
        "owner_resolution",
        "required_owners",
        "acked_owners",
        "owner_ack_refs",
        "required_check_config_digest",
        "required_check_snapshot",
        "validation_summary",
        "attestation_stage",
        "merge_commit_sha",
        "issued_at",
        "expires_at",
        "authorization",
        "required_checks_policy_ref",
        "required_checks_policy_digest"
      ],
      "properties": {
        "schema_version": {
          "const": "1.0"
        },
        "kind": {
          "const": "PRE_RELEASE_OWNER_COMPLETE"
        },
        "attestation_id": {
          "$ref": "#/$defs/Uuid"
        },
        "repository": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"
        },
        "pr_number": {
          "type": "integer",
          "minimum": 1
        },
        "issue_number": {
          "type": "integer",
          "minimum": 1
        },
        "target_release_branch": {
          "type": "string",
          "pattern": "^release/[0-9]{4}-[0-9]{2}-[0-9]{2}$"
        },
        "head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "content_diff_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "owner_resolution": {
          "$ref": "#/$defs/OwnerResolution"
        },
        "required_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "acked_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "owner_ack_refs": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/OwnerAckReference"
          }
        },
        "required_check_config_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "required_check_snapshot": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/RequiredCheck"
          }
        },
        "validation_summary": {
          "$ref": "#/$defs/ValidationSummary"
        },
        "attestation_stage": {
          "enum": [
            "READY_TO_MERGE",
            "MERGED"
          ]
        },
        "merge_commit_sha": {
          "anyOf": [
            {
              "$ref": "#/$defs/Sha1"
            },
            {
              "type": "null"
            }
          ]
        },
        "issued_at": {
          "type": "string",
          "format": "date-time"
        },
        "expires_at": {
          "type": "string",
          "format": "date-time"
        },
        "authorization": {
          "$ref": "#/$defs/Signature"
        },
        "required_checks_policy_ref": {
          "type": "string",
          "minLength": 1
        },
        "required_checks_policy_digest": {
          "$ref": "#/$defs/Sha256"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "attestation_stage": {
                "const": "READY_TO_MERGE"
              }
            },
            "required": [
              "attestation_stage"
            ]
          },
          "then": {
            "properties": {
              "merge_commit_sha": {
                "type": "null"
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "attestation_stage": {
                "const": "MERGED"
              }
            },
            "required": [
              "attestation_stage"
            ]
          },
          "then": {
            "properties": {
              "merge_commit_sha": {
                "$ref": "#/$defs/Sha1"
              }
            }
          }
        }
      ]
    }
  }
}
```
