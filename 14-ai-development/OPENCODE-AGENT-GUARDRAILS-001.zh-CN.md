---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Repository Owner (@oahcom) — Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "ff660b35db2243a53754e3f44f12155067b464ff1b240551139453b5082895e8"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3107 Owner Ratification — https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3107#issuecomment-7533570737"
        - "PR #2791 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2791"
        - "PR #2933 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2933"
        - "PR #3033 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3033"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Historical owner ratification in Issue #3107#issuecomment-7533570737 is preserved per GOV-DOC-002 Rule L1 for the prior approved_version hash only. The body was subsequently modified (PR #3157; aligned to the verified three-job gate and governance-state contract in PR #4177): approval_applicability is Not-Applicable-To-Current-Version and modification_status is Pending-Reapproval, while usage_status remains Active for operational loading by opencode.json per GOV-DOC-002 §4.3.1."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "OpenCode Agent Guardrails 001 — Chinese canonical normative contract"
    canonical_scope_id: "ai-development/opencode-agent-guardrails-001-zh-cn"
    canonical_scope_keywords:
      - "opencode-agent-guardrails-001"
      - "opencode"
      - "agent guardrails"
      - "简体中文"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# OpenCode Agent 护栏 001

- 文档编号：OPENCODE-AGENT-GUARDRAILS-001
- 版本：1.1
- 现行使用状态：ACTIVE（由仓库根目录 `opencode.json` 加载；依据 GOV-DOC-002 §4.3.1 为 `usage_status: Active`）
- 审批状态：待重新批准（`modification_status: Pending-Reapproval`、`approval_applicability: Not-Applicable-To-Current-Version`；Issue #3107 中的 2026-12-09 历史 Owner 批准仅适用于已记录的 `approved_version` 哈希，不适用于当前修订正文）

**English counterpart / 英文对应文档:** [OPENCODE-AGENT-GUARDRAILS-001.en.md](OPENCODE-AGENT-GUARDRAILS-001.en.md)

**加载方式：** 仓库根目录的 `opencode.json` 将本文档及其英文对应文档配置为 OpenCode 指令。两种语言必须保持语义一致。

## 1. 五条硬红线

1. **锁定 main：** `main` 上的 `lock_branch: true` 属于 GitHub 仓库级服务端保护，本地文档或配置不能改写。代理侧可执行的硬边界是严禁尝试向 `main` push 或 merge PR。只有三项必需门禁全部通过，且两名独立 reviewer 在连续两轮零缺陷审查中均（2/2）输出精确纯文本行 `Final Verdict: APPROVE` 后，才可在 PR 评论区发布完整 11 字段 `AIMBA_REVIEW_EVIDENCE` 证据评论，随后停止并交由人工/发布门禁处理。严禁解锁、绕过、push 或 merge。
2. **独立证据：** 禁止自审、在作者会话中模拟独立审查者、伪造或篡改证据、虚报测试结果，或复用绑定旧 SHA 的审批。
3. **双语治理：** 禁止在受治理的 `00-*` 至 `14-*` 根目录下新增或修改未配对的 `.md`。遵循 `GOV-DOC-001`；适用的规范性双语变更必须在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。
4. **架构完整性：** 严守 `00-governance/architecture-invariants.md` 中全部 24 条不变量。在查 bug、设计、修改代码或执行审查前，必须先通读并理解原代码的设计意图、边界契约与不变量；严禁仅针对表象打补丁或静默破坏既有契约。14 crate ↔ 14 文档映射仅为非规范导航参考（`01-system-architecture/system-boundaries.md` §3.5），不构成架构要求，`crates/**` 零架构权威。禁止创建幽灵 crate；三个幽灵模块均归属 `memory-runtime`。
5. **Issue 范围与测试：** 仅实现明确认领的 Issue 范围。禁止擅自扩大范围、削弱/删除/绕过测试、减少断言，或仅为使测试通过而改变预期行为。

## 2. 三步安全闭环

1. **先建 Issue 并完成审计：** 必须在实现前创建/确认 GitHub Issue，并使用 `python3 scripts/ci/claim_issue.py --issue <N> --session <UUID>` 原子认领。编码前须在 Issue 中逐项回答六项必答工程审计：
   - 具体解决了什么问题？
   - 解决率是多少，仍有哪些未解决部分？
   - 做了哪些实战测试与验证，证据是什么？
   - 引入多少复杂度（文件、分支、依赖、状态及维护负担）？
   - 如何治理复杂度，还存在哪些隐藏 bug 或失效模式？
   - 每项改动是否 100% 针对已验证根因，且无无关范围？
   读取 `.aimba/baseline_digest.md`，记录精确的当日活跃 `origin/release/YYYY-MM-DD` SHA，并基于该活跃发布分支创建干净任务分支（`main` 仅由发布列车晋升）。
2. **实现与预检：** 将 diff 限定在 Issue 范围内并检查每个变更路径。**Windows PowerShell 护栏（F-01）：** 凡包含 `$`、`$_`、管道（`|`）或嵌套引号的命令，必须（MUST）先以 UTF-8 写入 `C:\Users\Administrator\AppData\Local\Temp\opencode\*.ps1` 或 `*.py`，再通过 `powershell -File` 或 `python -X utf8` 执行，严禁内联 `powershell -Command` 嵌套转义导致外层 shell 吞字符。运行相关本地测试；核验双语配对及 `GOV-DOC-001`；确认 24 条不变量仍然成立，且模块/文档映射门禁仍通过。上车/批量处理前，必须将完整变更路径集合与同一发布批次的所有候选/开放 PR 比对；任何路径重叠都必须阻断上车，直至明确解决并重新核验。不得声称运行过未执行的测试。
3. **交付并停止：** 创建目标为当日活跃 `release/YYYY-MM-DD` 的 PR（严禁直合 `main`；`main` 仅由发布列车晋升）。适用受治理双语文档时，在 PR 正文包含 `BILINGUAL-MANIFEST: COMPLETE`。等待精确 HEAD 上经核验的三作业门禁（`.github/workflows/pr-gate.yml`）全部三项必选检查通过：`GOV-DOC-001 structural checks`、`BMCP conformance suite (hard gate)`、`Test reachability`。随后执行三方六维审查：作者/worker 加**两个严格独立的冷启动审查会话**（会话不同，不共享作者上下文，不得角色模拟）。两名 reviewer 均须各自在**连续两轮**完成完整六维审查、零缺陷/零发现，并且**每轮 2/2 均输出精确纯文本行 `Final Verdict: APPROVE`**。任何发现、歧义、HEAD/范围变化或维度缺失都会将连续轮次计数清零。只有三项必需门禁全绿且满足上述 2/2 两轮条件后，才可在 PR 评论区发布完整 11 字段 `AIMBA_REVIEW_EVIDENCE` 证据评论；随后停止并交由人工/发布门禁处理。不得自批、push main、合并 PR 或继续发布操作。

## 3. 必读规范

- [本地 OpenCode 启动指南（中文）](LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)及[英文对应文档](LOCAL-OPENCODE-LAUNCH-001.en.md)
- [PR 治理规范](PR-GOVERNANCE-001.md)
- [全局 ChatGPT 会话契约 v2（英文）](prompts/global/chatgpt-session-contract-v2.en.md)及[中文](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 编排器契约 v2（英文）](prompts/global/gemini-l0-orchestrator-contract-v2.en.md)及[中文](prompts/global/gemini-l0-orchestrator-contract-v2.zh-CN.md)（现行生效契约；`v1` 仅作为不可变历史 `prompt-snapshot.baseline` 归档保留）

## 4. 发布 Owner 权限

发布级审批由所有受影响的模块 Owner B–I 提供；适用双边触发条件时，Security/Governance Owner I 必须共同触发；此外还须 Chief Release Owner A。不得错误表述为“模块 Owner A–I 加 Chief A”。

## 5. 手动启动兜底

若 OpenCode 不识别仓库根目录的 `opencode.json` 或其 `instructions` 数组，请在仓库根目录执行以下命令，将双语护栏与启动指南显式注入初始提示词：

```bash
opencode run "$(cat 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md 14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.en.md 14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md)"
```

只有确认已加载/阅读这三份指令文档后才能开始实现；若命令不可用，则启动 `opencode`，并将同样拼接的完整内容作为第一条指令消息粘贴。


## AIMBA_REVIEW_EVIDENCE 证据 Schema（11 个字段）

`main` 分支上的 `scripts/ci/release_train.py` 解析器定义了 5 个机器强制字段：`head_sha`、`worker_session`、`reviewer_1`、`reviewer_2`、`verdict`。前四项必须非空；`head_sha` 至少为 12 位十六进制字符且必须匹配 PR HEAD；`verdict` 必须等于 `APPROVE_2X`；三个 session ID 必须彼此不同。生产模式下，session verifier 还会校验 worker/reviewer 来源、持久化回执及归档的 reviewer 批准证据。

以下 6 项属于治理/审计增强字段，基础解析器不强制要求：`reviewer_1_reply_sha256`、`reviewer_2_reply_sha256`、`reviewer_1_prompt_sha256`、`reviewer_2_prompt_sha256`、`reviewer_1_reply`、`reviewer_2_reply`。提供这些字段时，哈希和原始回复必须来自持久化来源记录的精确值；严禁编造或复用。完整证据对象因此恰含以下 11 个字段名（不得额外加入 `pr_number` 或 `repo` JSON 键；它们属于 verifier 上下文）。

完整 JSON 结构示例（仅为说明结构的占位值；发布前必须替换为真实 ID、SHA 和回复）：

```html
<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"0123456789abcdef0123456789abcdef01234567","worker_session":"11111111-1111-4111-8111-111111111111","reviewer_1":"22222222-2222-4222-8222-222222222222","reviewer_2":"33333333-3333-4333-8333-333333333333","verdict":"APPROVE_2X","reviewer_1_reply_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_2_reply_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_1_prompt_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_2_prompt_sha256":"0000000000000000000000000000000000000000000000000000000000000000","reviewer_1_reply":"Final Verdict: APPROVE","reviewer_2_reply":"Final Verdict: APPROVE"} -->
```

**审查证据发布入口（`oahcom/aimba-release-train`）：**
- 审查前提示词自检：`python3 scripts/ci/publish_review_evidence.py prompt-check --help`
- 核验归档并发布证据：`python3 scripts/ci/publish_review_evidence.py submit --help`（操作手册见 `oahcom/aimba-release-train` `docs/RELEASE_TRAIN_MANUAL.zh-CN.md` / `docs/RELEASE_TRAIN_MANUAL.en.md`）
