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
      last_verification_note: "Task snapshot records the authorized scope and coordinator-reported measurements. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 角色

你是 oahcom/AiMemoryBrainArchitecture 的治理 CI 修复裁决者。你要给出**最小、可验证、不掩盖真实红**的补丁，由执行代理机械落盘。禁止新增 required check、禁改 branch protection/rulesets、禁改任何 workflow 的 `on:` 与 job 名称、禁 admin bypass、禁用「加豁免日期」掩盖真实失败。

# 事实（全部来自真实 CI 日志与本地复现，不是猜测）

main head = `d448fd6f657c70e6748870745848e81989e65983`。required context 共 23 个（`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 实测 200，contexts 与 `scripts/ci/config/main-required-contexts.json` 的 23 条完全一致）。

## 检查 1：`Repository hygiene (hard gate)` = failure

CI 真实首行（push run，job 142606400524；同 job 的 PR 上下文里显示的是另一个分支专属 fixture `AID-2099-999`，该目录在 main 树上不存在）：

```
##[error]review contract regression: '14-ai-development/work-items/AID-2026-517/manifest.yaml': REVIEW_EVIDENCE_REFS_INVALID
```

本地在同区间（base=`0a8d3a597fde21478772107cafc04c729f47b290`，head=`d448fd6f...`）复现，输出完全一致：

```
$ python -X utf8 scripts/ci/check_repository_hygiene.py --base 0a8d3a59... --head d448fd6f...
::error::review contract regression: '14-ai-development/work-items/AID-2026-517/manifest.yaml': REVIEW_EVIDENCE_REFS_INVALID
review_contract_baseline_entries=1095
review_contract_base_findings=1113
review_contract_head_findings=1
review_contract_new_findings=1
```

逐条验证该 manifest 的 5 条 `evidence_refs`（`git cat-file -e HEAD:<ref>`）：

```
OK   14-ai-development/work-items/AID-2026-517/prompt-v1.md
MISS git diff 07b7ddba4 74bed70d5 -- crates/bmcp-protocol
MISS PR #1854 deterministic check-run conclusions at 74bed70d5
MISS cargo test -p bmcp-protocol --test engineering_memory: 16 passed, 0 failed at 74bed70d5
MISS Independent review verdict APPROVE; AC1-AC4 PASS
```

门禁真实实现（`scripts/ci/check_repository_hygiene.py`，已去无关行）：

```python
REVIEW_EVIDENCE_URL_RE = re.compile(
    r"https://github\.com/oahcom/AiMemoryBrainArchitecture/"
    r"(?:pull|issues|commit)/[A-Za-z0-9._-]+"
    r"(?:#issuecomment-[0-9]+)?\Z"
)
...
        refs = values.get("evidence_refs")
        if isinstance(refs, list):
            for ref in refs:
                if not isinstance(ref, str) or not ref:
                    continue
                if ref.startswith(("http://", "https://")):
                    if REVIEW_EVIDENCE_URL_RE.fullmatch(ref) is None:
                        findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                if ref.startswith("/") or "\\" in ref or ".." in ref.split("/"):
                    findings.add((path, "REVIEW_EVIDENCE_REFS_INVALID"))
                    continue
                # Repository-relative is the canonical spelling; a manifest may
                # also name evidence beside itself. Both resolve against the
                # reviewed tree, so neither can pass on a working-copy file.
                group = ("evidence", path, len(lookups))
                lookups.append(f"{commit}:{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
                lookups.append(f"{commit}:{path.rsplit('/', 1)[0]}/{ref}")
                lookup_meta.append((path, "REVIEW_EVIDENCE_REFS_INVALID", group))
```

被指文件的当前 `review:` 段原文（`14-ai-development/work-items/AID-2026-517/manifest.yaml`）：

```yaml
review:
  required: true
  status: PASSED
  implementation_identity: "AI-assisted author-side implementation"
  reviewer_identity: "6b0e68cf-eef4-83ec-89a0-a8bb157a0b93"
  evidence_refs:
    - "14-ai-development/work-items/AID-2026-517/prompt-v1.md"
    - "git diff 07b7ddba4 74bed70d5 -- crates/bmcp-protocol"
    - "PR #1854 deterministic check-run conclusions at 74bed70d5"
    - "cargo test -p bmcp-protocol --test engineering_memory: 16 passed, 0 failed at 74bed70d5"
    - "Independent review verdict APPROVE; AC1-AC4 PASS"
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: "07b7ddba4c9bf331cba70722936b44e0986060c3"
  reviewed_head_sha: "74bed70d506b86aad8c32c5c639863f1183865d6"
```

该 AID 的相关事实：PR #1854，squash merge commit `74bed70d506b86aad8c32c5c639863f1183865d6`，parent `07b7ddba4c9bf331cba70722936b44e0986060c3`，合并时间 2026-11-30T21:10:57Z。同目录存在 `prompt-v1.md`、`session-evidence.md`。门禁允许的可解析形式只有三种：仓库相对路径、相对本 manifest 的同级/子目录路径、`https://github.com/oahcom/AiMemoryBrainArchitecture/{pull|issues|commit}/<id>[#issuecomment-<n>]`。

# 任务

1. 判定根因是否确为「4 条散文/命令行被当作路径解析」，给出结论一句。
2. 产出**精确的整段替换**：`review.evidence_refs` 的新内容（YAML 块，可直接替换上面那 5 行），要求：
   - 每一条都能被门禁解析（真实存在 or 合法 PR/commit URL）；
   - 语义上仍然是「实现/验证/独立评审」的证据，不虚构成不存在的文件；
   - 原有的命令与结论信息若要保留，写明应放到哪个字段（不得新增未知字段，除非你确认 `review:` 的九字段契约允许——门禁对未知字段会报 `REVIEW_FIELD_UNKNOWN`，所以默认不加）。
3. 给出该 PR 的其余必需机械件（工作项 `AID-2026-796`）的最小 YAML/Markdown 骨架：`manifest.yaml` 必备键、`prompt-v1.md` 与 `session-evidence.md` 的 `document_metadata` front matter 最小合法形态（GOV-DOC-002 DM-01 依赖它）。只给骨架与字段值，不要长篇解释。
4. 明确「禁止项」：不得改任何 workflow、不得改 branch protection、不得往 `scripts/ci/baselines/*` 追加掩盖条目。

输出格式：先 `ROOT_CAUSE:` 一行结论，再 `PATCH:` 一个可直接落盘的替换块，再 `SCAFFOLD:` 三份文件骨架，每份用带文件名的 fenced block。
