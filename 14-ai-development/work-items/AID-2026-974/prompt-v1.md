---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-974 RT-16 cross-tenant search/read must fail closed

Executed task book (dispatched by the coordinating session; reproduced here as
the executed prompt snapshot):

## Task

你是 **RT-16 lane**：补上「未授权 principal 跨租户 search/read 必须 fail-closed」这条真缺口。Windows PowerShell，**禁止 WSL**。内容由 ChatGPT 出，你只落盘/验证/推送/盯门禁。

### 现状（实测，别重新论证）
- 身份只从 transport 取（`rt_15_transport_identity.rs`、`memory_read_tests.rs:86/110`），`#2406` 提供了端口注入前提。
- `crates/bmcp-server/src/tool_catalog.rs:272` 的 `authorize()` 校验了 `principal_class` / `scope` / `capability`，**但没有比较 tenant** → tenant-a 的 caller 可能读到 tenant-b 的数据。
- 缺的测试：`tests/rt_16_cross_tenant_authorization.rs`（不存在）。

### 执行
1. `git fetch origin main` → worktree `D:\code\.tmp-rt16\wt`（产物先落 `D:\code\.tmp-rt16\out\`）。
2. **先写复现测试并看它红**：构造 tenant-a principal + tenant-b 资源 → 期望 `Err`（**具体错误变体**，含 tenant 维度可区分），当前实现应返回 `Ok`。贴真实输出。红不了就停手回报。
3. 投 ChatGPT 出最小修复：`authorize()` 增加 **tenant 相等校验**，不匹配 → 该维专属错误变体（不要复用 `scope` 或 `capability` 的错误，否则失败原因不可区分）；**fail-closed**（缺 tenant 字段也拒，不是放行）。
4. 三条测试，全部断言具体结果：① 跨租户 → 专属错误变体；② 同租户正常通过（正向具体值断言）；③ tenant 字段缺失 → 拒绝（不得默认放行）。
5. **公共 API 约束**：尽量**不改任何 `pub` 签名**（改内部实现 + 私有 helper）。若必须改 `pub`，先回报 —— 另一条 lane 正在重生成 `scripts/ci/api-snapshot/`，你改公共面会让它的 PR 再次漂移。
6. 本地四门全 exit 0（`cmd /c` 取码，WinLibs + `.cargo\bin`、`CC=gcc`）：`cargo test -p bmcp-server`、`cargo test --workspace --no-fail-fast`、`cargo clippy -p bmcp-server --all-targets -- -D warnings`、`cargo fmt --all --check`。
7. 单 PR **≤400 行**；**先撞车检查**（GraphQL 查开放 PR 是否改 `tool_catalog.rs` 或 `tests/rt_16_*`），有交集先回报。
8. 证据先上分支 → **draft** PR（body：四行字段 + per-issue 表（`#2186`）+ `Blocking surface`（若 API 面有变化，写明需跟随重生成 golden）+ 四类反模式自检 + Verification「修前红/修后绿」；`AID: AID-2026-PENDING` 占位；证据引用用**分号**）→ claim AID（max+1，撞号顺延）→ `--repair-projection`（见 `B projection updated`）→ 证据三件套（`document_metadata`、`role: work-record`、sha/bytes 一致）→ 换 AID → **最后** ready。配额 403 停手回报。

### 红线
不放宽任何既有校验、不让缺字段默认通过；不改别人 PR/分支；不 admin bypass、不 force push、不 `sleep`、不写等待脚本。

## Owner ruling received after the first red run

`pub` may change, but only after excluding the "ask the storage/authorization
port for the resource's owning tenant" path. That path was checked and does
not exist without a public-surface change: the handler holds only
`&dyn MemoryReadPort`, so an ownership lookup would have to be a new public
trait method (whose only safe default is `None`, i.e. deny every read), and
`dyn` cannot reach an inherent `pub(crate)` helper. The response DTOs carried
no ownership field, so the server had no evidence to compare.
