---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompts - AID-2026-911

All three prompts below were dispatched verbatim from this file's sections to one ChatGPT conversation
(`6b0ef7b0-080c-83e8-b969-9f8672daf261`, account `acct10`, local relay `127.0.0.1:7000`). Replies were landed
verbatim into the repository; the operator session only copied content, ran the workspace commands, and
pushed.

## Prompt 1 - rebuild the e2e_vs_01 delivery assertion

```text
你是 Rust 代码作者。只做一件事：给出一处 `old -> new` 的断言替换片段。不要解释、不要给建议、不要给多个方案，只给一个代码块。

# 仓库事实（已实测，不要质疑、不要改写）

文件：`crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`（609 行，Rust 集成测试）。

当前 168-184 行原文（逐字）：

```rust
    let mut adapter = InMemoryContextDeliveryAdapter::default();
    assert_eq!(
        adapter
            .apply(
                "session-vs-01",
                DeliveryPayload::from_snapshot(&snapshot).expect("payload"),
            )
            .expect("deliver snapshot"),
        ApplyOutcome::Applied
    );
    assert_eq!(
        adapter
            .applied_snapshot("session-vs-01")
            .expect("applied snapshot")
            .version(),
        1
    );
```

相关 API 实测签名：

- `DeliveryPayload::from_snapshot(&ContextSnapshot) -> Result<DeliveryPayload, _>`
- `DeliveryPayload::content(&self) -> &str`
- `InMemoryContextDeliveryAdapter::apply(&mut self, session_id: &str, payload: DeliveryPayload) -> Result<ApplyOutcome, _>`（payload 按值传入，会被移动）
- `InMemoryContextDeliveryAdapter::applied_snapshot(&self, session_id: &str) -> Option<&ContextSnapshot>`
- `ContextSnapshot::version(&self) -> u64`
- `ContextSnapshot::serialize(&self) -> Result<String, ContextError>`
- 同文件顶部已 `use` 了 `ApplyOutcome, ContextDeliveryAdapter, DeliveryPayload, InMemoryContextDeliveryAdapter`，并使用 `serde_json` 之外的现有依赖；不新增 use 之外的依赖。

# 缺陷

上面前一条断言把 `version() == 1` 当成"交付成功"的证据，这是假绿：版本号相等不能证明交付给 adapter 的内容与 `snapshot` 序列化后的内容等价。要把它升级成**内容等价断言**：交付载荷的字节必须等于该会话快照序列化后的字节。

# 硬约束

1. 只改这段断言区域；`fn e2e_vs_01_*` 的四个函数名一个都不许改。
2. 净增行数 ≤ 12 行（含为保存载荷字节而引入的绑定）。
3. 锚点唯一：替换块必须只在 168-184 行出现一次。
4. 不改 `crates/*/src/`，不引入新依赖，不改 import 行。
5. `version() == 1` 的断言与 `ApplyOutcome::Applied` 的断言可以保留（不是必须）。
6. 必须能在 Rust 2021 下编译通过：注意 `apply` 会按值消费 payload，`content()` 返回 `&str`，`serialize()` 返回 `Result<String, _>`。

# 输出格式（严格遵守）

只输出一个 ```rust 代码块，内容就是替换后的完整代码段（即 old 块的新版本），不要输出 old 块、不要 diff 标记、不要行号。
```

## Prompt 2 - reject the tautological assertion, require the applied-payload check

```text
﻿方案退回。你给的断言是恒真的：`DeliveryPayload::from_snapshot` 的实现就是 `content = snapshot.serialize()?`，所以 `payload.content() == snapshot.serialize()` 只是在测库自己抄自己，adapter 存什么都照样绿——假绿没被消灭。

补充实测事实（推翻你的假设）：

- `InMemoryContextDeliveryAdapter::applied_snapshot(&self, session_id: &str) -> Option<&DeliveryPayload>`，返回的是 **`&DeliveryPayload`，不是 `&ContextSnapshot`**。
- `DeliveryPayload::content(&self) -> &str`（即取回 adapter 里**实际存下来的**内容）。
- 因此要证明"内容真的被交付并留存"，必须断言 **adapter 里存下的内容** 与 **源快照序列化结果** 字节相等，而不是断言 payload 与 snapshot 相等。

重出一条，仍然只给一个 ```rust 代码块，替换 168-184 行整段，净增 ≤12 行，四个 `fn e2e_vs_01_*` 名字不动：

要求：
1. `apply(...)` 之后（`ApplyOutcome::Applied` 断言保留），从 `adapter.applied_snapshot("session-vs-01")` 取回实际存下的载荷，断言其 `content().as_bytes()` 与 `snapshot.serialize().expect(...)` 的字节完全相等。
2. 断言失败信息要能说明"交付内容与源快照不一致"，可带 `{}`/`{:?}` 插值。
3. `version() == 1` 那条可以删掉或保留，但不能是唯一的 applied 断言。
4. 不引入新 import，不改 src。
```

## Prompt 3 - pull request body

```text
你是一位严格的仓库审查者。请产出一份 **GitHub Pull Request 正文**（Markdown 原文，不要代码围栏包裹整篇，不要前言后语）。只输出正文。

# 事实（全部实测，不得改写数字）

仓库：`oahcom/AiMemoryBrainArchitecture`
分支：`feat/applied-delivery-evidence-conformance` → `main`
head commit：`ec458746353cab47fe9bb81ef24604aa576b3e30`

变更（2 个文件，全在 `crates/*/tests/`，`crates/*/src/` 零改动）：

1. 新增 `crates/bmcp-protocol/tests/applied_delivery_evidence_conformance.rs`（529 行，9 个 `#[test]`）：
   - 断言 schema 工件 `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` 的 `additionalProperties: false` 封闭性；
   - 断言 `required` 恰好 47 项，并**逐项删除**每个必填字段验证必失败、且失败信息里带该字段名；
   - 三组 enum（`evidence_kind` 4 值 / `evidence_tier` 3 值 / `managed_region_coverage` 4 值）正反例，两个 `const`（`schema_artifact_revision`、`message_type`）正反例；
   - 两轴不混：`schema_artifact_revision` 的 const 与"不得声明 `schema_version`"分别断言，`schema_version` 作为未声明属性必须被拒；
   - 两条 `allOf` 条件规则各自的正反例（TIER_1 ⇒ coverage 必须 COMPLETE；FINAL_REQUEST_SUBMITTED ⇒ 必须带 submission_monotonic_sequence）。
2. 修改 `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs`（+8/−3，四个 `fn e2e_vs_01_*` 函数名不变）：
   - 原先只断言 `adapter.applied_snapshot("session-vs-01").version() == 1`，版本号相等不能证明交付内容正确，是假绿；
   - 改为从 adapter 取回**实际存下的载荷**，断言其 `content().as_bytes()` 与 `snapshot.serialize()` 的字节完全相等，并在断言消息里写明"delivered content must equal the source snapshot serialization"。

验证（本机 Windows，rustc 1.100.0，WinLibs mingw 16.2.0，`CC=gcc`，worktree `D:\code\.tmp-land3\wt`）：

- `cargo test -p bmcp-protocol --test applied_delivery_evidence_conformance` → `9 passed; 0 failed; 0 ignored`，exit 0
- `cargo test -p brain-cli --test e2e_vs_01_vertical_slice` → `4 passed; 0 failed; 0 ignored`，exit 0
- `cargo test --workspace --no-fail-fast` → **76 个 suite，964 passed，0 failed，0 ignored**，exit 0
- `cargo clippy -p bmcp-protocol -p brain-cli --all-targets -- -D warnings` → exit 0
- `cargo fmt --all --check` → 空 diff，exit 0

# 必须在正文里写准的三条边界（写错会被打回）

1. **这些测试测的是 main 上已经存在的 schema 工件**（`bmcp.applied-delivery-evidence-1.0.0.schema.json` 已在 main），不是拿实现去对齐一份未宣告的规范，也不是"凭实现升级状态"。必须显式写这一句。
2. **不得声称 1.2.17 已 canonical / 已定稿**。事实是：#2062 的 1.2.17 自述为 `CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION`，`protocol-index.md:114` 写的是 `canonical current version: NOT DECLARED`。正文只能描述"对既有 schema 工件的封闭性与必填面做 conformance 测试"。
3. Blocking surface 必须列明：本轮**只**做这两个测试文件；`Base branch health`、`Required context drift`、`Claim authority drift`、`Repository hygiene` 这些 base 分支既有债务**不在本 PR 范围内、不追**；本 PR 不开第二个 PR。

# 正文必须包含的结构（顺序照此）

1. 四个字段行（逐行，原样）：
   - `Work Item ID: __AID__`
   - `Related issue(s): NONE`
   - `AI-assisted work: YES`
   - `Session evidence reference(s): 14-ai-development/work-items/__AID__/session-evidence.md`
2. `## What changed`（写变更与动机，含"假绿"的说明）
3. `## Scope boundary`（第 1、2 条边界）
4. per-issue 表，表头**必须逐字**为：`| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`，表体一行：`| NONE | N/A | N/A |`
5. `## Blocking surface`（第 3 条边界 + 明说没有阻塞项在本 PR 内）
6. `## Anti-pattern self-check`，逐条给"本 PR 如何避免"，四条缺一不可：
   - ①不可达分支：测试里没有永不执行的分支，9 个用例全部实际运行且各自独立断言
   - ②错误被翻译成预期内状态：必填缺失/枚举越界/未声明属性一律断言 `is_err()` 并校验错误文本含字段名，不把失败当通过
   - ③判定读缓存快照：e2e 断言读的是 adapter 实际存下的载荷，不是构建期的中间值
   - ④实现违反自己声明的契约：断言对象是 schema 文件本身（`additionalProperties:false`、47 项 required、两条 allOf），实现漂移会直接变红
7. `## Verification`（把上面五条命令与真实数字列成表或列表）

风格：简洁、可核对、不吹。中文。
```

