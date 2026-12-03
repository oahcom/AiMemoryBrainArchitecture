import io, subprocess, json

TOK = io.open(r"D:\code\_aimb\token.txt", encoding="utf-8").read().strip()
REPO = "oahcom/AiMemoryBrainArchitecture"
WT = r"D:\code\wt-govtrace-lane2"


def git(*a):
    p = subprocess.run(["git", *a], cwd=WT, capture_output=True)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


head = git("rev-parse", "HEAD")[1]
base = git("rev-parse", "HEAD^")[1]

body = """# fix(governance): normalise the GOV-REAPPROVAL steward identity in both language copies

## Work item and traceability / 工作项与可追溯

- Work Item ID: NONE (metadata repair on one governance register; no work item is created or renumbered)
- Related issue(s): #2180
- AI-assisted work: YES
- Session evidence reference(s): `commit:%(head)s`
- Related PR(s): NONE
- Session ID / Prompt ID + version + SHA-256: N/A (metadata repair, no prompt snapshot consumer)
- Accountable Owner: repository gate Owner (no domain Owner approval claimed)
- Implementing session / author: opencode lane GOVTRACE-2
- Independent reviewer (GitHub login): NOT_REVIEWED
- Integration / Acceptance authority: repository gate Owner
- PR-GOVERNANCE-001 status / 标准状态: ADOPTED

### Per-Issue AI session evidence / 每个 Issue 的 AI 会话证据

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #2180 | LEGACY_UNDECLARED | `commit:%(head)s` |

## Change / 变更

- Objective: remove one `STEWARD_UNAUTHORIZED` finding without widening `ALLOWED_STEWARDS`.
- Scope and non-goals: two lines, one per language copy of the same register. No checker change, no baseline entry, no allowlist expansion.
- Changed paths: `14-ai-development/governance-register/GOV-REAPPROVAL-2026-12-03-memory-compiler-context-reapproval{,.en}.md`
- Base branch + exact base SHA: `main` @ `%(base)s`
- Head branch + exact Head SHA: `fix/govtrace-steward` @ `%(head)s`

## Root cause / 根因

`ALLOWED_STEWARDS` compares by exact equality and only strips quotes; it does not normalise suffixes:

```python
ALLOWED_STEWARDS = {
    "user-authorized operator (delegated by account owner)",
    "Architecture Governance",
    "USER-PRINCIPAL-DELEGATED",
}
```

The register wrote `USER-PRINCIPAL-DELEGATED (delegated by account owner)` — a hybrid of two distinct canonical identities, and therefore a value that does not exist in the allowlist.

A second trap made this hard to see: `_steward_finding_path()` normalises the finding path to the non-mirror name, so the `.en.md` copy hides behind the canonical filename. Only `--json` exposes the real file:

```text
"files": [".../GOV-REAPPROVAL-2026-12-03-memory-compiler-context-reapproval.en.md"]
"detail": "...en.md: non-canonical steward value(s) ['USER-PRINCIPAL-DELEGATED (delegated by account owner)']"
```

## Fix / 修法

Both language copies now declare the canonical value `steward: USER-PRINCIPAL-DELEGATED`. The identity being claimed is unchanged — the string was simply not a canonical spelling of it.

## Verification / 验证

| Command | Exit | Result |
|---|---|---|
| `python -X utf8 scripts/ci/check_owner_governance_traceability.py` (before) | 1 | 3 `NEW`, including `STEWARD_UNAUTHORIZED` on this register |
| `python -X utf8 scripts/ci/check_owner_governance_traceability.py` (after) | 1 | the `STEWARD_UNAUTHORIZED` line for this register is gone; `stale: []` |
| `python -X utf8 -m unittest tests.session_evidence.test_check_owner_governance_traceability` | 0 | 33 tests OK |
| `python -X utf8 scripts/render_work_item_index.py --check` | 0 | up to date (377 work-item directories) |
| `python -X utf8 scripts/check_bilingual_docs_full.py` | 1 | 74 pre-existing historical gaps; this register is **not** among them (its pair is complete) |

BILINGUAL-MANIFEST: COMPLETE

## Remaining findings / 剩余

The two remaining `NEW` findings belong to `OWNER-RULING-governance-subtraction-freeze-2026-12-03.md` (`APPROVAL_AUTHORITY_UNRESOLVED`, `DECISION_UNCONSUMED`) and are owned by another lane; this PR deliberately does not touch that ruling.

## Rollback

Revert this commit; the two lines return to the hybrid value and the finding returns.
""" % {"head": head, "base": base}

payload = json.dumps({
    "title": "fix(governance): normalise the GOV-REAPPROVAL steward identity in both language copies",
    "head": "fix/govtrace-steward",
    "base": "main",
    "body": body,
    "draft": False,
})

rc, out = git("push", "-u", "origin", "HEAD:refs/heads/fix/govtrace-steward")
print("push_rc", rc)

r = subprocess.run([
    "curl.exe", "-s", "-X", "POST",
    "-H", "Authorization: Bearer " + TOK,
    "-H", "User-Agent: oc",
    "-H", "Accept: application/vnd.github+json",
    "-H", "Content-Type: application/json",
    "-d", payload,
    "https://api.github.com/repos/%s/pulls" % REPO,
], capture_output=True)
d = json.loads(r.stdout.decode("utf-8", "replace"))
print(d.get("number"), d.get("state"), (d.get("message") or "")[:200])
print(d.get("html_url") or "")
