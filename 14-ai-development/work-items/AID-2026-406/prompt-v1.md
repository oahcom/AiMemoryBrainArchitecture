---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-406/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Registration prompt for AID-2026-406; the executed text is the dispatched review prompt, and its execution is not verified by this record.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-406"
      - "prompt"
      - "manifest base commit pointers"
      - "repository scope"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-406 — Repository-Scoped Manifest Base-Pointer Validation
## Implementation Prompt v1

The body below is the prompt text actually dispatched to the authoring ChatGPT session.

【仓库】oahcom/AiMemoryBrainArchitecture，main=349e840281b2af99b944bac6e9a5eea738ab0040（2026-11-29）。

一、#1499 已交付，请给收尾文案
PR #1609（baseline + AID-2026-384 载体 + gate_ratchet ID 注册）与 PR #1611（checker/tests/workflow 接线）均已 merged。main 现存：
- scripts/ci/check_manifest_base_pointers.py、scripts/ci/test_check_manifest_base_pointers.py（16 tests OK）
- scripts/ci/baselines/manifest-base-pointers.txt：8 条登记（INVALID 7 + INCOMPLETE 1：AID-2026-006/009/029/051/116/253/342/362）
- .github/workflows/repository-hygiene.yml 已接线该 checker 与自测
请输出：(1) issue #1499 的收尾评论正文（说明交付物、8 条缺陷仍只是登记未修、不宣称已修复、不追加 baseline、后续修复另开工单）；(2) 是否直接关闭 #1499。

二、新的硬阻塞：main 自身 Repository hygiene 硬门禁红（最高优先级）
job 141261979098 = Repository hygiene (hard gate) FAIL。本地在 349e84028 复现：
python scripts/ci/check_manifest_base_pointers.py --commit 349e84028 --baseline scripts/ci/baselines/manifest-base-pointers.txt
exit 1，输出：
BASE POINTERS: target=349e840281b2af99b944bac6e9a5eea738ab0040 manifests=188 recognized=184 declarations=184 excluded_note_source=5 valid=175 invalid=8 policy=0 incomplete=1
BASELINE_NEW INVALID 14-ai-development/work-items/AID-2026-313/manifest.yaml :: /base_commit_sha reason=object_missing_in_complete_object_database sha=ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5

根因（已核实）：AID-2026-313 的 manifest 写的是 repository: oahcom/chatgpt-session-ops、base_commit_sha: ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5（另一仓库的提交，本仓库对象库当然没有）。而 check_manifest_base_pointers.py 全文对 "repository" 字段零引用——它把任何 base_commit_sha 都当本仓库对象校验。全仓 188 个 manifest 里外部仓库只有这 1 个（AID-2026-313），其余都是本仓库或缺省。
请输出：
1) checker 的最小补丁（精确替换块或完整 diff）：按 manifest 声明的 repository 作用域，外部仓库指针不得产生 INVALID/INCOMPLETE，也不得靠往 baseline 追加条目；本仓库指针的现有行为与 8 条 baseline 语义必须不变。
2) 配套测试：改哪个测试文件、新增哪几个用例、每个用例断言什么（含外部仓库 + 伪造 sha 必须不报错，本仓库 + 伪造 sha 必须仍报 INVALID）。
3) 是否需要新 AID 工单？若需要给 manifest.yaml 全文（含 review 九键、session_evidence、documentation 只列本 PR tree 内路径）与 PR 标题/正文骨架（Work Item ID / Related issue(s) / AI-assisted work: YES / Session Evidence Reference(s) 逐行一路径）。
4) 该修法会不会与 #1634（blob-pin 诊断过滤 + AID-2026-404）冲突。

三、#1463 收口裁定
实现 PR #1621 已开（head cef0b7421，改 scripts/ci/check_manifest_blob_pins.py +167/-7、assert_manifest_blob_pin_negative.py +9/-3 及两个测试文件），CI 只红 Session identity ratchet（main 全局红，PR #1632 正在修）。另有 #1634 在做 blob-pin 诊断过滤与 unresolved baseline 接线。
请裁定：#1463 用 #1621 单独收口，还是必须先合并 #1634？并给出 #1463 的关闭评论正文（若可由 #1621 收口）。

要求：只给可执行内容——补丁、测试断言、正文；不要复述背景，不要给选项清单。
