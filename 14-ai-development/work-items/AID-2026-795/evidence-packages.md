---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record

  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-795/evidence-packages.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Work-item annex proposing an evidence-package shape. It is not evidence, not acceptance and not a checkpoint result; independent review is not claimed."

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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-795"
      - "storage-consistency-evidence-packages"
      - "checkpoint-closure"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Storage Consistency Evidence Packages — Candidate

- Work Item: AID-2026-795 (claimed; claim ref `refs/heads/aid-claims/AID-2026-795`)
- Version: 0.1.0-draft
- Date: 2026-12-01
- Status: **Draft / Candidate / Informative**
- Location: this annex, inside the work item. The normative contract it accompanies remains
  [`10-storage-consistency/storage-physical-consistency-contract.md`](../../../10-storage-consistency/storage-physical-consistency-contract.md).
- Mirrors: none. This annex is work-item scoped and is not a normative document, so the
  bilingual pairing obligation does not attach to it. A new normative file could not be
  introduced at all: `check_bilingual_docs.py` rejects every *added* Markdown file outside
  `NORMATIVE_ROOTS`, while pairing a new normative document requires exactly such an added
  mirror under `docs/en` and `docs/zh-CN`. The PR body records that as an open structural
  question rather than working around it silently.
- Companion contract: `10-storage-consistency/storage-physical-consistency-contract.md`
- Authority note: this document proposes the *shape* of an evidence package. It is not evidence, not acceptance, and not a claim that any checkpoint has passed.

## 1. Why this document exists

The companion contract classifies eight checkpoints as `EVIDENCE_REQUIRED` (SC-04, SC-05, SC-06, SC-10, SC-12, SC-13, SC-17, SC-18) and states, in one paragraph, that a closing package must "pin the exact code/configuration/backend and test environment", include "reproducible crash cuts", and "record D/E/F/G/I plus Storage acceptance". That paragraph is a requirement, not a specification: it does not say which cut points, which artifacts, or what an observed result must look like. Without that, two reviewers can disagree about whether a package exists, and an implementer cannot tell whether a test is sufficient before running it.

This document fixes the shape so that a package can be rejected for a missing named artifact instead of for failing an unwritten expectation. It defines nothing about how Storage is built.

## 2. Package rules that apply to every checkpoint

1. A package is an immutable commit plus a directory. The commit is pinned by full SHA; the directory is pinned by path. Later commits do not retroactively change a recorded package.
2. Every artifact is produced by a named command recorded verbatim in the package, with the tool and backend versions that ran it. A number without its command is not evidence.
3. Raw artifacts are retained, not summarized: backend log or WAL files, `sqlite3` query output, exit codes, and process/KILL transcripts.
4. A package states the environment: operating system, filesystem, backend build, durability configuration (for example `PRAGMA synchronous`), and whether storage was local, virtualized or networked.
5. Each checkpoint's package is referenced from the checkpoint row it intends to close. A package that is not referenced closes nothing.
6. A package that reproduces an unfavourable result is still a valid report. It does not close the checkpoint, and it must not be deleted.
7. Recorded absence (`NOT_RECORDED`) is never a pass. Where an artifact cannot be taken, the package says so and the checkpoint stays `FAIL`.

## 3. Checkpoint packages

### EP-04 — log framing, log-before-data ordering and the durability barrier (closes SC-04)

- **Cut points.** (a) after the write set is validated, before the commit record; (b) after the commit record is written, before the durability barrier returns; (c) after the barrier returns, before the success receipt is constructed.
- **Procedure.** Drive one representative Owner write per cut point; kill the process at the cut point without unwinding; reopen the database in a fresh process; read the affected record through the ordinary read path.
- **Required artifacts.** the segment/WAL file captured before recovery; the process kill transcript including signal and PID; the post-recovery read result; the receipt table contents after recovery; the backend and durability-configuration version string.
- **Pass condition.** for (a) and (b): no receipt exists and no partially written record is readable; for (c): the receipt exists and the record is readable; in all three cases the reopened database passes an integrity check.
- **Does not count.** a unit test with a mocked or stubbed flush; a WAL filename; a configuration value read from source; a claim that "SQLite is durable by default".

### EP-05 — checkpoint identity, atomicity and contiguous replay (closes SC-05)

- **Cut points.** during checkpoint write; after checkpoint write but before its log position is durable; between two contiguous log segments.
- **Procedure.** create a checkpoint with known content; interrupt as above; reopen; compare the recovered state against the expected state computed from the log prefix; then remove or truncate one middle segment deliberately.
- **Required artifacts.** the checkpoint file and its recorded position; the segment inventory before and after; the recovered-state dump; the recovery diagnostics for the truncated case; exit codes.
- **Pass condition.** the recovered state equals the state implied by the contiguous valid prefix; the truncated-segment case stops visibility and reports a repair requirement instead of silently skipping the gap.
- **Does not count.** replay of a log that was never interrupted; a successful reopen with no comparison against an independently computed expected state.

### EP-06 — partial records, torn commits and crash-safe restore activation (closes SC-06)

- **Cut points.** mid-record write; mid commit-marker write; during restore staging; between restore staging and activation.
- **Procedure.** inject truncation and byte corruption at the named offsets; reopen; attempt a read of the affected record; separately, interrupt a restore between staging and activation and then serve.
- **Required artifacts.** the corrupted database file itself; the exact byte offsets changed; the read result and error class; the staged image and the live image checksums for the restore case; the post-restart serving decision.
- **Pass condition.** ambiguous state is withheld and reported as unknown; corruption is never converted into an empty database, a silent rollback or an assumed commit; a failure before activation leaves the prior live image byte-identical.
- **Does not count.** a test that corrupts an unused table; an integrity check that runs after the record has already been read as valid.

### EP-10 — read-your-writes and replica serving gates (closes SC-10)

- **Cut point.** none: this checkpoint is about ordering of observable reads, not about crash. The controlled variable is the replica's applied position.
- **Procedure.** commit on the authoritative path; read from the committing session; read from a replica that is behind the commit position; then advance the replica to the commit position and read again.
- **Required artifacts.** the commit receipt with its position; each read result with the connection identity used; the replica applied position at the time of each read; the replica lag measurement.
- **Pass condition.** the committing session observes its own write; the behind replica either refuses the authoritative read or marks it stale; after catch-up the replica returns the committed version and no older one.
- **Does not count.** a read from the same connection only; a replica test where the replica is always current; a cache hit reported as a replica read.

### EP-12 — fail-closed on missing, stale, corrupt or underscoped Fence projection (closes SC-12)

- **Cut points.** none: four deliberately wrong projection states are the controlled variable.
- **Procedure.** for each of: projection absent; projection one generation behind the D-issued cursor; projection row corrupted; projection scope narrower than the target lineage — read and publish the affected record.
- **Required artifacts.** the D-issued generation/cursor used as the reference; the projection row before and after the injected state; the read result and error class for each of the four cases; the publication decision for each case.
- **Pass condition.** every case refuses to serve or publish, and the refusal names the projection state; no case falls back to local row order or to namespace equality alone.
- **Does not count.** deleting the projection and observing an empty result; a case where the record was already forgotten for an unrelated reason.

### EP-13 — restore validates D Fence and I PermissionEpoch before exposure (closes SC-13)

- **Cut points.** after restore activation but before the authority gates; after the gates but before serving.
- **Procedure.** take a backup from before a Fence and a PermissionEpoch change; restore it; before allowing any read, apply the gates; attempt to read the record the Fence suppresses.
- **Required artifacts.** the backup's provenance and its Fence/PermissionEpoch position; the authority values read at restore time; the gate decisions; the read result; the independent anti-rollback anchor value, if the profile declares one.
- **Pass condition.** the pre-Fence image does not resurrect the record; the gate comparison is visible in the artifacts; a missing or rolled-back anchor blocks serving rather than being assumed current.
- **Does not count.** a restore whose backup was taken after the Fence; a gate that runs after the read already returned data.

### EP-17 — participant terminality and deterministic replay across resources (closes SC-17)

- **Cut point.** between participant prepare and participant terminal record; between terminal decision and participant acknowledgement.
- **Procedure.** run a coordinated operation across two resources; interrupt at each cut point; replay the participant with the identical GID and digest; replay once more with a changed digest.
- **Required artifacts.** each participant's prepare and terminal records; the coordinator decision record; the replay results for identical and changed digests; the visibility state of the affected writes at each stage.
- **Pass condition.** the identical replay returns the original terminal result without a second write; the changed digest conflicts; prepared writes stay hidden until every required participant is terminal.
- **Does not count.** a single-resource run described as coordinated; a replay that creates a new GID.

### EP-18 — declared RPO/RTO under a repeatable workload (closes SC-18)

- **Cut point.** none: this checkpoint is about measured recovery objectives under load.
- **Procedure.** run a workload with recorded commit rate; take a backup at a recorded point; destroy the primary; restore; measure the data-loss window and the time to serving; repeat the sequence at least twice.
- **Required artifacts.** the workload definition and commit-rate recording; backup and restore timings; the measured lost-commit count and window; the time from failure to first authoritative serve; every repetition's numbers, not their average alone.
- **Pass condition.** measured loss and recovery time stay inside the profile's declared RPO and RTO on every repetition, and the measurement method is reproducible from the recorded commands.
- **Does not count.** a single run; a projected rather than measured window; an RPO asserted from the backup schedule rather than from lost commits.

## 4. What a package does not do

A package does not change a checkpoint's class, does not authorize behaviour in production, and does not constitute D, E, F, G, I or Storage acceptance. Acceptance is a separate recorded decision naming the accepting Owner and the exact commit. A package that satisfies every pass condition above is still only a candidate for acceptance.

## 5. Explicit non-claims

This document does not claim that any package exists, that any checkpoint can now pass, that a backend is selected, or that the companion contract's candidate text is accepted. It defines the shape of a rejection-proof artifact and nothing more.
