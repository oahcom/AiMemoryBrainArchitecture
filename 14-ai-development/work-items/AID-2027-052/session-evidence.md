# Live PR scope and snapshot identity correction (2026-12-07)

The following SHA values are historical snapshots only, not live PR identity:

- Initial base snapshot `96379d9e278541acec2de0e16fd141e69019e877`: **HISTORICAL_ONLY**.
- Earlier PR head snapshot `15ea871ef27ffe55ea016dd9f54843b64ab337b7`: **HISTORICAL_ONLY**.
- The live PR base SHA and live PR HEAD SHA are resolved dynamically from GitHub PR #2851 metadata.

The current intended PR scope is exactly nine changed paths: six `docs/research/product-first/PRODUCT-FIRST-001-*.md` documents and the three files in `14-ai-development/work-items/AID-2027-052/` (`manifest.yaml`, immutable `prompt-v1.md`, and `session-evidence.md`). The prompt snapshot is not edited. `14-ai-development/work-items/INDEX.md` is excluded and restored identically to `origin/release/2026-12-07`; it was decoupled by merged PR #2940. Historical evidence below that describes the former ten-path snapshot or its INDEX existence row remains historical and does not describe the current scope.

# Session role / use case

Implementation authoring for AID-2027-052: reconcile the six existing PRODUCT-FIRST-001 research documents changed by PR #2851 with the Owner-approved V3 architecture freeze contract dated 2026-12-02. The implementing AI session is `6b1511af-4ad8-83ec-92ca-087d274fb0fc`.

## Actual AI input

implementing_ai_session: 6b1511af-4ad8-83ec-92ca-087d274fb0fc

The session was instructed to perform a bounded, documentation-only reconciliation of the existing PRODUCT-FIRST-001 research documents with the approved V3 architecture freeze contract.

The material instructions included:

- Preserve historical research conclusions as historical evidence; where earlier product recommendations conflict with the approved V3 Phase 1 architecture, explicitly state that V3 takes precedence.
- Align the documents with the frozen Phase 1 boundaries, including the single physical `brain.sqlite`, shared `SqliteUnitOfWork`, D Fence authority versus Storage projections, FTS5 restrictions and bounded lexical fallback, BMCP Unified `1.2.17`, and the restricted Phase 1 protocol surface.
- Preserve the distinction between Brain-owned canonical truth, authorization, Forget, Evidence and Applied semantics and the roles of external products or derived projections.
- Do not claim that candidate products are approved dependencies, implementation gates have passed, or RT-01 through RT-20 have passed.
- Do not modify governance registries, scripts, CI configuration, implementation crates, benchmarks, or other protected paths.
- Keep the changes within the six existing research documents and provide bilingual reconciliation content.

The executed prompt snapshot is recorded at `14-ai-development/work-items/AID-2027-052/prompt-v1.md`. Its recorded byte count is 7055 and SHA-256 is `4759abedcd337409003720cd09cb395688e8595831fc9d0690ce6d23348b9878`.

## Subsequent authorization

The original dispatch prompt explicitly prohibited modifying `14-ai-development/**`, including creating or changing Work Item files in that tree. A subsequent explicit instruction from the Owner separately authorized creation of the PR-specific Work Item directory under `14-ai-development/work-items/AID-*/`; the three files in `14-ai-development/work-items/AID-2027-052/` were created under that later, narrower authorization.

The later Owner-lane instruction for state-driven auto-convergence, §10.4, explicitly identifies `14-ai-development/work-items/INDEX.md` among mechanically closable items. It historically authorized the single `AID-2027-052` existence row that appeared in the earlier ten-path snapshot. That row was decoupled by merged PR #2940 and is not part of the current PR scope. It does not authorize broader INDEX reconciliation, rows for unrelated Work Items, other governance-registry changes, formal Stage 0 registration or readback, reviewer approval, Owner acceptance, or any gate waiver.

The Owner has independently confirmed this authorization in the PR discussion: [Owner authorization confirmation — comment 7482602438](https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2851#issuecomment-7482602438). The comment is posted by the repository Owner account `oahcom` and explicitly confirms both issuance of the instruction and authorization of exactly the one `AID-2027-052` existence row, subject to the limits stated above. The verbatim instruction transcription and its SHA-256 digest are recorded in the later "Owner lane instruction record" section of this file.

The repository transcription and digest make the quoted instruction reproducible and allow a later copy to be compared byte-for-byte. The Owner-account comment supplies an independently inspectable authorization confirmation bound to the GitHub account and comment reference. Together these records support auditability of the authorization; they are not a cryptographic signature and do not prove authorship through a cryptographic identity mechanism. The repository claim evidence below independently verifies Work Item ID allocation and PR binding, not the Owner instruction itself.

The official Work Item claim operation for PR #2851 returned `CLAIMED AID-2027-052; A authority; B projection updated` with exit code 0. The authoritative claim ref is `refs/heads/aid-claims/AID-2027-052`, and `git ls-remote origin` resolves it to commit `00d8529814b68e6c0f8b174c9ec173c8ed49e3c2`. That commit has parent `40afc35eb83761aa0f64dac893198bb064542a49` and adds `scripts/ci/aid-claims/records/AID-2027-052.yaml`.

The claim record identifies `work_item_id: AID-2027-052`, `status: CLAIMED`, `pull_request_number: 2851`, and `source_branch: docs/pure-arch-m19-research-product-first`. It also binds the claim to `14-ai-development/work-items/AID-2027-052/manifest.yaml` and identifies `refs/heads/aid-claims/AID-2027-052` as its live claim reference. The claim commit, ref target, record contents, PR number, source branch, and target manifest path are independently inspectable in the repository.

At frozen review head `6468020e428050e87deeae6820274fdc071cbd10`, a full-tree `git grep -n "AID-2026-1014" HEAD -- .` returned zero matches. The Work Item directory contains exactly these three files:

- `14-ai-development/work-items/AID-2027-052/manifest.yaml`
- `14-ai-development/work-items/AID-2027-052/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-052/session-evidence.md`

This establishes the repository-side allocation, PR binding, and old-ID migration evidence without treating the claim record as a substitute for the off-repository authorization instruction.


### Owner lane instruction record — transcription and provenance limits

- **Recorded date:** 2026-12-07
- **Delivery channel:** Owner lane, delivered as a user-turn directive in the owning ChatGPT conversation.
- **Instruction text:** The following is a verbatim transcription of the operative sentence supplied for this authorization record:

  > 若本赛道已产出阶段审计报告但尚未把机械可解问题（如 INDEX.md、双语配对 BILINGUAL-CATCH-UP:、claim、worktree 清理）或已获授权的收敛动作闭环，立即继续推进

- **Encoding and digest:** UTF-8; 205 bytes; SHA-256:
  `37722c5688d664db3e24e1b54245306e493f48f6008245d4be6489b86b863e65`

The digest identifies the exact UTF-8 text transcribed above. A later copy can be compared byte-for-byte by recomputing its SHA-256. The instruction was delivered in the owning conversation, not as a repository artifact.

**Owner confirmation reference:** `oahcom` posted the Owner confirmation on PR #2851 as comment `7482602438` on 2026-12-07T12:52:11Z
(`https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2851#issuecomment-7482602438`). The comment states that the instruction was issued, that it authorizes the single `AID-2027-052` existence row in `14-ai-development/work-items/INDEX.md`, and that the authorization is limited to that one row. The comment's author identity, comment id, and timestamp are independently inspectable in the repository's PR timeline.

**Authorization scope recorded:** The instruction and its confirmation are cited as the basis for the single `AID-2027-052` existence row in `14-ai-development/work-items/INDEX.md`. They do not authorize unrelated INDEX rows, a broader registry rewrite, other governance-registry changes, formal Stage 0 registration or readback, reviewer approval, Owner acceptance, or gate waivers. The historical row itself is excluded from the current PR scope after merged PR #2940.

**Proof boundary:** The confirmation establishes that the repository Owner account asserts the instruction and its narrow scope at the recorded time. It does not cryptographically bind the original user-turn directive to that account, and the repository claim record still proves only Work Item allocation and PR binding.

## AI-visible output

The live aggregate PR diff delivers six append-only V3 reconciliation addenda across the six existing research documents:

- The append blocks record the V3 reconciliation in the applicable research documents while retaining their historical research context.
- The integration-review addendum includes the applicable authority, disposition, protocol-boundary, storage/retrieval, retained-conclusion, and approval-boundary reconciliation content in bilingual form.
- The resulting content states that BMCP Unified `1.2.17` is the Phase 1 baseline and that Phase 1 exposes only `ProtocolDiagnostics` and authorized `MemoryRead`, including `memory.search_candidates` and `memory.read_verified`.
- The content preserves the distinction between D Fence persistence authority and Storage's derived/read-only projections, and does not treat external products as canonical authority.
### Six-question self-check — corrective scope

1. **Scope:** Are the live PR changes restricted to the six PRODUCT-FIRST-001 research documents and the three AID-2027-052 work-item files? **PASS (scope declaration; aggregate audit pending).** The intended aggregate diff is exactly nine paths. INDEX.md is excluded per merged PR #2940 and restored to the release base; it is not part of the current scope.
2. **Authority:** Do the research-document changes claim new classification, approval, verification, or canonical authority? **PASS.** The six research-document diffs append V3 reconciliation addenda to historical, non-normative research; they do not add `document_metadata` front matter or establish new authority.
3. **Classification:** Does this work preserve the frozen prompt boundary without a metadata workaround? **PASS.** No metadata, allowlist, exception, or governance-registry re-pin is added by the aggregate PR diff. The immutable prompt snapshot is not edited by this convergence correction.
4. **Architecture boundary:** Do the append-only V3 addenda change any approved V3 decision, Owner contract, BMCP surface, product adoption, or implementation authorization? **PASS.** They document the V3 boundaries and preserve historical research; they add no implementation authorization.
5. **Traceability and gate integrity:** Do the manifest and this evidence record describe the intended aggregate PR changed-file set and distinguish historical branch cleanup from the PR diff? **PASS (scope declaration; aggregate audit pending).** `manifest.yaml` lists six research documents and three AID-2027-052 work-item files. The former INDEX existence row is historical only and is excluded after merged PR #2940.
6. **Complexity degradation:** Does the PR add runtime components, services, products, dependencies, code paths, protocols, or operational obligations? **PASS.** The six append-only research addenda and three work-item records add documentation only; no executable or operational complexity is introduced.

**Six-question self-check result: PASS. Complexity-degradation gate: PASS.** These are author self-check results, not independent review or Owner acceptance. Current machine checks and CI results are recorded separately and are not inferred from historical runs.

### Historical machine verification (pre-correction heads; not current validation)

- `python3 scripts/check_document_management.py --require-changed 40afc35eb83761aa0f64dac893198bb064542a49`: **PASS**, exit 0. The six DM-01 findings are cleared; the declared-backlog category drops from 22 to 16 paths. The run still reports pre-existing non-blocking observations (including an unresolved BMCP scope-authority reference and the repository-wide DM-15 steward adoption census); these are not represented as repaired by this change.
- `python3 scripts/test_check_document_management.py`: **PASS**, 427/427, 0 skipped.
- `python3 -m unittest discover -s tests/merge_group -p 'test_*.py'`: **PASS**, 43 tests.
- `python3 -m unittest discover -s tests/session_evidence -p 'test_*.py'`: process exit 0. Test output included fixture/API diagnostics (including a 404 fixture and transient 503 retry notices); this local result is not represented as a GitHub Actions run.
- `BASE_SHA=40afc35eb83761aa0f64dac893198bb064542a49 HEAD_SHA=b67fb2a4c87e45930223fb50f5db0b291a7c09b6 python3 scripts/check_bilingual_docs.py`: **PASS**, exit 0; 10 changed paths inspected, 0 new bilingual gaps. This is a structural check, not semantic-parity approval. The run emitted the existing non-blocking `POLICY-INHERITANCE-DECLARATION` advisory for the governance-registry change.
- `python3 scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --baseline 40afc35eb83761aa0f64dac893198bb064542a49`: **PASS**, exit 0; enforced=1, grandfathered=411, violations=0.
- `python3 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json`: **PASS**, exit 0; new_manifest_noncompliance=0, regressions=0. The script explicitly notes that its legacy ratchet is not repository-wide conformance.
- `TMPDIR=/home/ubuntu/.tmp python3 scripts/ci/check_session_identity.py --preflight --base-ref 40afc35eb83761aa0f64dac893198bb064542a49`: **PASS**, exit 0; 1 changed entry, 0 violations. Setting TMPDIR outside the quota-limited `/tmp` resolved the earlier environmental INCOMPLETE result.

These are local checks, not GitHub Actions results. The final amended commit is rechecked after evidence synchronization.

The output is documentation content only. It does not assert that any product was adopted, any implementation was completed, or any acceptance gate passed.

## Outstanding work and verification boundary

The following items remain outstanding and are not represented as completed:

- Complete an independent review of the exact current PR head.
- Obtain Owner acceptance.

No independent review conclusion or Owner approval is asserted by this evidence record.

## Corrective pass verification

Earlier intermediate-branch cleanup notes describe removal of six `document_metadata` front-matter blocks and a governance-registry reconciliation. Those are historical commit/worktree operations relative to an intermediate branch state, not net changes delivered by this PR. The live aggregate PR diff is append-only across the six research documents and contains no research-document deletion. That historical snapshot had ten paths. The current intended scope is nine paths: six research documents and three `AID-2027-052` work-item files. `14-ai-development/work-items/INDEX.md` was decoupled by merged PR #2940 and is restored to the release base; it is not in the current changed-file scope.

The document-management and manifest-schema findings recorded in the preceding paragraphs are historical/intermediate-branch observations, not validation results for the live aggregate PR diff. They are retained as disclosed historical context and are not represented as current passing tests. No metadata exception, allowlist, or governance-registry change is claimed.
