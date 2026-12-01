---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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

The work was carried out by a subagent session spawned by a coordinating session, working from the
assignment reproduced in `prompt-v1.md`. The platform recorded no AI session identity for this work,
so the session identity is `NOT_RECORDED`; no free-text session label is asserted.

## Actual AI input

The executed assignment is the text reproduced in `prompt-v1.md`: take the already-complete
baseline branch `feat/2026-12-01-authz-baseline-rebuild` at commit `13b263e4bc`, register the work
item described below under a verified-free claim number, and open it as a pull request against
`main` through the repository's governance flow without merging.

## AI-visible output

The branch under review carries the authorization work itself. What it changes, in the words of the
code it adds:

- `PolicyDomain` is no longer a single `OpaqueId` wrapper. It is a three-dimensional key —
  tenant, grant domain, and issuer — with a hand-written `Hash` and `Eq` over all three components,
  because the derived implementation over the replaced field could not distinguish two domains that
  differ only in their grant domain or issuer. Every #2096 public symbol that consumed the old
  tuple shape was migrated rather than removed.
- `InvalidationSeq` is a newtype with checked ordering and a single constructor path, and
  `InvalidationEvent` now carries `sequence: InvalidationSeq` instead of a bare integer, so an
  event cannot be assembled out of order or compared against an unrelated counter.
- `EpochRegistry::watermark(&PolicyDomain)` reports the highest sequence per domain. Watermarks are
  monotonic per domain and independent across domains; a watermark request for a domain the
  registry has never observed fails closed instead of answering zero.
- The clock-regression path is fixed per domain: a regressing timestamp on one domain no longer
  suppresses or advances another domain's watermark.
- `ReasonCode` gains six variants plus a `from_wire` constructor that maps wire strings to those
  variants and rejects unknown strings, replacing the previous stringly-typed reason channel.

The registration side of this work item is the manifest, this evidence file, the INDEX membership
row, and a create-only claim record. Local verification of the branch, re-run by the coordinating
session rather than asserted from the implementation report, was `cargo test -p memory-authorization`
(142 unit tests and 2 doc tests passing), `cargo clippy -p memory-authorization --all-targets -- -D
warnings` (exit 0), and `cargo fmt --check` (exit 0).

The pull request is #2145 and its claim is `refs/heads/aid-claims/AID-2026-822` at commit
`f37b6b2c417d293205f0f534a888cd61b5620686`, created by `scripts/ci/claim_work_item.py` after the pull
request existed, because the create-only claim record binds the pull request number at creation time
and that number cannot exist before the pull request does. The claim record and the pull request
number are appended to the manifest evidence block in this second commit for the same reason.
