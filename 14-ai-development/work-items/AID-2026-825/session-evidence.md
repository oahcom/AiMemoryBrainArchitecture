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

Registration record for the §14 decision-cache unit of the five-way split ruled
by the Owner (`reply-6b0ce1c9-112443.md`, Q1 = B). All five units are registered
in one commit on `feat/2026-12-01-authz-baseline-rebuild`; this one covers the
twelve-dimension cache key. The platform recorded no AI session identity, so the
session identity is `NOT_RECORDED`.

## Actual AI input

来源：实际下发给子代理的任务书 — `prompt-v1.md` in this directory holds that
task book verbatim (including the "Windows PowerShell，禁止 WSL" header), plus
the two follow-up constraints that arrived with it. The ChatGPT-side original
ruling request behind the branch itself is `NOT_AVAILABLE`: this subagent never
saw it, and nothing here reconstructs it.

The registration assignment is: check out
`feat/2026-12-01-authz-decision-cache-twelve-rb` in a fresh worktree, merge
`origin/main` at `5a7e9f969e` (which carries #2145's three-dimensional
`PolicyDomain`, `InvalidationSeq`, `watermark(&PolicyDomain)`, `ReasonCode` and
`EpochAhead`/`authorize_at_current_epoch`) into it without rebasing or force
pushing, run the crate's tests, clippy and fmt, write the manifest and this
evidence file, render the INDEX row, then claim it with a create-only claim
record bound to the registration pull request. Do not rebase the branch; do not
merge the pull request.

## AI-visible output

Two crate files change over the branch's three commits (+1661 / -231):
`crates/memory-authorization/src/decision_cache.rs` and the new
`crates/memory-authorization/tests/export_surface.rs`. Registration adds the
work-item directory and its INDEX row; the catch-up merge adds no conflict,
pulling in only main's `epoch_registry.rs` additions and
`tests/epoch_monotonic_authorization.rs` (+126).

The branch keeps main's ten-dimension cache alive and stops it from pretending to
be §14:

- `DecisionCacheKey`, `AuthorizationDecisionCache` and `CacheEntry::new` keep
  their v1 shape and semantics (Owner ruling O-6). The ten-dimension
  implementation is preserved verbatim in a private `legacy` module and
  re-exported under its original names, and the root whitelist does not grow —
  the `decision_cache` root exports stay the five names they were.
- `PolicyDecisionCacheKey` is a separate type over `DecisionBindings`: §14's
  twelve dimensions, the delegation chain reference carried over from v1, and
  the whole three-dimensional `PolicyDomain`. Key construction is the write gate,
  so a missing dimension is refused before anything is stored, and the canonical
  form is length-prefixed per dimension so two dimensions holding the same string
  cannot collide and the applicable `ScopeRef` set is order-insensitive.
- Two `compile_fail` doctests pin the separation: neither key type can be passed
  where the other is expected, so no adapter can downgrade a §14 decision onto
  the legacy cache or vice versa. A v1 key binds no `PermissionEpoch` and no
  `PolicyDomain`, so it can never prove epoch currency.
- The lifecycle is §14's eight invalidation events. Six are instants and live in
  `ValidityBounds` — decision, credential, delegation, session, policy validity
  end, ownership/applicability scope-binding invalidation. Two are events and
  live in `CacheState` — `PermissionEpoch` advancement and receipt of an
  applicable revocation event. An entry's expiry is the earliest of the six
  instants it can order, which the test
  `decision_cache_v2_expiry_is_earliest_of_the_six_instants` exercises directly.
- `CacheState` requires four proofs (`epoch_current`, `epoch_continuous`,
  `revocation_clear`, `scope_binding_valid`) before either path will act;
  `provable()` turns any `false` into `CacheError::ValidityUnknown` rather than a
  stale hit.
- `insert_v2` stores nothing it cannot prove, and a DENY is cacheable only
  through `CacheEntry::negative`, which declares the negative decision
  authoritative for that exact key.
- `lookup_v2` returns `Miss` — meaning "reauthorize" — for an unproven epoch, a
  broken high-water mark, another domain, an unparsable clock, a corrupt entry,
  or any bound that is no longer current. TTL is an upper bound, never proof.
- `invalidate` drops the matching entry on receipt of an applicable revocation
  event, without waiting for TTL or a refresh.

## Verification recorded here

Run at the merged head `e15cf23427` in a dedicated worktree, not statically:

- `cargo test -p memory-authorization`: 177 tests passed, 0 failed, 0 ignored —
  lib 170, `tests/epoch_monotonic_authorization.rs` 5,
  `tests/export_surface.rs` 2 — plus 4 doc tests passed, two of which are the
  `compile_fail` pins (`decision_cache::PolicyDecisionCacheKey`, lines 99 and
  107 of `decision_cache.rs`) that reject feeding either key type to the other.
  The 5 epoch tests and the `PermissionEpoch::new`/`epoch_registry.rs` additions
  come from main's #2145/#2134 work pulled in by the merge.
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: exit 0,
  no diagnostics.
- `cargo fmt -p memory-authorization -- --check`: exit 0, no diff.

Public-surface checks after the merge, all as required:

- `git grep -n "EpochDomain" -- crates/memory-authorization`: no hits.
- `crates/memory-authorization/src/lib.rs` is byte-identical to `origin/main`
  (blob `6a497c5fe7`), so the root `pub use decision_cache::{...}` whitelist is
  main's five names unchanged.
- `git grep -n "PolicyDecisionCacheKey" -- crates/memory-authorization/src/lib.rs`:
  no hits; the §14 key is reachable only through the
  `memory_authorization::decision_cache::` path.

The ten-dimension `DecisionCacheKey`, `AuthorizationDecisionCache` and
`CacheEntryValidity` signatures are preserved verbatim: the legacy module's
public items differ from main's file only by the private `CacheEntry` →
`LegacyEntry` rename that frees the name for the v2 entry type.

## Known uncovered items

- The two event-shaped invalidations are modelled as `CacheState` booleans. No
  event-store subscription drives them, so the two-thirds of §14 that says "receipt
  of an applicable revocation event" is contract-only until a consumer wires it.
- No persistence: `DecisionCache` is a bounded in-process map guarded by a
  `Mutex`. There is no restart, eviction-under-contention or multi-process case.
- The legacy ten-dimension cache is retained, not migrated, and no caller is
  switched to the §14 path by this branch.
- `invalidate` takes one key; bulk invalidation by epoch or by domain is not
  provided.

## Claim provenance

- claim 由 `claim_work_item_id.py` 执行。
- 因 REST `git/trees`、`git/blobs`、`refs/heads/main` 读取响应发生 `IncompleteRead`（原样错误行：`IncompleteRead(981780 bytes read, 25837 more expected)`）。
- 执行侧使用 `AID_CLAIM_TOOL` transport shim 对上述读取端点提供兜底。
- **未修改仓库脚本、claim 判定逻辑或 `render_record()`**，record 仍由原脚本生成，未手造。
- 共同说明：这属于传输层读取适配，不是 claim 规则或记录格式的替代实现；正式修复由独立 CI 脚本 PR 完成，不得把临时 shim 描述成正式修复。
