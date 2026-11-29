---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-327 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every count in this report is tool output from the commands it quotes, re-run at the audited commit; it is not an approval. Acceptance of Issue #265 AC6 is not recorded here: the adjudication session returned [x] and the acting Owner recorded a dissent for [ ], both reproduced verbatim below."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #265 AC6: prompt-to-commit traceability debt boundary

Work Item ID: AID-2026-327
Issue: #265, acceptance criterion 6, "Prompt-to-commit traceability is available"
Audited commit: `e89e08286763910ab416efa6f795c19fbcf39ecb` (`origin/main` at 2026-11-29)
Auditor: execution lane (measurement and mechanical classification); acceptance adjudication supplied by the project's ChatGPT adjudication session, quoted verbatim below.

## Scope

This review answers one question: which of the manifests that fail the strict
`TRACEABLE` contract fail because prompt evidence exists but is unpinned, and
which fail because the evidence or the commit endpoint is genuinely absent.

It does not re-derive the checker contract, and it does not repair the debt it
measures. The checker (`scripts/ci/check_prompt_commit_trace.py`) and the
ratchet baselines are frozen for this review.

## Method

Every number below is reproducible with these commands, run from a worktree at
`e89e0828`:

```
python scripts/ci/check_prompt_commit_trace.py --commit e89e0828 --base e89e0828 --audit-only
python scripts/ci/check_prompt_commit_trace.py --commit e89e0828 --base e89e0828 --audit-only --json
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

Classification of the failing population used only these primitives:

- prompt path declarations: top-level `prompt_file`, nested `prompt.prompt_file`, and `session_evidence[*].executed_prompt_snapshot_file`;
- existence: `git cat-file -e e89e0828:<path>`;
- bytes: `git show e89e0828:<path>`, `git rev-parse e89e0828:<path>`;
- digests: `hashlib.sha256` over those bytes.

No prompt text, digest, or byte count in this document was authored by hand;
each digest is the SHA-256 of a blob that exists in the audited commit.

## Measured state

```
PROMPT-COMMIT-TRACE manifests=185
PRIMARY NO_TRACE=170
PRIMARY DIGEST_UNPINNED=0
PRIMARY DIGEST_MISMATCH=0
PRIMARY COMMIT_UNREACHABLE=0
PRIMARY TRACEABLE=15
```

The three debt buckets (`DIGEST_UNPINNED`, `DIGEST_MISMATCH`,
`COMMIT_UNREACHABLE`) are empty, which is the state `#1618` produced. The
finding-level counters are not empty, because a manifest that lacks an
implementation commit is classified `NO_TRACE` before its pin state is
considered:

```
FINDING digest_absent=87
FINDING digest_not_verified=3
FINDING digest_unpinned=54
FINDING digest_head_mismatch=1
FINDING digest_pinned_mismatch=1
FINDING commit_absent=157
FINDING commit_pending=12
```

These findings are latent, not resolved: recording an implementation commit for
one of those manifests would surface its pin defect as a primary status.

### Advance note, re-measured at `6efc76b7`

The tree advanced while this review was being written (`e89e0828` to
`e7119117` to `349e8402` to `d73d52bd9` to `6efc76b7`). Re-running the same three
commands at `6efc76b7` gives:

```
PROMPT-COMMIT-TRACE manifests=190
PRIMARY NO_TRACE=175
PRIMARY DIGEST_UNPINNED=0
PRIMARY DIGEST_MISMATCH=0
PRIMARY COMMIT_UNREACHABLE=0
PRIMARY TRACEABLE=15
```

The four classes become B1 13, B2 1, B3 160, B4 1. Every record added by the
advance falls in B3 (declared prompt file present, no implementation commit), so
the B3 sub-split becomes 31 pinned-only, 53 digest-without-pin, 76
without-digest. No class boundary moves. These figures are a snapshot of one
commit: the three commands above refresh them at any tip.

## Classification of the `NO_TRACE` manifests

The 170 records that fail at `e89e0828` split as follows; the advance note above
gives the same split at the current tip.

| Class | Definition | Count |
|---|---|---|
| B1 | no prompt-file field declared at all | 13/170 |
| B2 | a declared prompt path does not exist at the audited commit | 1/170 |
| B3 | declared and present, but no implementation commit | 155/170 |
| B4 | declared and present, implementation commit reachable, top-level digest not recorded | 1/170 |

B1 (13): `AID-2026-001`, `AID-2026-004`, `AID-2026-005`, `AID-2026-006`,
`AID-2026-008`, `AID-2026-009`, `AID-2026-029`, `AID-2026-030`,
`AID-2026-093`, `AID-2026-095`, `AID-2026-110`, `AID-2026-113`,
`FIX-2026-P1-T1`.

B2 (1): `AID-2026-261` declares
`session_evidence[0].executed_prompt_snapshot_file` =
`14-ai-development/work-items/AID-2026-261/prompt-v1.md`.
`git cat-file -e e89e0828:14-ai-development/work-items/AID-2026-261/prompt-v1.md`
exits 128. The work item directory contains only `evidence.md`,
`manifest.yaml`, and `session-evidence.md`.

B3 (155) splits by what is missing:

| Sub-class | Count |
|---|---|
| digest and immutable pin both verified, only the implementation commit is missing | 26 |
| digest recorded, no immutable pin | 53 |
| no digest recorded | 76 |

B4 (1): `AID-2026-064` declares `prompt_file` =
`14-ai-development/work-items/AID-2026-064/prompt-v1.md` (7130 bytes), records
`prompt_sha256: NOT_VERIFIED`, and records
`session_evidence[0].executed_prompt_sha256` =
`f169ed7738a1ed56a67e371ffdf57de944c4db9b344b9732001e51edfe052672`, which
matches the file bytes exactly. Its `implementation_commit_sha` resolves and is
an ancestor of the audited commit.

### Crosswalk: finding counts are not class counts

`digest_unpinned=54` is a finding-level count over all 185 manifests. The B3
sub-class "digest recorded, no immutable pin" is a class-level count over the
170 failing manifests and equals 53. The difference is `AID-2026-001`, a B1
record that carries a 64-hex `prompt_sha256` with no prompt-file declaration,
so the digest has no artifact to resolve against. The two numbers must not be
written as the same set.

### Recoverability boundary: what can be repaired, and what cannot

The class a record falls in decides whether it can be closed, and by what work.
Nothing in the recoverable column requires authoring a prompt: every repair below
records a fact that already exists in Git, or records that a fact is absent.

| Class | Count | Recoverable | What closes it |
|---|---|---|---|
| B3 | 155 | yes, by recording a real commit | add `implementation.implementation_commit_sha` for the commit that actually implemented the work item; the 76 without a digest additionally need `prompt_sha256` computed from the prompt file that already exists at that path, and the 53 with a digest but no pin need `prompt_file_blob_sha` from `git rev-parse <commit>:<path>` |
| B2 | 1 | only if the bytes still exist somewhere | either supply the actual executed snapshot the declaration names, or correct the declaration so it stops naming a path with no object; no digest can be computed from a path that does not resolve |
| B1 | 13 | no | no prompt file was ever recorded, so there is no blob to hash; the record can only stand as an honest absence |
| B4 | 1 | no, not by pinning | the file exists and the commit is reachable, but its provenance says the file was written after execution; pinning it would assert a pre-execution identity the record itself denies |

The failing population therefore must not be read as "only 13 are recoverable".
The largest class, B3 at 155 of 170, is recoverable in full, and the repair is
bookkeeping over commits and hashes that already exist rather than reconstruction
of lost evidence. What is genuinely unrecoverable is B1 (13), B4 (1), and B2's
bytes unless the snapshot survives elsewhere.

### Why the failing population is not "evidence never existed"

> The 170 `NO_TRACE` manifests must not be described uniformly as "execution evidence never existed". 156 of them declare a prompt-file path whose file actually exists at the audited commit; the main blocker for those records is the absence of a verifiable implementation commit, or the absence of a valid top-level digest, not the absence of the prompt file itself. Only 13 declare no prompt-file field at all, and one more declares a prompt path that does not exist at the audited commit. A distinction must be kept: file existence proves only that the artifact exists; it does not prove that it is an immutable pre-execution snapshot, and it does not by itself establish a complete prompt-to-implementation trace.

This paragraph is a translation of the adjudication's correction. The Chinese
text in `265-ac6-prompt-trace-debt.zh-CN.md` is authoritative.

## Conclusion Boundaries

Prompt-to-commit traceability is available as an implemented and executable verification capability under the frozen contract of `scripts/ci/check_prompt_commit_trace.py`. `TRACEABLE` requires a valid top-level 64-hex `prompt_sha256`, an `implementation_commit_sha`, at least one successfully verified immutable prompt-file pin (`prompt_file_blob_sha` or `prompt_file_commit_sha`), and ancestry of the implementation commit from the specified audit base. At `e89e0828`, 15 of 185 manifests are `TRACEABLE` (8.1%), while 170 are `NO_TRACE`; this establishes mechanism availability, not universal historical coverage or completion of all traceability debt. The 170 records comprise four mechanically distinguishable classes: B1 (13 manifests) declares no prompt-file field; reopening requires an actual prompt-file declaration, a valid top-level digest, a verified immutable file pin, and a reachable implementation commit. B2 (1 manifest) declares a prompt path that does not exist at the audit commit; reopening requires the declared path to resolve to an actual Git object and satisfy the same digest, pin, and implementation-ancestry requirements. B3 (155 manifests) has an existing declared prompt file but lacks a complete implementation trace: its 26 already-pinned records require a reachable implementation commit; its 53 records with a digest but no immutable pin require a verifiable pin in addition to a reachable implementation commit; and its 76 records without a digest require a digest derived from authentic prompt evidence, an immutable file pin, and a reachable implementation commit. B4 (1 manifest, AID-2026-064) has an existing prompt file and a reachable implementation commit but lacks a verified top-level digest; because its provenance explicitly identifies the file as written after execution and does not establish an immutable pre-execution snapshot, adding a digest and blob pin alone is not an acceptable reopening condition. It may be reconsidered only if authentic evidence establishes the executed prompt's pre-execution identity and the provenance classification is independently validated. The finding-level count of 54 unpinned digests is a separate audit dimension and must not be conflated with the 53 B3 manifests classified as having a digest but no pin. Separately, AID-2026-261 exposes a fail-open validation gap: a declared snapshot path can remain unchecked when its SHA-256 and byte-count fields are absent. This defect requires independent remediation and regression coverage. No checker logic, baseline, prompt text, or historical digest is changed by this assessment. All reopening decisions must be based on actual Git objects and independently verifiable provenance, never inferred from missing evidence or created by mechanically pinning a post-execution artifact.

## AC6 disposition (adjudication)

> [x] Prompt-to-commit traceability is available. The checker implements and exercises the frozen TRACEABLE contract, including digest validation, immutable prompt-file pin verification, and implementation-commit ancestry verification. Current coverage is 15/185 manifests (8.1%); the remaining 170 NO_TRACE manifests are explicitly classified with mechanically verifiable reopening conditions. This acceptance establishes mechanism availability, not universal manifest coverage or completion of all historical traceability debt.

## Owner dissent (acting)

The acting Owner does not accept the adjudication above and maintains AC6 at `[ ]`. Recorded verbatim:

> If "available" means only "the tool exists", then a repository with zero traceable manifests but a complete validator implementation would also pass, and the predicate would have no discriminating power. "Available" in a governance acceptance must mean available for the governed objects. Current coverage is 15/185 = 8.1%, and the blocker for 156 records is a recoverable implementation commit rather than unobtainable evidence, so the gap is not capability, it is unfinished work.
>
> AC6 therefore stays `[ ]`. If the Owner interprets it as mechanism availability, the acceptance basis must be changed and re-adjudicated; the new reading cannot be inserted into the original criterion after the fact.

Translated from the acting Owner's Chinese dissent; the Chinese text in `265-ac6-prompt-trace-debt.zh-CN.md` is authoritative. Both positions are kept: the adjudication's `[x]` above and this `[ ]`. This record does not choose between them.

## Registered defect: declared snapshot paths can escape blob-pin validation

**A declared executed-prompt snapshot path can silently escape blob-pin validation when its SHA-256 and byte-count fields are absent.** A manifest may declare `session_evidence[*].executed_prompt_snapshot_file` pointing to a nonexistent Git path without triggering a corresponding validation failure. The checker must not treat the absence of optional pin metadata as permission to ignore an explicitly declared snapshot path; declared prompt paths must independently satisfy existence validation or fail closed.

Evidence: at `e89e0828`, `check_manifest_blob_pins.py --commit HEAD` reports
`pins=352 ok=352 mismatch=0 path_missing=0 incomplete=0 unbound=0` while
`AID-2026-261` declares a snapshot path whose `git cat-file -e` exits 128. The
declaration is not counted, because pin extraction only runs for records that
carry `executed_prompt_sha256` or `executed_prompt_bytes`.

`#1645` (`d73d52bd9`, "generalise the absent-prompt snapshot sentinel rule")
narrowed but did not close this gap. It replaced the hardcoded `AID-2026-261`
exception with a shape test: any container whose `executed_prompt_sha256` is
sixty-four zeros and whose `executed_prompt_bytes` is `0` is treated as a valid
absent-prompt sentinel. `AID-2026-261` carries neither field, so it is not a
sentinel and is still not extracted. Re-run at `d73d52bd9`:
`pins=360 ok=360 mismatch=0 path_missing=0 incomplete=0 unbound=0`, while the
declared path still exits 128. A declaration that carries no digest at all
remains invisible.

## Non-claims

- This review does not claim that any of the 170 `NO_TRACE` manifests is
  traceable. It claims only that the 170 are classified by cause.
- This review does not claim that an existing prompt file is the prompt that was
  executed. File existence proves an artifact exists at a commit; it does not
  establish pre-execution provenance. That distinction is why `AID-2026-064`
  is left unpinned.
- This review does not repair, and does not author, any prompt text, digest, or
  byte count. It changes no manifest and no baseline.
- The coverage figure of 15/185 is a property of this audited commit. It is not
  a target and not a floor.
- This review records two incompatible positions on AC6, the adjudication's `[x]`
  and the acting Owner's `[ ]`, and does not resolve them. Neither is presented
  as the project's decision.
