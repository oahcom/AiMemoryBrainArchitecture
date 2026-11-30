---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-437/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied task; repository application, local tests and CI are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-437"
      - "Issue #1521"
      - "STAGE_0 work item registration identity"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：按裁决 114 路径 E 修正 `check_work_item_claims.py` 的 STAGE_0 身份解析（Work Item AID-2026-437）

你是本 Work Item 的唯一代码作者。我是执行代理：我只会把你给出的文本原样落盘、跑测试、提交、开 PR。因此：

- 不要给省略号（`...`）、不要给「类似这样」「其余不变」「照原样」等占位表达。
- 每个交付物必须是**可以直接整段落盘**的完整文本。
- 代码风格与现有文件一致：4 空格缩进、`from __future__ import annotations` 已存在、类型注解用现代写法、行宽约 88。
- 只允许改动下列文件，不得改动其它文件：
  - `scripts/ci/check_work_item_claims.py`
  - `scripts/ci/test_claim_work_item_id.py`
  - `14-ai-development/work-items/AID-2026-437/manifest.yaml`（新建）
  - `14-ai-development/work-items/AID-2026-437/prompt-v1.md`（新建）
  - `14-ai-development/work-items/AID-2026-437/session-evidence.md`（新建）
  - `14-ai-development/work-items/INDEX.md`（追加一行）

## 环境事实

- 仓库 `oahcom/AiMemoryBrainArchitecture`，分支 `feat/2026-11-29-claim-resolver-stage0`，base `origin/main`，当前 main 头 `430cd6f73`。
- Work Item ID：`AID-2026-437`，claim ref 已存在（`refs/heads/aid-claims/AID-2026-437`，claim commit `7906719f6ade8a1ad609da6194b20bd5c00afd5a`，expires 2026-12-14）。
- 关联 Issue：`#1521`。相关数据 PR：`#1703`（AID-2026-413）。
- 本 PR 只做工具修复，不含任何 manifest 数据迁移。

## 裁决（原文，prompt 114 → reply-6b0b9a72）

### 1. 裁决：选择第五种路径 E

**保留已批准的 71 条 `/date` 迁移，不剔除 AID-2026-025、不改写它的 manifest，也不改动 `/date` 规则；另开一个独立的 checker 工具 PR，修复 `check_work_item_claims.py` 对 STAGE_0 注册记录身份字段的识别，再让 #1703 rebase 并重新验收。**

- 工具修复与数据迁移仍然分 PR。
- 71 条批准数量不变，单一 `rule_id`、不超过 100 条。
- 不把合法的 STAGE_0 注册记录误判为身份缺失。
- 不引入 `OUT_OF_SCOPE` 等新的 ledger disposition。
- 不扩大 #1703 的 manifest 修改范围。

根因不是 `date` 插入错误，而是 claim checker 的身份读取逻辑没有覆盖仓库中已存在的 STAGE_0 注册记录形态。

### 2. 独立 checker PR 的改动要求

只改 `scripts/ci/check_work_item_claims.py`，在 `manifest_map_at()` 中增加一个严格限定的身份解析分支：

- 仅当 `record_type == "STAGE_0_WORK_ITEM_REGISTRATION"` 时，允许从 `work_item.proposed_id` 读取身份。
- 读取后仍须经过现有 `AID_RE` 校验。
- 对普通 manifest，继续只认现有顶层 `work_item_id` / `aid` 规则。
- 不得对任何 manifest 无条件回退读取 `work_item.proposed_id`。
- 不得改变 claim uniqueness、候选 ID、claim refs 与 changed-mode 的其他语义。

测试至少覆盖：

1. 合法 STAGE_0 记录：从 `work_item.proposed_id` 得到正确 ID，不再产生 `CLAIM_TREE_MISMATCH`。
2. STAGE_0 缺少 `proposed_id` 时仍然拒绝或按既有错误路径处理，不得静默接受。
3. `proposed_id` 不符合 `AID_RE` 时仍然报告身份错误。
4. 普通 manifest 不会因为存在嵌套 `work_item.proposed_id` 而改变身份解析结果。
5. 原有顶层 `work_item_id` / `aid` 测试全部保持通过。
6. 用 AID-2026-025 的真实形态做回归测试，确认只因插入顶层 `date` 而出现在 changed set 时，不再触发 mismatch。

### 3. #1703 的数据与 ledger 处置

71 条批准不变，AID-2026-025 仍属已批准迁移，不因 checker 缺陷改成 OPEN；AID-2026-047、AID-2026-092 保持 OPEN；不重建 ledger、不改写 `36c41d3b0`。

### 4. Work Item 证据口径

`session-evidence.md` 需同步说明：CI 暴露的是 `check_work_item_claims.py` 的兼容性缺陷，不是 manifest schema 或 date 推导失败；checker 修正由独立工具 PR 承担。

### 5. PR disposition

`Disposition: MERGE`、`Merge method: merge` 维持。

## 失败现象原文（job 141329919157，PR #1703）

```text
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-025 path=14-ai-development/work-items/AID-2026-025/manifest.yaml: manifest declares None under directory AID-2026-025
WORK ITEM ID CLAIM: VIOLATION (base=f1313bbe6783535518889ee0aa77a9e130a287b1 head=fe734895f7a54260a4807582e1fe10ec6b9b1b4c claim_refs=21 checked=1 violations=1 mode=changed)
```

被碰文件的 diff 只是插入一行：

```diff
@@ -19,6 +19,7 @@ work_item:
   work_class: "ARCHITECTURE_DESIGN"
   risk_level: "R3_SECURITY_AND_PROTOCOL"
   priority: "PENDING_AUTHORITY_DECISION"
 
+date: "2026-11-20"
 repository:
```

## 现有代码：`scripts/ci/check_work_item_claims.py` 第 220–278 行（待改函数，逐字）

```python
def manifest_map_at(
    tree: str,
) -> tuple[dict[str, list[str]], list[tuple[str, str, str]]]:
    """Map declared AID -> manifest paths, plus directory/declaration mismatches.

    The id is read from the manifest content, never from the directory name. A
    manifest whose directory disagrees with the id it declares is reported, and
    a manifest with no usable id is reported too: neither may hide a duplicate.
    The canonical work_item_id field takes precedence; legacy manifests may use
    aid as an alias when work_item_id is absent. If both fields are present,
    they must declare the same identity.
    """
    listing = try_git(
        "ls-tree", "-r", "-z", "--name-only", "--full-tree", tree, "--", MANIFEST_ROOT
    )
    if listing is None or listing.returncode:
        raise Incomplete(f"cannot list {MANIFEST_ROOT} on {tree}")
    ids: dict[str, list[str]] = {}
    mismatches: list[tuple[str, str, str]] = []
    for path in listing.stdout.split("\0"):
        if not path or not MANIFEST_RE.match(path):
            continue
        result = try_git("show", f"{tree}:{path}")
        if result is None or result.returncode:
            raise Incomplete(f"cannot read {path} on {tree}")
        try:
            data = yaml.safe_load(result.stdout)
        except yaml.YAMLError as exc:
            raise Incomplete(f"{path} on {tree} is not valid YAML: {exc}") from exc
        work_item_id = data.get("work_item_id") if isinstance(data, dict) else None
        legacy_aid = data.get("aid") if isinstance(data, dict) else None
        directory_id = MANIFEST_RE.match(path).group("dir")

        if work_item_id is not None and legacy_aid is not None:
            if work_item_id != legacy_aid:
                mismatches.append(
                    (
                        path,
                        f"identity conflict: work_item_id={work_item_id!r}, "
                        f"aid={legacy_aid!r}",
                        directory_id,
                    )
                )
                continue

        declared_id = work_item_id if work_item_id is not None else legacy_aid

        if (
            not isinstance(declared_id, str)
            or not declared_id
            or not AID_RE.match(declared_id)
        ):
            mismatches.append((path, repr(declared_id), directory_id))
            continue

        ids.setdefault(declared_id, []).append(path)
        if declared_id != directory_id:
            mismatches.append((path, declared_id, directory_id))
    return ids, mismatches
```

相关常量（文件顶部，已存在）：

```python
AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
MANIFEST_ROOT = "14-ai-development/work-items"
MANIFEST_RE = re.compile(
    rf"^{MANIFEST_ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3}})/manifest\.ya?ml$"
)
```

## 现有代码：`AID-2026-025/manifest.yaml` 第 1–30 行（逐字）

```yaml
manifest_version: "1.0"
record_type: "STAGE_0_WORK_ITEM_REGISTRATION"
registration_stage: "STAGE_0"
registration_status: "PENDING_COORDINATOR_REGISTRATION"

work_item:
  proposed_id: "AID-2026-025"
  identifier_status: "coordinator_verified_unique_see_identifier_evidence"
  title: "REQ-08 Identity and Security Contract Before Portable Memory Exchange"
  requirement_id: "REQ-08"
  requirement_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/348"
  related_requirements:
    - id: "REQ-07"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/347"
    - id: "REQ-09"
      issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/349"
  coordination_issue: "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/345"
  work_class: "ARCHITECTURE_DESIGN"
  risk_level: "R3_SECURITY_AND_PROTOCOL"
  priority: "PENDING_AUTHORITY_DECISION"

repository:
  name: "oahcom/AiMemoryBrainArchitecture"
  url: "https://github.com/oahcom/AiMemoryBrainArchitecture"
  baseline_branch: "main"
  baseline_commit: "c970c4a61b623c1f127624f60666b0a27e7e0594"
  known_architecture_invariants: "33b037318e459ebb73bea33b3186f31a41d5dcfe"
```

它是 base 里已存在的记录，本批 71 条中唯一的嵌套 `work_item:` 形态。

## 测试文件现状

路径：`scripts/ci/test_claim_work_item_id.py`（759 行，unittest，不是 pytest 原生风格，但 `python -m pytest` 可收集）。导入方式：

```python
import check_work_item_claims as checker  # noqa: E402
```

已有测试类与函数名：

- `FakeApi`（内存 GitHub git-data API）
- `GitFixture`（临时 git 仓库，方法：`git(*args)`、`write(relative, text)`、`commit(message)->sha`、`claim(work_item_id, record)`、`close()`）
- `record_for(work_item_id, **overrides)`、`manifest(work_item_id)`
- `ClaimToolTests`：`test_create_status_classification`、`test_record_is_utc_rfc3339_and_complete`、`test_claim_happy_path_creates_ref_and_cleans_candidate`、`test_already_claimed_is_read_only`、`test_race_has_exactly_one_winner_and_never_a_third_sha`、`test_principal_mismatch_is_rejected_before_any_write`、`test_invalid_id_and_manifest_path_are_rejected`
- `CheckerTests`：`test_valid_claim_passes`、`test_unclaimed_id_fails`、`test_terminal_status_is_not_reusable`、`test_record_id_mismatch_is_invalid`、`test_manifest_path_mismatch_is_invalid`、`test_pull_request_binding_mismatch_is_invalid`、`test_missing_record_on_claim_commit_is_invalid`、`test_unreadable_ledger_fails_closed`、`test_verify_all_requires_every_manifest_to_be_claimed`
- `TreeOccupancyTests`：`test_claim_rejected_when_manifest_exists_in_base_tree`、`test_claim_rejected_when_index_already_registers_id`、`test_claim_rejected_when_manifest_declares_id_under_wrong_directory`、`test_claim_rejected_when_tree_response_is_truncated`、`test_checker_rejects_claim_for_existing_base_manifest`、`test_checker_rejects_claim_without_candidate_manifest`、`test_checker_rejects_manifest_without_claim`、`test_checker_rejects_manifest_directory_id_mismatch`、`test_checker_rejects_claim_target_path_mismatch`、`test_checker_ignores_base_edits_to_an_untouched_manifest`、`test_checker_ignores_manifests_inherited_from_base`、`test_checker_accepts_one_new_manifest_with_matching_claim`、`test_legacy_aid_only_manifest_can_be_updated`、`test_legacy_aid_only_manifest_with_matching_directory_has_no_mismatch`、`test_matching_work_item_id_and_aid_are_accepted`、`test_conflicting_work_item_id_and_aid_are_rejected`、`test_manifest_without_both_identity_fields_is_rejected`、`test_new_legacy_aid_only_id_still_requires_claim`
- `WorkflowTests`：`test_required_wiring`

`TreeOccupancyTests` 的夹具与调用方式（逐字，供你写新测试时沿用）：

```python
class TreeOccupancyTests(unittest.TestCase):
    """p77: the id must be absent from the authoritative tree, not just unref'd."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def check(self, head, **overrides):
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        kwargs.update(overrides)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(**kwargs)
        return code, buffer.getvalue()
```

`manifest()` 辅助函数目前只产出扁平形态：

```python
def manifest(work_item_id: str) -> str:
    return f"work_item_id: {work_item_id}\ntitle: t\n"
```

`record_for()` 默认 `status: CLAIMED`、`claim.pull_request_number: None`、`provenance.claim_commit: SELF`。

## Work Item manifest schema 的 `required_top_level_keys`

```text
work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor,
accountable_owner, acceptance_authority, attribution, date, repository,
base_branch, base_commit_sha, scope, evidence, documentation, session_evidence,
implementation
```

另需的顶层键（同批 manifest 都在用）：`prompt_file`、`prompt_sha256`、`prompt_file_blob_sha`、`prompt_commit_trace_initial_registration`、`review`、`tracking_issue`。

## 可参照的既有 manifest 结构（AID-2026-421，逐字节风格参考）

```yaml
work_item_id: AID-2026-421
title: "Fix Session Evidence reference parsing order"
class: CI/GOVERNANCE
risk: R1
risk_rationale: >-
  A narrow parser normalization-order correction with offline regression tests.
status: DISPATCHED
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-11-29"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "f1313bbe6783535518889ee0aa77a9e130a287b1"
tracking_issue: "#1700"
prompt_file: "14-ai-development/work-items/AID-2026-421/prompt-v1.md"
prompt_sha256: "..."
prompt_file_blob_sha: "..."
prompt_commit_trace_initial_registration: true
scope:
  objective: ...
  in_scope: [...]
  out_of_scope: [...]
  contract: [...]
evidence: [...]
documentation:
  - path: ...
    relationship: implementation|evidence|reference
session_evidence:
  - role: authoring
    issue_refs:
    implementing_ai_session: "<uuid>"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-437/prompt-v1.md"
    executed_prompt_sha256: "..."
    executed_prompt_bytes: N
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
    session_evidence_ref: "14-ai-development/work-items/AID-2026-437/session-evidence.md"
review:
  required: true
  status: PENDING
  implementation_identity: "user-authorized operator (delegated by account owner)"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: NOT_AVAILABLE
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
implementation:
  status: NOT_STARTED
  summary: >-
    ...
  pull_request: PENDING
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_RUN
  files_changed: [...]
  tests:
    - "PASS: python -m pytest scripts/ci/test_claim_work_item_id.py -q"
```

`document_metadata` front matter 的字段集与取值照 AID-2026-421 的 `prompt-v1.md` / `session-evidence.md` 原样复制，只替换：
- `canonical_scope_keywords`：`AID-2026-437`、`Issue #1521`、`STAGE_0 work item registration identity`
- `evidence_reference` 路径换成 AID-2026-437 对应文件
- `last_verification_note` 换成与本 Work Item 事实一致的说明

INDEX.md 追加行格式（列顺序与现有行一致，制表符分隔的 Markdown 表格行）：

```text
| [AID-2026-437](AID-2026-437/manifest.yaml) | <title> | USER-PRINCIPAL-DELEGATED | GATE/TEST / R1 | <status> | `prompt-v1.md`; SHA-256 `<sha>`; `<bytes>` bytes; provenance NOT_VERIFIED | <scope 摘要> | NOT_ASSIGNED — independent exact-Head review not recorded | NOT_ASSIGNED — no Owner acceptance asserted; tracking Issue #1521 |
```

## 请交付（编号对应，缺一不可）

### ① `manifest_map_at()` 修改后的完整函数源码

整段替换用。要求：

- 新增分支只在 `data.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION"` 且顶层 `work_item_id`/`aid` 均缺失时生效；若其中已有顶层字段，仍按现有优先级处理。
- `proposed_id` 必须是 `str`，且必须能通过 `AID_RE.match`；否则走现有 `mismatches.append((path, repr(declared_id), directory_id))` 路径（`declared_id` 用取到的原始值，便于报错可读）。
- 若 `record_type` 是 STAGE_0 但 `work_item` 不是 mapping 或 `proposed_id` 缺失 → 仍进 mismatches，不得静默接受。
- 若 STAGE_0 记录同时有顶层 `work_item_id` 与 `work_item.proposed_id` 且不一致 → 必须报 identity conflict（与现有 `work_item_id`/`aid` 冲突同样的风格）。
- docstring 需要更新以描述这条限定分支，且不得声称对普通 manifest 回退读取 `proposed_id`。

### ② 测试函数完整源码

写在 `scripts/ci/test_claim_work_item_id.py` 内、`TreeOccupancyTests` 类末尾（给出插入位置说明，例如「插入到 `test_new_legacy_aid_only_id_still_requires_claim` 之后」），覆盖裁决第 2 节的 6 条。命名建议 `test_stage0_*` 前缀。要求：

- 使用现有 `GitFixture` / `record_for()` / `self.check()`，不新增夹具类。
- 若需要新增辅助函数（例如 `stage0_manifest(proposed_id)`），给出其完整源码与插入位置。
- 断言必须精确到 exit code 与输出子串（`CLAIM_TREE_MISMATCH` / `PASS` / `UNCLAIMED_ID`）。
- 第 6 条必须真实模拟：base 里存在 STAGE_0 形态 manifest（`record_type` + `work_item.proposed_id`，无扁平 id），head 只给它插一行 `date:`，期望 exit 0。

### ③ Work Item 三份文件全文

- `14-ai-development/work-items/AID-2026-437/manifest.yaml` 全文（YAML）。`prompt_sha256` / `prompt_file_blob_sha` / `executed_prompt_bytes` 三处写占位标记 `__PROMPT_SHA256__`、`__PROMPT_BLOB_SHA__`、`__PROMPT_BYTES__`，我实算后替换。
- `14-ai-development/work-items/AID-2026-437/prompt-v1.md` 全文骨架（front matter + 正文），正文按本 prompt 的任务描述写，占位处用 `__PROMPT_BODY__` 标记即可，我会把本文件正文嵌入。
- `14-ai-development/work-items/AID-2026-437/session-evidence.md` 全文，必须含：
  - `document_metadata` front matter
  - 精确行 `implementing_ai_session: __SESSION_UUID__`
  - 三个标题：`## Session role / use case`、`## Actual AI input`、`## AI-visible output`
  - 按裁决第 4 节口径写「What the session did」「Local results」两段

### ④ PR 标题与 body 全文

- 标题一行（conventional commit 风格，与仓库既有 PR 一致）。
- body 全文必须包含：`Work Item ID: AID-2026-437`、`Related issue(s)` 含 `#1521`、`AI-assisted work`、`Session evidence reference(s)`、Per-Issue 表格（#1521）、`Disposition: MERGE`、`Merge method: merge`。
- 本 PR 不改双语规范性文件，不要加 `BILINGUAL-MANIFEST`。

## 输出格式

按 ① ② ③ ④ 分节，每节用四个反引号围栏包住完整文本（内含三反引号也不会截断）。不要写解释性前言，不要写「以下是」之外的客套。
