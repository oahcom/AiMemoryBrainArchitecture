---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-268/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Prompt snapshot supplied for traceability; content is the prompt text sent to the implementing session."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Executed prompt snapshot for AID-2026-268 six-class rendering stage one"
    canonical_scope_id: "ai-development/aid-2026-268-six-class-render-prompt"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "six-class"
      - "prompt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 任务：在 main 当前实现上增量落实 #1350 阶段一契约（唯一代码作者 = 你）

你是本任务的唯一代码作者。协调方只做：应用 EDIT、实跑测试、回报结果。协调方不写代码、不改写你的产出。

## 已核实事实（不要重新论证，直接使用）

- 仓库 `oahcom/AiMemoryBrainArchitecture`，基线 `origin/main` = `30c616da3`。
- 当前 checker 已实现并必须保留（Owner 已裁定不得回退）：
  1. Option C reference-mode：`Pin.identity` / `LedgerRecord.identity` 为 `(manifest, field, path, reference_mode)` 四元组；
  2. `verify_reference_modes()` 的 historical 引用验证；
  3. 六列 `LEDGER_HEADER` 与七列 `LEDGER_HEADER_V2` 同时兼容，跨表重复 transition 检测；
  4. `--diff-base` 失败集比较（依赖 `failure_set_diff.py`）；
  5. `--allow-missing-ledger` / `--allow-missing-reference-mode` 的既有语义；
  6. 现有摘要行字段名与顺序 `main= manifests= pins= ok= mismatch= path_missing= incomplete= unbound=`（`filter_manifest_blob_pin_diagnostics.py` 的 `SUMMARY_RE` 依赖它，本次只能在其后追加新字段，不能删改既有字段）。
- 两份 baseline（`scripts/ci/baselines/manifest-blob-pins.txt`、`manifest-blob-pins-unresolved.txt`）当前都是纯注释空台账，本次必须保持为空，不得新增任何条目。
- main 实测：`manifests=197 pins=560 ok=560 mismatch=0 path_missing=0 incomplete=0 unbound=0`，exit 0，双 ratchet PASS。改完必须仍然全绿、两个 ratchet 仍 PASS。

## 唯一规范来源（原文摘录）

## 0. 阶段适用范围

本契约分阶段实施。阶段一以 `origin/main` 基线 `b333ad1c` 为实现起点；阶段二在阶段一的分类语义和双台账机制稳定后实施。

- **第 2、3 节自阶段二生效。** 这两节规定的通用形状发现、扩展覆盖范围及其完整性要求，不作为阶段一的验收条件。
- **第 4–10 节自阶段一生效。** 阶段一必须在既有固定字段清单 A–F 范围内落实这些要求，包括 Git 对象类型分类、可解释 unresolved 与扫描/执行失败的区分、独立分类计数、双台账和退出码语义。
- **阶段一不因尚未实现通用形状发现而不合规。** 阶段一的检查范围明确限定为当前固定字段清单 A–F，不得以阶段二的候选发现结果扩大阶段一基线，也不得以尚未覆盖通用形状为由判定阶段一不合规。
- **阶段二不因阶段一在 main 上通过而取消。** 阶段一通过只证明固定字段范围内的契约已经落实，不证明尚未纳入固定字段清单的形状候选均已覆盖或均无风险。阶段二仍须独立完成形状发现、候选分类、责任归属和迁移验收。

### 阶段一对象类型探测的适用边界

阶段一的 Git 对象类型探测只用于识别已存在的非 blob 对象。若 40-hex 声明值无法由当前 Git 对象库解析为对象，检查器不得仅据此产生 `UNRESOLVED`；应继续按声明的 source commit 和 locator 读取目标内容，并按原有规则判定 `MISMATCH`、`PATH_MISSING` 或其他适用分类。

`NON_BLOB` 仅适用于已确认存在且对象类型为 `commit`、`tree` 或 `tag` 的对象。`NON_BLOB` 独立计数，不增加 `pins` 或 `ok`，也不进入失败台账。阶段一不定义 `GIT_OBJECT_MISSING` reason code。

source commit 缺失、无效或不可解析属于可解释的验证不可完成，输出 `INCOMPLETE UNRESOLVED(SOURCE_MISSING)`，计入 unresolved，退出码为 `1`。Git 无法执行、manifest 无法读取、YAML 无法解析及扫描内部结构错误属于扫描/执行不完整，输出纯 `INCOMPLETE`，退出码为 `2`。

阶段一的普通台账只记录 `MISMATCH` 和 `PATH_MISSING`；unresolved 台账只记录 `INCOMPLETE UNRESOLVED(...)`。纯 `INCOMPLETE` 不进入任何台账。

两个阶段分别验收、分别记录证据；阶段二不得回写或混淆阶段一的历史基线。


## 5. Six-class classification contract

There are exactly six final classifications.

`NO_SCOPE` and `SCOPE_UNRESOLVABLE` are reason codes under `UNRESOLVED`, not additional final classifications.

### 5.1 Unique classification table

| Classification | 判定条件 | 退出码 | 台账归属 | 计入 `candidate_instances` |
|---|---|---:|---|---|
| `VERIFIED` | 验证完成，实际摘要与声明匹配 | 0 | 无 | Yes |
| `MISMATCH` | 验证完成，实际摘要与声明不匹配 | 1 | 普通 baseline | Yes |
| `PATH_MISSING` | scope 与 locator 已解析，但目标路径在指定树中不存在 | 1 | 普通 baseline | Yes |
| `UNRESOLVED` | scope 缺失、scope 目标无法解析，或其他必要验证信息无法解析 | 1 | 独立 unresolved 台账 | Yes |
| `NON_BLOB` | 40-hex Git 对象已确认是非 blob 对象 | 0 | 无 | Yes |
| `UNCLASSIFIED` | 显式 `blob_pins` 登记存在结构错误、重复或无法匹配 | 1 | 不进入任何 baseline | Yes，仅计入 malformed registration instances |

### 5.2 Stable reason codes

`UNRESOLVED` 必须提供明确、稳定的 reason code。

| Reason code | 含义 |
|---|---|
| `NO_SCOPE` | 没有满足 S-C 规则的 scope |
| `SCOPE_UNRESOLVABLE` | scope 已确定，但目标 commit/object 不可解析 |
| `GIT_OBJECT_MISSING` | 40-hex 声明对应的 Git 对象不存在 |
| `LOCATOR_MISSING` | 缺少必要 locator |
| `SOURCE_MISSING` | 缺少必要 source |
| `LOCATOR_UNRESOLVED` | locator 无法解析 |
| `DECLARED_PATH_AMBIGUOUS` | 声明路径存在歧义 |
| `DECLARED_NOT_VERIFIED` | 声明值是适用位置上的非 hex 哨兵，但没有可执行的验证摘要 |

`UNCLASSIFIED` 使用独立 reason code：

```text
INVALID_PIN_ID
MISSING_FIELD_PATH
REGISTRATION_TARGET_MISSING
REGISTRATION_TARGET_NOT_CANDIDATE
DUPLICATE_REGISTRATION
AMBIGUOUS_REGISTRATION_BINDING
MALFORMED_REGISTRATION
```

不得将 `UNCLASSIFIED` 用作普通未登记声明的分类。

### 5.3 Conservation invariants

必须满足以下两个守恒等式：

```text
candidate_instances =
    verified
  + mismatch
  + path_missing
  + unresolved
  + non_blob
  + unclassified
```

以及：

```text
candidate_instances =
    mapping_hex_instances
  + list_scalar_hex_instances
  + sentinel_instances
  + malformed_registration_instances
```

所有计数均为 occurrence 计数，不是 distinct digest 计数。

其中：

- `verified` 包括已验证的 Git blob 对象和内容 SHA-256。
- `unclassified` 只对应 malformed registration occurrences。
- 每个源候选只能贡献一个分类。
- 每个 malformed registration occurrence 只能贡献一个 `UNCLASSIFIED`。
- 有效 `blob_pins` 登记本身不额外增加候选数量。
- 不得将同一源候选重复计入多个 discovery category。

成功执行必须证明：

```text
silent = 0
unclassified = 0
duplicate_classifications = 0
duplicate_occurrence_ids = 0
```

其中 `unclassified = 0` 是通过有效登记元数据检查得出的完整性要求；未登记的源候选不影响该计数。

## 6. 40-hex 与 64-hex 验证路径

### 6.1 40-hex：Git object database

40-hex 声明必须通过 Git 对象库验证。

处理顺序：

1. 使用 `git cat-file -t` 查询对象类型。
2. 对象不存在时，分类为 `UNRESOLVED(GIT_OBJECT_MISSING)`。
3. 对象类型为 blob 时，使用该对象自身的 Git blob 内容计算 Git blob OID。
4. 对象类型为 commit、tree 或其他非 blob Git 对象时，分类为 `NON_BLOB`。
5. 不得因为字段名称或字段语义推断其为非 blob。

对于已确认的 blob：

```text
actual = SHA1("blob " + byte_length + NUL + actual_bytes)
```

必须与声明的 40-hex 值比较。

40-hex blob 的验证不得仅凭 manifest 中声明的路径或摘要自述通过。

### 6.2 64-hex：locator + SHA-256

64-hex 声明必须使用 locator 取得实际内容字节，再计算 SHA-256。

```text
actual = SHA256(locator_retrieved_bytes)
```

规则：

1. 必须使用该 occurrence 自己的 locator。
2. 不得使用 `git cat-file` 的 missing 结果作为 64-hex 分类依据。
3. 不得用 Git object existence 替代内容读取。
4. 不得将 64-hex 当作 Git object ID。
5. 报告必须记录：

   ```text
   object_type=not_queried
   ```

6. locator 缺失或无法解析时，按 `UNRESOLVED` 处理。
7. locator 已解析但指定树中路径不存在时，按 `PATH_MISSING` 处理。

### 6.3 Normalization

- 40-hex 和 64-hex 比较均大小写不敏感。
- 比较前使用 `.lower()`。
- 原始声明值必须保留。
- 不得将原始声明值覆盖为规范化值。

### 6.4 Sentinel handling

适用位置出现以下值时：

```text
NOT_VERIFIED
NOT_RECORDED
PENDING
NOT_APPLICABLE
```

如果该 occurrence 在对应 PR base manifest 中曾经是 40-hex 或 64-hex 候选，则分类为：

```text
UNRESOLVED(DECLARED_NOT_VERIFIED)
```

不得静默跳过或将其当作有效摘要。

## 7. Locator and path resolution

locator 解析、scope 解析与路径存在性是三个独立步骤。

| 情形 | 分类 |
|---|---|
| 无法确定 scope | `UNRESOLVED(NO_SCOPE)` |
| 已确定 commit scope，但 commit 对象不存在 | `UNRESOLVED(SCOPE_UNRESOLVABLE)` |
| 已确定 candidate scope，但 candidate target 无法解析 | `UNRESOLVED(SCOPE_UNRESOLVABLE)` |
| scope 已确定，但缺少 locator | `UNRESOLVED(LOCATOR_MISSING)` |
| scope 已确定，但 source 缺失 | `UNRESOLVED(SOURCE_MISSING)` |
| locator 无法解析 | `UNRESOLVED(LOCATOR_UNRESOLVED)` |
| 声明路径有歧义 | `UNRESOLVED(DECLARED_PATH_AMBIGUOUS)` |
| commit 已解析，但目标路径在其 tree 中不存在 | `PATH_MISSING` |
| candidate tree 已解析，但目标路径不存在 | `PATH_MISSING` |
| locator 已解析，目标字节不匹配 | `MISMATCH` |
| locator 已解析，目标字节匹配 | `VERIFIED` |

特别规定：

**commit 对象存在，但该 commit tree 中声明的路径不存在，必须分类为 `PATH_MISSING`。**

不得将这一情形归为：

- `NO_SCOPE`
- `SCOPE_UNRESOLVABLE`
- `UNRESOLVED`

`NO_SCOPE` 只表示无法通过 S-C 规则确定 scope。

`SCOPE_UNRESOLVABLE` 只表示已经确定的 scope 所要求的目标对象无法解析。

路径不存在不等于目标 commit 不存在。

## §8. Baseline ratchets：分类输出与台账比较分离

### 8.1 职责边界

`check_manifest_blob_pins.py` 只负责扫描 manifest，并对每个候选 occurrence 输出分类结果；它不读取、不生成、不比较 baseline，也不实现 ratchet 逻辑。

台账比较由 workflow 中的两个独立 `gate_ratchet.py` 步骤承担。两个步骤分别消费各自的分类输出过滤器和 baseline 文件。不得把两类债务合并进同一个 baseline。

分类结果按 occurrence 处理，不得按 digest、字段名或去重后的集合比较。Occurrence 身份至少包含 `manifest_path` 与完整 `structural_field_path`；同一 manifest 中不同位置的相同 digest 是不同 occurrence，不同 manifest 中相同位置的相同 digest 也互不合并。

### 8.2 普通问题台账

普通台账：

`scripts/ci/baselines/manifest-blob-pins.txt`

其 ratchet 输入只允许包含：

- `MISMATCH`
- `PATH_MISSING`

过滤器不得包含 `INCOMPLETE` 或 `UNRESOLVED`。尤其不得把 unresolved 债务吸收到普通台账中。

workflow 过滤器：

```sh
sed -n '/^MISMATCH /p; /^PATH_MISSING /p'
```

### 8.3 Unresolved 台账

Unresolved 台账：

`scripts/ci/baselines/manifest-blob-pins-unresolved.txt`

其 ratchet 输入只允许包含分类为 `UNRESOLVED` 的 occurrence。为兼容旧输出消费者，检查器保留 `INCOMPLETE` 前缀，并以唯一格式：

```text
INCOMPLETE UNRESOLVED(...)
```

承载该分类。这里 `INCOMPLETE` 是兼容性前缀，不是额外分类；`UNRESOLVED` 才是该 occurrence 的分类。Unresolved ratchet 过滤器必须按该格式提取，不能把所有 `INCOMPLETE` 行无差别地视为 unresolved。

workflow 过滤器：

```sh
sed -n '/^INCOMPLETE UNRESOLVED(/p'
```

若某个 `INCOMPLETE` 行不带 `UNRESOLVED` 分类标记，它不属于本 unresolved 台账；它表示检查器未能完成扫描或发生其他内部不完整状态，必须作为检查执行失败处理，不能被 ratchet 接纳为债务。

### 8.4 比较语义与变更处置

两个 ratchet 步骤分别与各自 baseline 做 occurrence 级 multiset 比较：

- 新增 occurrence：失败，不得自动吸收。
- 已有 occurrence 仍存在：按 multiplicity 匹配。
- baseline 中 occurrence 消失：不得静默删除；必须作为待审核的债务消除变更处理。
- 同一身份出现多次时，必须保留 multiplicity；不得使用 set 比较，也不得仅按 digest 去重。
- 两个 baseline 的更新、审核和批准相互独立；普通台账的更新不得改变 unresolved 台账，反之亦然。

普通 ratchet 只接收 `MISMATCH` 与 `PATH_MISSING`；unresolved ratchet 只接收 `INCOMPLETE UNRESOLVED(...)`。两个过滤器的边界是强制契约，不得通过扩大过滤范围来使门禁变绿。

## 9. Output identity and diagnostics

所有问题记录必须同时包含以下四项：

```text
manifest=<manifest-path>
field=<complete-structural-field-path>
classification=<classification>
reason=<reason-code>
```

另外必须包含：

- `declared`
- `actual`

其中：

1. `declared` 保留该 occurrence 的原始声明值。
2. `actual` 必须来自实际读取或重算。
3. 无法取得实际值时必须明确表示，不得伪造。
4. `reason` 必须使用稳定机器可读标识。
5. `field` 必须包含完整结构路径和列表索引。
6. 每条记录必须能唯一反向定位到源 manifest occurrence。
7. `UNCLASSIFIED` 记录必须能定位到错误登记记录。
8. `NON_BLOB` 必须记录实际 Git object type。
9. 64-hex 必须记录 `object_type=not_queried`。
10. 每次运行必须报告六类数量及两个守恒等式。
11. 每次运行必须报告 `silent`、`unclassified`、`duplicate_classifications`、`duplicate_occurrence_ids`。

## 10. Exit-code contract

进程退出码只有三种。

| Exit code | Meaning | Conditions |
|---:|---|---|
| `0` | PASS | 所有候选均为 `VERIFIED` 或 `NON_BLOB`，两份台账无新增，且无完整性错误 |
| `1` | VIOLATION | 存在任何 `MISMATCH`、`PATH_MISSING`、`UNRESOLVED` 或 `UNCLASSIFIED`；包括已有 baseline 内仍然存在的问题 |
| `2` | INTERNAL_ERROR | 内部执行错误导致完整扫描无法完成 |

### 10.1 Exit-code semantics

1. `UNRESOLVED` 使用 exit code 1。
2. `NO_SCOPE` 作为 `UNRESOLVED` 的 reason，使用 exit code 1。
3. `SCOPE_UNRESOLVABLE` 作为 `UNRESOLVED` 的 reason，使用 exit code 1。
4. `UNCLASSIFIED` 使用 exit code 1。
5. baseline 中已有的问题仍然属于 VIOLATION，不得因为已登记入账就变成 PASS。
6. 台账只用于追踪、比较和审核，不用于掩盖问题。
7. 退出码 2 只表示内部执行错误，例如无法完成 YAML 扫描、Git 命令执行失败、manifest 无法读取或解析，或内部数据结构错误。

CI 只消费布尔门禁结果。exit code 1 与 exit code 2 对门禁都意味着失败。

两者的区别只存在于人类可读报告、错误分类及台账处理，不应通过把普通 unresolved 问题提升为 exit code 2 来制造额外的 CI 状态。

## 11. `--commit` argument contract

`--commit` 接受：

- `HEAD`
- 完整 commit SHA
- 其他能够被 Git 唯一解析为 commit 的合法 revision

必须通过 Git 自行解析：

```bash
git rev-parse --verify '<revision>^{commit}'
```


## 13. Delivery constraints

- 实现、测试、独立审查必须来自**协调会话之外**的会话；协调会话不写实现代码。
- 独立审查必须针对最终 head，而不是更早版本。
- 「检查器跑起来了」不是证据；证据是完整形状发现、正确六分类、字节级验证及无静默遗漏。
- 不得通过要求所有 manifest 增加空 `blob_pins` 数组来实现发现完整性。
- 不得将源声明复制到第二份强制登记结构以制造第二份真相。
- 不得通过 baseline 吸收 unresolved 或 registration 问题来获得 PASS。
- 不得因为已有 baseline 债务而跳过实际验证。

## 14. Contract uniqueness

本正文是 `scripts/ci/check_manifest_blob_pins.py` 的唯一规范性契约来源。

1. 候选集由本正文规定的 YAML scalar 形状定义。
2. `blob_pins` 是可选补充登记，不是候选发现入口。
3. 六分类及其退出码、reason code、台账归属是唯一有效分类口径。
4. S-C scope 判定规则是唯一有效 scope 口径。
5. commit 对象存在但目标路径不存在时，唯一分类为 `PATH_MISSING`。
6. `NO_SCOPE` 和 `SCOPE_UNRESOLVABLE` 只能作为 `UNRESOLVED` 的 reason code。
7. 40-hex 与 64-hex 必须使用各自独立的验证路径。
8. 退出码 0、1、2 的语义以本正文为准。
9. `--commit` CLI revision 与 pin 自己声明的 commit SHA 必须分别校验。
10. 此前所有与本正文冲突的 Issue 评论、实现假设、测试预期及局部判据，均自动失效。
11. 评论可以提供证据、测试结果、审查发现及变更建议，但不得独立创设或覆盖契约。
12. 后续契约修改必须先更新本正文，再以更新后的正文作为实现、测试、baseline 和独立审查的共同依据。


## 本次交付范围（阶段一；候选发现仍用现有固定字段清单 A–F，不实现 §2 的通用形状发现）

1. 单一 `Finding` 渲染器：每条问题记录同时含 `manifest=` `field=` `classification=` `reason=` `declared=` `actual=`，并在适用时追加 `path=`、`object_type=`。
2. 六分类计数 `verified/mismatch/path_missing/unresolved/non_blob/unclassified` + 两个守恒等式 + `silent`/`unclassified`/`duplicate_classifications`/`duplicate_occurrence_ids` 四项完整性指标。
3. `UNRESOLVED` 必须以 `INCOMPLETE UNRESOLVED(...)` 单行渲染（`INCOMPLETE` 是兼容前缀），且带稳定 reason code（§5.2）。不带 `UNRESOLVED` 的纯 `INCOMPLETE` 仍表示扫描/执行失败，exit 2。
4. `NON_BLOB`：对 40-hex 声明用 `git cat-file -t` 探测，确认是 `commit`/`tree`/`tag` 时分类为 `NON_BLOB`，记录实际 `object_type=`，不计入 `pins`/`ok`，不进任何台账，exit 0。对象不存在仍走原有读取与判定路径（§0「阶段一对象类型探测的适用边界」）。
5. ledger violation 独立成行、独立计数（`ledger_violations=`），不进入 `candidate_instances`，exit 1；账本缺失/不可解析仍 exit 2。
6. `--diff-base` 的失败集必须从同一份六分类结果派生，不得有第二套记账路径；`UNBOUND_BLOB_SHA256` 仍需可被映射。
7. 同步更新 `filter_manifest_blob_pin_diagnostics.py`：`INCOMPLETE UNRESOLVED(` → unresolved 台账；`MISMATCH ` / `PATH_MISSING ` / `NON_BLOB ` → blob 侧（`NON_BLOB` 不是失败，但必须被识别为已知输出而不是 unclassified）；未识别的输出仍 exit 2，不得被静默丢弃。
8. 测试：更新 `scripts/ci/test_check_manifest_blob_pins.py`、`scripts/ci/test_assert_manifest_blob_pin_negative.py`、`tests/test_manifest_pin_ledger.py` 的期望；新增 `scripts/ci/test_filter_manifest_blob_pin_diagnostics.py`。

## 硬约束

- 不得扩大任何 ratchet 过滤器范围来吸收债务；不得让 unresolved 债务进入普通台账，反之亦然。
- 不得修改两份 baseline 文件的内容。
- 不得删除或弱化上述任何 Option C 能力。
- 不得修改 manifest / schema YAML。
- 不得引入新第三方依赖；只用标准库与已用到的 `yaml`。
- 任何「为了让门禁变绿」的过滤放宽一律禁止。

## 输出格式（必须严格遵守，否则无法机械应用）

先输出「改动清单」：每条给 编号 / 文件 / 目的 / 对应契约条款。
再输出 EDIT 脚本，每块格式：

```
<<<EDIT 1: scripts/ci/check_manifest_blob_pins.py>>>
SEARCH:
<与文件字节精确一致的原文片段，含缩进，必须在文件中唯一出现>
REPLACE:
<替换后的文本>
<<<END EDIT 1>>>
```

规则：SEARCH 必须唯一；不要整文件重写；不要输出 diff / patch / 省略号；一次给全所有 EDIT。

## 当前文件全文

### scripts/ci/check_manifest_blob_pins.py

```python
#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


MANIFEST_ROOT = "14-ai-development/work-items"
BASELINE_PATH = "scripts/ci/baselines/manifest-blob-pins.txt"
LEDGER_PATH = "scripts/ci/manifest-pin-ledger.md"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BASELINE_COMMIT_RE = re.compile(r"Measured against main ([0-9a-f]{40})\.")
HISTORICAL_PROMPT_ALGORITHMS = {
    "prompt-history-sha256",
    "prompt-history-bytes",
}

# A blob_sha256 declaration is a claim about committed file bytes. The name
# token may carry a qualifier suffix (model_blob_sha256_lf); the declaration
# still needs a path binding. An unbound declaration is a violation, not an
# out-of-scope field.
BLOB_SHA256_KEY = re.compile(
    r"^(?P<base>(?:.*_)?)blob_sha256(?:_[a-z0-9]+)*$"
)

LEDGER_HEADER = (
    "manifest",
    "field",
    "path",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_HEADER_V2 = (
    "manifest",
    "field",
    "path",
    "reference_mode",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_SEPARATOR = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*){5,6}\|?$"
)


class Incomplete(Exception):
    """The checker cannot establish a trustworthy result."""


class Violation(Exception):
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Finding:
    violation_type: str
    manifest: str
    field: str
    path: str
    algorithm: str
    evidence: str

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                "manifest-blob-pins",
                self.violation_type,
                self.manifest,
                self.field,
                self.path,
                self.algorithm,
            ),
            evidence=self.evidence,
        )


def add_finding(
    findings: list[Finding],
    violation_type: str,
    manifest: str,
    field: str,
    path: str,
    algorithm: str,
    evidence: str,
) -> None:
    findings.append(
        Finding(
            violation_type=violation_type,
            manifest=manifest,
            field=field,
            path=path,
            algorithm=algorithm,
            evidence=evidence,
        )
    )


@dataclass(frozen=True)
class Pin:
    manifest: str
    field: str
    path: str
    declared: str
    source_commit: str
    algorithm: str = "git"
    reference_mode: str = "current"

    @property
    def identity(self) -> tuple[str, str, str, str]:
        return (self.manifest, self.field, self.path, self.reference_mode)

    @property
    def value_identity(self) -> tuple[str, str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class LedgerRecord:
    manifest: str
    field: str
    path: str
    previous_pin: str
    new_pin: str
    repin_commit: str
    reference_mode: str = "current"

    @property
    def identity(self) -> tuple[str, str, str, str]:
        return (self.manifest, self.field, self.path, self.reference_mode)

    @property
    def algorithm(self) -> str:
        if self.previous_pin.isdigit() and self.new_pin.isdigit():
            return "bytes"
        if HEX64.fullmatch(self.previous_pin) and HEX64.fullmatch(self.new_pin):
            return "sha256"
        return "git"

    @property
    def value_identity(self) -> tuple[str, str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class ReferenceModeIssue:
    manifest: str
    field: str
    reason: str


class Git:
    def __init__(self, root: Path):
        self.root = root
        self._historical_blob_cache: dict[
            tuple[str, str, str], bool
        ] = {}

    def run(self, *args: str) -> bytes:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_commit(self, ref: str, description: str = "commit") -> str:
        if not isinstance(ref, str) or not ref.strip():
            raise Incomplete(f"{description} is absent")
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a blob from a commit tree, distinguishing absent paths from bad commits."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot read Git blob {spec}: {exc}") from exc
        if result.returncode:
            raise Violation(f"PATH_MISSING path={path}")
        return result.stdout

    def historical_blob_exists(
        self,
        commit: str,
        path: str,
        declared_blob: str,
    ) -> bool:
        """Prove a declared blob existed at this path anywhere in reachable history."""
        resolved = self.resolve_commit(commit, "historical reference commit")
        if not path or path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(f"invalid historical reference path: {path!r}")
        if not HEX40.fullmatch(declared_blob):
            raise Incomplete(
                f"historical reference is not a full Git blob SHA: "
                f"{declared_blob!r}"
            )

        cache_key = (resolved, path, declared_blob)
        cached = self._historical_blob_cache.get(cache_key)
        if cached is not None:
            return cached

        output = self.run(
            "log",
            "--format=%H",
            "--diff-filter=AMR",
            resolved,
            "--",
            path,
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]

        found = False
        for historical_commit in commits:
            if not HEX40.fullmatch(historical_commit):
                raise Incomplete(
                    f"invalid commit in historical path log: "
                    f"{historical_commit!r}"
                )
            spec = f"{historical_commit}:{path}"
            object_type = self.run("cat-file", "-t", spec)
            if object_type.decode("ascii", "strict").strip() != "blob":
                continue
            blob_sha = self.run("rev-parse", "--verify", spec)
            resolved_blob = blob_sha.decode("ascii", "strict").strip()
            if not HEX40.fullmatch(resolved_blob):
                raise Incomplete(
                    f"historical path did not resolve to a full blob SHA: {spec}"
                )
            if resolved_blob == declared_blob:
                found = True
                break

        self._historical_blob_cache[cache_key] = found
        return found

    def has_path(self, commit: str, path: str) -> bool:
        """Test tree membership without turning an expected absent path into an error."""
        resolved = self.resolve_commit(commit)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{resolved}:{path}"],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        self.run("cat-file", "-e", f"{resolved}^{{commit}}")
        return False

    def first_parent(self, commit: str) -> str | None:
        resolved = self.resolve_commit(commit)
        fields = self.run("rev-list", "--parents", "-n", "1", resolved)
        parts = fields.decode("ascii", "strict").strip().split()
        if len(parts) < 2:
            return None
        if not HEX40.fullmatch(parts[1]):
            raise Incomplete(f"invalid first parent for commit {resolved}")
        return parts[1]

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        a = self.resolve_commit(ancestor, "ancestor commit")
        d = self.resolve_commit(descendant, "descendant commit")
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Incomplete(detail or f"cannot establish ancestry: {a} -> {d}")

    def first_parent_commits(self, older: str, newer: str) -> list[str]:
        old = self.resolve_commit(older, "history start")
        new = self.resolve_commit(newer, "history end")
        if not self.is_ancestor(old, new):
            raise Incomplete(f"history start {old} is not an ancestor of {new}")
        output = self.run(
            "rev-list", "--first-parent", "--reverse", f"{old}..{new}"
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]
        for commit in commits:
            if not HEX40.fullmatch(commit):
                raise Incomplete(
                    f"invalid commit in first-parent history: {commit!r}"
                )
        return commits

    def changed_manifest_paths(self, parent: str, commit: str) -> list[str]:
        output = self.run(
            "diff", "--name-only", "--diff-filter=ACMR",
            parent, commit, "--", MANIFEST_ROOT,
        )
        return sorted(
            path for path in output.decode("utf-8", "strict").splitlines()
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def as_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pointer_token(key: Any) -> str:
    return str(key).replace("~", "~0").replace("/", "~1")


def walk_declarations(
    node: Any,
    pointer: str = "",
):
    """Yield blob_sha256 declarations, excluding valid absent-prompt sentinels."""
    stack = [(pointer, node)]
    while stack:
        ptr, current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                child = f"{ptr}/{pointer_token(key)}"
                if isinstance(key, str) and BLOB_SHA256_KEY.match(key):
                    if not (
                        key == "executed_prompt_sha256"
                        and is_absent_prompt_snapshot_sentinel(current)
                    ):
                        yield child, key, value, current
                stack.append((child, value))
        elif isinstance(current, list):
            for index, value in enumerate(current):
                stack.append((f"{ptr}/{index}", value))


def bind_blob_sha256_path(container: dict, field: str) -> tuple[str | None, str | None]:
    """Find the path bound to a blob_sha256 declaration in its own mapping only."""
    match = BLOB_SHA256_KEY.match(field)
    if not match:
        return None, None

    base = match.group("base").rstrip("_")
    names = [f"{base}_path", f"{base}_file"] if base else []

    for name in names + ["path", "file"]:
        value = container.get(name)
        if nonempty(value):
            return name, value.strip()

    # A bare base key ("root" for "root_blob_sha256") counts only when its
    # value reads as a path, so a description string cannot be mistaken for one.
    value = container.get(base) if base else None
    if nonempty(value) and (
        "/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value)
    ):
        return base, value.strip()

    return None, None


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def is_absent_prompt_snapshot_sentinel(container: Any) -> bool:
    """Recognize an explicitly recorded prompt snapshot that was absent."""
    return (
        isinstance(container, dict)
        and nonempty(container.get("executed_prompt_snapshot_file"))
        and container.get("executed_prompt_sha256") == "0" * 64
        and type(container.get("executed_prompt_bytes")) is int
        and container.get("executed_prompt_bytes") == 0
    )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
    reference_mode_issues: list[ReferenceModeIssue] | None = None,
    allow_missing_reference_mode: bool = False,
) -> list[Pin]:
    """Extract supported pins and apply the Owner Option C reference semantics."""
    pins: list[Pin] = []
    issues = reference_mode_issues if reference_mode_issues is not None else []

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
        reference_mode: str = "current",
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        if declared == "NOT_VERIFIED":
            return

        normalized_path = path.strip() if isinstance(path, str) else ""

        if algorithm in {"sha256", "prompt-history-sha256"}:
            if not isinstance(declared, str):
                raise Incomplete(
                    f"invalid SHA-256 declaration for {field}: "
                    f"expected string, got {type(declared).__name__}"
                )
            declared_text = declared.strip()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            if isinstance(declared, bool) or not isinstance(declared, (int, str)):
                declared_text = repr(declared)
            else:
                declared_text = str(declared).strip()
        else:
            declared_text = (
                declared.strip() if isinstance(declared, str) else repr(declared)
            )
        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str) and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
                reference_mode=reference_mode,
            )
        )

    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(f"index.{path_key}", document.get(path_key), document.get(digest_key))

    for index, item in enumerate(document.get("gate_a_reconstruction", []) or []):
        if not isinstance(item, dict) or "reconstructed_root_blob" not in item:
            continue
        source = item.get("source_commit") or item.get("commit")
        if not source and nonempty(item.get("note")):
            match = re.search(r"\bcommit\s+([0-9a-f]{40})\b", item["note"])
            source = match.group(1) if match else None
        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    source_evidence = as_mapping(document.get("baseline_and_source_evidence"))
    authored_indexes = source_evidence.get(
        "authored_indexes", document.get("authored_indexes", [])
    )
    for index, item in enumerate(authored_indexes or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("root", "root_blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"authored_indexes[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                    reference_mode="historical",
                )

    for index, item in enumerate(document.get("related_evidence", []) or []):
        if not isinstance(item, dict):
            continue

        digest_keys = (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        )
        declared_pairs = [
            (path_key, digest_key)
            for path_key, digest_key in digest_keys
            if digest_key in item
        ]
        if not declared_pairs:
            continue

        mode_present = "reference_mode" in item
        mode_value = item.get("reference_mode")

        if not mode_present:
            if allow_missing_reference_mode:
                reference_mode = "current"
            else:
                issues.append(
                    ReferenceModeIssue(
                        manifest_path,
                        f"related_evidence[{index}].reference_mode",
                        "missing reference_mode",
                    )
                )
                reference_mode = "current"
        elif mode_value not in ("historical", "current"):
            issues.append(
                ReferenceModeIssue(
                    manifest_path,
                    f"related_evidence[{index}].reference_mode",
                    f"invalid reference_mode {mode_value!r}",
                )
            )
            reference_mode = "current"
        else:
            reference_mode = mode_value

        for path_key, digest_key in declared_pairs:
            add(
                f"related_evidence[{index}].{path_key}",
                item.get(path_key),
                item.get(digest_key),
                reference_mode=reference_mode,
            )

    if "evidence_blob" in document:
        add("evidence_file", document.get("evidence_file"), document.get("evidence_blob"))

    if "d_source_blobs" in document:
        source = document.get("d_source_commit")
        entries = document.get("d_source_blobs")
        if isinstance(entries, list):
            for index, entry in enumerate(entries):
                if not isinstance(entry, str) or ":" not in entry:
                    add(f"d_source_blobs[{index}]", "", repr(entry), source)
                    continue
                name, digest = entry.rsplit(":", 1)
                add(f"d_source_blobs[{index}]", name.strip(), digest.strip(), source)

    def prompt_file(document: dict) -> str:
        explicit = document.get("prompt_file")
        if "prompt_file" in document:
            if not isinstance(explicit, str) or not explicit.strip():
                raise Incomplete(
                    f"invalid prompt_file in {manifest_path}: "
                    "expected a non-empty string"
                )
            return explicit.strip()

        version = document.get("prompt_version")
        if not isinstance(version, str):
            raise Incomplete(
                f"cannot resolve current prompt path in {manifest_path}: "
                "prompt_file and prompt_version are both absent"
            )

        version = version.strip().lower()
        filenames = {
            "v1": "prompt-v1.md",
            "v2": "prompt-v2.md",
        }
        filename = filenames.get(version)
        if filename is None:
            raise Incomplete(
                f"unsupported prompt_version {version!r} "
                f"in {manifest_path}"
            )

        return str(PurePosixPath(manifest_path).parent / filename)

    def add_historical_prompt_pair(
        container: dict,
        scope: str,
        digest_key: str,
        bytes_key: str,
    ) -> None:
        """Check one historical digest/byte pair against the sibling v1 snapshot."""
        has_digest = digest_key in container
        has_bytes = bytes_key in container
        if not has_digest and not has_bytes:
            return

        if has_digest != has_bytes:
            raise Incomplete(
                f"historical prompt declaration must contain both "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )

        digest = container[digest_key]
        byte_count = container[bytes_key]
        digest_unverified = (
            isinstance(digest, str)
            and digest.strip().upper() == "NOT_VERIFIED"
        )
        bytes_unverified = (
            isinstance(byte_count, str)
            and byte_count.strip().upper() == "NOT_VERIFIED"
        )

        if digest_unverified and bytes_unverified:
            return
        if digest_unverified != bytes_unverified:
            raise Incomplete(
                f"historical prompt declaration has mixed verified state: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if digest is None or byte_count is None:
            raise Incomplete(
                f"historical prompt declaration has an empty pair: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if isinstance(digest, str) and not digest.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty digest: "
                f"{scope}.{digest_key}"
            )
        if isinstance(byte_count, str) and not byte_count.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty byte count: "
                f"{scope}.{bytes_key}"
            )

        v1_path = str(
            PurePosixPath(prompt_file(container)).parent / "prompt-v1.md"
        )
        add(
            f"{scope}.{digest_key}",
            v1_path,
            digest,
            algorithm="prompt-history-sha256",
        )
        add(
            f"{scope}.{bytes_key}",
            v1_path,
            byte_count,
            algorithm="prompt-history-bytes",
        )

    # Legacy top-level current prompt declaration. This is intentionally
    # distinct from the nested `prompt` mapping used by the ledger model.
    if "prompt_sha256" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            document,
            "prompt.top_level",
            digest_key,
            bytes_key,
        )

    prompt = as_mapping(document.get("prompt"))
    if "prompt_sha256" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            prompt,
            "prompt",
            digest_key,
            bytes_key,
        )

    for index, item in enumerate(document.get("session_evidence", []) or []):
        if not isinstance(item, dict):
            continue

        field = f"session_evidence[{index}].executed_prompt_snapshot_file"
        path_key = "executed_prompt_snapshot_file"
        if is_absent_prompt_snapshot_sentinel(item):
            continue
        if "executed_prompt_sha256" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_sha256"),
                algorithm="sha256",
            )
        if "executed_prompt_bytes" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_bytes"),
                algorithm="bytes",
            )
    return pins


def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
    reference_mode_issues: list[ReferenceModeIssue] | None = None,
    allow_missing_reference_mode: bool = False,
) -> list[Pin]:
    resolved = git.resolve_commit(commit)
    raw = git.object_bytes(resolved, manifest_path)
    try:
        document = yaml.safe_load(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Incomplete(
            f"cannot parse manifest {manifest_path} at {resolved}: {exc}"
        ) from exc
    if not isinstance(document, dict):
        raise Incomplete(
            f"manifest {manifest_path} at {resolved} is not a YAML mapping"
        )
    return extract_manifest_pins(
        manifest_path,
        document,
        resolved,
        reference_mode_issues=reference_mode_issues,
        allow_missing_reference_mode=allow_missing_reference_mode,
    )


def read_all_pins(
    git: Git,
    commit: str,
    allow_missing_reference_mode: bool = False,
) -> tuple[list[str], list[Pin], list[ReferenceModeIssue]]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)
    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")
    pins: list[Pin] = []
    issues: list[ReferenceModeIssue] = []
    for manifest_path in manifests:
        pins.extend(
            load_manifest_pins(
                git,
                resolved,
                manifest_path,
                reference_mode_issues=issues,
                allow_missing_reference_mode=allow_missing_reference_mode,
            )
        )
    return manifests, pins, issues


def verify_blob_sha256_declarations(
    git: Git,
    commit: str,
    manifests: list[str],
    findings: list[Finding] | None = None,
) -> tuple[int, int, int, int, int, int, list[str]]:
    """Verify every non-empty blob_sha256 declaration in every manifest.

    These declarations are deliberately kept outside the append-only ledger
    identity model. They are independently checked against the candidate
    commit's file bytes and cannot silently become ledger-authorized pins.
    """
    pins = ok = mismatch = missing = incomplete = unbound = 0
    problems: list[str] = []
    findings = findings if findings is not None else []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            # The normal manifest loader already checks this input. Keep this
            # second pass fail-closed if the tree cannot be read consistently.
            incomplete += 1
            problems.append(f"INCOMPLETE manifest={manifest_path}: {exc}")
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: top-level YAML is not a mapping"
            )
            continue

        for pointer, field, declared, container in walk_declarations(document):
            # Empty/null placeholders are not blob identities.
            if declared is None or (
                isinstance(declared, str) and not declared.strip()
            ):
                continue

            pins += 1

            if isinstance(declared, bool) or not isinstance(declared, str):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer}: invalid digest declaration {declared!r}"
                )
                continue

            declared = declared.strip()
            _, path = bind_blob_sha256_path(container, field)

            if not path:
                unbound += 1
                problems.append(
                    f"UNBOUND_BLOB_SHA256 manifest={manifest_path} "
                    f"pointer={pointer} field={field} declared={declared}"
                )
                add_finding(
                    findings, "UNBOUND_BLOB_SHA256", manifest_path,
                    f"{pointer}:{field}", "", "sha256",
                    f"unbound declaration {declared}",
                )
                continue

            try:
                data = git.object_bytes(commit, path)
            except Violation:
                missing += 1
                problems.append(
                    f"PATH_MISSING blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared}"
                )
                add_finding(
                    findings, "PATH_MISSING", manifest_path,
                    f"{pointer}:{field}", path, "sha256",
                    f"declared digest {declared}; pinned path is absent",
                )
                continue
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path}: {exc}"
                )
                continue

            actual = hashlib.sha256(data).hexdigest()
            if actual != declared.lower():
                mismatch += 1
                problems.append(
                    f"MISMATCH blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared} "
                    f"actual={actual}"
                )
                add_finding(
                    findings, "MISMATCH", manifest_path,
                    f"{pointer}:{field}", path, "sha256",
                    f"declared={declared} actual={actual}",
                )
            else:
                ok += 1

    return pins, ok, mismatch, missing, incomplete, unbound, problems


def pin_map_for_manifest(
    git: Git,
    commit: str,
    manifest_path: str,
) -> dict[tuple[str, str, str, str, str], Pin]:
    pins = load_manifest_pins(git, commit, manifest_path)
    result: dict[tuple[str, str, str, str, str], Pin] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise Incomplete(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::"
                f"{pin.reference_mode}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse legacy six-column and mode-aware seven-column ledger tables."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    headers: list[tuple[int, tuple[str, ...]]] = []

    for index, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = tuple(
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        )
        if cells in (LEDGER_HEADER, LEDGER_HEADER_V2):
            headers.append((index, cells))

    if not headers:
        raise Incomplete(
            f"{LEDGER_PATH} has no exact six-column or seven-column ledger header"
        )

    records: list[LedgerRecord] = []
    seen_transitions: set[tuple[tuple[str, str, str, str, str], str]] = set()

    for header_index, header in headers:
        columns = len(header)
        if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
            lines[header_index + 1].strip()
        ):
            raise Incomplete(
                f"{LEDGER_PATH}: invalid Markdown table separator "
                f"after line {header_index + 1}"
            )

        separator_cells = [
            cell.strip()
            for cell in lines[header_index + 1].strip().strip("|").split("|")
        ]
        if len(separator_cells) != columns:
            raise Incomplete(
                f"{LEDGER_PATH}: separator must have {columns} columns"
            )

        for line_number in range(header_index + 2, len(lines)):
            stripped = lines[line_number].strip()
            if not stripped:
                break
            if not stripped.startswith("|") or not stripped.endswith("|"):
                break

            cells = [
                cell.strip().strip("`")
                for cell in stripped[1:-1].split("|")
            ]
            if len(cells) != columns or any(not cell for cell in cells):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"expected {columns} non-empty cells"
                )

            if columns == 6:
                manifest, field, path, previous_pin, new_pin, repin_commit = cells
                reference_mode = "current"
            else:
                (
                    manifest,
                    field,
                    path,
                    reference_mode,
                    previous_pin,
                    new_pin,
                    repin_commit,
                ) = cells
                if reference_mode not in ("historical", "current"):
                    raise Incomplete(
                        f"{LEDGER_PATH}:{line_number + 1}: "
                        f"invalid reference_mode {reference_mode!r}"
                    )

            if manifest.startswith("/") or ".." in Path(manifest).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid manifest path {manifest!r}"
                )
            if path.startswith("/") or ".." in Path(path).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid pinned path {path!r}"
                )
            if not field.strip():
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: field must be non-empty"
                )

            valid_previous = (
                previous_pin.isdigit()
                or bool(HEX40.fullmatch(previous_pin))
                or bool(HEX64.fullmatch(previous_pin))
            )
            valid_new = (
                new_pin.isdigit()
                or bool(HEX40.fullmatch(new_pin))
                or bool(HEX64.fullmatch(new_pin))
            )
            if not valid_previous:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid previous_pin {previous_pin!r}"
                )
            if not valid_new:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid new_pin {new_pin!r}"
                )
            if not HEX40.fullmatch(repin_commit):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "repin_commit must be a full lowercase SHA"
                )

            record = LedgerRecord(
                manifest=manifest,
                field=field,
                path=path,
                previous_pin=previous_pin,
                new_pin=new_pin,
                repin_commit=repin_commit,
                reference_mode=reference_mode,
            )

            if record.algorithm == "bytes":
                valid_kind = previous_pin.isdigit() and new_pin.isdigit()
            elif record.algorithm == "sha256":
                valid_kind = bool(HEX64.fullmatch(previous_pin)) and bool(
                    HEX64.fullmatch(new_pin)
                )
            else:
                valid_kind = bool(HEX40.fullmatch(previous_pin)) and bool(
                    HEX40.fullmatch(new_pin)
                )
            if not valid_kind:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: mixed pin kinds in ledger row"
                )

            transition_key = (record.value_identity, record.repin_commit)
            if transition_key in seen_transitions:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "duplicate ledger transition across ledger tables"
                )
            seen_transitions.add(transition_key)
            records.append(record)

    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path, reference_mode = identity
    pins = load_manifest_pins(git, commit, manifest_path)
    matches = [
        pin for pin in pins
        if (
            pin.field == field
            and pin.path == path
            and pin.reference_mode == reference_mode
            and pin.algorithm == algorithm
        )
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{reference_mode}::{algorithm} "
            f"(matches={len(matches)})"
        )
    return matches[0].declared


def read_baseline_commit(git: Git, target_commit: str) -> str:
    raw = git.object_bytes(target_commit, BASELINE_PATH)
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{BASELINE_PATH} is not UTF-8: {exc}") from exc
    match = BASELINE_COMMIT_RE.search(content)
    if not match:
        raise Incomplete(
            f"{BASELINE_PATH} does not declare "
            "'Measured against main <full-commit-sha>.'"
        )
    baseline = git.resolve_commit(match.group(1), "manifest pin baseline commit")
    if not git.is_ancestor(baseline, target_commit):
        raise Incomplete(
            f"manifest pin baseline {baseline} is not an ancestor "
            f"of target {target_commit}"
        )
    return baseline


def verify_unledgered_history(
    git: Git,
    baseline_commit: str,
    target_commit: str,
    records: list[LedgerRecord],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    findings: list[Finding] | None = None,
) -> list[str]:
    """Check only target-mismatching identities after the committed baseline.

    Ledger rows are still checked against actual transitions. Rows at or before
    the baseline are historical context, not transitions to re-audit.
    """
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    for record in records:
        repin = git.resolve_commit(record.repin_commit, "ledger repin commit")
        if git.is_ancestor(repin, baseline):
            continue
        key = (record.value_identity, repin)
        if key in records_by_transition:
            raise Incomplete(
                f"duplicate ledger record for "
                f"{record.manifest}::{record.field}::{record.path} "
                f"({record.reference_mode}, {record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    findings = findings if findings is not None else []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str, str], str]
    ] = set()

    for commit in commits:
        parent = git.first_parent(commit)
        if parent is None:
            raise Incomplete(f"cannot inspect first parent of history commit {commit}")
        for manifest_path in git.changed_manifest_paths(parent, commit):
            if not git.has_path(parent, manifest_path):
                continue
            if not git.has_path(commit, manifest_path):
                continue
            before = pin_map_for_manifest(git, parent, manifest_path)
            after = pin_map_for_manifest(git, commit, manifest_path)

            for value_identity in sorted(set(before).intersection(after)):
                old_pin = before[value_identity]
                new_pin = after[value_identity]
                if old_pin.declared == new_pin.declared:
                    continue

                transition_key = (value_identity, commit)
                record = records_by_transition.get(transition_key)

                # Changes to unrelated identities are outside this baseline
                # authorization check unless a ledger row explicitly claims them.
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.reference_mode}, {old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
                    )
                    add_finding(
                        findings, "UNLEDGERED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"unledgered transition at {commit}",
                    )
                    continue
                if (
                    record.previous_pin != old_pin.declared
                    or record.new_pin != new_pin.declared
                ):
                    violations.append(
                        f"VIOLATION ledger row does not authorize actual "
                        f"transition at {commit}: {label}: "
                        f"actual={old_pin.declared}->{new_pin.declared} "
                        f"ledger={record.previous_pin}->{record.new_pin}"
                    )
                    add_finding(
                        findings, "UNAUTHORIZED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"ledger row does not authorize transition at {commit}",
                    )
                    continue
                scanned_transitions.add(transition_key)

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.reference_mode}, {record.algorithm}) "
                f"at {record.repin_commit}"
            )
            add_finding(
                findings, "NON_MATCHING_REPIN_TRANSITION",
                record.manifest, record.field, record.path,
                record.algorithm,
                f"repin {record.repin_commit} is not a matching first-parent transition",
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    allow_missing_ledger: bool = False,
    findings: list[Finding] | None = None,
) -> tuple[list[str], int]:
    """Validate mode-separated ledger chains and prove recorded transitions."""
    findings = findings if findings is not None else []
    resolved_target = git.resolve_commit(target_commit)
    tree_paths = set(
        git.run(
            "ls-tree", "-r", "--name-only", resolved_target
        ).decode("utf-8", "strict").splitlines()
    )
    if BASELINE_PATH not in tree_paths:
        return [], 0
    if LEDGER_PATH not in tree_paths:
        if allow_missing_ledger:
            return [], 0
        raise Incomplete(
            f"{LEDGER_PATH} is absent from commit {resolved_target}; "
            "ledger must be present before pin verification can pass"
        )

    records = parse_ledger(git.object_bytes(resolved_target, LEDGER_PATH))
    grouped: dict[tuple[str, str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, reference_mode, algorithm = value_identity
        if manifest_path not in target_manifests:
            raise Incomplete(
                f"ledger identity references absent manifest: {manifest_path}"
            )
        previous_new: str | None = None
        for record in chain:
            repin = git.resolve_commit(
                record.repin_commit,
                f"ledger repin_commit for {manifest_path}::{field}",
            )
            parent = git.first_parent(repin)
            if parent is None:
                raise Incomplete(f"repin commit {repin} has no first parent")
            if previous_new is not None and record.previous_pin != previous_new:
                raise Incomplete(
                    f"ledger history discontinuity for "
                    f"{manifest_path}::{field}::{path}::{reference_mode}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.previous_pin} "
                    f"actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.new_pin} "
                    f"actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                findings.append(
                    Finding(
                        "NON_ANCESTOR_REPIN",
                        manifest_path,
                        field,
                        path,
                        algorithm,
                        f"ledger repin commit {repin} is not an ancestor "
                        f"of target {resolved_target}",
                    )
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::"
                f"{reference_mode}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}::{reference_mode}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
        findings=findings,
    )
    return history_violations, len(records)


def verify_reference_modes(
    git: Git,
    target_commit: str,
    pins: list[Pin],
    issues: list[ReferenceModeIssue],
) -> tuple[int, int, int, list[str]]:
    """Verify historical pins against any reachable blob at the declared path."""
    mismatch = 0
    incomplete = 0
    ok = 0
    problems: list[str] = []

    for issue in issues:
        incomplete += 1
        problems.append(
            f"INCOMPLETE {issue.field} manifest={issue.manifest}: "
            f"{issue.reason}"
        )

    for pin in pins:
        if pin.reference_mode != "historical":
            continue

        if pin.algorithm != "git":
            incomplete += 1
            problems.append(
                f"INCOMPLETE {pin.field} path={pin.path}: "
                "historical reference_mode requires a Git blob SHA-1 pin"
            )
            continue

        if not HEX40.fullmatch(pin.declared):
            incomplete += 1
            problems.append(
                f"INCOMPLETE {pin.field} path={pin.path}: "
                f"invalid historical Git blob declaration {pin.declared!r}"
            )
            continue

        if not pin.path:
            mismatch += 1
            problems.append(
                f"MISMATCH {pin.field} path=<not-declared> "
                f"declared={pin.declared} "
                "actual=not-found-in-reachable-history"
            )
            continue

        try:
            exists = git.historical_blob_exists(
                target_commit,
                pin.path,
                pin.declared,
            )
        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {pin.field} path={pin.path}: {exc}"
            )
            continue

        if exists:
            ok += 1
        else:
            mismatch += 1
            problems.append(
                f"MISMATCH {pin.field} path={pin.path} "
                f"declared={pin.declared} "
                "actual=not-found-in-reachable-history"
            )

    return ok, mismatch, incomplete, problems


def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    findings: list[Finding] | None = None,
) -> int:
    git = Git(root)
    findings = findings if findings is not None else []
    resolved = git.resolve_commit(commit, "candidate commit")
    manifests, pins_list, reference_mode_issues = read_all_pins(
        git,
        resolved,
        allow_missing_reference_mode=allow_missing_reference_mode,
    )

    ok = mismatch = missing = incomplete = 0
    unbound = 0
    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str, str]] = set()
    pins = len(pins_list)

    (
        historical_ok,
        historical_mismatch,
        historical_incomplete,
        historical_problems,
    ) = verify_reference_modes(
        git,
        resolved,
        pins_list,
        reference_mode_issues,
    )
    ok += historical_ok
    mismatch += historical_mismatch
    incomplete += historical_incomplete
    problems.extend(historical_problems)

    for pin in pins_list:
        if pin.reference_mode == "historical":
            continue

        declared = pin.declared
        path = pin.path
        kind = pin.field

        if pin.algorithm in {"bytes", "prompt-history-bytes"}:
            if not declared or not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid byte-count declaration {declared!r}"
                )
                continue
        elif pin.algorithm in {"sha256", "prompt-history-sha256"}:
            if not HEX64.fullmatch(declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid SHA-256 declaration {declared!r}"
                )
                continue
        elif not HEX40.fullmatch(declared):
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind}: invalid Git blob declaration {declared!r}"
            )
            continue

        if not path:
            missing += 1
            problems.append(
                f"PATH_MISSING {kind} path=<not-declared> declared={declared}"
            )
            add_finding(
                findings, "PATH_MISSING", pin.manifest, pin.field,
                "<not-declared>", pin.algorithm,
                "pin declaration has no path binding",
            )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)
        except Violation as exc:
            missing += 1
            problems.append(f"{exc}; declared={declared}")
            add_finding(
                findings, "PATH_MISSING", pin.manifest, pin.field,
                path, pin.algorithm, str(exc),
            )
            continue
        except Incomplete as exc:
            incomplete += 1
            problems.append(f"INCOMPLETE {kind} path={path}: {exc}")
            continue

        if pin.algorithm in {"sha256", "prompt-history-sha256"}:
            actual = hashlib.sha256(data).hexdigest()
        elif pin.algorithm in {"bytes", "prompt-history-bytes"}:
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            if pin.algorithm not in HISTORICAL_PROMPT_ALGORITHMS:
                mismatch_identities.add(pin.value_identity)
            problems.append(
                f"MISMATCH {kind} path={path} "
                f"declared={declared} actual={actual}"
            )
            add_finding(
                findings, "MISMATCH", pin.manifest, pin.field,
                path, pin.algorithm,
                f"declared={declared} actual={actual}",
            )
        else:
            ok += 1

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(
        git, resolved, manifests, findings=findings
    )

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    ledger_records: int | None = None
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
            findings=findings,
        )
        problems.extend(ledger_violations)
    except Violation as exc:
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(f"INCOMPLETE ledger={LEDGER_PATH}: {exc}")

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound}"
        )
        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        for problem in problems:
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or any(problem.startswith("VIOLATION ") for problem in problems)
    )
    if incomplete:
        return 2
    if has_violation:
        return 1
    return 0


def scan_failure_set(root: Path, commit: str) -> list[Failure]:
    """Measure one commit and return structured, stable-key findings."""
    findings: list[Finding] = []
    status = verify(
        root,
        commit,
        verbose=False,
        allow_missing_ledger=False,
        findings=findings,
    )
    if status == 2:
        raise Incomplete(f"cannot completely measure manifest pins at {commit}")
    return [finding.as_failure() for finding in findings]


def diff_failure_sets(root: Path, base_ref: str, candidate_ref: str) -> int:
    try:
        git = Git(root)
        base = git.resolve_commit(base_ref, "diff base commit")
        candidate = git.resolve_commit(candidate_ref, "candidate commit")

        base_failures = scan_failure_set(root, base)
        candidate_failures = scan_failure_set(root, candidate)

        new_failures = compare_failure_sets(base_failures, candidate_failures)
        for failure in new_failures:
            print(
                "NEW: "
                + json.dumps(
                    failure.to_dict(),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        return 1 if new_failures else 0
    except (FailureSetError, Incomplete) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument(
        "--commit",
        required=True,
        help="Commit to measure; when --diff-base is set, this is the candidate.",
    )
    parser.add_argument(
        "--diff-base",
        help="Compare structured findings at this base commit against --commit.",
    )
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification. This option is forbidden "
             "with --diff-base because both sides of a differential scan must "
             "have complete ledger evidence.",
    )
    parser.add_argument(
        "--allow-missing-reference-mode",
        action="store_true",
        help="Treat an absent related_evidence.reference_mode as legacy "
             "current mode for base measurement only; invalid values still fail.",
    )
    args = parser.parse_args(argv)

    if args.diff_base and args.allow_missing_ledger:
        parser.error(
            "--diff-base cannot be combined with --allow-missing-ledger: "
            "both base and candidate scans must have complete ledger evidence"
        )

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        if args.diff_base:
            return diff_failure_sets(args.root, args.diff_base, commit)
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
            allow_missing_reference_mode=args.allow_missing_reference_mode,
        )
    except (Incomplete, FailureSetError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

```

### scripts/ci/filter_manifest_blob_pin_diagnostics.py

```python
#!/usr/bin/env python3
"""Select manifest blob-pin diagnostics without hiding checker failures.

The checker has two valid failure classes (exit 1): blob-pin diagnostics
and unresolved-ledger diagnostics. Each ratchet consumes only its own
class. Exit 2, unexpected output, or an unclassified exit-1 result is
INCOMPLETE and must not be interpreted as a clean failure set.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys


SUMMARY_RE = re.compile(
    r"^main=[0-9a-fA-F]{40,64}\s+"
    r"manifests=\d+\s+pins=\d+\s+ok=\d+\s+"
    r"mismatch=\d+\s+path_missing=\d+\s+"
    r"incomplete=\d+\s+unbound=\d+$"
)

# The checker prints a second summary line when a ledger is present:
#   ledger_records=<n>
LEDGER_SUMMARY_RE = re.compile(r"^ledger_records=\d+$")

# These are the blob field-family labels emitted by the checker in the
# PATH_MISSING <kind> path=<not-declared> diagnostic form.
BLOB_MISSING_KINDS = frozenset(
    {
        "blob_sha",
        "blob_sha256",
        "blob_bytes",
        "bytes",
    }
)


def is_summary(line: str) -> bool:
    value = line.strip()
    return bool(SUMMARY_RE.fullmatch(value) or LEDGER_SUMMARY_RE.fullmatch(value))


def classify(line: str) -> str | None:
    """Return 'blob', 'unresolved', 'other', or None for unknown output."""
    value = line.strip()

    if not value or is_summary(value):
        return "other"

    if value.startswith(
        (
            "MISMATCH ",
            "INCOMPLETE ",
            "UNBOUND_BLOB_SHA256 ",
            "NON_BLOB ",
        )
    ):
        return "blob"

    if value.startswith("PATH_MISSING "):
        fields = value.split()

        # Blob-field diagnostics use:
        # PATH_MISSING <field-kind> path=<not-declared> ...
        # Prompt-snapshot diagnostics use:
        # PATH_MISSING path=<path>; declared=<sha>
        if len(fields) >= 2 and fields[1] in BLOB_MISSING_KINDS:
            return "blob"

        if len(fields) >= 2 and fields[1].startswith("path="):
            return "other"

        return None

    if value.startswith("VIOLATION ledger"):
        return "unresolved"

    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=("blob", "unresolved"),
        required=True,
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="checker command, following --",
    )
    args = parser.parse_args(argv)

    command = args.command
    if command and command[0] == "--":
        command = command[1:]

    if not command:
        print(
            "INCOMPLETE: missing checker command",
            file=sys.stderr,
        )
        return 2

    try:
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        print(
            f"INCOMPLETE: cannot execute manifest blob-pin checker: {exc}",
            file=sys.stderr,
        )
        return 2

    # Keep the checker output's individual diagnostic lines. The checker
    # currently emits its findings on stdout; stderr is also inspected so
    # a future diagnostic stream change cannot silently drop failures.
    output_lines = (
        proc.stdout.splitlines()
        + proc.stderr.splitlines()
    )

    selected: list[str] = []
    recognized_diagnostic = False
    unknown: list[str] = []

    for line in output_lines:
        kind = classify(line)

        if kind is None:
            unknown.append(line)
            continue

        if kind == "other":
            continue

        recognized_diagnostic = True
        if kind == args.scope:
            selected.append(line)

    if unknown:
        for line in unknown:
            print(line, file=sys.stderr)
        print(
            "INCOMPLETE: checker emitted unclassified output",
            file=sys.stderr,
        )
        return 2

    for line in selected:
        print(line)

    if proc.returncode not in (0, 1):
        print(
            f"INCOMPLETE: checker exited {proc.returncode}",
            file=sys.stderr,
        )
        return 2

    if proc.returncode == 1 and not recognized_diagnostic:
        print(
            "INCOMPLETE: checker exited 1 without a recognized diagnostic",
            file=sys.stderr,
        )
        return 2

    # Exit 1 is a valid completed scan. A diagnostic belonging to the
    # other ratchet scope is intentionally not emitted into this scope.
    return 1 if selected else 0


if __name__ == "__main__":
    raise SystemExit(main())

```

### scripts/ci/assert_manifest_blob_pin_negative.py

```python
#!/usr/bin/env python3
"""Assert that the immutable manifest blob-pin negative sample is rejected."""

import argparse
import subprocess
import sys
from pathlib import Path


EXPECTED_COMMIT = "9a2063ae1fa5d905b3817cd4eddba065a06daa73"

# The checker now also reads legacy top-level and historical prompt
# declarations. The immutable fixture therefore has additional prompt pins
# and mismatches compared with the original checker implementation.
#
# These values are measured against the same immutable fixture commit.
EXPECTED_SUMMARY = (
    "main=9a2063ae1fa5d905b3817cd4eddba065a06daa73 "
    "manifests=108 pins=305 ok=153 mismatch=148 "
    "path_missing=0 incomplete=0 unbound=4"
)
EXPECTED_MISMATCHES = 148

# The sample also carries four unbound blob_sha256 declarations. They are
# counted exactly, not tolerated: an extra or missing one is a changed sample.
EXPECTED_UNBOUND = 4


def emit_checker_output(result):
    if result.stdout:
        print(
            result.stdout,
            end="" if result.stdout.endswith("\n") else "\n",
        )
    if result.stderr:
        print(
            result.stderr,
            file=sys.stderr,
            end="" if result.stderr.endswith("\n") else "\n",
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit", default=EXPECTED_COMMIT)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()

    if args.commit != EXPECTED_COMMIT:
        print(
            "INCOMPLETE: negative assertion is restricted to its immutable fixture",
            file=sys.stderr,
        )
        return 2

    root = Path(args.root).resolve()
    checker = root / "scripts" / "ci" / "check_manifest_blob_pins.py"

    if not checker.is_file():
        print(f"INCOMPLETE: checker not found: {checker}", file=sys.stderr)
        return 2

    try:
        result = subprocess.run(
            [
                sys.executable,
                str(checker),
                "--commit",
                EXPECTED_COMMIT,
                "--allow-missing-reference-mode",
            ],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        print(f"INCOMPLETE: checker could not execute: {exc}", file=sys.stderr)
        return 2

    if result.returncode == 2:
        emit_checker_output(result)
        print(
            "INCOMPLETE: negative-sample checker returned exit 2",
            file=sys.stderr,
        )
        return 2

    lines = result.stdout.splitlines()
    summaries = [line for line in lines if line.startswith("main=")]
    mismatches = [line for line in lines if line.startswith("MISMATCH ")]
    missing = [line for line in lines if line.startswith("PATH_MISSING ")]
    incomplete = [line for line in lines if line.startswith("INCOMPLETE ")]
    unbound = [
        line
        for line in lines
        if line.startswith("UNBOUND_BLOB_SHA256 ")
    ]

    evidence_matches = (
        summaries == [EXPECTED_SUMMARY]
        and len(mismatches) == EXPECTED_MISMATCHES
        and len(missing) == 0
        and len(incomplete) == 0
        and len(unbound) == EXPECTED_UNBOUND
    )

    if result.returncode != 1:
        emit_checker_output(result)
        print(
            "VIOLATION: negative sample was not rejected; "
            f"checker exit={result.returncode}, expected=1",
            file=sys.stderr,
        )
        return 1

    if not evidence_matches:
        emit_checker_output(result)
        print(
            "VIOLATION: negative sample rejection did not produce the "
            "expected immutable evidence",
            file=sys.stderr,
        )
        return 1

    print(
        "NEGATIVE_ASSERTION_PASS: "
        "immutable sample rejected; "
        "manifests=108 pins=305 ok=153 mismatch=148 "
        "path_missing=0 incomplete=0 unbound=4"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

```

### .github/workflows/repository-hygiene.yml（相关步骤）

```yaml
            exit 2
          fi

          if [ "$negative_status" -ne 0 ]; then
            echo "VIOLATION: immutable negative sample was not rejected with expected evidence"
            exit 1
          fi

      - name: Ratchet manifest blob pins
        env:
          BASELINE_REF: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || github.event.before }}
        shell: bash
        run: |
          set -euo pipefail
          test -n "$BASELINE_REF" || {
            echo "INCOMPLETE: event has no authoritative base commit"
            exit 2
          }
          git fetch --no-tags origin "$BASELINE_REF"
          python3 scripts/ci/gate_ratchet.py \
            --baseline-id manifest-blob-pins \
            --baseline scripts/ci/baselines/manifest-blob-pins.txt \
            --baseline-ref "$BASELINE_REF" \
            --format schema \
            --command "python3 scripts/ci/filter_manifest_blob_pin_diagnostics.py --scope blob -- python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD"

      - name: Ratchet unresolved manifest blob-pin diagnostics
        env:
          BASELINE_REF: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || github.event.before }}
        shell: bash
        run: |
          set -euo pipefail
          test -n "$BASELINE_REF" || {
            echo "INCOMPLETE: event has no authoritative base commit"
            exit 2
          }
          python3 scripts/ci/gate_ratchet.py \
            --baseline-id manifest-blob-pins-unresolved \
            --baseline scripts/ci/baselines/manifest-blob-pins-unresolved.txt \
            --baseline-ref "$BASELINE_REF" \
            --format schema \
            --command "python3 scripts/ci/filter_manifest_blob_pin_diagnostics.py --scope unresolved -- python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD"

      - name: Self-check manifest blob pin verification
        run: |
          python3 scripts/ci/test_check_manifest_blob_pins.py
```
