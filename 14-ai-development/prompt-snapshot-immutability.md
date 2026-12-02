---
document_metadata:
  domain: ai-development
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "测量命令在 origin/main 18c16d8d07 上由投递代理执行，stdout 见正文；§1–§5 的判定口径与分类名由 ChatGPT 会话产出，未经独立复核。"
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
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Prompt 快照不可变契约（CANDIDATE）

- Work Item: M20-PROMPT-LOCK（未分配 AID）
- Date: 2026-12-02
- Baseline: `origin/main` = `18c16d8d07835212c8328bd1aa7d49a6fd6edae7`
- Status: **CANDIDATE**
- Attribution: user-authorized operator (delegated by account owner)
- Scope: 文档与只读校验规格，不含实现

本文件把「历史 prompt 快照是不可变证据」写成可判定的契约，并给出三类东西：现有护栏的真实盘点（哪些已经在跑、哪些只是隐式）、只读校验器的规格（判据/退出码/输出，不落实现）、以及把 DM-15 的缺 steward 账拆成「普通待补」与「外部证据承载」的治理口径。

本文所有数字来自 2026-12-02 在 `18c16d8d07` 上的实测命令；凡推断处标注「推断」。

## §1 不变性契约

### 1.1 快照定义与路径判据

不能把「快照」简单等同于 `prompt-v*.md`。同一类证据也存在于 `*.source.txt`（见 1.5），manifest 另有独立的 executed prompt 与 session evidence 引用。因此分三层：

- **Prompt Snapshot**：承载历史提示词内容身份的不可变文件。
- **Prompt Evidence Reference**：指向快照的 manifest / evidence 引用。
- **Snapshot Metadata**：描述快照身份、来源与完整性的外部元数据。

**裁决：内容角色优先、路径规则兜底的两层定义。**

| 类别 | 可判定路径 | 是否纳入不可变契约 |
|---|---|---|
| 版本化 prompt 快照 | `14-ai-development/work-items/*/prompt-v*.md` | 是 |
| 原始 prompt 来源文件 | `14-ai-development/work-items/*/*.source.txt`，且被 manifest / evidence 引用为 prompt 来源 | 是 |
| 已执行 prompt 快照 | `prompt-v*-executed.md` | 是（已含在上一行路径匹配内） |
| errata / scope correction | `prompt-v*-errata.md`、`prompt-v*-scope-correction.md` | 是，但语义上是补充证据 |
| session evidence | 被 `session_evidence[*]` 引用且承担历史 prompt 证据的文件 | 是 |
| 普通说明文档 | 仅提及 prompt、不承担历史提示词内容身份的 `.md` | 否 |

注：

- `prompt-v1-executed.md` 已落在 `prompt-v*.md` 匹配范围内，不另设冲突规则。
- `prompt-v1-errata.md` / `prompt-v2-scope-correction.md` 同属路径匹配；其补充证据身份不意味着原快照可改。
- `.source.txt` 不能只凭扩展名自动判为快照，必须有 manifest / evidence 引用或显式 census 记录。
- 其他扩展名的历史快照，显式分类记录优先于扩展名推断。

### 1.2 完整性真值与冲突裁决

| SHA-256 | Bytes | 判定 |
|---|---|---|
| 相同 | 相同 | PASS |
| 不同 | 相同 | MISMATCH |
| 相同 | 不同 | INCONSISTENT_PIN |
| 不同 | 不同 | MISMATCH |
| 缺失 | 存在 | INCOMPLETE |
| 存在 | 缺失 | INCOMPLETE |
| 两者均缺失 | — | UNPINNED |

**SHA-256 决定内容身份，bytes 不能替代 SHA-256。** SHA 相同而 bytes 不同时判 `INCONSISTENT_PIN`，不得因为「内容哈希一致」就归为 PASS。

存在多个有效 pin 时：

1. 不得自行选择较宽松的 pin；
2. 每个有效 pin 都必须与对应文件字节一致；
3. 任一有效 pin 不一致即整体失败；
4. `executed_prompt_sha256` 不得替代顶层 `prompt_sha256`，也不得作为顶层 pin 的候选来源（与 `00-governance/registry-migration/policy.md` §4.8 一致）。

### 1.3 允许与禁止的改动

**允许：**

- 新增独立的 errata、scope correction、review report、evidence 文件；
- 在 manifest 中新增指向既有快照的引用；
- 新增 SHA-256、bytes、provenance、commit / blob 等外部证据；
- 新增独立的不可变分类 census；
- 修复 manifest 中的错误 pin，但必须留下可审计的修复记录，且不得把当前文件内容未经证明地当成原始历史内容；
- 在快照之外补充 steward 与治理元数据。

**禁止：**

- 在快照内部追加 front matter；
- 在快照开头、结尾或中间追加任何字节；
- 修改任何已有字节，包括空白、标点与换行；
- LF / CRLF 转换；
- BOM 增加、删除或转换；
- UTF-8 或其他编码重新编码；
- Unicode normalization；
- 自动格式化、Markdown 格式修复、尾随空格清理；
- 为满足 DM-15、document management 或 schema 要求而改写快照；
- 以修改 manifest pin 的方式掩盖未经授权的快照变化。

这里的「不可变」是**字节级不可变**，不是「文本语义相同即可」。

### 1.4 可执行的不允许判据

一个已登记的 immutable-evidence 文件出现下列任一情况即为 `VIOLATION`：

1. 路径在登记基线中存在，但目标 commit 中不存在；
2. 当前 SHA-256 与登记 SHA-256 不同；
3. 当前字节数与登记字节数不同；
4. 未经授权发生变化且无独立变更归因记录；
5. 仍被 manifest 引用，但 pin 不完整或无法解析；
6. 从不可变分类台账中被静默移除；
7. 原始快照被替换成带治理元数据的改写版本。

**关键判据：不能以「内容看起来一样」或「Markdown 能正常解析」豁免字节差异。**

### 1.5 本轮已发生的违反（实测）

在 `18c16d8d07` 上，仓库自带的 manifest pin 校验已经报出 4 个 prompt 快照漂移，且四者当前的头部都是 `---` + `document_metadata:` 块，即已被「补 front matter」改坏：

| 文件 | declared sha256 | actual sha256 | bytes 声明 → 实测 |
|---|---|---|---|
| `AID-2026-600/prompt-v1.md` | `96fc4705281d7b38ff63416b44d4144c4c5c5ad5fd02da1166073fcbd22a0d82` | `8a829185e6106ebc3ef8ffd716dcba115fb249ce0ba0e52cbf37b7fa286f3d8e` | 1836 → 1798 |
| `AID-2026-707/prompt-v1.md` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | 14856 → 15586 |
| `AID-2026-822/prompt-v1.md` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | 3982 → 3977 |
| `AID-2026-920/prompt-v1.md` | `1e99aa88b17003eeec367aaacffc253d8459bd6969e88dae7008c53edf9f845e` | `90d291545b8b1c417ec2fd1ee7057d703f95b7c9ef20d7d336bf8c244f86f623` | 未声明 → 待登记 |

归因（git）：

- `AID-2026-707`：`6a33dd26ae`（#2121，*repair AID-2026-707 evidence front matter*）向 `prompt-v1.md` 插入 29 行 front matter，manifest 未同步；
- `AID-2026-822`：`c2b0031dd0`（#2212，*repair front matter schema violations*）同机制；
- `AID-2026-600`：`36be2ba5b2` 在快照内做 1 行原地改字，manifest 仍保留 `96fc47…`；
- `AID-2026-920`：`d2113aa785`（#2116，*repin owner-snapshot blob … retire the stale CRLF pin*）新建快照并写 pin，但两侧不一致（疑似重编码后只改了一侧）。

**这 4 份都不在「缺 steward」的 88 份里**——它们正是因为补上了 steward 才离开该名单，同时把 pin 打破。DM-15 的补 steward 压力，精确地破坏了它想保护的那条证据链。

此外，`AID-2026-186` / `AID-2026-241` 的 `session_evidence[0]` pin 指向 `prompt-v1-original.source.txt`，bytes 2285 → 2340、6983 → 7130，sha 亦不符：同类塌陷不止 `prompt-v*.md` 一种文件名。

## §2 现有护栏盘点

### 2.1 `deferred_required` 的隐式豁免

`scripts/check_document_management.py`：

- `:912` 参数定义 `deferred_required: frozenset[str] = frozenset()`；
- `:937` 缺失字段时用 `if sub.get("required") is True and f"{where}{name}" not in deferred_required` 跳过；
- `:948` 递归透传；
- `:1007-1008` 注释说明 steward 对新建/变更文档 schema-required，历史语料由 DM-15b census 跟踪；
- `:1009` 唯一调用点 `check_kinds(meta, schema(root), errors, deferred_required=frozenset({"steward"}))`。

即：schema 把 `steward` 声明为 required，但这一处被显式豁免；文档体系里没有任何地方写明「prompt 快照因此不补 steward」。**这是实现层的隐式豁免，不是已定义的不可变快照政策。**

`deferred_required` 也不足以证明「快照永久豁免 steward」。需要明确写死的是：

> 对被正式登记为 `immutable-evidence` 的历史快照，steward 不得通过修改快照本体补齐；其治理责任由外部证据登记与 pin 承担。

### 2.2 现有 SHA/bytes 护栏（已经存在，且当前是红的）

| 工具 | 已有能力 | 定位 |
|---|---|---|
| `scripts/ci/check_manifest_blob_pins.py` | manifest pin 与文件字节核对，覆盖顶层与嵌套 `prompt.*`、`executed_*`、`session_evidence[i].*`；退出码 0/1/2 | 权威的 manifest→blob 一致性校验 |
| `scripts/ci/check_prompt_commit_trace.py` | prompt blob 与 HEAD prompt 字节比对，并强制 `prompt_sha256` | commit/blob 历史追踪 |
| 本文件 §3 拟定的只读分类校验器 | 分类台账、覆盖率、归因记录、分类完整性 | 治理层校验，**不重复计算既有 pin** |

接线：`.github/workflows/repository-hygiene.yml:157,170,214,231`、`.github/workflows/gates.yml:399,409,416,426,435,503,508,557`；例外台账 `scripts/ci/baselines/manifest-blob-pins.txt`（上述 4 份不在其中）。

结论：sha 一致性**不是没人管**，而是「管了、当前红」；缺的是契约文本与显式分类，不是第二个计算器。

### 2.3 缺口及优先级

| 优先级 | 缺口 | 具体问题 | 应对 |
|---|---|---|---|
| P0 | 缺不可变契约文本 | 没有明确禁止修改历史快照 | §1 |
| P0 | 缺 88 份显式分类 | DM-15 仍把这批视为缺 steward 对象 | 独立 census |
| P0 | 缺变更归因规则 | 漂移能被发现，但无法据漂移判断责任与授权 | 外部 provenance 记录 |
| P1 | 缺分类覆盖校验 | 无法证明应受保护的文件都已登记 | §3 校验器 |
| P1 | sentinel 覆盖不完整 | `NOT_AVAILABLE` 字符串形态未被现有 sentinel 判定覆盖 | 校验器独立判 `INCOMPLETE` |
| P1 | 缺失与未 pin 未分离 | path missing / pin missing / pin incomplete 易混为一类 | 四类诊断 |
| P2 | 相邻扩展名覆盖不全 | `*.source.txt` 等同类证据未统一纳入 | 扩展 census 范围 |
| P2 | CI blocking 策略未明确 | 检查存在，但契约没写阻断条件 | §3.8 |

### 2.4 `NOT_AVAILABLE` 的处理裁决

`AID-2026-828` 的 `prompt_sha256` / `prompt_bytes` 写成字符串 `NOT_AVAILABLE`，现有 sentinel 判定未覆盖该形态。分类校验器必须把以下统一视为「缺少有效 pin」并输出 `INCOMPLETE`：字段不存在、`null`、空字符串、`NOT_AVAILABLE`、其他未被 schema 允许的占位字符串。不得把占位字符串当成有效 SHA 或有效字节数。这不需要修改 `check_manifest_blob_pins.py`，也不需要改动其现有 sentinel 逻辑。

## §3 只读校验脚本规格

### 3.1 名称与职责

`scripts/ci/check_prompt_snapshot_immutability.py`

职责：校验快照分类台账是否完整、是否与仓库路径及 manifest 引用一致、是否存在无法归因的变化。**不重新实现 manifest pin 的 SHA/bytes 比较。**

| 检查项 | 本脚本 | `check_manifest_blob_pins.py` |
|---|---|---|
| 分类台账合法性 | 是 | 否 |
| immutable-evidence 覆盖率 | 是 | 否 |
| 文件路径存在性 | 是 | 有相关检查 |
| manifest SHA/bytes 对比 | 不重复实现 | 是 |
| `NOT_AVAILABLE` 分类 | 是（判 INCOMPLETE） | 保留现有行为 |
| 变更归因记录 | 是 | 否 |
| pin 是否存在 | 是（覆盖状态） | 是（具体 pin） |
| pin 是否一致 | 消费既有结果或委托既有工具 | 是 |

### 3.2 输入

```bash
python scripts/ci/check_prompt_snapshot_immutability.py \
  --commit HEAD \
  --baseline origin/main \
  --inventory scripts/ci/baselines/prompt-snapshot-immutability.json
```

| 参数 | 必需 | 语义 |
|---|---|---|
| `--commit` | 是 | 被检查的目标 commit |
| `--baseline` | 是 | 计算本次变化与归因的比较基线 |
| `--inventory` | 是 | immutable-evidence 分类台账 |
| `--json` | 否 | 机器可读输出 |
| `--changed-only` | 否 | 只报告相对 baseline 变化的文件 |

所有文件内容必须从指定 commit 读取，不得默认混用工作树与 commit 内容（推断：经 Git object database 读取更可靠）。

### 3.3 分类台账结构

独立文件 `scripts/ci/baselines/prompt-snapshot-immutability.json`，不是新 manifest，也不改 work-item registry。

```json
{
  "schema_version": 1,
  "policy": "immutable-evidence",
  "entries": [
    {
      "path": "14-ai-development/work-items/AID-2026-100/prompt-v1.md",
      "classification": "immutable-evidence",
      "steward_semantics": "external-evidence-ownership",
      "sha256": "<verified-original-sha256>",
      "bytes": 2405,
      "source": "manifest.yaml",
      "source_commit": "<verified-commit>",
      "change_policy": "no-in-place-modification"
    }
  ]
}
```

上例是结构示例，不是 88 份清单；`source_commit` 必须填经验证的真实值。**暂时无法确认原始 SHA 的历史文件，不得把当前 SHA 自动登记为可信原始 SHA**，应登记为待核实状态，避免把已损坏的文件重新认证为原始证据。

### 3.4 校验判据

| 编号 | 判据 | 失败分类 |
|---|---|---|
| V01 | inventory 格式、版本、字段合法 | INVALID_INVENTORY |
| V02 | 每个登记路径在目标 commit 存在 | ABSENT |
| V03 | 文件被明确登记为 `immutable-evidence` | UNCLASSIFIED |
| V04 | 每个文件都有有效 SHA-256 | INCOMPLETE |
| V05 | 每个文件都有有效 bytes | INCOMPLETE |
| V06 | 对应 manifest / evidence pin 可定位 | UNPINNED |
| V07 | pin 值与 inventory 值不冲突 | INCONSISTENT_PIN |
| V08 | 当前文件与已确认基线 SHA/bytes 一致 | MISMATCH |
| V09 | 新增、删除、改写均有变更归因记录 | UNATTRIBUTED_CHANGE |
| V10 | manifest 引用的快照未被漏登记 | UNCLASSIFIED |

归因记录不能把变化自动合法化：即使有归因，违反不可变契约的原地修改仍是 `VIOLATION`；归因的用途是确定责任、事件与后续恢复路径。

### 3.5 四种核心诊断分类

| 分类名 | 定义 |
|---|---|
| `MISMATCH` | 文件存在，但实际 SHA/bytes 与声明值不符 |
| `ABSENT` | 已登记的快照路径在目标 commit 不存在 |
| `UNPINNED` | 文件存在，但没有可识别的有效 pin |
| `INCOMPLETE` | pin 存在但 SHA/bytes 缺失、占位或无法解析 |

一个文件可同时存在多个问题，主分类按 `ABSENT → INCOMPLETE → UNPINNED → MISMATCH` 顺序输出。其他治理错误独立报告，不得塞进这四个分类。

### 3.6 退出码

| Exit | 含义 |
|---|---|
| `0` | PASS：分类、路径、pin 覆盖与归因检查全部通过 |
| `1` | VIOLATION：出现 MISMATCH / ABSENT / UNPINNED / 未分类文件 / 未授权变更 |
| `2` | INCOMPLETE：输入、inventory、commit 或必要证据不完整，无法判断 |
| `3` | INVALID_INPUT：参数、inventory schema 或输入格式非法 |

优先级：有明确违规即 `1`（即使同时存在不完整证据）；无明确违规但检查无法完成 `2`；参数或 inventory 本身无法解析 `3`；全部完成且无问题 `0`。

### 3.7 stdout 格式

```text
PROMPT-SNAPSHOT-IMMUTABILITY: VIOLATION
commit: <commit>
baseline: <baseline>
inventory: <inventory>

SUMMARY:
  classified: <n>
  verified: <n>
  MISMATCH: <n>
  ABSENT: <n>
  UNPINNED: <n>
  INCOMPLETE: <n>
  UNATTRIBUTED_CHANGE: <n>

DETAIL:
  MISMATCH  path=<path> declared_sha256=<sha> actual_sha256=<sha> declared_bytes=<n> actual_bytes=<n>
  ABSENT    path=<path>
  UNPINNED  path=<path>
  INCOMPLETE path=<path> reason=<reason>

EXIT: 1
```

```json
{
  "status": "VIOLATION",
  "commit": "<commit>",
  "baseline": "<baseline>",
  "summary": {
    "classified": 0, "verified": 0,
    "MISMATCH": 0, "ABSENT": 0, "UNPINNED": 0,
    "INCOMPLETE": 0, "UNATTRIBUTED_CHANGE": 0
  },
  "diagnostics": []
}
```

### 3.8 CI 接线与阻断策略

接入 `.github/workflows/repository-hygiene.yml`，位于 manifest blob pin 检查之后；顺序：manifest/schema 基础检查 → `check_manifest_blob_pins.py` → `check_prompt_commit_trace.py` → `check_prompt_snapshot_immutability.py` → 其他不依赖快照完整性的文档检查。

**裁决：分类校验器正式接入后必须 blocking。** 但本轮不新增 CI 接线，也不要求消除已有 4 份不符文件。blocking 的前置条件：88 份已有经核实的登记、原始 pin 的可信来源已确定、已知异常已进显式异常台账、校验器不会把现存异常错误地重登记为 PASS。在此之前只做本地运行与非阻断观察。

## §4 DM-15 收敛方案

### 4.1 分类目标（含算术更正）

| 类别 | 数量 | 治理动作 |
|---|---:|---|
| DM-15 missing steward（当前实测） | 351 | 当前基线 |
| 其中历史 prompt 快照 | 88 | 分类为 `immutable-evidence` |
| 其他缺 steward 文档 | 263 | 正常补齐 steward |

**算术更正：351 − 88 = 263，不是 157。** 若目标确实是 157，还需要另外 106 份的合法分类或治理处置依据；当前事实没有证明这 106 份属于任何其他豁免类别。

**裁决：本轮只批准 351 → 263 的分类调整，不批准宣称 351 → 157 已有事实依据。** 将来若发现另外 106 份符合既有合法分类条件，应单独建立证据与分类记录，不得为凑数字扩大 `immutable-evidence` 范围。

（任务书引用的 355 是更早基线；同一份 `--list-missing --json` 在当前 main 上给出 351。）

### 4.2 88 份的显式分类

分类名固定为 `immutable-evidence`。不得使用 `deferred`、`legacy`、`grandfathered`、`steward-exempt`、`unclassified` 等替代名（它们分别暗示「只是延后」「未说明保护要求」「无治理责任」「与目标相反」）。

`immutable-evidence` 的含义：

> 文件本身承担历史证据身份，内容不可修改；其治理责任通过外部身份 pin、来源记录与归因链承担，而不是通过在文件内部追加 steward 元数据承担。

### 4.3 承载形式

**裁决：采用独立 JSON census，不向 88 份快照写入 metadata，也不修改 work-item manifest 的既有字段。**

理由：不改快照本体、不改 manifest schema、不改 registry migration policy、可供只读校验器读取、分类增删可经 Git 历史审计、并能区分「已确认原始 pin」与「待核实」。

### 4.4 与 `deferred_required` 的关系

硬边界：本轮不改 `scripts/check_document_management.py`、不改 `deferred_required`、不改 schema required 规则。因此必须分清两层：

- **第一层，DM-15 原始检查结果**：现有命令仍会报 351 份 missing，其中含 88 份快照。
- **第二层，治理分类结果**：外部 census 显式分类后，账目为 `DM-15 raw missing: 351 / immutable-evidence: 88 / ordinary steward remediation: 263`。

**独立 census 不会自动改变 `check_document_management.py --list-missing` 的输出。** 要让工具本身从 351 变 263，需要未来获得代码层授权，让它识别显式分类源；本轮禁止实施该修改。因此本轮也不能声称工具已收敛到 263，更不能声称已到 157。

### 4.5 为什么这不是逃逸

必须同时满足五项：

1. 88 份逐个列出路径，不接受通配符代替完整清单；
2. 每份有独立 SHA-256；
3. 每份有独立 bytes；
4. 每份有可追溯的 manifest / evidence 来源；
5. 未来任何内容漂移都必须产生 blocking violation。

如此可证明：这些文件不是遗漏、不是无限期忽略、不是无责任主体，而是由外部 pin 保障的历史证据责任。**steward 语义从快照内部迁移到外部证据治理，不等于取消 steward 责任。**

### 4.6 剩余文档的处理

剩余 263 份继续走正常 DM-15 路径：不允许批量套用 `immutable-evidence`、不允许因同目录相似性自动豁免、不允许把普通设计文档/报告/决策记录误认成历史快照；需要 steward 的文档应在文档本体或既有合法外部承载方式中满足要求，补齐前后继续用现有 DM 检查器验证。若其中某份确实是历史证据文件，必须单独提交分类依据。

## §5 检测命令

### 5.1 本地完整检测

```bash
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

本轮基线输出：

```text
manifests=349 pins=1029 ok=1014 mismatch=11 path_missing=0 incomplete=4 unbound=0 excluded=0
```

这条命令检查的是全部 manifest pin，不只是 88 份文件。

### 5.2 缩小到 `prompt-v*.md` 子集

```bash
git ls-files '14-ai-development/work-items/*/prompt-v*.md'
```

当前为 355 份：`prompt-v1.md` 335、`prompt-v2.md` 11、`prompt-v1-executed.md` 6、`prompt-v3-w5-session-evidence.md` / `prompt-v2-scope-correction.md` / `prompt-v1-errata.md` 各 1。注意：这是**全部**快照路径，不是 88 份 immutable-evidence 清单，也不能把当前文件字节当原始快照真值。

### 5.3 查看已知不符件

`check_manifest_blob_pins.py --commit HEAD` 已直接给出 `MISMATCH … declared=… actual=…` 行；当前必须持续跟踪 §1.5 表中 4 份，均属 `MISMATCH`，不是可「补 steward」修复的 metadata 问题。

### 5.4 四类状态的判定方式

| 分类 | 检测条件 | 处理 |
|---|---|---|
| `MISMATCH` | SHA 或 bytes 与可信声明不符 | 保留异常，追查原始字节与修改提交 |
| `ABSENT` | 登记路径不存在 | 查删除或路径迁移 |
| `UNPINNED` | 文件存在但无可识别 pin | 建立可追溯来源证据 |
| `INCOMPLETE` | pin 为空、缺失或占位 | 补可信证据，不得猜测 |

`AID-2026-828` 归 `INCOMPLETE`（`NOT_AVAILABLE`），既不是 `MISMATCH` 也不是 PASS。

### 5.5 declared vs actual 的本地复核

```bash
git show HEAD:14-ai-development/work-items/AID-2026-600/prompt-v1.md | sha256sum
git cat-file -s HEAD:14-ai-development/work-items/AID-2026-600/prompt-v1.md
```

Windows PowerShell 等价（必须对原始字节计算，避免管道把二进制文本化）：

```powershell
$p = '14-ai-development/work-items/AID-2026-600/prompt-v1.md'
git show "HEAD:$p" | Out-File -Encoding Byte -Path "$env:TEMP\snap.bin"
(Get-FileHash "$env:TEMP\snap.bin" -Algorithm SHA256).Hash.ToLower()
(Get-Item "$env:TEMP\snap.bin").Length
```

现有脚本未证明支持路径过滤或逐文件 JSON（本轮不虚构 `--path` / `--filter`）；四类逐文件诊断与完整 declared/actual 输出由 §3 的新校验器负责。

### 5.6 当前异常的治理处置

**裁决：本轮不修复 4 份已知不符文件**（AID-2026-600 / 707 / 822 / 920），它们继续作为 `MISMATCH` 暴露。不得再次补 front matter、不得用实际 SHA 覆盖 manifest 声明值、不得把当前文件重登记为可信原始快照、不得从 census 静默移除、不得以「历史修复」为由标为 PASS。恢复原始字节必须以能证明原始内容的 Git blob 或其他可信证据为依据，由独立授权的后续任务执行。`AID-2026-828` 继续作为 `INCOMPLETE` 暴露。`AID-2026-186` / `AID-2026-241` 纳入后续扩展调查，在缺少原始 pin 证据前不自动认定为已损坏。

### 5.7 当前检测结论

> 在 `18c16d8d07` 上，`check_manifest_blob_pins.py --commit HEAD` 实测 349 manifests / 1029 pins / 1014 ok / 11 mismatch / 0 path_missing / 4 incomplete / 0 unbound / 0 excluded。独立直读比对在 621 个 prompt 相关 pin 中发现 9 个不符，指向同样 4 个文件。四个不符文件均已被补 front matter 或发生原地改字，且都不在当前 88 份缺 steward 集合内。

这段事实不得改写为「355 份全部通过」或「88 份全部损坏」。

## 本文件不做什么

本文件仅定义 prompt 历史快照不可变契约、现有护栏缺口、只读校验器规格、分类治理方案与本地检测方法。明确不授权：

1. 不修改 `scripts/check_document_management.py`；
2. 不修改其中 `deferred_required` 的参数定义、递归透传或调用点；
3. 不修改任何 `prompt-v*.md`（补 front matter、补 steward、换行/编码转换及其他任何字节级修改）；
4. 不修改 `crates/` 下任何文件；
5. 不修改任何 baseline 文件；
6. 不实施新的校验脚本、不接入新的 CI job、不改变现有 CI 阻断策略；
7. 不修改 manifest 中的 SHA-256 或 bytes 来掩盖已发现的内容漂移；
8. 不把当前实际内容自动认定为历史原始快照；
9. 不把尚未获得证据支持的文件归入 `immutable-evidence`。

本轮只交付两份文档：`14-ai-development/prompt-snapshot-immutability.md` 与 `14-ai-development/prompt-snapshot-immutability.en.md`。

AID-2026-600 / 707 / 822 / 920 本轮保持现状，不恢复、不重写、不重新 pin，并必须继续由 §5 的方法检出为 `MISMATCH`。AID-2026-828 的 `NOT_AVAILABLE` pin 继续作为 `INCOMPLETE`。

本文件是后续治理的契约与规格，不代表相关代码、census、校验器或 CI 护栏已经落地。
