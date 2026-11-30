# Evidence — AID-2026-491

## Problem

`scripts/ci/check_protection_fingerprint.py` returned exit code `0` when a
field was `TIGHTENED`. Only `LOOSENED` produced exit code `1`:

```python
_, loosened, _ = compare(baseline["fingerprint"], live_full)
return 1 if loosened else 0
```

The `tightened` count was computed and then discarded. As a result the recorded
baseline could lag the platform indefinitely without any failing state. The
concrete instance: the baseline recorded 16 required contexts while the live
protection payload had 19, and an offline run of the unmodified checker
reported `CHANGED 1 LOOSENED 0 TIGHTENED 1` with exit code `0`.

The two existing tests `test_context_addition_is_tightened` and
`test_tightening_emits_baseline_sync_notice` asserted the classification and the
notice text, and the design document section 4.7 stated the exit-0 rule
explicitly. The behaviour was therefore intentional at the time it was written,
and the defect is that the intent was wrong: an unreviewed change was treated
as safe because of its direction.

## Adjudication

The adjudicating session (conv `6b0d6bba-ae5c-83ec-8f72-5c2140ac9c4c`) ruled
that the existing judgment is wrong and must be changed:

> TIGHTENED 是变化分类，不是安全豁免；baseline 同步是治理行为，不是检查器自动批准行为。

and accepted the dependency order `#1795` (baseline synchronization) →
this judgment PR → a later schema-v5 provenance PR.

## Change

1. `main()` in full mode now returns `1` whenever `changed` is non-zero. The
   summary and degraded paths still return `2`, and `--write` is unchanged.
2. `compare()` now calls `report_context_drift`, which prints:

   ```text
   PROTECTION_CONTEXT_DRIFT
   ONLY_BASE:
     - ...
   ONLY_LIVE:
     - ...
   BASE_COUNT: N
   LIVE_COUNT: M
   RESULT: FAIL
   ```

   Sorted, with `(none)` for an empty side, using real set sizes.
3. Section 4.7 of `14-ai-development/design/protection-fingerprint-ratchet.md` is
   **not** updated in this change. That document is treated as normative by the
   bilingual documentation gate and has no `.en.md` counterpart or `docs/en`
   mirror, so editing it requires a paired English mirror. The §4.7 correction
   is therefore deferred to a follow-up PR that pairs the document; until then
   §4.7 still states the old exit-0 rule and is known to be stale.

`classify_field`, `classify_contexts` and `classify_reviews` are unchanged: the
TIGHTENED/LOOSENED vocabulary remains diagnostic.

## Verification

```text
$ python -m unittest -q test_check_protection_fingerprint
Ran 73 tests in 0.134s
OK
```

Real drift, baseline 16 vs live 19:

```text
=== case1 baseline16 vs live19 (real drift, before #1795)
ONLY_BASE:
  - (none)
ONLY_LIVE:
  - Session identity preflight
  - Session identity ratchet
  - Work-item claim uniqueness
BASE_COUNT: 16
LIVE_COUNT: 19
RESULT: FAIL
CHANGED=1 LOOSENED=0 TIGHTENED=1 EXIT=1
```

After #1795 the baseline is 19 contexts, so the same comparison is expected to
return `CHANGED=0 ... EXIT=0`.

Negative fixtures (the check that the fuse was not replaced with copper wire):

```text
=== case3 baseline19 vs live18 (one removed) must FAIL
ONLY_BASE:
  - Session identity ratchet
ONLY_LIVE:
  - (none)
BASE_COUNT: 19
LIVE_COUNT: 18
RESULT: FAIL
CHANGED=1 LOOSENED=1 TIGHTENED=0 EXIT=1

=== case4 baseline19 vs live20 (one added) must FAIL
ONLY_BASE:
  - (none)
ONLY_LIVE:
  - Injected extra context
BASE_COUNT: 19
LIVE_COUNT: 20
RESULT: FAIL
CHANGED=1 LOOSENED=0 TIGHTENED=1 EXIT=1
```

Unchanged fixture:

```text
=== case2 baseline19 vs live19 (after #1795)
CHANGED=0 LOOSENED=0 TIGHTENED=0 EXIT=0
```

## Scope boundaries

- The baseline file and the workflow are owned by `#1795`; this change touches
  neither.
- No branch-protection field or required context is changed.
- No ratchet baseline is expanded.
- The credential 403 / `return 2` problem and the protection-change-records gate
  remain separate work items per the adjudication.

## Dependency

Because main still records 16 contexts until `#1795` merges, merging this change
first would make the scheduled fingerprint run fail on the real drift. Merge
order: `#1795` first, then this PR.
