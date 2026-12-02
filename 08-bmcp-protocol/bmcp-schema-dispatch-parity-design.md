---
document_metadata:
  domain: protocol
  role: research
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
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "只读审计。三方清单与文件计数于 base 91c1645bfc 实测；未运行 cargo test，未接入 CI，未修改 schema、crate 源码或既有检查脚本。"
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
    canonical_status: Candidate
    canonical_scope_id: protocol/bmcp-schema-dispatch-parity
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# BMCP schema-to-dispatch parity 检查器设计

- Status: CANDIDATE
- 判定基线：BMCP `1.2.17`（`bmcp.coc-jf10-unified-1.2.17.schema.json`），对应 Phase 1 唯一 `DECIDED` 协议基线
- 阶段归属：Phase 1 阻塞项 ③ 前半（检查器设计与手工检查清单）
- 依据原文（`13-engineering-decisions/decision-register.md` 第 87、88 行）：
  - C-DEC-008：BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线。范围仅覆盖 Phase 1 协议冻结与一致性判断，不表示超出该版本的协议能力已被采纳。证据锚点：`#2062`、`#1999`、`#2022`。
  - C-DEC-009：BMCP `1.3.0` 中超出 `1.2.17` 的特性统一归为 Phase 2 演进项，不得作为 Phase 1 冻结或合入的阻塞条件。此决定仅调整阶段归属，不预先批准任何 `1.3.0` 特性的最终设计。证据锚点：`#2062`、`#1999`、`#2022`。
- 非声明：本文不声称检查器已实现、已接入 CI、已通过评审或已获 Owner 批准；不声称 `1.3.0` 的任何特性已被采纳；不修改 `08-bmcp-protocol/schemas/*.json`、`crates/**`、`.github/**` 或既有 `check_*.py`。

## 1. 范围与判定对象

本检查器只回答一个问题：**Phase 1 协议基线 `1.2.17` 的 message_type 集合，在 schema、Rust dispatch 与 conformance 测试三处是否机械一致。**

判定对象固定为四个权威输入：

| 记号 | 含义 | 位置 |
|---|---|---|
| `S` | schema 顶层 branch 的主 discriminator 序列 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` 的 `/oneOf` |
| `D` | unified dispatch 的路由类型序列 | `crates/bmcp-protocol/src/lib.rs` 的 `UNIFIED_1_2_17_MESSAGE_TYPES` |
| `B` | validator branch 表序列 | `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` 的 `BRANCHES` |
| `T` | 按 schema branch 遍历的 conformance 测试集合 | `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs` |

`S`、`D`、`B` 是类型集合，`T` 是覆盖证明。检查器不把生成文件中的字符串数量直接等同于 parity，也不把全仓 32 个 schema 的并集当作 `1.2.17` 的应实现集合。

## 2. 三方对照表

### 2.1 第一层：unified `1.2.17` 的 11 个类型

差异类型取值仅限 `PARITY` / `MISSING_IMPL` / `MISSING_TEST` / `EXTRA_IN_IMPL`。

| message_type | schema 有 | Rust 实现有 | conformance 测试有 | 差异类型 |
|---|---|---|---|---|
| `COC_RECOVERY_CUTOFF_BATCH` | 有 | 有 | 有 | PARITY |
| `PARTICIPANT_SET_RECONCILIATION` | 有 | 有 | 有 | PARITY |
| `OWNER_LOCAL_PENDING_GATE` | 有 | 有 | 有 | PARITY |
| `OWNER_LOCAL_GATE_RELEASE` | 有 | 有 | 有 | PARITY |
| `RECOVERY_EPOCH_COMPLETED` | 有 | 有 | 有 | PARITY |
| `JF10_PREPARE_INTENT_REGISTERED` | 有 | 有 | 有 | PARITY |
| `JF10_PREPARED_PARTICIPANT_REGISTERED` | 有 | 有 | 有 | PARITY |
| `JF10_I_TERMINAL_DECISION_OBSERVED` | 有 | 有 | 有 | PARITY |
| `JF10_STORAGE_PARTICIPANT_RESOLVED` | 有 | 有 | 有 | PARITY |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | 有 | 有 | 有 | PARITY |
| `C_PROVIDER_OUTCOME_RECORDED` | 有 | 有 | 有 | PARITY |
| **合计** | **11** | **11** | **11** | **11 × PARITY** |

分类计数：

| 差异类型 | 数量 | 含义 |
|---|---:|---|
| `PARITY` | 11 | `S`、`D`、`B` 三处同序同集，且被 `T` 遍历覆盖 |
| `MISSING_IMPL` | 0 | schema 声明但 unified dispatch 未路由 |
| `MISSING_TEST` | 0 | schema branch 未被按 branch 遍历的测试覆盖 |
| `EXTRA_IN_IMPL` | 0 | unified dispatch 含 schema 未声明的类型 |

顺序判据：`S`、`D`、`B` 三者逐位相同（`oneOf` 索引 0..10 对常量索引 0..10 对 `BRANCHES` 索引 0..10）。本表是 base `91c1645bfc` 的实测结果，不是检查器的硬编码预期值；检查器必须每次重新读取四个权威输入。

### 2.2 第二层：全仓 22 个 unique message_type

全仓 `08-bmcp-protocol/schemas/*.json` 共 32 个文件，其中 31 个含有限的 `message_type` 约束，去重后 22 个值（与 `protocol-index.md` 的 22 行一致）。判定原则：

1. 全仓 schema 声明面与 unified `1.2.17` dispatch 面是两个不同集合，不得互相强制。
2. 不得把 legacy dispatch arm 计入 unified 集合。
3. `$defs` 内嵌结构的 `message_type` 不是顶层信封判别值。
4. 旧版 applied-ack schema 的声明不自动构成 unified `1.2.17` 的 dispatch 义务。

| message_type | 声明 schema 文件 | dispatch 归属 | 是否 Phase 1 阻塞 | 处置分类 |
|---|---|---|---|---|
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `bmcp.applied-delivery-evidence-1.0.0.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `COC_PARTICIPANT_MANIFEST` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `OWNER_ADMISSION_ENTRY` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `OWNER_GATE_RELEASE_ATTESTATION` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `RECOVERY_CUTOFF_BATCH` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `RECOVERY_JOIN_PROOF` | `bmcp.recovery-join-1.0.0..1.0.2.schema.json` | legacy arm | 否 | LEGACY_DISPATCH_PRESENT |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`、`bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | 无 | 否 | ACCEPTED_NO_DISPATCH |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | 同上两个 applied-ack schema | 无 | 否 | ACCEPTED_NO_DISPATCH |
| `Storage.PreparedParticipantReceipt` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | 无 | 否 | NON_ENVELOPE_DEFINITION |
| `Storage.StorageResolutionProof` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | 无 | 否 | NON_ENVELOPE_DEFINITION |
| 其余 11 个（见 2.1） | `bmcp.coc-jf10-unified-1.2.17.schema.json` | unified_1_2_17 | 是（必须保持 PARITY） | PARITY |

分类计数：`PARITY` 11、`LEGACY_DISPATCH_PRESENT` 7、`ACCEPTED_NO_DISPATCH` 2、`NON_ENVELOPE_DEFINITION` 2，合计 22。

第一层的四类差异计数（`PARITY` / `MISSING_IMPL` / `MISSING_TEST` / `EXTRA_IN_IMPL`）为 **11 / 0 / 0 / 0**。第二层的 11 个非 unified 类型不参与该四类计数；它们进入例外白名单（见 3.8），白名单命中不等于 `MISSING_IMPL`。

## 3. 检查器规格

### 3.1 定位与不变量

| 项目 | 定义 |
|---|---|
| 文件 | `crates/bmcp-protocol/tools/check_schema_dispatch_parity.py` |
| 类型 | 只读审计脚本，Python 3 标准库，无第三方依赖，无网络 |
| 默认目标 | `S`、`D`、`B`、`T` 四个 `1.2.17` 权威输入 |
| 副作用 | 无；不写文件，不改 schema，不接 CI |
| 输出 | 结构化计数 + 差异清单 + 退出码 |

检查器必须分离三个概念：`SCHEMA_DECLARED`（schema 声明了什么）、`RUST_DISPATCHED`（dispatch 入口实际把什么类型送入 unified validator）、`CONFORMANCE_COVERED`（测试是否对每个 branch 执行了约束验证）。

### 3.2 schema 侧读取规则

唯一 Phase 1 schema 输入：`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`。

| 项目 | JSON Pointer |
|---|---|
| 顶层 branch 集合 | `/oneOf` |
| 第 `n` 个 branch 的主 discriminator | `/oneOf/{n}/allOf/1/properties/message_type/const` |
| 条件守卫（非 branch） | `/oneOf/10/allOf/9/if/properties/message_type/const` |

读取算法：读顶层 `oneOf` → 要求为数组 → 要求分支数等于 `len(S)` → 逐 branch 取 `allOf[1].properties.message_type.const` → 保留原始顺序 → 校验主 discriminator 唯一且为非空字符串 → 把额外条件守卫中的 `const` 单独记录，不并入判别集合。

第 12 处 `const` 的处置：`C_PROVIDER_OUTCOME_RECORDED` 同时出现在 `/oneOf/10/allOf/1/...`（主）与 `/oneOf/10/allOf/9/if/...`（条件守卫）。计数口径必须区分：

| 计数口径 | 数量 |
|---|---:|
| 全部 `message_type.const` 出现次数（全仓 32 文件） | 255 |
| 全仓 `message_type.enum` 出现次数 | 0 |
| unified schema `oneOf` branch 数 | 11 |
| 主 discriminator 数 | 11 |
| 去重后 unified 类型数 | 11 |
| 条件守卫额外 `const` | 1 |

禁止：对整份 JSON 文本数 `"const"`；对所有 `message_type.const` 直接计数；把条件守卫的 `const` 当成第 12 个 branch；用全仓 22 个类型替代 unified 11 个类型。条件守卫里的 discriminator 必须等于所属 branch 的主 discriminator；出现无法解释的第三个值 → 退出码 2，不得静默忽略。

### 3.3 Rust 侧三层读取

| 层级 | 文件 | 符号 | 用途 |
|---|---|---|---|
| A：dispatch 权威 | `crates/bmcp-protocol/src/lib.rs` | `pub const UNIFIED_1_2_17_MESSAGE_TYPES: &[&str]` | 判定 `D` |
| B：validator 权威 | `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` | `pub static BRANCHES: &[BranchSpec]` | 判定 `B` |
| C：生成物静态一致性 | 同上，`message_type: "..."` 字面量 | — | 生成表与 `B` 顺序一致性 |

必须选 `D` 而非 `B` 作为 dispatch 判据，因为 `lib.rs` 的路由是 `if UNIFIED_1_2_17_MESSAGE_TYPES.contains(&message_type)` 先命中 unified validator、未命中再进 `match message_type` 的 7 个 legacy arm、再未命中返回错误。若有人只改 `BRANCHES`，validator 内部定义会变，但 dispatch 路由边界不会自动跟随；只比 `B` 会漏掉这一类漂移。同理不能只解析生成文件：生成文件可能过期，且它不决定路由。

抽取方式：对 `lib.rs` 用锚定正则 `pub const UNIFIED_1_2_17_MESSAGE_TYPES\s*:\s*&\[&str\]\s*=\s*&\[(.*?)\];`（跨行，`re.S`）取常量体后提取字符串字面量；对生成文件用 `message_type\s*:\s*"([^"]+)"`。两处都必须先断言签名存在，签名不存在 → 退出码 2（结构变化，不可判定），不是 1。

### 3.4 测试侧覆盖判定

禁止用 grep 类型名判定覆盖：`unified_1_2_17_conformance.rs` 里没有 11 个类型的字符串字面量，它从 schema 反向取 `branch["allOf"][1]["properties"]["message_type"]["const"]`。判定口径是"存在按 schema `oneOf` 遍历、且断言可失败的测试"，具体为下列 5 个必须同时存在：

| 测试函数 | 覆盖职责 |
|---|---|
| `generated_table_matches_schema_for_all_branches` | `S` 与 `B` 双向差集 + 逐 branch 字段比较（`envelope_required` 顺序、`branch_required`、`declared`、`envelope_consts`、`enums`、`conditionals`） |
| `minimum_schema_fixtures_validate_and_report_all_conditionals` | 每 branch 的最小 fixture 与 conditional 计数 |
| `discriminator_only_payload_fails_on_first_envelope_requirement` | 每 branch 的首个 envelope 必需字段 |
| `deleting_payload_digest_fails_for_every_branch` | 每 branch 的 `payload_digest` 必需性 |
| `deleting_each_required_field_fails_for_every_branch` | 每 branch 的逐字段必需性 |

覆盖判定：`|T| = 5`，且每个测试满足——以 schema `oneOf` 为遍历来源、不硬编码 11 个类型名、遍历真实 branch、对每 branch 执行断言、断言失败可使测试失败。仅"函数名存在"不构成覆盖；函数体被掏空后同名函数仍然通过 grep。检查器对函数体的识别能力有限：若无法静态确认遍历结构，返回 2 而不是假定有效。

附加校验：`unified_1_2_17_schema_drift.rs` 的 `embedded_schema_matches_source_schema` 与 `message_type_constant_matches_generated_branch_table` 必须都存在。`unified_1_2_17_wire_fixtures.rs` 当前 2 个测试、覆盖 5 个类型字面量，不作为 11 类型全覆盖的替代判据。

### 3.5 判据

| 判据 | 强制 | 失败条件 |
|---|---|---|
| `set(S) == set(D)` | 是 | 任一方向有差集 → `MISSING_IMPL` / `EXTRA_IN_IMPL` |
| `set(S) == set(B)` | 是 | 任一方向有差集 → validator 漂移 |
| `set(D) == set(B)` | 是 | 任一方向有差集 → 生成表与 dispatch 漂移 |
| `S == D == B`（含顺序） | 是 | 任一位置不同 |
| 三侧无重复项 | 是 | 任一集合出现重复 discriminator |
| 条件守卫去重 | 是 | 额外 `const` 被计为独立 branch |
| schema JSON 可解析 | 是 | 解析失败或结构不符约定 → 退出码 2 |

顺序必须作为判据，理由：`S`、`D`、`B` 当前逐位一致；`BRANCHES` 是生成物，其顺序承载与 schema 的对应关系；只比集合无法发现 branch 重排，而重排会让生成表的 `SchemaNode` 引用错位。

### 3.6 生成物一致性

两种一致性必须分开：

- 嵌入 schema 与源 schema：`unified_1_2_17.rs` 通过 `include_str!`（`unified_1_2_17_schema_drift.rs` 中的 `SOURCE_SCHEMA`）与生成 `specs::SCHEMA_JSON` 比较，判据是 **JSON 解析后结构等值**（数组顺序必须一致，对象键顺序与空白不计）。字节哈希不能替代：生成器重跑后注释或格式化变化会产生合法字节差异。
- 生成表与源 schema：`BRANCHES` 的 `message_type` 序列必须与 `S` 同序；字段级一致性由 `generated_table_matches_schema_for_all_branches` 承担，检查器只做静态确认（生成标记存在、`pub static BRANCHES` 存在、11 条字面量同序）。

### 3.7 退出码语义

| 退出码 | 名称 | 语义 |
|---:|---|---|
| 0 | PASS | 全部 Phase 1 判据成立：三方各 11、集合相等、顺序相等、无重复、5 个 branch 遍历测试与 2 个 drift 测试存在且结构可识别、嵌入 schema JSON 等值、白名单边界校验通过 |
| 1 | FAIL | 输入已成功解析，但存在确定性不一致：新增/缺失类型、`BRANCHES` 缺 branch、顺序漂移、重复 discriminator、覆盖测试消失、嵌入 schema 不等值、条件守卫 discriminator 与主 discriminator 不一致 |
| 2 | INDETERMINATE | 无法可靠判定：schema 缺失或不可读、JSON 不可解析、`oneOf`/`allOf[1]` 路径结构变化、常量签名不可识别、`BRANCHES` 结构不可识别、测试函数体无法静态确认遍历结构、白名单条目的 schema 归属无法确认、检查器自身遇到未支持的结构 |

禁止把"无法判定"折成 1，也禁止折成 0。已确认某 branch 不存在 → 1；无法读取 schema → 2；已确认常量少一项 → 1；常量无法解析 → 2。

### 3.8 例外白名单

白名单必须显式、封闭、按条授权，每条给可审计依据：

| 类型 | 不进 unified dispatch 的理由 | 依据 |
|---|---|---|
| `I_JF10_TERMINAL_DECISION_OBSERVED` | 只属于 applied-ack 1.1.0 / 1.1.1 schema，不属于 unified `1.2.17` 的 11 个顶层 branch | `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`、`bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | 同上 | 同上 |
| `Storage.PreparedParticipantReceipt` | `$defs` 内嵌结构的 `message_type`，不是顶层信封判别值 | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` |
| `Storage.StorageResolutionProof` | 同上 | 同上 |

白名单约束：不能扩大 `1.2.17` 的类型集合；不能抵消 unified branch 的缺失；不能用通配符；不能只按名称判断，必须同时核对声明文件与 JSON 结构位置；归属无法确认 → 退出码 2；新增例外必须引用协议决策，不能由检查器自行批准。`C-DEC-008` / `C-DEC-009` 只界定阶段边界，不是任意类型缺失的豁免依据。

## 4. 可执行检查清单（手工，命令级）

### 4.1 环境约束

工作目录为仓库根。允许 `python`、`python -X utf8`、`Select-String`、`git`。禁止 WSL、`bash.exe`、Linux 路径。除 4.3 明确标注的临时副本反向验证外，全部只读。

### 4.2 只读检查

检查 1：Python 与标准库。

```powershell
python --version
python -X utf8 -c "import json,re,pathlib,sys; print('stdlib=OK'); print('python='+sys.version.split()[0])"
```

期望：`Python 3.x`、`stdlib=OK`。

检查 2：关键文件存在。

```powershell
$files = @(
  "08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json",
  "crates/bmcp-protocol/src/lib.rs",
  "crates/bmcp-protocol/src/unified_1_2_17.rs",
  "crates/bmcp-protocol/src/unified_1_2_17_specs.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_wire_fixtures.rs"
)
foreach ($f in $files) { "{0} : {1}" -f $f,(Test-Path $f) }
```

期望：7 行全 `True`。任一为 `False` → 退出码 2。

检查 3：schema 主 discriminator 与计数。

```powershell
@'
import json
from pathlib import Path
p = Path("08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json")
d = json.loads(p.read_text(encoding="utf-8"))
types = [b["allOf"][1]["properties"]["message_type"]["const"] for b in d["oneOf"]]
for i, v in enumerate(types): print(i, v)
print("BRANCH_COUNT =", len(d["oneOf"]))
print("PRIMARY_CONST_COUNT =", len(types))
print("UNIQUE_TYPE_COUNT =", len(set(types)))
print("DUPLICATES =", sorted({x for x in types if types.count(x) > 1}))
print("EXPECTED =", len(types) == len(set(types)) == len(d["oneOf"]) == 11)
'@ | python -X utf8 -
```

期望：`BRANCH_COUNT = 11`、`PRIMARY_CONST_COUNT = 11`、`UNIQUE_TYPE_COUNT = 11`、`DUPLICATES = []`、`EXPECTED = True`。

检查 4：全仓 32 个 schema 的 `message_type` 分布（发现性核验，不替代检查 3）。

```powershell
@'
import json
from pathlib import Path
files = sorted(Path("08-bmcp-protocol/schemas").glob("*.json"))
values, finite, errors, consts, enums = set(), 0, [], 0, 0
def walk(n):
    global consts, enums
    out = []
    if isinstance(n, dict):
        m = n.get("message_type")
        if isinstance(m, dict):
            if "const" in m: consts += 1
            if isinstance(m.get("enum"), list): enums += 1; out.extend(m["enum"])
            if isinstance(m.get("const"), str): out.append(m["const"])
        for v in n.values(): out.extend(walk(v))
    elif isinstance(n, list):
        for v in n: out.extend(walk(v))
    return out
for p in files:
    try:
        v = [x for x in walk(json.loads(p.read_text(encoding="utf-8"))) if isinstance(x, str)]
        if v: finite += 1; values.update(v)
    except Exception as e:
        errors.append((str(p), str(e)))
print("FILES =", len(files))
print("FILES_WITH_FINITE_MESSAGE_TYPE =", finite)
print("UNIQUE_MESSAGE_TYPES =", len(values))
print("CONST_OCCURRENCES =", consts)
print("ENUM_OCCURRENCES =", enums)
print("PARSE_ERRORS =", len(errors))
'@ | python -X utf8 -
```

期望：`FILES = 32`、`FILES_WITH_FINITE_MESSAGE_TYPE = 31`、`UNIQUE_MESSAGE_TYPES = 22`、`CONST_OCCURRENCES = 255`、`ENUM_OCCURRENCES = 0`、`PARSE_ERRORS = 0`。

检查 5：dispatch 常量与 wire 版本常量存在。

```powershell
Select-String -Path "crates/bmcp-protocol/src/lib.rs" -Pattern "UNIFIED_1_2_17_MESSAGE_TYPES|BMCP_WIRE_SCHEMA_VERSION"
```

期望：两个符号各至少一处命中；`BMCP_WIRE_SCHEMA_VERSION` 当前值为 `"1.3.0"`（不构成本检查器失败，见 5.2）。

检查 6：`D` 的提取与计数。

```powershell
@'
import re
from pathlib import Path
s = Path("crates/bmcp-protocol/src/lib.rs").read_text(encoding="utf-8")
m = re.search(r"pub const UNIFIED_1_2_17_MESSAGE_TYPES\s*:\s*&\[&str\]\s*=\s*&\[(.*?)\];", s, re.S)
assert m, "constant signature not found"
values = re.findall(r'"([^"]+)"', m.group(1))
for i, x in enumerate(values): print(i, x)
print("DISPATCH_COUNT =", len(values))
print("UNIQUE_DISPATCH_COUNT =", len(set(values)))
print("DUPLICATES =", sorted({x for x in values if values.count(x) > 1}))
'@ | python -X utf8 -
```

期望：`DISPATCH_COUNT = 11`、`UNIQUE_DISPATCH_COUNT = 11`、`DUPLICATES = []`，且 0..10 的打印顺序与检查 3 完全一致。

检查 7：生成标记与 `BRANCHES`。

```powershell
Select-String -Path "crates/bmcp-protocol/src/unified_1_2_17_specs.rs" -Pattern "@generated by|pub static BRANCHES|message_type:"
```

期望：三处均命中；`message_type:` 共 11 条。

检查 8：`B` 的提取与计数。

```powershell
@'
import re
from pathlib import Path
s = Path("crates/bmcp-protocol/src/unified_1_2_17_specs.rs").read_text(encoding="utf-8")
assert "@generated by" in s and "pub static BRANCHES" in s
values = re.findall(r'message_type\s*:\s*"([^"]+)"', s)
print("BRANCH_MESSAGE_TYPE_COUNT =", len(values))
print("UNIQUE_BRANCH_TYPE_COUNT =", len(set(values)))
print("DUPLICATES =", sorted({x for x in values if values.count(x) > 1}))
'@ | python -X utf8 -
```

期望：`BRANCH_MESSAGE_TYPE_COUNT = 11`、`UNIQUE_BRANCH_TYPE_COUNT = 11`、`DUPLICATES = []`。

检查 9：5 个 branch 遍历测试存在。

```powershell
$tests = @(
  "generated_table_matches_schema_for_all_branches",
  "minimum_schema_fixtures_validate_and_report_all_conditionals",
  "discriminator_only_payload_fails_on_first_envelope_requirement",
  "deleting_payload_digest_fails_for_every_branch",
  "deleting_each_required_field_fails_for_every_branch"
)
foreach ($t in $tests) {
  $r = Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs" -Pattern "fn $t"
  "{0} : {1}" -f $t,(($null -ne $r) -and ($r.Count -eq 1))
}
```

期望：5 行全 `True`。注意：本检查只证明函数名与唯一性，不证明函数体断言仍在；函数体确认见 6.2 的 CAL-23。

检查 10：drift 测试存在。

```powershell
$tests = @("embedded_schema_matches_source_schema","message_type_constant_matches_generated_branch_table")
foreach ($t in $tests) {
  $r = Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs" -Pattern "fn $t"
  "{0} : {1}" -f $t,($null -ne $r)
}
```

期望：2 行全 `True`。

检查 11：定向测试名（不计入 `T`）。

```powershell
Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs" -Pattern "one_of_three_release_type_enum_is_enforced|one_of_ten_owner_authority_const_is_enforced|one_of_ten_origin_received_at_is_required|one_of_ten_not_invoked_forbids_provider_receipt|branch_eight_committed_requires_publication_receipt|branch_eight_committed_forbids_non_publication_proof|branch_seven_commit_won_requires_receipt_consumption_proof"
```

期望：7 个名字全部命中。

检查 12：测试数量。

```powershell
@'
import re
from pathlib import Path
for name in ["crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs",
             "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs",
             "crates/bmcp-protocol/tests/unified_1_2_17_wire_fixtures.rs"]:
    s = Path(name).read_text(encoding="utf-8")
    print(name, "TEST_COUNT =", len(re.findall(r"#\s*\[\s*test\s*\]", s)))
'@ | python -X utf8 -
```

期望：`conformance.rs = 24`、`schema_drift.rs = 2`、`wire_fixtures.rs = 2`。

检查 13：运行时验证（可选，需 Rust 工具链）。

```powershell
cargo test -p bmcp-protocol --test unified_1_2_17_conformance
cargo test -p bmcp-protocol --test unified_1_2_17_schema_drift
```

期望：`24 passed; 0 failed` 与 `2 passed; 0 failed`。本项是运行时证据，不替代 4.2 的静态判定。

检查 14：生成器行为（只读核对，不执行写入）。

```powershell
Select-String -Path "crates/bmcp-protocol/tools/gen_branch_specs.py" -Pattern "SCHEMA =|OUT =|rustfmt|wrote %s|def main"
```

期望：`SCHEMA` 指向 `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`；`OUT` 指向 `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`；存在 `rustfmt --edition 2021` 且 `check=True`；成功时打印 `wrote ... bytes, N branches ...`；无 `--check` / dry-run 参数。**不要在仓库里运行它**（会重写生成文件）。

### 4.3 反向验证（只在临时副本上）

检查 15：建立临时副本。

```powershell
$tmp = Join-Path $env:TEMP "bmcp-parity-redteam"
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
New-Item -ItemType Directory -Path $tmp | Out-Null
Copy-Item "08-bmcp-protocol" "$tmp/08-bmcp-protocol" -Recurse
Copy-Item "crates/bmcp-protocol" "$tmp/crates/bmcp-protocol" -Recurse
Write-Output "TEMP_ROOT=$tmp"
```

期望：副本建立成功；仓库 `git status --short` 不变。

检查 16：破坏 schema（临时副本）。把 `/oneOf/0/allOf/1/properties/message_type/const` 改为 `REDTEAM_SCHEMA_ONLY`，不动 Rust。

```powershell
python -X utf8 crates/bmcp-protocol/tools/check_schema_dispatch_parity.py --root $tmp
```

期望：退出码 1，差异清单出现 schema 侧 `REDTEAM_SCHEMA_ONLY` 与 `MISSING_IMPL`，且原 `COC_RECOVERY_CUTOFF_BATCH` 被报为 `EXTRA_IN_IMPL`。返回 0 说明检查器失效。

检查 17：删除一条 `BRANCHES`（临时副本，保留 10 条）。期望退出码 1，报告 `Schema=11 / Dispatch=11 / BRANCHES=10` 与 `set(S) - set(B)` 的一项。

检查 18：制造重复（临时副本，用已有类型替换另一条，总数仍 11、唯一 10）。期望 `DISPATCH_COUNT = 11`、`UNIQUE_DISPATCH_COUNT = 10`、`DUPLICATES = 1`、退出码 1。本步证明检查器不靠数量相等判成功。

检查 19：破坏 JSON（临时副本删一个结构符号）。期望 `SCHEMA_PARSE = ERROR`、退出码 2；返回 1 即判据错位。

检查 20：清理。

```powershell
Remove-Item $tmp -Recurse -Force
git status --short
```

期望：临时目录删除；`git status --short` 与执行前一致；schema、crate 源码、测试文件均未被修改。

## 5. `1.3.0` 隔离

### 5.1 契约

固定版本输入 + 显式前向声明 + 默认不启用前向校验。禁止"扫描全仓全部 schema → 汇总全部 message_type → 强制全部进入 unified dispatch"，该做法必然混淆协议版本、schema 家族与嵌套结构。

### 5.2 三个陷阱

陷阱一：`crates/bmcp-protocol/src/lib.rs` 已有 `pub const BMCP_WIRE_SCHEMA_VERSION: &str = "1.3.0";`，但 `08-bmcp-protocol/schemas/` 下没有任何 `1.3.0` schema 文件。该常量不得作为 Phase 1 schema 选择依据；检查器必须分别报告 `phase1_protocol_baseline = 1.2.17`、`rust_wire_schema_version = 1.3.0`、`phase1_schema_file = bmcp.coc-jf10-unified-1.2.17.schema.json`、`phase2_schema_present = false`，且该差异不导致失败、不被静默丢弃。

陷阱二：`crates/bmcp-protocol/Cargo.toml` 的 `version = "0.1.0"` 是 crate 发布版本，与协议版本无关。禁止按 Cargo 版本选择 schema、推导 branch 集合或推导阶段归属。

陷阱三：未来出现 `bmcp.coc-jf10-unified-1.3.0.schema.json` 时，Phase 1 行为不变：1.3.0 新增、删除、重排 branch 均不改变 `1.2.17` 的判定结果与退出码。

### 5.3 前向声明与开关

前向声明独立成文件（不在 Phase 1 输入集内）：`crates/bmcp-protocol/tools/schema-parity-forward-declarations.json`。字段职责：Phase 2 schema 版本、Phase 2 类型清单、类型来源 schema 文件、对应 `DECIDED` 依据、声明状态。

开关 `--allow-forward`，默认 `false`：

| 参数 | 默认 | 语义 |
|---|---|---|
| `--allow-forward` | false | 是否额外校验前向声明清单 |

关闭时只读 `1.2.17`，不要求前向声明文件存在，不扫描 Phase 2 类型，不把 Phase 2 差异计入 Phase 1 退出码。开启时额外校验：声明中的 schema 文件存在、声明类型确实来自该 schema、声明具备阶段归属依据、声明未覆盖或修改 Phase 1 结果。清单缺失且开关开启 → 2；声明与实存 schema 不符 → 1；清单不可解析 → 2。

### 5.4 不变式

`S(1.2.17) = D(1.2.17) = B(1.2.17)` 恒为 Phase 1 通过条件，Phase 2 声明不参与该等式。禁止：把 1.3.0 类型并入 1.2.17 允许集合；把 1.3.0 类型从缺失报告中静默删除；两版本集合并集后再比较；按 `BMCP_WIRE_SCHEMA_VERSION` 切换 Phase 1 schema 文件；用 `--allow-forward` 改变 Phase 1 的退出码判据。

## 6. `[待实测校准]` 清单

### 6.1 本次已实测（base `91c1645bfc`）

| ID | 项目 | 实测结果 |
|---|---|---|
| CAL-04 | unified schema `oneOf` 分支数 / 主 discriminator 数 / 去重类型数 | 11 / 11 / 11 |
| CAL-05 | 全仓 schema 文件数 / 含有限 message_type 的文件数 / 唯一类型数 | 32 / 31 / 22 |
| CAL-06 | `message_type.const` 全仓出现次数、`message_type.enum` 出现次数 | 255 / 0 |
| CAL-07 | `UNIFIED_1_2_17_MESSAGE_TYPES` 条数与顺序 | 11，与 `oneOf` 逐位一致 |
| CAL-08 | `BRANCHES` 条数与顺序 | 11，与 `oneOf` 逐位一致 |
| CAL-09 | conformance / drift / wire-fixtures 的 `#[test]` 数量 | 24 / 2 / 2 |
| CAL-10 | 7 个 legacy 类型的声明 schema 文件 | applied-delivery-evidence-1.0.0；recovery-cutoff-1.0.0..1.0.5；recovery-join-1.0.0..1.0.2 |
| CAL-11 | 4 个无 dispatch 类型的声明位置 | applied-ack 1.1.0 / 1.1.1（2 个）；storage-prepared-participant-proof-1.0.0 的 `$defs`（2 个） |
| CAL-12 | 生成器命令行、输出路径、rustfmt 依赖、是否有 check 模式 | 无参数直接运行；输出 `src/unified_1_2_17_specs.rs`；`subprocess.run(["rustfmt","--edition","2021",OUT], check=True)`；无 check/dry-run 模式 |
| CAL-13 | `protocol-index.md` 的 message_type 行数 | 22，与全仓唯一集合一致 |
| CAL-14 | `BMCP_WIRE_SCHEMA_VERSION` 当前值与 1.3.0 schema 文件是否存在 | `"1.3.0"` / 不存在 |
| CAL-15 | `crates/bmcp-protocol/Cargo.toml` 的 package version | `0.1.0` |

### 6.2 仍待实测

| ID | 项目 | 需要确认 |
|---|---|---|
| CAL-16 | 5 个 branch 遍历测试的函数体是否仍含真实遍历与可失败断言 | 逐函数确认，不靠函数名 |
| CAL-17 | `generated_table_matches_schema_for_all_branches` 的双向差集断言是否仍为双向 | 只查单向包含即为退化 |
| CAL-18 | 逐 branch 字段比较的字段清单是否仍为 7 类 | 缺项即为退化 |
| CAL-19 | `BRANCHES` 内是否存在其它 `message_type` 字段（如嵌套结构） | 排除过度计数 |
| CAL-20 | dispatch 入口是否还有其它路径能进入 unified validator | 只比常量不足以保证路由边界完整 |
| CAL-21 | 生成器同输入重复生成是否字节确定（含 rustfmt 版本影响） | 决定能否用字节比较做漂移检测；默认仍用 JSON 等值 |
| CAL-22 | 既有 `check_*.py` / `check_protocol_index.py` 与本文判据的重叠面 | 只读审查，避免重复实现；不修改既有脚本 |
| CAL-23 | 三个测试文件是否受 feature flag / 条件编译影响 | 确认实际执行覆盖范围 |
| CAL-24 | `cargo test` 在当前工具链下的退出码与耗时 | 检查 13 的基线数值 |
| CAL-25 | 检查器自身结构变化时的 2 判定是否覆盖全部不可判定路径 | 逐一对照 3.7 表 |

在 CAL-16 至 CAL-20 未完成前，检查器只能发布为"结构统计 + 集合/顺序判定"的草案，不得声称已完成覆盖有效性判定。

## 7. 结论

Phase 1 `1.2.17` 面当前是 `S`/`D`/`B`/`T` 四方 11/11/11/11、同序、无重复，四类差异计数为 `11 / 0 / 0 / 0`：**当前 schema 与实现在 `1.2.17` 上已经 parity，缺口是没有机械门把它钉住**。检查器的价值不在发现现有差异，而在于让"只改 schema"、"只改生成表"、"掏空遍历测试"这三种漂移在无 Rust 工具链的评审路径上也能被判成 1，且结构不可识别时判成 2 而不是放过。
