```markdown
# Local OpenCode / Agent Launch Guide (Daily 22:00 CST Release Train)

- Guide ID: AI-PROMPT-LOCAL-LAUNCH-001
- Version: 2.0
- Status: ACTIVE

**中文对应文档 / Chinese counterpart:** [LOCAL-OPENCODE-LAUNCH-001.zh-CN.md](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)

## 1. Auto-Loading and Issue Claim

1. OpenCode loads the three guardrail documents from root `opencode.json`. If relative paths are ignored, follow the manual fallback in `OPENCODE-AGENT-GUARDRAILS-001`.
2. Atomically claim the target Issue and sync the baseline in Fail-Open mode:
   ```bash
   python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>
   ```
3. Read `.aimba/baseline_digest.md` if present and verify the latest `origin/main` baseline and governance requirements.
4. Create a clean branch: `git checkout -b feat/issue-<N>-<slug> origin/main`.

## 2. PR and Required Checks

1. Open a PR targeting `main`; never commit or merge directly to `main`, and never target `release/*` directly.
2. Verify all six checks pass on the latest HEAD:
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. Submit bilingual documentation changes as matched pairs and put `BILINGUAL-MANIFEST: COMPLETE` in the PR body.
4. Before applying `ready-for-release`, complete six-dimension reviews by one worker and two independent cold-start reviewers, with two consecutive zero-defect `APPROVE` rounds.

## 3. Eleven-Field Machine-Verifiable Review Evidence

The three session UUIDs must be distinct: `worker_session`, `reviewer_1`, and `reviewer_2`. Both reviewers must have cold-start `session.create` records in `so-mcp`. Evidence must bind to the exact current PR HEAD.

**Post the complete `AIMBA_REVIEW_EVIDENCE` HTML comment as a PR Conversation comment.** `scripts/ci/release_train.py` scans only `pr.comments`; PR body evidence is not accepted.

Keep `AIMBA_REVIEW_EVIDENCE` as one compact JSON line with no raw newlines; encode reply newlines as `\\n` and escape `-->` inside reply values. The five parser-required fields are `head_sha`, `worker_session`, `reviewer_1`, `reviewer_2`, and `verdict`; the six production provenance/fallback fields are `reviewer_1_prompt_sha256`, `reviewer_2_prompt_sha256`, `reviewer_1_reply_sha256`, `reviewer_2_reply_sha256`, `reviewer_1_reply`, and `reviewer_2_reply`. See `OPENCODE-AGENT-GUARDRAILS-001` for the exact JSON template; digests must match actual prompts and replies. Any HEAD change requires a fresh review.

## 4. Daily 22:00 CST Release Train

- `main` remains locked outside the release-train window. Never merge directly.
- The release train validates required checks and comment evidence for `ready-for-release` PRs. Ineligible PRs must not be promoted.
- The release train performs speculative integration, failure bisection and ejection, then follows the established governance process for release and baseline refresh. Documentation must never be presented as proof of an actual release or machine verification.

## 5. ChatGPT-First Local Orchestration Boundary

Local OpenCode is limited to orchestration, material transport and mechanical execution. It does not author business logic or normative-document text. Its permitted work is:

1. Claim Issues and read repository, GitHub, CI and worktree state;
2. Create, switch and clean up branches and worktrees;
3. Submit complete task materials to ChatGPT and harvest raw ChatGPT session replies;
4. Mechanically apply patches already produced and explicitly authorized by ChatGPT, without filling gaps, rewriting or expanding the patch;
5. Run local tests, formatting checks and governance checks, preserving actual commands and output;
6. Create or update PRs from approved content and report accurate links and status.

All planning, requirement clarification, architecture design, technical judgment, business-code authoring, normative-document authoring and independent review must be performed through ChatGPT sessions via `D:\code\chatgpt-session-ops`. OpenCode must not write code or normative text under the pretext of "small fixes", "filling omissions" or "making tests pass".

When the ChatGPT session channel is unavailable, report `DEGRADED`, explicitly identifying the channel failure, completed read-only work and blocked tasks. Never silently switch to a local model or autonomous OpenCode authoring.

## 6. Windows Control Channel and Execution Environment

For cross-Gemini-account control of Windows desktop OpenCode, use RMC `oachom-local` as the single entry point into Windows PowerShell:

```text
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoLogo -NoProfile -NonInteractive -Command "<PowerShell command>"
```

PowerShell invokes the manager only through:

```powershell
python D:\code\opencode-supervisor\oc_mgr.py <command>
```

The only permitted target is the Windows desktop CLI:

```text
%APPDATA%\ai.opencode.desktop\cli\*\opencode-cli.exe
```

Never use OpenCode inside WSL, `cmd /c`, `.bat` or `.cmd` wrappers. Never interrupt or watch a top-level `parentID=None` session. Manager commands are limited to `audit`, `inspect`, `steer`, `approve`, `owner list`, `owner set` and `cleanup`. Before `steer`, complete `audit` and `inspect` for the same target. State-changing actions such as `approve`, `owner set` and `cleanup` require explicit Owner authorization.

All temporary inputs and outputs must be UTF-8 and stored under:

```text
C:\Users\Administrator\AppData\Local\Temp\opencode\
```

Mutating operations must use dry-run first when supported and the target must be checked. Only when a `.sh` file must explicitly be run, set:

```powershell
$env:BASH_BIN = 'C:\Program Files\Git\bin\bash.exe'
```

Never invoke WSL bash or a shell of uncertain origin implicitly. If the manager, PowerShell or desktop CLI is unavailable, stop and report truthfully; do not bypass the channel.

## 7. Six-Part Dispatch Template

Every dispatch must contain the following six parts. Use the same fields for Chinese- and English-language tasks:

1. **Work identity / 任务身份**: repository, Issue, PR, branch, exact base SHA and head SHA.
2. **Objective and boundaries / 目标与边界**: objective, allowed operations, prohibitions and non-goals.
3. **ChatGPT authority / ChatGPT 权威裁决**: real conversation reference, decision, prompt version and known commit/SHA.
4. **Execution target / 执行对象**: Windows account, RMC node, target session, worktree and file paths.
5. **Commands and environment / 命令与环境**: complete PowerShell command, working directory, UTF-8 temporary files, dry-run and expected output.
6. **Acceptance and stop conditions / 验收与停止条件**: acceptance oracle, evidence, Owner authorization, failure conditions and stop/report format.

When any required fact is missing, perform read-only inspection and verification only. Never guess and continue with writes.
```
