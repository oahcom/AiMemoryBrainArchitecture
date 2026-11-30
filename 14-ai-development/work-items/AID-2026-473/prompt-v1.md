---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Reconstructed implementation-task snapshot. The original platform-transmitted prompt bytes and provenance are not independently verified. Implementation and test measurements are operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

You are the design authority for a CI gate fix in `oahcom/AiMemoryBrainArchitecture`. I am an
orchestrator: I gather evidence and apply your output verbatim. You author every line.

## Measured situation

`origin/main` = `17c23f562`, 15/20 green. Two contexts are red for one root cause:

```
Work-item claim uniqueness
GOV-DOC-002 metadata checks
```

Reproduced locally, push shape (what the `push` branch of `.github/workflows/document-management.yml` runs):

```
python -X utf8 scripts/ci/check_work_item_uniqueness.py \
  --base <merge>~1 --head <merge> \
  --registry-ref refs/remotes/origin/work-item-claims --remote origin
鈫?VIOLATION: AID-2026-438 is already CLAIMED in the claim ledger by pull request 1756
鈫?WORK-ITEM UNIQUENESS: VIOLATION 鈥?introduced=1
# same commit pair WITHOUT --registry-ref:
鈫?WORK-ITEM UNIQUENESS: PASS 鈥?introduced=1
```

Mechanism: `is_own_claim()` returns False when `pull_request is None`; the workflow's push branch
passes `--registry-ref "$LEDGER_REF" --remote origin` although its own comment two lines above says
"the push run keeps the tree rule and does not re-evaluate claim ownership". So every merge that
introduces a new work-item id makes main red on its own merge commit.

Three open PRs propose different fixes; I need you to pick one and say why the others lose.

**PR #1809** `fix/aid-2026-450-push-claim-ownership`, head `62cdce81d`, AID-2026-450, full record set,
checker diff:

```diff
@@ -647,6 +647,15 @@ def check(
+        if registry_ref and pull_request is None:
+            # A push to main is post-merge: the authoritative claim already
+            # decided ownership before the merge, and a push carries no pull
+            # request identity to attribute ownership to. Re-evaluating
+            # ownership here would let the merged pull request's own claim
+            # block its own merge commit. The base-tree ledger mode is not
+            # post-merge and is unchanged: an unidentified candidate can
+            # never prove it owns a base-tree row.
+            continue
         if is_own_claim(claim, pull_request, repository):
             continue
         blocked.setdefault(claim["work_item_id"], claim)
```
plus 162 lines of tests.

**PR #1801** `fix/main-health-push-claim`, head `6ef2fac6d`, **no work item at all**, checker diff:

```diff
@@ -649,6 +649,28 @@
+        if registry_ref:
+            a_record = a_records.get(claim["work_item_id"])
+            a_claim = a_record.get("claim") if isinstance(a_record, dict) else None
+            a_pull_request = (
+                a_claim.get("pull_request_number")
+                if isinstance(a_claim, dict)
+                else None
+            )
+            if (
+                a_record is not None
+                and a_claim_authorises(a_record, pull_request)
+                and (
+                    a_pull_request is None
+                    or claim.get("pull_request") == a_pull_request
+                )
+            ):
+                continue
         blocked.setdefault(claim["work_item_id"], claim)
```
plus 294 lines of tests.

**PR #1780** head `04ae11979`, AID-2026-441: its diff against main is **86 lines of tests only** 鈥?the
checker change it described already landed elsewhere, so it no longer changes behaviour.

## Second, independent blocker I found while doing this

Every PR that introduced a fresh id now fails `Work-item claim uniqueness` with:

```
VIOLATION: WORK_ITEM_PROJECTION_INCOMPLETE AID-2026-450 holds refs/heads/aid-claims/AID-2026-450
but has no row in refs/remotes/origin/work-item-claims; the A claim was never projected into the
ledger, so the allocation is not READY
```

`scripts/ci/claim_work_item.py` is the single writer, and its saga is: POST the create-only A ref 鈫?201 鈫?append the B projection. But if A already exists it prints `CLAIM REFUSED: <id> is already held
by A` and returns 1 **without projecting** (`main()`, lines 334-337). `project_a_claim()` exists but
is only reachable after a 201. Its own docstring says "the only repair is a retried projection" 鈥?and there is no CLI path to retry it. So an id whose A landed but whose B push failed is permanently
stuck, and every work item created that way blocks its PR forever. This is the state of AID-2026-447,
-449 and -450 right now.

## What I need from you

1. **Pick the winner** among #1809 / #1801 / #1780 and say why the losers lose, in terms a reviewer
   can check. Consider: does the winner keep PR-time ownership enforcement exactly as strict? does the
   exemption depend on data the push event actually has? what happens when the ledger is present but
   the A ref is missing, and when both exist but disagree?
2. **Give me the exact final content** of the changed hunk(s) if you disagree with the winner's
   current form, and the regression tests that must exist (name them by behaviour: what input, what
   exit code, what message).
3. **Design the projection repair** for `claim_work_item.py`: the smallest change that lets an
   existing A claim be projected into B when B is missing, without ever creating B rows for ids A does
   not hold, and without turning B into an allocator. Give the exact code you want in `main()` and any
   helper changes, plus the tests. If you judge this should instead be a separate script, say so and
   write it.
4. **One ledger note line** for the AID-2026-450 projection row (single sentence, factual).

Output format: for each deliverable, a line `===FILE: <path>|REPLACE===` or `===FILE: <path>|PATCH===`
followed by one fenced block containing the complete file or the exact unified diff. No prose outside
those blocks except a short `===DECISION===` block at the very top and a `===TESTS===` list at the end.
