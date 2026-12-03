import io, subprocess, json

TOK = io.open(r"D:\code\_aimb\token.txt", encoding="utf-8").read().strip()
REPO = "oahcom/AiMemoryBrainArchitecture"
WT = r"D:\code\wt-rt"


def git(*a):
    p = subprocess.run(["git", *a], cwd=WT, capture_output=True)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


head = git("rev-parse", "HEAD")[1]
base = git("rev-parse", "HEAD^")[1]

body = """# feat(rt): make the V3 RT-01..RT-20 contract executable with an honest three-state verdict

## Work item and traceability / 工作项与可追溯

- Work Item ID: NONE (measurement harness; no work item is created or renumbered)
- Related issue(s): #2180, #2181, #2182, #2183, #2184, #2185, #2186
- AI-assisted work: YES
- Session evidence reference(s): `commit:%(head)s`
- Related PR(s): NONE
- Session ID / Prompt ID + version + SHA-256: N/A (harness change, no prompt snapshot consumer)
- Accountable Owner: repository gate Owner (no domain Owner approval claimed)
- Implementing session / author: opencode lane RT-HARNESS
- Independent reviewer (GitHub login): NOT_REVIEWED
- Integration / Acceptance authority: repository gate Owner
- PR-GOVERNANCE-001 status / 标准状态: ADOPTED

### Per-Issue AI session evidence / 每个 Issue 的 AI 会话证据

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #2180 | LEGACY_UNDECLARED | `commit:%(head)s` |

## Change / 变更

- Objective: RT-01..RT-20 existed only as prose. Nothing could turn "RT-05 passes" into a machine-checkable claim, and nothing stopped a lane from asserting a pass it never ran.
- Scope and non-goals: a registry plus a runner plus its self-test, one new FTS-authority integration test, and a concurrency bench. No production crate logic is changed; no gate is relaxed; no baseline is touched.
- Base branch + exact base SHA: `main` @ `%(base)s`
- Head branch + exact Head SHA: `feat/rt-harness` @ `%(head)s`

## Why three states instead of pass/fail / 为什么是三态

`check_rt_contract.py` emits `PASS`, `FAIL` or `UNVERIFIED`, and **UNVERIFIED never counts as PASS**:

- `PASS` requires a named executable assertion and a run that proves it, including an explicit `coverage_complete` flag for reused tests that only cover part of the clause.
- `FAIL` is a run that exited non-zero.
- `UNVERIFIED` is the honest default: a clause with no executable assertion, or a reused test whose coverage the registry cannot claim.

Exit codes: all PASS -> `0`; any FAIL -> `1`; no FAIL but at least one UNVERIFIED -> `2`. The `2` is deliberate: a green run that silently promotes unverified clauses is exactly the failure mode this harness exists to prevent.

## Measured state on this head / 实测分布

```text
RT CONTRACT SUMMARY: pass=2 fail=0 unverified=18
```

- **PASS:** RT-12 (T1 online forget fences projects and enqueues without reclaiming) and RT-19 (compiler dependency graph).
- **UNVERIFIED:** the other eighteen, including RT-01, RT-02 and RT-20, whose command does exit `0` but whose reused test does not cover the whole clause (`coverage_complete=false`), so they are not promoted.
- **Cannot be verified at all today:** RT-17. The symbols `TaintSet`, `ContentTrust` and `untrusted_source` do not exist anywhere in the repository, so no test can assert their propagation. This is recorded as missing capability, not as a passing clause.

## Verification / 验证

| Command | Exit | Result |
|---|---|---|
| `cargo test --workspace --offline` | 0 | 131 suites, 1907 passed, 0 failed, 3 ignored |
| `python -X utf8 scripts/ci/test_check_rt_contract.py` | 0 | 14 tests OK |
| `python -X utf8 scripts/ci/check_rt_contract.py` | 2 | `pass=2 fail=0 unverified=18` (by design) |
| `python -X utf8 scripts/ci/check_rt_gates.py --self-test` | 0 | the existing four-state gate is unaffected |
| `python -X utf8 scripts/ci/check_line_endings.py` | 0 | 0 violations |

Mutation-checked self-test: removing the `assertion` field requirement turns `test_registry_rejects_missing_fields` red, and removing the `[待实测校准]` rejection turns its case red. Both were restored afterwards.

## Files / 文件

- `scripts/ci/check_rt_contract.py`, `scripts/ci/rt_contract.json`, `scripts/ci/test_check_rt_contract.py` — registry, runner, self-test.
- `crates/memory-*`-adjacent integration test `rt_02_fts_authority.rs` — the two assertions that `rt02_single_uow_fence.rs` does not already cover.
- `benchmarks/brain-bench/benches/concurrency.rs` — concurrent measurement infrastructure. It is a bench, **not** a correctness assertion, and the registry does not count it as one.

## Follow-up / 后续

The eighteen UNVERIFIED clauses each need a named executable assertion before they can move. RT-17 needs the taint symbols defined in the domain/protocol crates first. This PR deliberately does not fabricate those tests, because a fabricated pass is worse than a recorded gap.
""" % {"head": head, "base": base}

payload = json.dumps({
    "title": "feat(rt): make the V3 RT-01..RT-20 contract executable with an honest three-state verdict",
    "head": "feat/rt-harness",
    "base": "main",
    "body": body,
    "draft": False,
})

rc, out = git("push", "-u", "origin", "HEAD:refs/heads/feat/rt-harness")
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
