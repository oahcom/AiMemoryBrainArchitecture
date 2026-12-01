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
      last_verification_note: "This file is an executed prompt snapshot. Its content is preserved as supplied task material. Independent prompt provenance, review, and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Executed prompt snapshot - AID-2026-704

本次任务实际投递给 AI 会话的指令正文（第一段逐字保留），其后列出同一会话各轮消息的附加材料清单与字节数。材料本体或其等价文本在仓库中可追溯，未在此重复正文。

---

## 投递指令原文（消息 1a：phase-3.6 applied-forget 合并）

你是 AiMemoryBrainArchitecture 的规格收敛作者。仓库状态词表：DECIDED / CANDIDATE / TO_VALIDATE / OPEN。
唯一权威的矛盾登记是 docs/architecture-convergence/ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md，你不得新造结论，只能引用既有条目 ID。

任务：把下面附带的 phase 规格源文件内容，**按主题归一**后合并进目标目录的现有主文档（扩写已有 ## 章节，或新增 ## 章节），不要另建新文件。
输出格式：对每一个被改动的文件，输出完整文件全文，用如下块包裹（原样照抄标记）：
<<<FILE path=docs/en/<目录>/<文件名>.md
<完整文件全文>
>>>
英文版写完后，用同样的块输出对应的 docs/zh-CN/... 中文版全文，章节结构与编号必须与英文一一对应。
被合并条目一律标 Status: CANDIDATE，不得标 DECIDED；未定项显式写 OPEN。
每个新章节顶部加一行：Sources consolidated from: <repo-relative path 逗号分隔>
禁止新造协议结论；需要引用矛盾时只写 CONFLICT-REGISTER 的条目 ID。
不要输出解释、不要输出 diff、不要输出对照表（对照表我另开一条消息要）。

## 本轮附加约束
目标目录：\docs/en/01-system-architecture/\（中文对应 \docs/zh-CN/01-system-architecture/\）。
本轮落点：
- \data-flows.md\：第 5 节 Forget / retention data flow 扩写为 applied-forget 数据流，新增 reconciliation 阶段与顺序/失败窗口条目；第 9 节 Failure and recovery 补对账收敛路径。
- \component-interactions.md\：第 4 节交互契约补 G↔CoC applied 交互，第 7 节错误分类补 applied 证据缺失与顺序违例的类别。
必须成对输出：先 \docs/en/01-system-architecture/data-flows.md\、\docs/en/01-system-architecture/component-interactions.md\ 完整全文，再输出对应两份 zh-CN 完整全文，共 4 个块。
文件现有章节树见附带 m14_01_tree.txt；新增章节编号接在现有最大编号之后，不得重排已有章节、不得删除已有内容。
每个新增或扩写章节顶部一行 Sources consolidated from: <repo-relative path>，该章节结尾单独一行 Status: CANDIDATE。

---

## 后续消息（同一会话 6b0eab4a-197c-83ec-a858-d4527904d849）

1. `m14_src_p1.md` — 33528 bytes, SHA-256 `6711a20ff553333d1e7dd002e7965a9e424a14c4ddaba707c57c9860aec1be9d` — docs/en/06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md (full text, as attached material)
2. `m14_01_tree.txt` — 5113 bytes, SHA-256 `f5720aad344b45b4b151a7d6d37aae155782fd4114f0f457199298c9724c3efc` — docs/en + docs/zh-CN 01-system-architecture per-file heading tree (as attached material)
3. `m14_m1a_fix.md` — 1713 bytes, SHA-256 `968583978379a58aa183310b8c487bc2094c68483e1bd2fa4c001eeb9556b6de` — follow-up correction message (line budget + zero-deletion constraint)
4. `m14_m1b_hdr.md` — 2779 bytes, SHA-256 `2568e07e54a850156d7b650bfb617123283be82d18e6fc916d07eb6f83ea5a4e` — follow-up message: identity-binding increment (INSERT mode)
5. `m14_m1c_hdr.md` — 2869 bytes, SHA-256 `09820d821d1173e85f152fce638b664264158afa750a613f13f1a618e596eb37` — follow-up message: C-submit causal-order increment (INSERT mode)
6. `m14_body_fix.md` — 813 bytes, SHA-256 `4c939b18c447d860e5d6037fc301b49b2e61e1f00080a114446f526c1edc33dd` — follow-up message: PR body path-claim correction

## 说明

- 每个后续消息都以同一条固定任务头开头（DECIDED/CANDIDATE/TO_VALIDATE/OPEN 词表、只引用既有 CONFLICT-REGISTER 条目、`<<<FILE` / `<<<INSERT` 输出块协议）。
- 消息 1a 的附带材料 `m14_src_p1.md` 是仓库既有跨分区文档的全文转写，等价文本见 `docs/en/06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md`。
- 本快照只保存指令正文与材料清单，不复制 33 KB 材料本体，避免在同一仓库重复存储既有文档。
