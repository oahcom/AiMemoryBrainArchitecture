# Execution Prompt Snapshot — AID-2027-023

## Task

Prepare a narrowly scoped evidence and PR-description repair for
`oahcom/AiMemoryBrainArchitecture` PR #2874.

Frozen PR identity:

- Head: `591e10754b11c82127a7ec7db9240c189e3b0dd6`
- Base commit: `40afc35eb83761aa0f64dac893198bb064542a49`
- PR state supplied by the operator: `MERGEABLE / BLOCKED`

The supplied CI snapshot reports 28 checks: 22 SUCCESS and 6 non-success.
Only two failures are attributed to this PR:

1. `GOV-DOC-001 structural checks`
2. `Session Evidence`

Do not rerun the full historical script suite merely to reproduce the
operator-supplied frozen CI facts.

## Root causes to address

### GOV-DOC-001

The bilingual documentation checker requires the PR body to contain the
literal line:

`BILINGUAL-MANIFEST: COMPLETE`

or a fully documented approved exception.

The owner has authorized the COMPLETE declaration for this PR because the
English and Chinese `principal-actor-and-authorization-contract` mirrors
were synchronized in this PR. The other six sibling documents were not
changed by this PR and must not be claimed as converged.

### Session Evidence

The PR body must include:

- `Related issue(s)`
- `AI-assisted work`
- `Session evidence reference(s)`
- The exact three-column table header:

  `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`

The repository must also contain this PR's own work-item evidence package:
manifest, prompt snapshot, and session-evidence record.

There is no linked GitHub Issue for this PR. Do not invent an Issue number.
Represent the no-Issue case explicitly in the PR body and table.

## Authorized work-item identity

Use only:

`14-ai-development/work-items/AID-2027-023/`

Do not reuse or modify AID-2026-1013 or AID-2027-019, AID-2027-020,
AID-2027-021, or AID-2027-022.

## Scope

Prepare exactly these three work-item files:

1. `manifest.yaml`
2. `prompt-v1.md`
3. `session-evidence.md`

Prepare a complete replacement PR body that retains the existing sections:

- Summary
- What changed
- Verification
- Scope compliance
- Not claimed

The PR body must additionally contain the three Session Evidence fields, the
per-Issue mapping table, and the exact COMPLETE manifest declaration.

## Hard boundaries

Do not modify:

- `scripts/**`
- `.github/**`
- `crates/**`
- `benchmarks/**`
- root `09-security-governance/**`
- unrelated work-item directories

Do not create or fabricate approval records, approver identities, governance
decisions, issue references, test output, or CI results.

Do not claim that all seven bilingual documents have been converged.

Do not claim that PR #2874 is merged, accepted, independently reviewed, or
that post-change CI is green until actual evidence establishes those facts.

## Evidence and verification rules

- Record the supplied CI snapshot as operator-provided evidence.
- Distinguish checks actually run from checks whose results are pending.
- Do not invent a session UUID or transcript reference.
- If the actual AI session identifier or transcript cannot be retrieved,
  record `NOT_RECORDED` and explain the limitation.
- Record prompt provenance conservatively. Do not call a reconstructed or
  normalized prompt byte-for-byte identical to the raw conversation unless
  that identity is established.
- After this file is written, calculate its SHA-256, byte count, and Git blob
  SHA from the actual file bytes. Replace the manifest placeholders with
  those measured values.
- Keep the prompt pin fields synchronized between `manifest.yaml` and its
  `session_evidence` entry.

## Acceptance criteria

1. The manifest is structurally consistent with the repository's established
   work-item manifest shape.
2. The prompt file is committed under the authorized AID-2027-023 directory.
3. The session evidence explains the actor, input basis, supplied CI facts,
   work performed, and work not performed.
4. The PR body contains every required Session Evidence field and the exact
   three-column mapping table header.
5. The PR body contains the exact standalone line
   `BILINGUAL-MANIFEST: COMPLETE`.
6. The COMPLETE declaration is limited to the two changed principal/actor
   authorization mirrors.
7. The PR body retains the existing required sections and makes no unsupported
   verification or approval claims.
8. No prohibited path is modified.
9. The post-change CI results are reported only after the actual PR checks
   return.
