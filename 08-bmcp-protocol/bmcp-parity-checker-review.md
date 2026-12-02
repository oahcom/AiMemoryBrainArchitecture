---
document_metadata:
  domain: protocol
  steward: "Architecture Governance"
  role: review-report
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
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Findings are measured on 2026-12-02 against feat/m20-bmcp-parity-checker at 7a0417189e, on copies under the temporary directory; the truth sources were not modified. No second party re-ran the cases."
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

# BMCP message_type parity 检查器审查（`scripts/check_bmcp_message_type_parity.py`）

**审查对象：** `feat/m20-bmcp-parity-checker` @ `7a0417189e`，唯一新增文件 `scripts/check_bmcp_message_type_parity.py`（1733 行 / 50,605 字节）。
**审查方式：** 全文静态审读 + 在临时副本上实跑 6 个对抗构造（真值源零改动）+ 一次独立外部评审（材料为脚本全文与设计文档全文；会话 `6b0fea9b-59b0-83ee-b8a7-75093ede4597`）。
**审查日期：** 2026-12-02。

## 结论

**有真缺陷：3 条「应报错却报绿」的漏检路径已复现。** 其中 2 条落在任务指定的 5 个方向上（注释掉的常量、`#[cfg(test)]` 同名数组），第 3 条是同一类词法盲区的另一面（块注释包住整个 `BranchSpec`）。

作为只读辅助检查器可用；作为 CI 强制门禁暂不可用——`exit 0` 目前不能证明「生产 dispatch、validator 表、conformance 覆盖」三者真实一致。

| 项目 | 结果 |
|---|---|
| 正向（真值源） | `EXIT=0`，`S/D/B = 11/11/11`，`T = 5/5`，`Same ordering: YES` |
| 指定 5 例 | 2 绿（漏报）/ 3 红（符合期望） |
| 附加 1 例 | 1 绿（漏报） |
| 建议 | 修 1 行可关掉第 1 条；第 2、3 条需去注释与「唯一声明」判据 |

## §A 提取边界与误判形态

按风险排序。行号对应 1733 行原文。

| # | 位置 | 输入形态 | 实际行为 | 方向 |
|---:|---|---|---|---|
| A1 | `extract_dispatch` 447-460 | 数组里某条被 `//` 注释掉 | 注释只用于 `residual` 语法校验；`findall` 取的是**未去注释**的 `match.group(1)`，被注释的字面量照样进 `D` | 该红报绿 |
| A2 | `extract_dispatch` 437 | 同文件存在第二个同名声明（`#[cfg(test)]` / 另一作用域） | `DISPATCH_SIGNATURE.search` 取**第一个**文本匹配，不识别 `cfg`、模块与可达性 | 该红报绿 |
| A3 | `extract_branches` 490、507 | 注释块里包着一个完整 `BranchSpec { message_type: "..." }` | `BRANCH_MESSAGE_TYPE.finditer` 扫原始 `body`；`branch_spec_count` 也数注释里的 `BranchSpec {`，两边一起虚增、计数校验互相抵消 | 该红报绿 |
| A4 | `inspect_conformance_test` 918-919 | 测试用 `schema["oneOf"]` 直接遍历，循环体为空 | `direct_one_of_iteration` 分支直接把函数级 `has_assertion` 当 `branch_assertion`，不提取循环体 | 该红报绿（当前 5 个测试未走该分支，属潜在） |
| A5 | `compare_sequences` 1168-1300 | S/D/B 同步删一项且顺序一致 | 全脚本没有任何「基线必须 11 项」的断言；同步缩减后仍 PASS | 该红报绿 |
| A6 | 904-910 | 循环体 `assert!(true && x)` / `assert_eq!(x, x)` | `assertion_only_true` 只 `fullmatch` 整个循环体恰为 `assert!(true)` 的极窄形态 | 该红报绿 |
| A7 | 964-999 | token 藏在字符串字面量里 | `remove_rust_comments` 保留字符串内容，`required_tokens` 与 `has_assertion` 都是子串/正则命中，`let _ = "minimal_object payload_digest error_for_missing";` 即可满足 §B5 的 token 要求 | 该红报绿 |
| A8 | 592-684 | 同名测试函数在文件更早处出现 | `find_test_function` 返回第一个匹配，不校验重复定义 | 该红报绿 |
| A9 | 517-590、686-749 | 合法 Rust 原始字符串 `r#"..."#`、字符字面量 `'{'` | 手写扫描器只认普通字符串；`{` / `]` 会被当结构符号 | 报红（2）而实际一致 |
| A10 | 1490-1518 | 任一 `IndeterminateError` | `run()` 在第一个错误处终止，JSON 里 `S/D/B/T` 是空数组/空字典 | 调用方误读为「零项」而不是「不可判定」 |
| A11 | 1312-1320 | `--allow-forward` | 该 flag 要求的 `08-bmcp-protocol/schema-parity-forward-declarations.json` 在 `7a0417189e` 与 `origin/main` 都不存在，跑必得 `exit 2` | 死路径（见 §C） |

`exit_code` 优先级本身正确：`ERROR` 置 2 后 `FAIL` 不再下调。问题不在优先级，在「判定输入」被词法盲区污染。

## §B 对抗构造：实跑结果

副本位于 `%TEMP%\opencode\pr_rev\cases2\`，每个 case 是 `base` 的完整拷贝，只改一个文件；`scripts/check_bmcp_message_type_parity.py` 在所有副本中逐字节未改（SHA-256 `7FC0EC68…5DD1F2`）。

| 例 | 构造 | 期望 | 实跑 | 一致？ |
|---|---:|---|---|---|
| B1 | `lib.rs` 的 `UNIFIED_1_2_17_MESSAGE_TYPES` 中 `"C_PROVIDER_OUTCOME_RECORDED",` 改成 `// "C_PROVIDER_OUTCOME_RECORDED",` | 1 / `MISSING_IMPL` | **0**，`D=11` 且该类型仍在 `D` 里 | 否（漏报） |
| B2 | 在真实常量前插入 `#[cfg(test)]` 的 11 项同名常量，生产数组删掉最后一项（10 项） | 2（或确定性 1） | **0**，`D=11`（读到了测试副本） | 否（漏报） |
| B3 | schema `/oneOf/0/allOf/1/properties/message_type` 去掉 `const`，改成 `$ref` + `$defs` | 2 / `INDETERMINATE` | **2**，`/oneOf/0/allOf/1/properties/message_type/const is missing.` | 是 |
| B4 | `lib.rs` 数组里把 `"C_PROVIDER_OUTCOME_RECORDED",` 复制一份 | 1 / `DUPLICATE_MESSAGE_TYPES` | **1**，`DUPLICATE_MESSAGE_TYPES` + `ORDER_DRIFT`（`D=12`） | 是 |
| B5 | `unified_1_2_17_conformance.rs` 的 `deleting_payload_digest_fails_for_every_branch` 保留 `for branch in branches(&schema) {`，循环体清空 | 2 / `CONFORMANCE_TEST_UNRECOGNIZABLE` | **2**，四项检查同时失败 | 是 |
| B6（附加） | `unified_1_2_17_specs.rs` 用 `/* */` 把第 11 个 `BranchSpec` 整块包住 | 1（`B` 少一项） | **0**，`B=11` | 否（漏报） |

B1、B2、B6 的 `run_output.txt` 与 `--json` 输出都在各自 case 目录下；B1 的 `D` 明确含被注释的类型，B2 的生产数组只有 10 项，B6 的 `B` 明确含被注释的 branch。

一个补充事实：外部评审在只读源码时判定 B1「能检测」，理由是「抽取前删掉了 `//` 注释」。实跑否定该判断——注释只用于 residual 校验，不用于 `findall`。这说明这条边界靠读代码容易看反，必须实跑。

## §C YAGNI：可删代码与行数

| 代码块 | 行 | 判断 |
|---|---:|---|
| `check_forward_declarations` 1312-1446 + `find_schema_message_type` 1448-1488 + `FORWARD_RELATIVE_PATH` 67-70 + `--allow-forward` 1692-1699 + `result` 字段 1541 | **约 190** | 高置信可删。所依赖的 forward 声明文件在 `7a0417189e` 与 `origin/main` 均不存在，flag 只能产出 `exit 2`；Phase 2 前向声明也不属于 Phase 1 parity 闭环 |
| 三个手写扫描器：`extract_rust_array_body` 517-590、`find_test_function` 592-684、`remove_rust_comments` 686-749 | 231 → 约 70 | 可收敛。三份状态机重复维护同一套「字符串/转义/行注释/块注释」逻辑，且三份都不认原始字符串；合成一个带 `skip_comments` 模式的扫描器约省 **150** 行，同时消掉 A9 的三处成因 |
| `print_text_report` 1561-1663 | **103** | 条件可删。若消费方是 CI（只读 `--json`），默认输出 JSON、删掉文本排版；若要人读 stdin 报告则保留 |
| `if len(self.tests) != 5` 1052-1055 | 4 | 死判断：`tests` 字典由 5 个名字填满，长度恒为 5 |
| `check_phase2_presence` 1302-1310 | 9 | 保留（9 行换一条真实信号，划算） |

**合计：高置信约 190 行；结构收敛约 150 行；若要纯 JSON 再减 103 行。** 相对 1733 行约 10%–25%。

不建议删的：三态退出码、`check_duplicates`、S/D/B 顺序比较、`check_embedded_schema` 的结构等值——这些是本脚本唯一「确定性」的部分。

## §D 与 `08-bmcp-protocol/scripts/check_protocol_index.py` 的职责重叠

`check_protocol_index.py`（291 行）做的是**仓库级**对账：扫 `schemas/*.json` 全部 32 个文件、按属性名 `message_type` 递归收 `const`/`enum`、去重得到 22 个类型，再与 `protocol-index.md` 的表格行做双向差集与路径存在性校验，失败只返回 1。它是 `gates.yml` 里已接线的门禁。

本检查器做的是**版本级**对账：固定 `bmcp.coc-jf10-unified-1.2.17.schema.json`，按 `/oneOf/{n}/allOf/1/properties/message_type/const` 精确取值，只认 11 项，并与 `lib.rs` 常量、`BRANCHES` 生成表、5 个测试结构比对，失败分 1/2。

重叠只有约 20–30 行：读 JSON、非空字符串校验、重复值统计、诊断结构。

- **不可合并**：22 是仓库级聚合口径，11 是 Phase 1 权威口径，把 22 当基线会直接抹掉 legacy 与 `$defs` 的边界；索引表是文档，`D`/`B` 是代码，前者不能当后者的权威。
- **不可复用其抽取器**：`check_protocol_index.py` 的递归扫描会把条件守卫、`$defs`、非信封结构一并收进来，正好是本检查器用 JSON Pointer 严格限定要排除的东西。复用它等于放宽判定。
- **可以共享的只有无业务语义的 30 行辅助**，但当前只有两个消费者、发布节奏不同，抽公共模块反而把两道门绑在一起——建议**现在不抽**，等第三个消费者出现再说。

结论：职责边界正确，保持两个独立入口；重叠不构成合并理由。

## 缺陷与最小修法（只描述，不给补丁）

1. **`extract_dispatch` 对注释掉的条目计数（A1，已复现）**
   最小修法：把 `RUST_STRING.findall(match.group(1))` 改为对已去 `//` 注释的 `body` 求值，让「用于 residual 校验的文本」与「用于取值的文本」是同一份。

2. **同名声明只认第一个文本匹配（A2，已复现）**
   最小修法：统计 `DISPATCH_SIGNATURE` 的匹配数，不等于 1 就报 `exit 2`；或检查匹配位置前 200 字符内是否出现 `#[cfg(`，出现即判「声明不可达/不可判定」。

3. **`extract_branches` 在原始 `body` 上正则（A3，已复现）**
   最小修法：取出 `body` 后先过一次去注释，再做 `BRANCH_MESSAGE_TYPE` 与 `BranchSpec {` 计数；两者必须都在去注释后的文本上统计。

4. **`direct_one_of_iteration` 绕过循环体断言（A4）**
   最小修法：删掉该分支的特例，让所有识别路径统一走「提取循环体 → 循环体内必须存在可失败断言」；`elif` 分支目前是唯一的弱化口子。

5. **没有基线长度判据（A5）**
   最小修法：加一条「`len(S) == len(D) == len(B) == 11`，否则 `exit 1`」；11 与 `PHASE1_PROTOCOL_BASELINE` 同级放在文件头常量区，注明来源是设计文档而非本脚本的观测值。

6. **token 可被字符串满足（A7）**
   最小修法：`required_tokens` 与 `has_assertion` 改在「去注释且去字符串内容」的文本上判定；现有 `remove_rust_comments` 保留字符串是刻意的，不能直接改，需要一个只用于 token 匹配的变体。

## 复现方式

```
副本根：%TEMP%\opencode\pr_rev\cases2\{B1..B6}
每例：cd <case>; python scripts\check_bmcp_message_type_parity.py
真值源：C:\Users\...\Temp\opencode\parity（= feat/m20-bmcp-parity-checker @ 7a0417189e，审查期间未改动）
```

`base` 副本与 worktree 的 `scripts/`、`crates/bmcp-protocol/src/lib.rs` SHA-256 一致，可确认副本起点未漂移。
