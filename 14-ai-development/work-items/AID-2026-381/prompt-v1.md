---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-381/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Prompt snapshot is an authoring reference. Exact transmission provenance has not been independently verified."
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
    canonical_scope: "Implementation instructions for AID-2026-381 registry migration inventory re-pin."
    canonical_scope_id: "ai-development/aid-2026-381-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "prompt"
      - "registry-migration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# 裁决请求：registry 迁移 inventory 的 source_tree pin 策略 + 69 项 prompt_sha256 失败归类

仓库 D:\code\AiMemoryBrainArchitecture。工作树 origin/main = 29dfd1b5f4c4215cabd4df07a2e7998ae9f933d3（取证时点；远端持续合并，SHA 会再动）。
迁移工具与 inventory 已由 #1513（6c6f8cfe）落在 main。

## 1 实测事实（全部复现过，非推测）

### 1.1 pin 的逐字值与行号
- `00-governance/registry-migration/inventory.yaml:2` → `source_tree: efbdebfa`（abbrev 8 位；完整 = efbdebfaa9fede98c9f2501e2fb941f344d0ca03，是 origin/main 的祖先，落后 170 个 commit）
- `inventory.yaml:1` `inventory_version: 1`；`:3` `source_prefix: 14-ai-development/work-items/`；`:4` `entries:`；entries 共 140 条（139 AID + 1 FIX-2026-P1-T1），每条 4 字段，全部 `migration_state: NOT_MIGRATED` / `registry_path: null`
- `00-governance/registry-migration/policy.md:53` `**Source tree for this migration run:** \`efbdebfa\``；`:54` `**Scope:** 140 work-item manifests: 139 AID records and 1 FIX record`；`policy.zh-CN.md:53-54` 同义镜像
- `00-governance/registry-migration/inventory.rules.md:182` `## 7. Fixed source tree and new work items`；`:184` "The inventory records the source tree used for its creation. It is not a permanent discovery snapshot."；`:149` 状态矩阵行：`Inventory source tree does not match the validator's selected source tree | INCOMPLETE | Inventory is not valid for this tree`

### 1.2 工具对 source_tree 的校验逻辑
`tools/migrate_work_item_registry.py`：
- `:433` `declared_source = inventory["source_tree"]`
- `:434-438` 正则 `COMMIT_PREFIX_RE`（≥7 位 hex）不匹配 → ConfigurationError
- `:439-443` **核心**：`if not resolved_commit.startswith(declared_source.lower())` → `CONFIGURATION ERROR: inventory source_tree does not identify the selected source commit: {declared} != {resolved}`，exit 4
- `:444-450` 反向再校验 `--source-tree` 解析结果与请求 revision 一致
- `:496-503` **硬编码计数**：`len(entries) != 140` → exit 4；`aid_count != 139 or fix_count != 1` → exit 4
- `:505-511` 树中每个 manifest 身份必须在 entries 中，否则 AssessmentError（fail-closed，exit 2）
- `:1008-1009` `len(by_id) != 140` → fail-closed；`:1063-1065` `total_cells != 1680` → fail-closed
- `:1027-1053` prompt_sha256 计数口径：`state == KNOWN` → pass++；`state == UNCONFIRMED` → fail++；`UNKNOWN` 不计入 pass 也不计入 fail

### 1.3 prompt_sha256 的比对口径（`:856-925`）
1. 从 manifest 取声明值，路径优先级 `PROMPT_SHA_PATHS`（`:86-90`）= `prompt_sha256` / `prompt.sha256` / `prompt.prompt_sha256`；无声明 → `UNKNOWN`（"no registered prompt digest declaration was found"）
2. 声明值非 64-hex → `UNCONFIRMED`；多个候选不一致 → `UNCONFIRMED`
3. 必须恰好各有一个 `prompt_file`（`:95-98`）与 `prompt_file_commit_sha`（`:99-102`），否则 `UNCONFIRMED`（"a single explicit registered prompt path and prompt commit are required"）；commit 非 40 位 → `UNCONFIRMED`
4. 取 `git rev-parse --verify {commit}:{path}` 的 blob 原始字节，`sha256(blob.data)` 与声明值小写逐字比较；不一致 → `UNCONFIRMED`；一致 → `KNOWN`

即：**比对对象 = 声明 digest vs manifest 自己 pin 的 `prompt_file_commit_sha:prompt_file` 的 blob 字节 sha256**，不是 vs 源树、也不是 vs HEAD。

### 1.4 用 pin efbdebfa 跑通的真实输出
```
items=140  field_cells=1680  prompt_sha256_pass=8  prompt_sha256_fail=69  schema=NOT_PRESENT/DEFERRED
summary: {KNOWN: 846, UNCONFIRMED: 184, UNKNOWN: 650}
prompt_sha256 非 KNOWN = 132 = UNCONFIRMED 69 + UNKNOWN 63
失败原因分布：60 × "a single explicit registered prompt path and prompt commit are required"
             8  × "registered prompt digest is not a 64-hex SHA-256"
             1  × "registered prompt commit must be a full 40-character commit SHA"
             63 × UNKNOWN（无声明，不计入 fail）
```

### 1.5 69 项失败前 5 样例（aid / declared / actual）
- AID-2026-001 / `c49b09af16fd34941926665b450b8cd0788283240f4b31b2877695bc5b8b1cb7` / null（manifest 无 `prompt_file`、无 `prompt_file_commit_sha`，只有 `prompt_sha256`）
- AID-2026-014 / `a212497f149e6a620c5f83c2a3f0acbfde2f808db9f45a77caa5082494eacd32` / null（有 `prompt_file`，无 commit）
- AID-2026-023 / `b7346c08e8fc07dd7293ced7f7606c4c1addd5279968d01a912f31688dcbb122` / null（有 `prompt_file`，无 commit）
- AID-2026-003 / `NOT_VERIFIED`（非 64-hex）/ actual = `f797be6866b0127ea51efbcbf029f683c161429eb78739e0cb5b0b37e96a47d5`（`bb1ac7a5…:14-ai-development/work-items/AID-2026-003/prompt-v1.md`，唯一可算出 actual 的失败项）
- AID-2026-041 / `599deef702e35c30e7e89785dc86b996e040e056787ca3114f2d9bab78f027bc` / null（`prompt_file_commit_sha: "NOT_SEPARATELY_COMMITTED (same commit as registration package)"`，非 40 位）

### 1.6 关键耦合（决定 pin 策略可行性，必须纳入裁定）
- 当前 main 的 `14-ai-development/work-items/*/manifest.yaml` = **171** 份（170 AID + 1 FIX），inventory 只有 140 条 → `validate_inventory` 的 `len(entries) != 140`（`:496`）与"树中 manifest 身份必须在 entries 中"（`:505`）会**同时**失败。**单纯改 pin 一定仍然 exit 4。**
- `scripts/ci/check_work_item_registry.py --tree HEAD --strict-inventory` 在 main 上实测：exit 1，**31 × INVENTORY_ENTRY_MISSING**（140 + 31 = 171，与 1.6 第一条自洽；缺的是 AID-2026-007/012/013/016/212/269/287/292 及 292 之后的 23 项新登记项）。不带 `--strict-inventory` 时该检查为 NOT_APPLICABLE（gates.yml:403 跑的是不带 strict 的形式）。
- `scripts/ci/check_repository_hygiene.py:240-242` 用**精确路径**白名单 `00-governance/registry-migration/inventory\.yaml`，注释（`:233-236`）明确"a second YAML under registry-migration/ must stay refused until a reviewer admits it deliberately" → **新建第二份 inventory 会撞 repository-hygiene**。
- `tools/migrate_work_item_registry.py` 目前**不在任何 CI workflow 里被执行**（gates.yml 无引用），所以 exit 4 只在人工跑时暴露。
- 因此任何"重 pin 到 main"都必须同时：改 pin + 扩 inventory 到 171 条 + 把 `:496/:500/:1008/:1063` 的 140/139/1/1680 改成派生值或新常量 + 同步 policy.md:53-54 与 policy.zh-CN.md:53-54。

## 2 需要你裁定的两件事

**A. pin 策略**（三选一，或你另定）：(1) 更新到当前 main 的完整 SHA；(2) 把 source_tree 改为可选/`current` 哨兵并去掉相等校验；(3) 保留 efbdebfa 硬 pin，另建一份面向当前 main 的新 inventory（需同时改 hygiene 白名单）。请明确说明对"可复现性"与"过期即失效"（main 每合并一次 pin 就失效，工具立刻 exit 4）的取舍，以及计数常量怎么处理（硬编码改派生，还是保留并随 inventory 一起改）。

**B. 69 项 prompt_sha256 失败在迁移时落 `UNCONFIRMED` 还是 `UNKNOWN`**。注意现行实现口径：有声明但不合格 = UNCONFIRMED，无声明 = UNKNOWN；69 项全部是"有声明但不合格"，其中 60 项缺 `prompt_file_commit_sha`。请裁定是否维持该口径、还是把"缺 pin 位置"降级为 UNKNOWN，并说明理由（对 registry 记录语义与后续补救成本的影响）。

## 3 输出要求（我要机械转录，不要散文）
1. 裁定结论，A/B 各一段，含取舍理由（≤ 400 字/项）。
2. **逐字 YAML 改动正文**：`inventory.yaml` 头部 4 行改成什么、entries 是否新增 31 条（若新增，给出新增条目的逐字格式模板 + 插入位置 + 排序规则）；`policy.md:53-54` 与 `policy.zh-CN.md:53-54` 的替换文本。
3. **工具改动正文**：若需改 `tools/migrate_work_item_registry.py`，给出每个 hunk 的原文行与替换行（含行号），特别是计数常量的处理方式；若不需改，明说"不改"。
4. 若选方案 (3)，给出 hygiene 白名单 hunk 正文。
5. 明确一句：本轮改动是否允许写入 `00-governance/registry/`（我按"绝不写入"执行，除非你明确要求）。
