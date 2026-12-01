---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This prompt is the executor-supplied instruction set that produced the five source replacement pairs and the regression test for AID-2026-554. Its digest is measured from the committed LF-normalised Git blob. Platform-side transmission provenance is not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

﻿Same conversation, next deliverable. You decided IMPLEMENT NOW for #1746. I will execute it mechanically. Produce exact artefacts; I will not edit your text.

CONTEXT (measured today, main 224630c34)
- `python -X utf8 -m unittest scripts.ci.test_check_prompt_commit_trace` -> Ran 44 tests, OK.
- Emitted baseline for main: 269 manifests, and ZERO of them carry `digest_head_mismatch`; none is TRACEABLE with a head mismatch. So making the mixed state fail closed changes no existing row and cannot trip the prompt-to-commit ratchet.
- Reproduction of the defect (real `audit()`): primary_status=TRACEABLE, prompt_dimension=PINNED_OK, findings=['digest_head_mismatch','digest_unpinned'].
- Working tree: clean origin/main at 224630c34.

CODE UNDER CHANGE (verbatim, current main; line numbers are the file's)

### classify_primary (153-169)
def classify_primary(
    digest_present: bool,
    implementation_present: bool,
    any_pin: bool,
    pinned_ok: bool,
    commit_reachable: bool,
) -> str:
    # This precedence is part of the public audit contract.
    if not digest_present or not implementation_present:
        return "NO_TRACE"
    if not any_pin:
        return "DIGEST_UNPINNED"
    if not pinned_ok:
        return "DIGEST_MISMATCH"
    if not commit_reachable:
        return "COMMIT_UNREACHABLE"
    return "TRACEABLE"

### candidate loop (375-470)
        head_matches: list[bool] = []
        pin_results: list[bool] = []
        has_any_pin = False
        blob_bytes = None

        for candidate in verified:
            expected = candidate["digest"].lower()
            path = candidate.get("path")
            source = candidate.get("source")

            head_bytes = read_path_at_commit(root, commit, path)
            head_ok = bool(
                head_bytes is not None
                and hashlib.sha256(head_bytes).hexdigest() == expected
            )
            head_matches.append(head_ok)
            if not head_ok:
                add_finding("digest_head_mismatch")

            declared_bytes = candidate.get("bytes")
            bytes_ok = True
            if isinstance(declared_bytes, int):
                bytes_ok = head_bytes is not None and (
                    declared_bytes == len(head_bytes)
                )
                if not bytes_ok:
                    add_finding("digest_pinned_mismatch")

            candidate_blob_pin = candidate.get("blob_pin")
            candidate_commit_pin = candidate.get("commit_pin")

            if not (
                real(candidate_blob_pin)
                or real(candidate_commit_pin)
            ):
                add_finding("digest_unpinned")
                continue

            has_any_pin = True
            pin_ok = True
            ... (blob-pin and commit-pin verification, unchanged) ...
            pin_results.append(pin_ok)

        pinned_ok = bool(has_any_pin and pin_results and all(pin_results))
        if has_any_pin and not pinned_ok:
            add_finding("digest_pinned_mismatch")

### call site (495-505)
        primary = classify_primary(
            digest_present=bool(verified) or real(digest),
            implementation_present=real(implementation_sha),
            any_pin=has_any_pin,
            pinned_ok=pinned_ok,
            commit_reachable=commit_dimension == "REACHABLE",
        )

### ratchet exemption (605-625)
        # Preserve the narrow digest_unpinned semantic migration.
        if (
            "digest_unpinned" in added
            and "digest_pinned_mismatch" not in old_item_findings
            ...
        ):
            added.discard("digest_unpinned")

### test class helper (NestedPromptEvidenceTests, 452-500)
    def _repo(self, tmp, manifest): ...  # writes manifest, git init/add/commit, returns root
    def _manifest(self, evidence): ...   # {"work_item_id": ..., "session_evidence": ..., "implementation": {"status":"DISPATCHED"}}
    def _audit(self, tmp, manifest): ... # builds repo, audits (root, head, head)[0]

### existing mixed test (600-620)
    def test_top_level_and_nested_are_both_verified(self):
        ...
        self.assertIn("digest_head_mismatch", row["findings"])
        self.assertNotEqual(row["prompt_dimension"], "PINNED_OK")

REQUIRED BEHAVIOUR
1. A candidate that declares a digest but has no own pin, and whose digest does not match the audited head (or whose declared byte count does not match), must make primary classification fail closed: the row must not be TRACEABLE and must not be PINNED_OK. Keep the existing no-pin population behaviour: rows where NO candidate has any pin stay DIGEST_UNPINNED (do not turn them into DIGEST_MISMATCH).
2. Keep `digest_unpinned` and `digest_head_mismatch` findings present; do not suppress a mismatch by re-labelling it as unpinned.
3. The classification precedence comment says it is part of the public audit contract: if you add a decision input, keep the parameter list backward compatible at call sites or update every call site in the same patch (grep for classify_primary in scripts/ and tests/). Say in the manifest contract which precedence rule changed.
4. No change to ratchet exemption semantics for the existing digest_unpinned migration.

ARTEFACTS I NEED (exact delimiters, nothing outside them at the end)

===OLD:1===
<exact bytes currently in the file, including indentation>
===NEW:1===
<replacement bytes>
===END===
(repeat OLD/NEW pairs 1..N in file order; each OLD must appear exactly once in the file)

===TESTOLD:1===
...
===TESTNEW:1===
...
===END===
(same for scripts/ci/test_check_prompt_commit_trace.py; include a new test that builds the mixed fixture - valid top-level blob pin plus a nested executed_prompt_sha256 that does not match - and asserts primary_status is not TRACEABLE and that a ratchet comparison against a baseline containing the old TRACEABLE row reports a violation; use the class's existing helpers)

===MANIFEST===
<full 14-ai-development/work-items/AID-2026-554/manifest.yaml. Use the schema of AID-2026-549 on main: work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor, accountable_owner, acceptance_authority, attribution, date "2026-12-01", repository, base_branch main, base_commit_sha 224630c34c334beae3882bd6ff9f2ee85c3e0fda, scope{objective,in_scope,out_of_scope,contract}, evidence, documentation[], session_evidence[] with issue_refs as a block list containing "#1746", session_evidence_ref, prompt_file, prompt_sha256, prompt_file_blob_sha, prompt_commit_trace_initial_registration: true, review{required:true,status:PENDING,...}, implementation{status:IMPLEMENTED,summary,files_changed,tests}. Write the literal tokens __PROMPT_SHA256__, __PROMPT_BYTES__ and __PROMPT_BLOB_SHA__ where I must substitute measured values.>
===END===
===SESSIONEVIDENCE===
<full .../AID-2026-554/session-evidence.md, with the document_metadata front matter shape of AID-2026-549/session-evidence.md on main (domain ai-development, role work-record, lifecycle{approval.decision_status Draft, evidence_verification{verification_status Unverified,last_verified_date "2026-12-01",last_verification_note}, usage_status Active, modification_status Modified}, authority{canonical_status Non-Canonical,normative_status Informative,canonical_conflict_status None}, steward "Architecture Governance"). Sections: Session role / use case; Actual AI input (conv_id 6b0e68fa-2c64-83ec-8f34-ddeec9c8b073, account acct1, direct session connection + PoW channel); AI-visible output; Implementation summary; Verification (quote the 44-test run and the reproduction above as the pre-fix control); Residual limitations; Related issues: #1746. Do not claim review or Owner acceptance.>
===END===
===INDEXROW===
<one line for 14-ai-development/work-items/INDEX.md, pipe table row with a repository-relative link to AID-2026-554/manifest.yaml, same columns as the AID-2026-549 row; use the literal tokens __PROMPT_SHA256__ and __PROMPT_BYTES__>
===END===
===PRBODY===
<full pull-request body. It must satisfy the Session Evidence gate: a `## Related issue(s)` section with a single `- #1746` line; `## AI-assisted work` with a bare `YES` line; `## Session evidence reference(s)` naming 14-ai-development/work-items/AID-2026-554/session-evidence.md; `## Work Item ID` AID-2026-554; and a per-Issue mapping table with header exactly | Related Issue | Issue AI-assisted work | Evidence refs for this Issue | and one row for #1746 with YES and that evidence path. No fenced code block may contain a path that does not exist in the head tree. Then the change summary, the measured pre-fix control, and the explicit list of what this PR does NOT do.>
===END===
