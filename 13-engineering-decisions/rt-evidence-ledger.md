---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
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

# RT-01–RT-20 证据台账（M20-RT-LEDGER-UPDATE）

## 1. 本台账的边界

本文件只记录 RT-01–RT-20 对照 V3 冻结契约的测试、静态源码、注册器和 CI 实测证据，以及由这些证据支持的独立覆盖判定。本文件不修改门禁定义、不修改 `scripts/ci/rt_contract.json` 或 `scripts/ci/rt_gates.json`，也不替代 V3 契约原文。

规范性依据：

- `13-engineering-decisions/architecture-freeze-v3-contract.md`：§3（3.1–3.7）、§4（RT-01–RT-20）、附录 A（BR-01–BR-07）及附录 B（NT-01–NT-10）。
- RT-01–RT-20 对应的 Umbrella Issues：#1865–#1874。
- 本次审查基线：`40afc35eb83761aa0f64dac893198bb064542a49`。

本轮只采用两档判定。它们描述的是**证据对 V3 冻结契约的实际覆盖程度**，不是机器注册器的状态，也不等同于 workflow 的成功状态。

| 判定 | 含义 |
|---|---|
| `PROVEN` | 在本次审查基线上，已有可定位的测试或静态证据，并有实际执行记录；现有证据覆盖该 RT 对应的 V3 冻结要求。不得仅凭注册、编译成功或 CI job 绿灯判为 `PROVEN`。 |
| `PARTIAL` | 已有部分可核验的测试、静态证据或执行记录，但至少一个 V3 要求仍有明确缺口、注册/执行不完整，或关键边界尚未验证。每个缺口必须单独记录、说明补证方式并归属 Umbrella Issue。 |

### 1.1 与旧四档判定的关系

旧版台账使用 `PROVEN`、`PARTIAL`、`NO-TEST-EXISTS`、`PENDING` 四档。本次 Issue #2620 的审查统一收敛为 `PROVEN` / `PARTIAL`：

- 旧 `NO-TEST-EXISTS` 不再作为独立档位。若对应要求没有测试或其他可接受证据，应归入 `PARTIAL`，并明确写出“无测试/无证据”的具体子要求。
- 旧 `PENDING` 不再作为独立档位。若测试存在但未执行、无法执行，或执行结果无法证明要求，应归入 `PARTIAL`，并记录未执行原因或未验证边界。
- 旧 `PROVEN` 只有在本轮重新核验后仍满足完整覆盖要求时，才可保留为 `PROVEN`。
- 执行报告 `PASSED`、`coverage_complete=true`、CI workflow 成功和本文件的 `PROVEN` 是不同概念，必须分别记录，不得互相替代。
- `UNVERIFIED` 是注册器或执行报告中的状态，不是本文件的第三种判定档位。若注册器为 `UNVERIFIED`，但其他精确 SHA 的测试源码和实际执行证据足以证明完整覆盖，本文件可以独立判为 `PROVEN`；必须同时保留注册器状态及其原因。

### 1.2 保鲜规则（防腐烂）

本台账是绑定精确 commit 的证据快照，不是持续事实。任何后续变更都必须能判断它是否过期。

1. **精确 SHA 绑定**：每条 `Last verified` 必须写完整 40 位 commit SHA，且必须等于本条证据实际核验的基线。不得使用短 SHA、`main`、`HEAD`、日期或“最近”等替代值。本台账历史 M20 审查基线为 `40afc35eb83761aa0f64dac893198bb064542a49`（仅对应 Issue #2620 源码覆盖审查快照，不代表后续 PR 的实时门禁运行）。
2. **同 PR 刷新**：任何 PR 触及本台账引用的实现、测试、注册器、检查脚本或 workflow 时，必须在同一 PR 中刷新受影响的证据、判定和 `Last verified`；若 PR 仅移除 `rt_gates.json` 伪状态字段而未改动 `crates/**` 或 RT 测试目标（如 PR #2974），严禁伪造未生成的新 Run ID 或覆写历史审查 SHA，须明确以当前 `head` 的实时 `check_rt_gates.py --run` 及 `rt-gates-report.json` 实测为准。
3. **路径触及失效规则**：某条证据的 `Last verified` 之后，只要其引用路径发生变更，该条证据就必须重新核验；不得因为测试函数名未变而假定测试语义未变，也不得以历史基线 `40afc35eb83761aa0f64dac893198bb064542a49` 的旧报告替代当前 PR `head` 的实时门禁实测。
4. **提交数量阈值**：作为额外保鲜告警，统计每条 `Last verified` 之后触及其引用路径的提交数。达到或超过 10 个提交时，该条标记为需要刷新；该阈值是告警，不替代路径变更检查，也不自动证明证据失效。
5. **注册器差异保留**：`rt_contract.json`、`rt_gates.json`、检查脚本、workflow 与本台账的独立判定必须分开记录。若它们之间存在状态或覆盖差异，必须保留差异及根因，不得通过修改台账文字将差异抹平。
6. **失败与跳过不可折算为通过**：测试返回 0 但执行了 0 个测试、过滤掉目标测试、benchmark 场景 `SKIPPED`、只编译未执行，均不得作为对应行为已通过的证据。
7. **复核范围**：刷新时必须重新核验 V3 对应条款、实际测试断言、真实执行命令及输出、注册器选择的测试目标，以及适用的 CI workflow。对并发、跨租户、物理落盘、跨进程和时序边界，不得用单元测试或静态符号存在性替代端到端证据。

## 2. 审查基线与实测执行证据

### 2.1 本次审查基线

- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 精确基线 SHA：`40afc35eb83761aa0f64dac893198bb064542a49`
- GitHub MCP：已按上述 SHA 读取 V3 冻结契约、中文与英文既有台账、`scripts/ci/rt_contract.json`、`scripts/ci/check_rt_contract.py`、`scripts/ci/rt_gates.json`、`scripts/ci/check_rt_gates.py` 及 RT-01–RT-20 指定测试源码。
- 远程执行节点：`vm-43-ubuntu`。
- 独立 worktree：`/tmp/rt2620-audit-40afc35`。
- worktree 基线：历史 Issue #2620 审查时 `git rev-parse HEAD` 返回 `40afc35eb83761aa0f64dac893198bb064542a49` 且工作树干净；该历史基线与后续 PR #2974 在当前 `head` 上执行的实时门禁验证 Run 严格区分。
- 工具链：VM 提供 Python 3 与 Cargo；Cargo 位于 `/home/ubuntu/.cargo/bin`。为避免改动仓库及污染工作目录，执行时将 `TMPDIR` 指向 `/var/tmp/rt2620-tmp`，将 `CARGO_TARGET_DIR` 指向 `/var/tmp/rt2620-cargo-target`。
- 本轮执行没有修改仓库实现、测试、注册器或 workflow 文件。

### 2.2 `check_rt_contract.py`：严格注册器结果

执行命令：

```bash
python -X utf8 scripts/ci/check_rt_contract.py --jobs 2 --timeout 1800
```

退出码：`2`。

关键输出摘要：

```text
RT CONTRACT SUMMARY: pass=3 fail=0 unverified=17
EXITCODE=2
```

该结果是 `check_rt_contract.py` 自身注册策略的结果，不是独立审查矩阵的最终判定。

检查器的核心政策是：静态注册的 command 必须实际执行成功，预期 assertion marker 必须出现，且 gate 的 `coverage_complete=true`，才可记为注册器 `PASS`。空 command、marker 缺失或 `coverage_complete=false` 均不能记为注册器 `PASS`。因此：

- `3 PASS / 17 UNVERIFIED` 不等于只有三条 RT 有测试。
- `UNVERIFIED` 不自动等于本台账的 `PARTIAL`；仍需检查其他测试入口、真实测试源码和执行记录。
- 反过来，独立测试执行成功也不能自动修正注册器中的 command、marker 或 `coverage_complete`。

本次 `check_rt_contract.py` 的三个注册器 PASS 是 RT-12、RT-13、RT-19；RT-02 的预期 marker 未出现，具体原因见本文件后续 RT-02 详细小节。

### 2.3 `check_rt_gates.py --run`：第二套注册器实测

执行命令：

```bash
python scripts/ci/check_rt_gates.py --run --report /var/tmp/rt2620-gates-report-final.json
```

退出码：`0`。

关键原始输出：

```text
RT SUMMARY: passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0
RT gate evaluation: PASS (passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0; 20/20 recorded runs)
```

上述历史实测报告绑定的审查基线 `commit_sha` 为（仅属 Issue #2620 历史快照，不代表 PR #2974 当前 `head` 的实时 CI Run）：

```text
40afc35eb83761aa0f64dac893198bb064542a49
```

这仅证明历史审查基线 `40afc35eb83761aa0f64dac893198bb064542a49` 上 `rt_gates.json` 登记的 20 个测试目标均产生了成功执行记录，不代表每个目标覆盖了 V3 对应 RT 的全部子要求；测试函数选择、断言内容和未覆盖的契约边界仍按源码逐项审查。

按 §1.2 口径，PR #2974 不伪造未生成的新 Run ID，也不以 `40afc35eb83761aa0f64dac893198bb064542a49` 历史快照冒充当前验证：`rt_gates.json` 已删除每条的 `status` 与 `evidence_run_url`，注册器不再保存第二种真值。任何当前 PR 或分支的实时门禁状态均以 `check_rt_gates.py --run` 实时输出及其 `rt-gates-report.json` artifact 实测为准（GitHub Actions `pull_request` 工作流检出合成合并提交 `refs/pull/<n>/merge` 并记录其 `commit_sha`，直推/本地运行记录当前 `HEAD`）；本文件、注册器注释或任何历史记录都不能把红判成绿。

特别说明：

- RT-03、RT-14、RT-18 在 `rt_contract.json` 中没有可执行 command，但在 `rt_gates.json` 中有测试目标，并由本次 `check_rt_gates.py --run` 执行。
- RT-20 在 `rt_contract.json` 中有 command；其 command 所执行的 crate graph 测试与 NT-10 runtime 压力场景不是同一覆盖范围。
- `rt-gates-report.json` 的 `20/20` 是注册目标执行结果，不是本台账的 `20/20 PROVEN`。
- 本文件正文里引用的 `rt_gates.json:NN-MM` 行号是删除 `status` / `evidence_run_url` 之前的位置；删除后每个 gate 块向上偏移，行号仅作历史定位，判定以 gate `id` 为准。

### 2.4 RT-06 / RT-07 专用测试的独立实测

RT-06 专用测试文件执行命令：

```bash
cargo test --offline --manifest-path crates/bmcp-server/Cargo.toml --test rt_06_permission_epoch_invalidation -- --nocapture
```

结果：

```text
test result: ok. 4 passed; 0 failed; 0 ignored
```

RT-07 专用测试文件执行命令：

```bash
cargo test --offline --manifest-path crates/memory-runtime/Cargo.toml --test rt_07_watermark_conversion -- --nocapture
```

结果：

```text
test result: ok. 8 passed; 0 failed; 0 ignored
```

这两组结果证明专用测试文件在本次基线上可执行且测试通过。但 `rt_gates.json` 的实际目标/函数选择没有覆盖这两个专用文件中的全部测试，因此本台账将 RT-06、RT-07 保留为 `PARTIAL`：缺口在注册与 CI 执行完整性，而不是将已通过的专用测试误写为失败。

### 2.5 NT-10 `brain-bench` 专项实测

执行命令：

```bash
cargo bench --offline -p brain-bench --bench nt10 -- --test
```

退出码：`0`。

但 benchmark 明确报告以下三个场景被跳过，不能把命令退出码 0 解释为 NT-10 全部场景通过：

```text
SKIPPED nt10/long_read_transaction_wal: unsupported before Criterion measurement:
SqliteMemoryStorage does not expose a read transaction handle, connection accessor, or WAL/checkpoint metrics

SKIPPED nt10/t2_physical_cleanup_latency: unsupported before Criterion measurement:
No production physical-cleanup job, completion receipt, or reclamation watermark is exposed

SKIPPED nt10/crash_recovery: unsupported before Criterion measurement:
No supported crash-injection harness or interrupted-transaction recovery fixture is available
```

上述三个场景分别缺少可用的长读事务/WAL 测量接口、生产物理清理完成证据，以及 crash injection / interrupted-transaction recovery fixture。它们是 RT-20 当前保留缺口的直接执行证据。

### 2.6 base SHA `40afc35eb83761aa0f64dac893198bb064542a49` 的 GitHub Actions 状态

以下 GitHub Actions workflow run 均绑定审查基线 base SHA `40afc35eb83761aa0f64dac893198bb064542a49`，触发事件均为 `push`。结果如下：

| Workflow / 检查 | Run ID | 结果 | 说明 |
|---|---:|---|---|
| Architecture Gates | `47555737605` | `success` | `rt-gates`、`public-api-snapshot`、`crate-layering` 三个 job 成功 |
| Rust Phase 1 Workspace Tests | `47555737640` | `success` | `rust-workspace-test` job 成功 |
| Brain Bench CI | `47512048117` | `success` | workflow 成功；其 `bench.yml` 执行范围不等于 NT-10 三个已跳过场景的覆盖 |
| Repository hygiene | `47555737756` | `failure` | base SHA 上该 workflow 失败 |
| Architecture document management gate | `47512048466` | `failure` | GOV-DOC-002 metadata job 失败 |

因此，本节所列 base SHA 的 CI 不应概括为“全绿”。Architecture Gates、Rust Phase 1 和 Brain Bench 三项成功；Repository hygiene 与 GOV-DOC-002 metadata 检查失败。本节只描述 base SHA 的 CI 状态；PR head 的 CI 状态不在本节，见 PR #2845。不得将 base SHA 的 workflow run 与 PR head 的 check-run 结论混用。上述 workflow 状态只描述对应 CI 检查，不替代各 RT 的契约覆盖判定。

## 3. RT-01–RT-20 汇总判定

本节只给出汇总，不在此展开单条 RT 的详细证据、子要求、缺口和补测步骤。详细内容按 RT-01–RT-10、RT-11–RT-20 分别列于后续章节。

“注册器状态”同时列出两套注册器，避免把不同执行入口的状态混为一谈：

- `contract`：`scripts/ci/rt_contract.json` 经 `check_rt_contract.py` 得出的状态。
- `gates`：`check_rt_gates.py --run` 对 `scripts/ci/rt_gates.json` 的实时判定，由 `rt-gates-report.json` artifact（含 `commit_sha`）记录；注册器自身不再保存状态字段。
- `PASSED`（来自实时 `check_rt_gates.py --run` 及其 `rt-gates-report.json` 输出报告，非 `rt_gates.json` 静态字段）/ `PASS` / `UNVERIFIED` 均是门禁或注册器自身状态，不是本台账 verdict。

| gate | verdict | 缺口数 | umbrella | 注册器状态 |
|---|---|---:|---|---|
| RT-01 | `PARTIAL` | 2 | #1867 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-02 | `PARTIAL` | 2 | #1867 | contract: `UNVERIFIED`（expected marker 未观察到）；gates: `PASSED` |
| RT-03 | `PROVEN` | 0 | #1867 | contract: `UNVERIFIED`（command 为空）；gates: `PASSED` |
| RT-04 | `PROVEN` | 0 | #1866 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-05 | `PROVEN` | 0 | #1866 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-06 | `PARTIAL` | 1 | #1872 | contract: `UNVERIFIED`；gates: `PASSED`（专用 4/4 测试另行实跑） |
| RT-07 | `PARTIAL` | 1 | #1869 | contract: `UNVERIFIED`；gates: `PASSED`（专用 8/8 测试另行实跑） |
| RT-08 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-09 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-10 | `PARTIAL` | 1 | #1870 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-11 | `PROVEN` | 0 | #1870 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-12 | `PROVEN` | 0 | #1867 | contract: `PASS`；gates: `PASSED` |
| RT-13 | `PROVEN` | 0 | #1867 | contract: `PASS`；gates: `PASSED` |
| RT-14 | `PROVEN` | 0 | #1867 | contract: `UNVERIFIED`（command 为空）；gates: `PASSED` |
| RT-15 | `PROVEN` | 0 | #1872 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-16 | `PROVEN` | 0 | #1872 | contract: `UNVERIFIED`；gates: `PASSED` |
| RT-17 | `PROVEN` | 0 | #1869 | contract: `UNVERIFIED`（`unverified_reason` 已过期）；gates: `PASSED` |
| RT-18 | `PARTIAL` | 2 | #1873 | contract: `UNVERIFIED`（command 为空）；gates: `PASSED` |
| RT-19 | `PROVEN` | 0 | #1868 | contract: `PASS`；gates: `PASSED` |
| RT-20 | `PARTIAL` | 4 | #1874 | contract: `UNVERIFIED`（`coverage_complete=false`）；gates: `PASSED` |

**本轮独立判定计数：`PROVEN=13`，`PARTIAL=7`。** 注册器结果与独立判定不一致的 gate 必须保留双重状态，并在详细小节中说明具体原因；不得通过将注册器绿灯直接等同于契约完整覆盖来消除差异。

#### RT-01 — 单一 SQLite UoW、七个 Ports 与完整回滚

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1、§3.2 / BR-01、BR-07 / NT-01、NT-06、NT-10
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test uow_atomicity uow_atomicity_rolls_back_fence_and_index_together -- --exact --nocapture`
- gates_target：`scripts/ci/rt_gates.json:31-43`；目标 `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`，该条未配置 `case_names`，按目标测试文件记录；contract 的命令则单独选择 `uow_atomicity` 中一个精确测试。
- actual_test_files：
  - `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`
  - `crates/memory-event-store-sqlite/tests/rt_01_single_uow.rs`
  - `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
- actual_test_functions：
  - `five_steps_land_in_one_commit_cursor`（`rt_01_single_uow.rs:264`）
  - `second_begin_inside_the_uow_returns_explicit_error`（`:382`）
  - `failure_at_index_invalidation_rolls_every_table_back`（`:420`）
  - `independent_connection_write_probe_is_rejected_as_busy`（`:495`）
  - `port_writes_are_gated_on_the_uow_handle`（`:537`）
  - `gid_decisions_land_on_the_callers_transaction`（`:569`）
  - `event_acceptance_and_compile_outbox_share_one_transaction`（event-store 文件 `:101`）
  - `identical_acceptance_and_outbox_replay_preserve_original_rows`（`:154`）
  - `missing_accepted_event_cannot_create_compile_outbox`（`:193`）
  - `acceptance_and_outbox_roll_back_together`（`:205`）
  - `active_write_tx_rejects_nested_transaction_control`（`:223`）
  - contract 精确测试：`uow_atomicity_rolls_back_fence_and_index_together`（`uow_atomicity.rs`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；存储事务步骤、事件/outbox 和 GID 分别有断言，但未证明七个 Ports 全部绑定同一事务 | `rt_01_single_uow.rs:264-380,537-602`；event-store `:101-222`；`uow_ports.rs:83-136` |
| 并发 | 已覆盖同一 UoW 打开期间第二次 begin 与独立连接写入被拒绝；未证明七个 Ports 的并发调用组合 | `rt_01_single_uow.rs:382-418,495-535` |
| 故障注入 | 已覆盖 index invalidation 步骤失败后事务状态整体回滚；事件/outbox 也有独立回滚测试 | `rt_01_single_uow.rs:420-493`；event-store `:205-222` |
| 跨租户 | N/A；本 RT 的核心验收对象是事务协调与 Port 绑定 | V3 `architecture-freeze-v3-contract.md:218-236` |
| 物理落盘 | 已覆盖 SQLite 表状态提交后独立连接读回，以及失败后快照一致 | `rt_01_single_uow.rs:264-380,420-493` |
| 跨进程 | N/A；现有断言验证独立连接，不等同于跨进程验收 | `rt_01_single_uow.rs:495-535` |
| 时序与 Epoch | 部分覆盖；提交游标与 fence cursor 对齐、锁等待有界，但未覆盖七个 Ports 共同事务下的 epoch 变化 | `rt_01_single_uow.rs:264-380,382-418` |

- gaps：
  - **RT-01-G1**
    - 缺失边界：七个正交 Ports 全部使用同一个 `ActiveWriteTx` 的端到端证明，尤其是 `AdmissionLedgerPort`。
    - 现有证据为何不足：V3 定义七个 Ports（`architecture-freeze-v3-contract.md:204-216`）；一般 Ports 使用 `&mut Tx`（`uow_ports.rs:83-136`），但 `AdmissionLedgerPort` 仍是临时接口形态，注释明确说明它通过 `with_immediate_tx` 和 adapter 的 `begin_immediate`/`commit` 作为过渡方案，尚未收敛为传入的 UoW tx（`admission.rs:208-224`）。现有存储测试仅对部分 Port 做了 `ActiveWriteTx` 类型约束（`rt_01_single_uow.rs:537-567`）。
    - 补测要求：新增一个集成测试，在单个 `SqliteUnitOfWork::begin_write()` 返回的 `ActiveWriteTx` 上依次调用 EventAcceptance、DAuthority、CanonicalCommit、CompileOutbox、AdmissionLedger、PublicationDecision、GidDecision 七个 Port；断言所有写入在同一个提交后同时可见，且无 Port 自行 begin/commit 或创建第二写连接。
  - **RT-01-G2**
    - 缺失边界：覆盖七个 Ports 全部写入路径的联合故障回滚。
    - 现有证据为何不足：当前 rollback 测试覆盖 D fence、projection、canonical mutation、index invalidation（`rt_01_single_uow.rs:420-493`），事件/outbox 则在另一测试中独立回滚（event-store `:205-222`）；两组证据没有在同一个事务中包含 AdmissionLedger 和 GID 等所有 Port 写入。
    - 补测要求：在 G1 的七 Port 集成测试中，分别在每个 Port 写入后注入一次失败；每次丢弃事务后，用新连接逐表对比事务前快照，断言七个 Port 的所有受影响表均无残留，游标、projection、outbox 和 admission/GID 状态全部回滚。
- registry_status：contract **UNVERIFIED**（命令存在，但 `coverage_complete=false`；其 `unverified_reason` 明确指出现有 rollback test 未证明七个 Ports 共享同一 `ActiveWriteTx`，见 `rt_contract.json:11-38`）；gates **PASSED**（`rt_gates.json:31-43`，只证明该 gate 记录的目标测试通过，不等价于七 Port 完整覆盖）。
- audit_reason：RT-01 的事务核心已有相当具体的实测证据：同一存储 UoW 内 fence、projection、canonical mutation 与 index watermark 使用同一提交游标；第二次 begin 和独立连接写入被拒绝；失败时存储快照恢复；事件/outbox 与 GID 也各自证明了调用方事务写入。但 V3 的规范对象是七个正交 Ports，而不是几组分离的事务测试。`AdmissionLedgerPort` 仍保留临时事务形态，且没有一个覆盖全部七个 Port 的统一成功与失败路径。因此不能把 gate 的 PASSED 提升为完整 PROVEN，保留 PARTIAL，缺口限定为七 Port 共同 tx 绑定与联合回滚两项。

#### RT-02 — FTS 写入必须由当前 D Authority 授权

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2、§3.3 / BR-01 / NT-05、NT-06
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt02_single_uow_fence rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected -- --exact --nocapture`
- gates_target：`scripts/ci/rt_gates.json:45-68`；目标包括 `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`、`uow_atomicity.rs`、`sc12_projection_fail_closed.rs`；选择的 case 为 `rt02_d_fence_advanced_in_same_tx_fails_closed`、`uow_atomicity_rolls_back_fence_and_index_together`、`uow_fts_write_path_requires_active_write_tx`、`rt02_stale_when_cursor_advances_without_generation_change`、`rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence`。
- actual_test_files：
  - `crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs`
  - `crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs`
  - `crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs`
  - `crates/memory-storage-sqlite/tests/uow_atomicity.rs`
  - `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs`
- actual_test_functions：
  - `rt02_d_fence_advanced_in_same_tx_fails_closed`（`rt02_single_uow_fence.rs:40`）
  - `rt02_gated_write_succeeds_and_is_searchable`（`rt_02_fts_authority.rs:61`）
  - `rt02_raw_fts_insert_bypass_is_visible_without_authority_gate`（同文件 `:94`）
  - gates 选择的另外三个函数：`uow_atomicity_rolls_back_fence_and_index_together`、`uow_fts_write_path_requires_active_write_tx`、`rt02_stale_when_cursor_advances_without_generation_change`、`rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence`（各自所在文件见 `gates_target`）。
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；验证同事务 fence 变化后 fail closed，也验证受控 FTS 写入，但 raw SQL 写入旁路也被实测观察到 | `rt02_single_uow_fence.rs:40`；`rt_02_fts_authority.rs:61-124` |
| 并发 | N/A；本 RT 核心是写入授权来源，不是并发竞态验收 | `rt_contract.json:41-68` |
| 故障注入 | 部分覆盖；存在 stale authority 与 rollback 相关 gate case，但 contract 目标未覆盖全部写入口 | `rt_gates.json:60-66` |
| 跨租户 | N/A；本 RT 的直接目标是 FTS 写入与 D Authority 的绑定 | `rt_contract.json:41-43` |
| 物理落盘 | 部分覆盖；FTS 搜索可观察受控写入及 raw insert 的索引结果，但未证明所有可调用写入口均受保护 | `rt_02_fts_authority.rs:61-124` |
| 跨进程 | N/A；现有目标未要求跨进程写入授权测试 | `rt_gates.json:45-68` |
| 时序与 Epoch | 已覆盖 fence 在同一事务中推进后拒绝旧状态的路径；未证明所有 FTS 写入路径均读取当前 D Authority | `rt02_single_uow_fence.rs:40`；`rt_gates.json:60-66` |

- gaps：
  - **RT-02-G1**
    - 缺失边界：所有可由生产调用方触达的 FTS 写入入口都必须受当前 D Authority 约束，且不能通过 Storage 本地投影或裸写接口绕过。
    - 现有证据为何不足：受控路径有 `rt02_gated_write_succeeds_and_is_searchable`，但 `rt_02_fts_authority.rs:94` 的 `rt02_raw_fts_insert_bypass_is_visible_without_authority_gate` 明确展示直接 raw FTS insert 不经过 authority gate。该测试本身没有证明生产 API 可触达此旁路，但也没有证明生产暴露面已将其封闭。
    - 补测要求：从生产可访问的公开 Storage/FTS API 枚举全部写入口；对每个入口分别构造无 fence、过期 fence、cursor 前进但 generation 不变三种状态，断言写入均 fail closed；同时加入 API 暴露面测试，证明生产调用方无法取得可绕过 authority gate 的 raw FTS 写能力。
  - **RT-02-G2**
    - 缺失边界：contract 精确测试选择器必须实际执行现有测试，而不是零测试通过。
    - 现有证据为何不足：contract 登记的函数名是 `rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected`（`rt_contract.json:44-55`），源码实际函数名是 `rt02_d_fence_advanced_in_same_tx_fails_closed`（`rt02_single_uow_fence.rs:40`）。按登记名称使用 `--exact` 时，执行输出为 `running 0 tests`、`1 filtered out`，退出码仍为 0，故退出码不能证明测试断言运行过。
    - 补测要求：将 contract 的测试名与源码实际函数名统一；运行后断言 stdout 中恰有目标测试 `... ok` 且 `running 1 test`，并增加 checker 负向测试：精确名称不存在时必须判定失败或 UNVERIFIED，不得以退出码 0 判 PASS。
- registry_status：contract **UNVERIFIED**（精确测试名不匹配，且 `coverage_complete=false`；`rt_contract.json:41-68`）；gates **PASSED**（`rt_gates.json:45-68`，记录了同名函数的正确 case 及其他补充 case）。
- audit_reason：RT-02 已有证据表明同事务内 D fence 推进会使旧状态 fail closed，也有受控 FTS 写入成功及搜索可见的测试。但 raw FTS insert 旁路测试揭示了一个必须明确封闭的写入边界；当前证据不足以推断该 raw 路径是否能被生产调用方触达。与此同时，contract 的 exact filter 名称错误，实测零测试仍以退出码 0 结束。两者分别是写入面覆盖不足与注册执行失真，故维持 PARTIAL，不能因 gates PASSED 将其升级为 PROVEN。

#### RT-03 — 并发 Forget、Read、Index 不得暴露已抑制数据

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2、§3.3、§3.6 / BR-01 / NT-01、NT-05、NT-06、NT-10
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:70-82`；目标 `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`，未配置 `case_names`，以目标文件整体作为 gate 记录。
- actual_test_files：
  - `crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs`
- actual_test_functions：
  - `concurrent_reader_never_observes_the_target_after_t1_returns`（`:183`）
  - `index_rebuild_racing_a_forget_never_resurrects_the_target`（`:299`）
  - `write_lock_wait_is_bounded_and_reported_without_partial_state`（`:383`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；T1 返回后读路径不可见、索引重建不复活目标、锁失败无部分状态 | `rt_03_concurrent_forget_read_index.rs:183-298,299-382,383-...` |
| 并发 | 已覆盖；并发 reader、Forget 与 index rebuild 竞态均有独立测试 | `rt_03_concurrent_forget_read_index.rs:183-382` |
| 故障注入 | N/A；本 RT 的已登记验收重点是并发交错与 fail-closed，而不是逐写入步骤注入异常 | `rt_gates.json:70-82` |
| 跨租户 | N/A；该测试文件的验收对象是 Forget/Read/Index 并发一致性 | `rt_contract.json:71-83` |
| 物理落盘 | 已覆盖；测试使用 SQLite fixture 并观察持久化状态与索引读回 | `rt_03_concurrent_forget_read_index.rs:49-150,183-382` |
| 跨进程 | N/A；现有测试验证并发线程/连接交错，不声明跨进程覆盖 | `rt_03_concurrent_forget_read_index.rs:177-298` |
| 时序与 Epoch | 已覆盖；以 T1 返回作为可见性边界，并检查写锁等待有界 | `rt_03_concurrent_forget_read_index.rs:183-298,383-...` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`，登记原因仍称没有完整并发集成测试；`rt_contract.json:71-83`）；gates **PASSED**（`rt_gates.json:70-82`，目标文件已登记为 fault-injection/integration 证据）。
- audit_reason：该 RT 的实测文件包含三条直接对应验收目标的测试：T1 返回后 reader 不再观察到目标、index rebuild 与 Forget 竞态不复活目标、写锁等待有界且不留下部分状态。测试范围与 V3 对并发 Forget/Read/Index fail-closed 的核心断言一致。contract 注册器仍未登记可执行命令，且其 `unverified_reason` 与实际存在的测试文件不一致；这是 registry 状态问题，不足以推翻已由 gate 记录并由测试源码支撑的行为证据。因此按既定矩阵判 PROVEN，同时保留 contract UNVERIFIED 的事实状态。

#### RT-04 — Authority Evidence 不得由外部构造或反序列化伪造

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2 / BR-02 / N/A
- umbrella_issues：#1866（Domain Model, Fact/Claim & Provenance Contracts）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:84-95`；目标 `crates/bmcp-server/tests/rt_04_evidence_construction.rs`，未配置 `case_names`，以目标文件整体作为 gate 记录。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_04_evidence_construction.rs`
- actual_test_functions：
  - `struct_literals_cannot_construct_either_evidence_type`（`:45`）
  - `untrusted_json_cannot_deserialize_evidence`（`:80`）
  - `no_unchecked_or_numeric_evidence_constructors_exist`（`:105`）
  - `the_two_same_named_forget_fence_evidence_types_cannot_impersonate`（`:138`）
  - `authorization_evidence_cannot_be_forged_outside_its_issuer`（`:170`）
  - `all_authority_evidence_types_reject_serde_round_trips`（`:230`）
  - `an_untampered_triple_is_accepted`（`:346`）
  - `a_tampered_epoch_is_rejected_as_expired`（`:361`）
  - `tampered_identity_dimensions_are_rejected_individually`（`:393`）
  - `tampered_cursor_and_canonical_commit_are_rejected`（`:463`）
  - `tampered_fence_state_is_rejected`（`:536`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；私有构造、serde 拒绝、unchecked 构造拒绝及 tampered evidence 拒绝均有独立断言 | `rt_04_evidence_construction.rs:45-229,230-279,346-560` |
| 并发 | N/A；Evidence 防伪与跨字段验证不以并发为验收前提 | `rt_contract.json:86-99` |
| 故障注入 | N/A；测试采用编译失败与输入篡改验证，不是运行时故障注入 | `rt_04_evidence_construction.rs:40-229` |
| 跨租户 | 已覆盖；tampered identity dimensions 覆盖身份绑定篡改，需与 RT-05 的完整 tenant replay 组合解读 | `rt_04_evidence_construction.rs:393-462` |
| 物理落盘 | N/A；该 RT 验收的是 Evidence 类型构造与验证边界 | `rt_04_evidence_construction.rs:45-279` |
| 跨进程 | N/A；不属于 Evidence 构造防伪的独立验收要求 | `rt_contract.json:86-99` |
| 时序与 Epoch | 已覆盖；epoch tamper 会被拒绝为过期 Evidence | `rt_04_evidence_construction.rs:361-392` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json:86-99`）；gates **PASSED**（`rt_gates.json:84-95`）。
- audit_reason：该测试文件不只验证 serde 反序列化拒绝，还覆盖 struct literal、unchecked/numeric constructor、Issuer 边界，以及 epoch、身份维度、cursor/canonical commit、fence state tamper。正向基线也有 `an_untampered_triple_is_accepted`，避免测试只证明“全部拒绝”。这些断言与 BR-02 的防伪 Evidence 要求直接对应。contract 没有可执行命令，因此 contract registry 保持 UNVERIFIED；但独立 gate 已登记目标测试并实跑 PASSED，源码覆盖足以支撑本条 PROVEN 裁决。

#### RT-05 — Cursor/Epoch 类型隔离及 Principal、Tenant、Scope Replay 拒绝

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2、§3.6 / BR-02 / NT-01
- umbrella_issues：#1866（Domain Model, Fact/Claim & Provenance Contracts）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:97-124`；目标 `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` 与 `crates/memory-runtime/tests/rt_05_replay_rejection.rs`；case 选择覆盖四种 domain 不可互换、禁止 default/max/min 合成、index generation 隔离，以及 principal、scope、tenant replay 拒绝和一致 Evidence 正向接受。
- actual_test_files：
  - `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs`
  - `crates/memory-runtime/tests/rt_05_replay_rejection.rs`
- actual_test_functions：
  - `harness_rejects_a_broken_snippet_and_accepts_a_valid_one`（domain `:175`）
  - `four_domains_are_pairwise_incomparable_unaddable_and_unconvertible`（`:184`）
  - `same_domain_operations_remain_available`（`:225`）
  - `no_cursor_or_epoch_is_default_constructible`（`:235`）
  - `no_cross_domain_max_or_min_synthesis`（`:245`）
  - `index_generation_is_not_a_canonical_commit_cursor`（`:265`）
  - `a_consistent_triple_is_accepted`（runtime `:66`）
  - `tenant_a_evidence_cannot_read_tenant_b_candidates`（`:80`）
  - `principal_replay_is_rejected`（`:95`）
  - `scope_replay_is_rejected`（`:107`）
  - `matching_fence_and_commit_cursors_do_not_short_circuit_the_scope_check`（`:119`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；四类 cursor/epoch 的不可互换性、禁止合成及 Evidence replay 拒绝均有正反向断言 | domain `:184-280`；runtime `:66-...` |
| 并发 | N/A；本 RT 的主要验收对象是类型隔离和 Evidence 绑定，不是并发写入 | `rt_gates.json:97-124` |
| 故障注入 | N/A；compile harness 负例验证非法类型用法不能编译，不是运行时故障注入 | domain `:117-182` |
| 跨租户 | 已覆盖；Tenant A 的 Evidence 不得读取 Tenant B candidates | runtime `:80-94` |
| 物理落盘 | N/A；类型隔离与 replay rejection 的核心测试使用领域值和 runtime verifier | domain `:184-280`；runtime `:66-...` |
| 跨进程 | N/A；未将跨进程作为本 RT 的独立验收项 | `rt_gates.json:97-124` |
| 时序与 Epoch | 已覆盖；cursor/epoch domain 不可互换，并验证匹配 cursor 不能绕过 scope 检查 | domain `:184-280`；runtime `:119-...` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json:101-114`）；gates **PASSED**（`rt_gates.json:97-124`）。
- audit_reason：domain 测试通过编译级负例验证四种 cursor/epoch domain 不可比较、不可相加、不可转换、不可默认构造，也禁止跨域 max/min 合成；runtime 测试进一步验证 principal、tenant、scope replay 被拒绝，并有一致三元组正向接受。特别是 matching fence/commit cursor 不得短路 scope 检查，覆盖了仅比较 cursor 值可能产生的错误放行路径。该证据与 NT-01 和 BR-02 的绑定要求一致，故按矩阵判 PROVEN；contract 注册缺失不改变 gate 和源码证据的覆盖结论。

#### RT-06 — PermissionEpoch 前进后必须拒绝旧 Authorization Evidence

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2、§3.6 / BR-02 / NT-01、NT-10
- umbrella_issues：#1872（Security, Authorization & Global Forget Governance）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:127-154`；gate 主目标为 `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs`，附加目标为 `crates/memory-authorization/tests/epoch_monotonic_authorization.rs`、`crates/memory-runtime/tests/retrieval_suppression.rs`；登记 11 个 case，包含 epoch 单调性、同 epoch 幂等、stale suppression、final handoff 重检、持久化重开和并发推进。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs`
  - `crates/memory-authorization/tests/epoch_monotonic_authorization.rs`
  - `crates/memory-runtime/tests/retrieval_suppression.rs`
- actual_test_functions：
  - `permission_epoch_is_persisted_across_storage_reopen`（`rt_06_permission_epoch_invalidation.rs:91`）
  - `stale_authorization_evidence_is_rejected_after_persisted_epoch_advance`（`:125`）
  - `concurrent_epoch_advance_and_evidence_check_fail_closed_after_advance`（`:159`）
  - `concurrent_advances_are_monotonic_and_grants_follow_the_epoch`（`:218`）
  - 其余两个 gate 附加目标中的选择器名称按 registry 记录为 `forward_epoch_passes`、`regressing_decision_epoch_is_refused`、`future_epoch_is_refused`、`same_epoch_is_idempotent`、`unknown_domain_is_refused`、`stale_permission_epoch_is_suppressed`、`final_handoff_rechecks_advanced_fence_epoch_and_regression`；本次未将这些 selector 名称冒充为已逐行核验的源码函数名。
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖主要 epoch 持久化、旧 Evidence 拒绝和并发推进路径 | `rt_06_permission_epoch_invalidation.rs:91-257` |
| 并发 | 已覆盖并发 epoch advance 与 evidence check，以及多个 advance 的单调性 | `rt_06_permission_epoch_invalidation.rs:159-... ,218-...` |
| 故障注入 | N/A；现有目标验证 epoch 竞态与拒绝行为，不是事务故障注入 | `rt_gates.json:127-154` |
| 跨租户 | N/A；本 RT 直接验收 PermissionEpoch 与旧 Evidence 的失效关系 | `rt_contract.json:116-129` |
| 物理落盘 | 已覆盖；权限 epoch 在 storage reopen 后仍持久存在 | `rt_06_permission_epoch_invalidation.rs:91-124` |
| 跨进程 | N/A；已验证 reopen 与并发线程，不据此声明跨进程覆盖 | `rt_06_permission_epoch_invalidation.rs:91-257` |
| 时序与 Epoch | 已覆盖主要路径；推进后的旧 Evidence 被拒绝，并发推进保持单调 | `rt_06_permission_epoch_invalidation.rs:125-... ,159-... ,218-...` |

- gaps：
  - **RT-06-G1**
    - 缺失边界：RT-06 专用四项测试必须作为可审计的 gate 选择项被明确绑定，且与 final handoff / retrieval suppression 的附加 case 一起形成可复现的完整验收集合。
    - 现有证据为何不足：专用文件实测 4/4 通过，但 `rt_gates.json:135-152` 的 `planned_test_paths` 列表只列 `epoch_monotonic_authorization.rs` 与 `retrieval_suppression.rs`，没有将主目标 `rt_06_permission_epoch_invalidation.rs` 纳入 `planned_test_paths`；同一 gate 同时列出 11 个 case selector，专用文件中可逐行确认的只有四个实际函数。独立测试通过与 gate 选择器完整绑定是两个不同事实。
    - 补测要求：将 `rt_06_permission_epoch_invalidation.rs` 明确加入 gate 的实际执行路径；将四个专用函数与两个附加测试文件的 case 分组列出；运行 gate 时分别断言每个目标测试至少执行一次，输出实际运行数并验证非零，且保留 final handoff 的 epoch 前进后拒绝旧授权断言。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`，且其旧说明认为现有 epoch monotonicity 测试未建立 stale Evidence 端到端失效；`rt_contract.json:116-129`）；gates **PASSED**（`rt_gates.json:127-154`）；专用测试文件独立执行结果 **4 passed, 0 failed**。
- audit_reason：RT-06 的行为证据并非空缺：专用测试已验证 epoch 持久化、持久化推进后拒绝旧 Evidence、并发推进与验证 fail closed，以及并发推进单调性，独立执行为 4/4。PARTIAL 的保留原因是 gate 的主目标路径与 `planned_test_paths` 列表不一致，且 registry 选择器没有将专用文件四个函数的执行情况清晰地逐项对应。此处缺口属于可审计执行绑定，不应误写为 PermissionEpoch 核心行为完全没有测试，也不能仅凭 gate PASSED 推定选择器已完整执行。

#### RT-07 — IndexWatermark 到 DerivedIndexWatermark 的唯一可信转换

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.2 / BR-02b / NT-01
- umbrella_issues：#1869（Memory Runtime, Retrieval & Forget Suppression）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:157-174`；目标 `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`；case 选择器登记 deterministic conversion、reported gap、unknown fence、zero generation、partition imbalance 和唯一转换入口六项。
- actual_test_files：
  - `crates/memory-runtime/tests/rt_07_watermark_conversion.rs`
- actual_test_functions：
  - `conversion_is_deterministic_and_uses_authoritative_metadata`（`:122`）
  - `a_reported_gap_is_preserved_and_has_no_verified_generation`（`:143`）
  - `an_unreported_fence_leaves_gap_and_generation_unknown`（`:151`）
  - `an_imbalanced_partition_is_not_silently_max_merged`（`:160`）
  - `persisted_commit_ahead_of_verified_commit_is_rejected`（`:172`）
  - `unregistered_partition_is_rejected`（`:180`）
  - `duplicate_partition_ids_are_rejected_as_a_batch`（`:191`）
  - `exactly_one_audited_conversion_exists_in_the_workspace`（`:201`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；确定性、gap、unknown、partition imbalance、stale commit 与唯一转换入口均有测试 | `rt_07_watermark_conversion.rs:122-208` |
| 并发 | N/A；该 RT 验收的是纯转换语义与单一转换入口 | `rt_contract.json:131-143` |
| 故障注入 | N/A；当前测试验证非法/不平衡 watermark 拒绝，不属于运行时故障注入 | `rt_07_watermark_conversion.rs:160-200` |
| 跨租户 | N/A；转换输入是 watermark 与 authority metadata | `rt_07_watermark_conversion.rs:78-120` |
| 物理落盘 | N/A；该 RT 验收纯转换边界，不是 storage 持久化 | `rt_07_watermark_conversion.rs:115-208` |
| 跨进程 | N/A；转换函数为本地纯转换，不要求跨进程 | `rt_07_watermark_conversion.rs:115-208` |
| 时序与 Epoch | 部分覆盖；验证已报告 gap、未报告 fence、commit ahead 和 generation unknown，但缺少零 generation 专项断言 | `rt_07_watermark_conversion.rs:143-179` |

- gaps：
  - **RT-07-G1**
    - 缺失边界：`generation == 0` 时必须保持 unknown，不得生成一个看似已验证的 generation 0。
    - 现有证据为何不足：gate case 明确登记 `a_zero_generation_stays_unknown_instead_of_becoming_generation_zero`（`rt_gates.json:166-172`），但实际测试文件中没有该函数；当前文件有 gap/unknown 与 partition imbalance 测试（`rt_07_watermark_conversion.rs:143-170`），却不能代替零值边界的独立断言。
    - 补测要求：增加 `a_zero_generation_stays_unknown_instead_of_becoming_generation_zero` 测试，输入 `IndexWatermark` 的 generation 为 0、verified metadata 不存在；断言转换结果不产生 `Some(0)` 形式的已验证 generation，且 unknown/gap 状态按契约保留；再将该函数加入实际执行的 gate case 清单。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json:131-143`）；gates **PASSED**（`rt_gates.json:157-174`）；专用测试文件独立执行结果 **8 passed, 0 failed**。
- audit_reason：当前转换测试覆盖确定性、authoritative metadata、reported/unreported gap、partition 不平衡、commit ahead、未注册 partition、重复 partition ID，以及 workspace 中唯一转换入口。独立测试 8/8 通过，足以证明大部分转换约束。但 gate 已明确列出 zero-generation 专项 case，而源码中没有对应测试函数；其他 unknown/gap 测试不能替代对零值是否被误当作有效 generation 的直接断言。故保留一个可直接补测的 PARTIAL 缺口。

#### RT-08 — Region Stage 变化不得改变多轮 User/Assistant 历史顺序

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4、§3.5 / BR-03 / NT-02、NT-09
- umbrella_issues：#1870（Memory Context Manager & Versioning）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:177-187`；目标 `crates/memory-context/tests/rt_08_history_ordering.rs`，未配置 `case_names`，以目标文件整体作为 gate 记录。
- actual_test_files：
  - `crates/memory-context/tests/rt_08_history_ordering.rs`
- actual_test_functions：
  - `rt_08_history_ordering_survives_region_stage_transitions`（`:51`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；Promotion、Demotion、局部 jump 后验证目标 Region 改变且其他 Region 不变，User/Assistant 顺序保持 | `rt_08_history_ordering.rs:51-...` |
| 并发 | N/A；本 RT 验收 Region Stage 变化与历史顺序保持 | `rt_gates.json:177-187` |
| 故障注入 | N/A；本 RT 不要求运行时故障注入 | `rt_contract.json:146-158` |
| 跨租户 | N/A；测试输入是多轮会话与 Region projection | `rt_08_history_ordering.rs:30-100` |
| 物理落盘 | N/A；本 RT 验收 context projection 的结构与顺序语义 | `rt_08_history_ordering.rs:51-100` |
| 跨进程 | N/A；不属于 Region Stage 顺序语义的验收范围 | `rt_gates.json:177-187` |
| 时序与 Epoch | 已覆盖会话轮次顺序；不将其扩张解释为时间戳或 epoch 持久化验证 | `rt_08_history_ordering.rs:51-... ,91-...` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json:146-158`）；gates **PASSED**（`rt_gates.json:177-187`）。
- audit_reason：该测试构造三轮 User/Assistant history，并执行 Stage2 到 Stage1 promotion、Stage1 到 Stage2 demotion，以及仅提升目标 Region 的 entity/symbol jump；随后断言未受影响的 Region 保持原值、global stage 反映剩余 Region 状态，并逐轮检查 User/Assistant 内容及原始顺序未变（`rt_08_history_ordering.rs:51-...`）。这些断言直接覆盖 RT-08 的 Region-local transition 与多轮历史顺序目标。contract registry 没有可执行命令，但独立 gate 已登记目标文件并实跑 PASSED，故按矩阵判 PROVEN。

#### RT-09 — Host Thinking Read-Back 与历史 Assistant 文本隔离

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4 / BR-03 / NT-04
- umbrella_issues：#1870（Memory Context Manager & Versioning）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:189-199`；目标 `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`，未配置 `case_names`，以目标文件整体作为 gate 记录。
- actual_test_files：
  - `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`
- actual_test_functions：
  - `rt09_thinking_window_is_isolated_from_context_selection`（`:66`）
  - `rt09_window_digest_changes_for_every_semantic_mutation`（`:124`）
  - `rt09_unrecoverable_references_fail_closed_on_new_and_deserialize`（`:180`）
  - `rt09_a_readback_isolated_and_digest_only_rejected`（`:236`）
  - `rt09_b_redacted_and_hidden_never_expose_body`（`:286`）
  - `rt09_c_epoch_forget_digest_and_idempotence`（`:310`）
  - `rt09_d_lifecycle_precedes_digest_validation`（`:327`）
  - `rt09_e_all_twelve_lifecycle_and_body_state_combinations`（`:344`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；ThinkingWindow 隔离、digest 变化、不可恢复引用拒绝、readback visibility 与 lifecycle/body-state 组合均有断言 | `rt_09_thinking_readback_isolation.rs:66-121,124-211,236-385` |
| 并发 | N/A；该 RT 验收 readback 隔离和引用有效性，不要求并发 | `rt_gates.json:189-199` |
| 故障注入 | N/A；测试使用非法引用、过期 epoch 和错误 digest 输入，不属于运行时故障注入 | `rt_09_thinking_readback_isolation.rs:180-211,310-385` |
| 跨租户 | N/A；本 RT 的直接验收对象是 Host readback 与历史 Assistant 内容的隔离 | `rt_09_thinking_readback_isolation.rs:236-308` |
| 物理落盘 | N/A；测试验证 ThinkingView 与 readback 的内存语义 | `rt_09_thinking_readback_isolation.rs:213-385` |
| 跨进程 | N/A；不属于 ThinkingView 引用解析语义的验收范围 | `rt_gates.json:189-199` |
| 时序与 Epoch | 已覆盖；验证 stale epoch、forget watermark、digest 变化以及 lifecycle 先于 digest validation | `rt_09_thinking_readback_isolation.rs:310-385` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json:161-174`）；gates **PASSED**（`rt_gates.json:189-199`）。
- audit_reason：该文件覆盖 readback 与历史文本的隔离、Redacted/Hidden 不泄露 body、DigestOnly 引用拒绝、引用构造与反序列化 fail closed、digest 对语义变更敏感，以及 stale epoch/forgotten body/stale digest/lifecycle 状态的解析拒绝。最后一个测试穷举 3 种 lifecycle 与 4 种 body state 的 12 种组合，只有 Active + BodyAuthoritative 可解析成功。证据与 RT-09 的隔离和 digest invalidation 目标一致，故按矩阵判 PROVEN；contract 未登记命令仍单独保留为 registry UNVERIFIED。

#### RT-10 — High-Cache、Balanced、Low-Cache 的语义等价性

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4、§3.5 / BR-03 / NT-09、NT-10
- umbrella_issues：#1870（Memory Context Manager & Versioning）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json:201-212`；目标 `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`，未配置 `case_names`，以目标文件整体作为 gate 记录。
- actual_test_files：
  - `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs`
- actual_test_functions：
  - `layouts_differ_without_changing_selection_semantics`（`:85`）
  - `lifecycle_forget_suppression_is_policy_independent`（`:125`）
  - `authorization_scope_is_enforced_under_every_policy`（`:150`）
  - `provenance_and_digest_integrity_are_policy_independent`（`:177`）
  - `ordering_truncation_and_suppression_are_deterministic`（`:214`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；三种 policy 的 layout、Forget suppression、scope、provenance/digest、ordering/truncation 均有测试，但 Trust/Taint 差异输入未覆盖 | `rt_10_cache_policy_equivalence.rs:9-13,85-237` |
| 并发 | N/A；本 RT 验收三种缓存策略的语义等价性，不要求并发 | `rt_gates.json:201-212` |
| 故障注入 | N/A；测试使用生命周期、scope、digest 等反例输入，不属于运行时故障注入 | `rt_10_cache_policy_equivalence.rs:125-210` |
| 跨租户 | 部分覆盖；验证 foreign scope 被拒绝，但没有完整多租户 Trust/Taint 差异对照 | `rt_10_cache_policy_equivalence.rs:150-173` |
| 物理落盘 | N/A；测试直接验证 ContextCandidate 选择和 snapshot hash 语义 | `rt_10_cache_policy_equivalence.rs:41-81,177-210` |
| 跨进程 | N/A；本 RT 的策略等价性测试不要求跨进程 | `rt_gates.json:201-212` |
| 时序与 Epoch | N/A；当前测试重点是 lifecycle suppression 与确定性排序，没有独立 epoch 语义要求 | `rt_10_cache_policy_equivalence.rs:125-237` |

- gaps：
  - **RT-10-G1**
    - 缺失边界：三种 CachePolicy 对非 clean Taint/Trust 输入的语义等价性。
    - 现有证据为何不足：测试辅助函数 `candidate()` 始终将 taint 设置为 `TaintSet::clean()`（`rt_10_cache_policy_equivalence.rs:41-57`）；五个测试虽然覆盖 layout、lifecycle、scope、provenance/digest 与 ordering/truncation（`:85-237`），但没有构造 untrusted/tainted candidate，也没有断言三种 policy 对其 trust/taint 传播或呈现保持相同安全语义。V3 的 gate criterion 明确要求五项语义不变量包含 Trust/Taint（`rt_contract.json:176-188`）。
    - 补测要求：为同一组 candidate 分别构造 clean、untrusted-source、tainted 等至少三类输入；在 HighCache、Balanced、LowCache 下执行完整 selection/render 路径，断言 taint 集合、trust state、拒绝/降级行为与可见内容完全一致；增加一个差分测试，在任何 policy 产生更高信任或丢失 taint 时失败。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`，原因明确指出没有三策略差分语义等价测试；`rt_contract.json:176-188`）；gates **PASSED**（`rt_gates.json:201-212`）。
- audit_reason：当前测试确实覆盖了三种策略的 layout 差异与选择语义不变、Forget lifecycle suppression、scope enforcement、provenance/digest integrity、ordering/truncation determinism，因此不是没有策略等价性证据。但候选构造始终使用 clean taint，无法证明不同策略不会改变非 clean 内容的信任状态、taint 传播或呈现安全语义。V3 明确把 Trust/Taint 纳入五项等价性不变量，因此这一处是实质性覆盖缺口，不应由其余四类测试代替。按既定矩阵保留 PARTIAL。

#### RT-11 — High-Cache 尾部轮转必须保留完整 ConversationTurn

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.4 / BR-03 / NT-02、NT-04
- umbrella_issues：#1870（Memory Context Manager & Versioning）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-11 项；目标 `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/memory-context/tests/rt_11_conversation_turn_rotation.rs`
- actual_test_functions：
  - `max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest`（`:106`）
  - `max_turns_zero_drops_every_complete_turn`（`:169`）
  - `max_turns_equal_to_length_keeps_every_turn`（`:199`）
  - `max_turns_greater_than_length_keeps_every_turn`（`:208`）
  - `max_turns_one_retains_turn_two_from_a_two_turn_input`（`:217`）
  - 辅助断言 `assert_turn_2_exchanges_are_intact`（`:53`）、`assert_all_turns_kept`（`:89`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；验证完整轮次保留/丢弃、原始顺序、无交叠，并验证 ToolCall/ToolResult exchange 完整 | `rt_11_conversation_turn_rotation.rs:53-104,106-167,169-225` |
| 并发 | N/A；本 RT 验收轮次切分语义，不涉及并发写入 | `rt_gates.json` RT-11 项 |
| 故障注入 | N/A；本 RT 不涉及运行时故障注入 | `rt_11_conversation_turn_rotation.rs:106-225` |
| 跨租户 | N/A；轮转输入是 ConversationTurn 序列 | `rt_11_conversation_turn_rotation.rs:22-104` |
| 物理落盘 | N/A；测试对象为 context 层轮次结构 | `rt_11_conversation_turn_rotation.rs:106-225` |
| 跨进程 | N/A；本 RT 不要求跨进程轮转 | `rt_gates.json` RT-11 项 |
| 时序与 Epoch | 已覆盖轮次先后顺序与 tail 截取边界；不将轮次顺序扩大解释为 Epoch 持久化 | `rt_11_conversation_turn_rotation.rs:106-225` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`rt_contract.json` RT-11 项仍称未注册 whole-ConversationTurn 测试）；gates **PASSED**（`rt_gates.json` RT-11 项）。
- audit_reason：测试以完整 `ConversationTurn` 为轮转单位，验证 max_turns 为 0、1、等于输入长度和大于输入长度时的保留/丢弃结果；同时断言 dropped 与 kept 顺序、集合不交叠，并通过 exchange 完整性辅助断言检查 ToolCall/ToolResult 不被拆散。`max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest` 还输出 contract 预期标记 `RT11_COMPLETE_CONVERSATION_TURN_ROTATION`。contract 注册器未更新属于登记缺失；源码和 gate 已提供直接覆盖本条核心不变量的证据，故按既定矩阵判 PROVEN。

#### RT-12 — T1 Online Forget 在单次提交中完成权威状态与可见性切换

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-01、BR-04 / NT-01、NT-05、NT-06
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test forget_t1_t2 t1_fences_projects_and_enqueues_without_reclaiming -- --exact --nocapture`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-12 项；目标 `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`
- actual_test_functions：
  - `t1_moves_every_observable_state_in_one_commit`（`:200`）
  - `t1_is_online_while_an_old_reader_snapshot_is_open`（`:320`）
  - `t2_finalizes_the_debt_and_zeroes_the_canary`（`:381`）
  - `t1_is_idempotent_on_the_d_path_and_keeps_the_projection_empty`（`:415`）
  - `a_rejected_t1_leaves_no_trace`（`:443`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；检查 D Fence、permission epoch、Forgotten projection、payload tombstone、FTS invalidation、cleanup debt 与读路径不可见 | `rt_12_online_forget.rs:200-319` |
| 并发 | 已覆盖；旧 reader snapshot 保持可读时，T1 必须在线完成，新连接观察到已提交的 Forget | `rt_12_online_forget.rs:320-380` |
| 故障注入 | 已覆盖；拒绝的 T1 不得留下 fence、cleanup debt、索引或 projection 的部分变更 | `rt_12_online_forget.rs:443-...` |
| 跨租户 | N/A；该文件使用单一 scope 验证 T1 原子性，跨租户隔离由 RT-16 验收 | `rt_12_online_forget.rs:107-123,200-319` |
| 物理落盘 | 已覆盖；通过 raw SQLite 查询、新连接读回、FTS count、page_count 与 cleanup 状态检查提交后的持久化结果 | `rt_12_online_forget.rs:200-319,320-380,381-414` |
| 跨进程 | N/A；旧/新 SQLite connection 的验证不等同于跨进程故障恢复测试 | `rt_12_online_forget.rs:320-380` |
| 时序与 Epoch | 已覆盖；检查 D fence generation、D cursor、permission epoch、T1 即时生效、幂等重放和 T2 后续完成 | `rt_12_online_forget.rs:200-319,381-442` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **PASS**（命令与 `required_paths` 已登记，`coverage_complete=true`；`rt_contract.json` RT-12 项）；gates **PASSED**（`rt_gates.json` RT-12 项）。contract 登记的旧测试文件名与 gate 当前专用测试文件不是同一路径，故 PASS 仅代表 contract 命令自身通过，不把两个路径视为同一测试。
- audit_reason：专用测试覆盖 T1 在一个提交中推进 D Fence、更新 projection、清空 FTS 文档、写入 payload tombstone 并持久化 T2 cleanup debt；同时验证 T1 不等待旧 reader 释放、不执行物理压实、fresh connection 立即观察到不可见状态。另有 T2 canary zero-hit、T1 幂等及拒绝请求无残留测试。以上证据覆盖 T1 与 T2 分离的核心生命周期要求。contract 旧命令的目标文件与 gate 目标不同，是注册器维护问题，不构成本轮矩阵中尚未关闭的行为缺口。

#### RT-13 — T2 遇到长 Reader 时安全重试并完成维护

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-04 / NT-06、NT-10
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml --test rt_13_maintenance_reader_contention t2_retry_scheduler_completes_after_reader_releases_during_backoff -- --exact --nocapture`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-13 项；目标 `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`；case 选择六项：
  `t2_checkpoint_blocked_by_long_reader_reports_busy`、
  `t2_checkpoint_success_reports_truncated_wal`、
  `t2_checkpoint_succeeds_after_reader_releases`、
  `t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains`、
  `t2_retry_scheduler_completes_after_reader_releases_during_backoff`、
  `t2_pending_cleanup_resumes_after_database_reopen`。
- actual_test_files：
  - `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- actual_test_functions：
  - `t2_checkpoint_blocked_by_long_reader_reports_busy`（`:155`）
  - `t2_checkpoint_success_reports_truncated_wal`（`:193`）
  - `t2_checkpoint_succeeds_after_reader_releases`（`:214`）
  - `t2_retry_scheduler_alerts_and_returns_pending_when_reader_remains`（`:251`）
  - `t2_retry_scheduler_completes_after_reader_releases_during_backoff`（`:319`）
  - `t2_pending_cleanup_resumes_after_database_reopen`（`:389`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；验证 T2 busy、pending debt、重试成功、canary zero-hit 和 reopen 后恢复 | `rt_13_maintenance_reader_contention.rs:155-430` |
| 并发 | 已覆盖；长 Reader 持有 snapshot 时触发 T2，另有线程在 backoff 期间释放 reader | `rt_13_maintenance_reader_contention.rs:155-192,214-250,319-388` |
| 故障注入 | 已覆盖；通过真实 WAL checkpoint busy 条件触发失败，检查重试耗尽和释放后的成功路径 | `rt_13_maintenance_reader_contention.rs:155-192,251-318,319-388` |
| 跨租户 | N/A；本 RT 重点是 SQLite 维护与 reader contention | `rt_13_maintenance_reader_contention.rs:75-87,155-430` |
| 物理落盘 | 已覆盖；检查 checkpoint frame、WAL 状态、cleanup debt 持久化及数据库 reopen 后恢复 | `rt_13_maintenance_reader_contention.rs:193-250,389-...` |
| 跨进程 | 部分覆盖；数据库 reopen 检查持久化恢复，但不构成多进程 crash-recovery 验收 | `rt_13_maintenance_reader_contention.rs:389-...` |
| 时序与 Epoch | 已覆盖；验证 reader 阻塞时 retry 次数/backoff 有界，reader 释放后 scheduler 完成并清除 debt | `rt_13_maintenance_reader_contention.rs:251-388` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **PASS**（命令、目标路径与 `coverage_complete=true` 已登记；`rt_contract.json` RT-13 项）；gates **PASSED**（`rt_gates.json` RT-13 项，列出六个 case）。
- audit_reason：测试覆盖了 reader 持有时 checkpoint busy、T2 debt 保持 pending、重试耗尽告警、reader 释放后直接重试，以及 scheduler 在 backoff 中观察到 reader 释放并完成清理；另验证 cleanup debt 可在数据库 reopen 后恢复。专用测试文件六项 case 与 gate 选择相符，contract 命令也指向该专用文件中的成功重试函数。这里的 reopen 证据不被夸大为跨进程 crash recovery；RT-13 的核心验收是长 reader 阻塞下 T2 安全等待/重试与最终完成，已有证据足以支持 PROVEN。

#### RT-14 — WAL、SHM、Journal、Backup 与 Snapshot 必须分别审计 Purge 结果

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.3 / BR-04 / NT-06、NT-10
- umbrella_issues：#1867（Memory Brain & Storage Physical Consistency）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-14 项；目标 `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/memory-event-store-sqlite/tests/rt_14_purge_state_audit.rs`
- actual_test_functions：
  - `rt_14_each_purge_artifact_is_audited_separately`（`:151`）
  - 辅助函数 `audit_file`（`:114`）、`describe`（`:132`）、`journal_mode`（`:86`）、`integrity`（`:93`）、`file_digest`（`:100`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；对每类物理 artifact 单独生成审计结果，而不是继承主数据库清理结果 | `rt_14_purge_state_audit.rs:114-150,151-...` |
| 并发 | N/A；本 RT 的目标是物理副本状态的独立审计 | `rt_14_purge_state_audit.rs:151-...` |
| 故障注入 | N/A；测试检查 artifact 状态与审计证据，不是 T2 retry 故障注入 | `rt_14_purge_state_audit.rs:114-150` |
| 跨租户 | N/A；该测试使用 namespace fixture 验证 artifact 审计，不以跨租户隔离为目标 | `rt_14_purge_state_audit.rs:48-75,139-150` |
| 物理落盘 | 已覆盖；独立检查文件是否存在、大小、数据库完整性、journal mode 与 digest | `rt_14_purge_state_audit.rs:77-112,114-150` |
| 跨进程 | N/A；未将跨进程执行作为该 artifact matrix 的独立验收条件 | `rt_gates.json` RT-14 项 |
| 时序与 Epoch | N/A；本 RT 不验收 Fence/Epoch 单调性 | `rt_14_purge_state_audit.rs:114-...` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`，登记原因称缺少独立 WAL/SHM/Journal/Backup/Snapshot purge matrix；`rt_contract.json` RT-14 项）；gates **PASSED**（`rt_gates.json` RT-14 项）。
- audit_reason：源码已有专用 `rt_14_each_purge_artifact_is_audited_separately` 测试，并提供 artifact 独立审计辅助函数，能够分别观察物理文件状态、大小、完整性、journal mode 与 digest。该测试目标与 gate 登记的物理 purge audit 直接对应，且 gate 实跑为 PASSED。contract 仍然没有命令，`unverified_reason` 与当前源码测试的存在相冲突；这是 registry 内容陈旧，而不是行为证据缺失，故本轮按既定矩阵判 PROVEN，同时如实保留 contract UNVERIFIED。

#### RT-15 — BMCP Transport Identity 必须来自已验证 TransportContext

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-01、NT-07
- umbrella_issues：#1872（Security, Authorization & Global Forget Governance）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-15 项；目标 `crates/bmcp-server/tests/rt_15_transport_identity.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_15_transport_identity.rs`
- actual_test_functions：
  - `rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params`（`:65`）
  - `rt_15_invalid_transport_credential_never_reaches_memory_port`（`:120`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；验证 Memory Port 接收到的 identity 来自 transport，且 params.principal_id 不能覆盖它 | `rt_15_transport_identity.rs:65-119` |
| 并发 | N/A；本 RT 验收身份来源与 dispatch 边界 | `rt_15_transport_identity.rs:65-145` |
| 故障注入 | 已覆盖；无效 transport credential 必须在抵达 Memory Port 前失败 | `rt_15_transport_identity.rs:120-...` |
| 跨租户 | 部分覆盖；验证 transport identity 不可被参数覆盖，但完整跨租户 search/read 由 RT-16 验收 | `rt_15_transport_identity.rs:65-119` |
| 物理落盘 | N/A；本 RT 验收 transport dispatch identity | `rt_15_transport_identity.rs:65-145` |
| 跨进程 | N/A；测试在 BMCP server 进程边界内验证 transport 到 Port 的身份传递 | `rt_15_transport_identity.rs:65-145` |
| 时序与 Epoch | N/A；本 RT 不验收 PermissionEpoch 或 D Fence 推进 | `rt_15_transport_identity.rs:65-145` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；登记说明认为现有 inline transport_auth 测试未形成 end-to-end params.principal_id dispatch test；`rt_contract.json` RT-15 项）；gates **PASSED**（`rt_gates.json` RT-15 项）。
- audit_reason：专用测试直接从 transport identity 进入 Memory Port，并以 params.principal_id spoofing 作为反例；另一个测试验证无效 credential 不会到达 Memory Port。这两项断言正面覆盖 RT-15 的身份权威来源与 fail-closed 边界。contract 的空命令及旧说明未反映专用测试文件，是注册器滞后；gate 已登记该文件并实跑 PASSED，因此按既定矩阵判 PROVEN。

#### RT-16 — BMCP Search/Read 必须拒绝跨 Tenant 资源访问

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-01、NT-07
- umbrella_issues：#1872（Security, Authorization & Global Forget Governance）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-16 项；目标 `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`
- actual_test_functions：
  - `rt_16_cross_tenant_spoofing_never_reaches_port`（`:135`）
  - `rt_16_argument_tenant_and_principal_spoofing_is_rejected`（`:155`）
  - `rt_16_missing_or_invalid_credentials_fail_closed`（`:172`）
  - `rt_16_missing_scope_or_capability_fails_closed`（`:185`）
  - `rt_16_cross_tenant_resource_is_rejected_without_disclosure`（`:390`）
  - `rt_16_same_tenant_resource_is_returned_with_exact_facts`（`:425`）
  - `rt_16_missing_tenant_is_rejected_at_the_transport_boundary`（`:475`）
  - `rt_16_sqlite_search_and_read_are_isolated_by_authenticated_tenant`（`:626`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；验证跨租户拒绝、不泄露、同租户正向读回及 transport spoofing 拒绝 | `rt_16_cross_tenant_authorization.rs:135-200,390-497,626-...` |
| 并发 | N/A；本 RT 的核心是 tenant authorization 与信息隔离 | `rt_16_cross_tenant_authorization.rs:135-200,390-497` |
| 故障注入 | 已覆盖；缺失/无效凭证、缺失 scope/capability、伪造 tenant/principal 均必须 fail closed | `rt_16_cross_tenant_authorization.rs:155-200,475-497` |
| 跨租户 | 已覆盖；跨租户资源拒绝且不披露，SQLite Search/Read 使用认证 tenant 隔离 | `rt_16_cross_tenant_authorization.rs:390-474,626-...` |
| 物理落盘 | 已覆盖；SQLite fixture 写入 tenant-scoped record 后，经 Search/Read 请求验证认证 tenant 约束 | `rt_16_cross_tenant_authorization.rs:498-625,626-...` |
| 跨进程 | N/A；测试验证 BMCP transport/server 组合路径，不据此声称多进程隔离 | `rt_16_cross_tenant_authorization.rs:116-200,331-425` |
| 时序与 Epoch | N/A；该 RT 不验证 permission epoch 变化 | `rt_16_cross_tenant_authorization.rs:135-200,390-497` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；旧说明称无 end-to-end cross-tenant search/read 测试；`rt_contract.json` RT-16 项）；gates **PASSED**（`rt_gates.json` RT-16 项）。
- audit_reason：测试不止覆盖参数伪造和缺失权限，还直接构造跨租户资源请求，断言拒绝时不披露资源事实；同租户路径则验证返回精确事实，SQLite 组合路径进一步覆盖认证 tenant 下的 Search 与 Read 隔离。该证据与 RT-16 的跨租户 fail-closed 目标直接对应。contract 未登记命令及其旧说明已落后于当前测试文件；gate 已登记专用测试并实跑 PASSED，故按既定矩阵判 PROVEN。

#### RT-17 — Untrusted Taint 必须贯穿 Search、Read、Compression 与 Projection

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-02 / NT-05、NT-07
- umbrella_issues：#1869（Memory Runtime, Retrieval & Forget Suppression）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-17 项；目标 `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs`
  - `crates/memory-domain/src/trust.rs`
- actual_test_functions：
  - `rt17_protocol_envelope_preserves_direct_untrusted_taint`（`:5`）
  - `rt17_protocol_envelope_preserves_derived_taint`（`:23`）
  - `rt17_protocol_envelope_preserves_both_taint_bits`（`:40`）
  - `rt17_protocol_envelope_does_not_accept_duplicate_taint_keys`（`:62`）
  - `rt17_protocol_envelope_rejects_trailing_data_after_taint_payload`（`:79`）
  - `rt17_search_path_keeps_each_candidates_taint`（`:123`）
  - `rt17_read_path_keeps_content_taint_and_content`（`:162`）
  - `rt17_compression_path_derivation_retains_taint`（`:179`）
  - `rt17_projection_path_derivation_retains_taint`（`:193`）
  - `rt17_empty_taint_is_never_inflated`（`:210`）
  - `rt17_partial_taint_object_is_rejected_not_defaulted_clean`（`:233`）
  - `rt17_merge_is_monotonic_and_never_clears`（`:242`）
  - `rt17_tainted_input_is_refused_at_the_trust_boundary`（`:251`）
  - `search_and_read_return_the_declared_taint_not_a_constant`（`:491`）
  - `undeclared_rows_stay_conservative_in_the_adapter`（`:562`）
  - `clean_content_entering_context_stays_clean_across_projection`（`:595`）
  - `untrusted_content_stays_tainted_across_search_read_compression_projection`（`:642`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；覆盖协议 envelope、direct/derived taint、拒绝 malformed payload、单调 merge 与四条内容路径传播 | `rt_17_untrusted_taint_propagation.rs:5-102,123-270,491-700` |
| 并发 | N/A；本 RT 验收 taint 传播不可清除，不以并发为前提 | `rt_17_untrusted_taint_propagation.rs:123-270` |
| 故障注入 | 已覆盖；重复 key、trailing data、partial taint object 与 trust-boundary refusal 均有拒绝断言 | `rt_17_untrusted_taint_propagation.rs:62-102,233-270` |
| 跨租户 | N/A；本 RT 的测试重点是 taint provenance 与传播链，不代替 RT-16 的 tenant isolation | `rt_17_untrusted_taint_propagation.rs:123-270,491-700` |
| 物理落盘 | 已覆盖；包含 SQLite adapter/search/read/projection 组合路径，并验证内容与 taint 一致返回 | `rt_17_untrusted_taint_propagation.rs:304-400,491-700` |
| 跨进程 | N/A；协议 envelope roundtrip 不等同于多进程部署测试 | `rt_17_untrusted_taint_propagation.rs:5-122` |
| 时序与 Epoch | 部分覆盖；证明 taint merge 单调、不被清除，但不证明 PermissionEpoch 或 D Fence 的时序行为 | `rt_17_untrusted_taint_propagation.rs:242-270,642-...` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；`unverified_reason` 声称 `TaintSet`、`ContentTrust`、`untrusted_source` 不存在；`rt_contract.json` RT-17 项）；gates **PASSED**（`rt_gates.json` RT-17 项）。
- audit_reason：contract 的 `unverified_reason` 与本 SHA 源码事实直接矛盾：`ContentTrust` 定义于 `trust.rs:161`，`TaintSet` 定义于 `trust.rs:196`，`untrusted_source()` 定义于 `trust.rs:217`。测试还覆盖协议序列化、Search、Read、Compression、Projection 四条传播路径，验证 clean 内容不被错误提升、untrusted 内容不被错误清除，并拒绝不完整或畸形 taint 表达。contract 需要修正的是过期的存在性说明和未登记的命令；这不构成实现层缺口，故按矩阵判 PROVEN。

#### RT-18 — BMCP Catalog、Schema、Dispatch、Authorization 与 Return Parity

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.6 / BR-05 / NT-07、NT-08
- umbrella_issues：#1873（BMCP Protocol Canonical Baseline & Conformance）
- registered_test：`NONE`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-18 项；目标 `crates/bmcp-server/tests/rt_18_catalog_parity.rs`，未配置 `case_names`，按目标文件整体执行。
- actual_test_files：
  - `crates/bmcp-server/tests/rt_18_catalog_parity.rs`
  - `crates/bmcp-server/src/tool_catalog.rs`
- actual_test_functions：
  - `rt_18_published_catalog_matches_the_pinned_contract`（`:220`）
  - `rt_18_schema_dispatch_parity_rejects_arguments_the_schema_forbids`（`:285`）
  - `rt_18_authz_parity_gates_every_identity_tool_fail_closed`（`:352`）
  - `rt_18_unknown_and_phase2_tools_are_rejected_not_silently_dispatched`（`:411`）
  - `rt_18_return_shape_matches_the_published_output_envelope`（`:432`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；catalog、schema dispatch、authz、unknown-tool deny、return envelope 已覆盖，但未形成完整八维 parity 的逐项证据 | `rt_18_catalog_parity.rs:220-269,285-349,352-429,432-481` |
| 并发 | N/A；本 RT 验收协议定义与 dispatch parity | `rt_18_catalog_parity.rs:220-481` |
| 故障注入 | 已覆盖部分拒绝路径；未知工具、Phase 2 工具、缺失必填参数、额外参数、缺少身份/scope/capability 均 fail closed | `rt_18_catalog_parity.rs:285-429` |
| 跨租户 | 部分覆盖；授权测试按 identity class、scope、capability 检查，但不是独立的跨租户资源隔离测试 | `rt_18_catalog_parity.rs:352-408` |
| 物理落盘 | N/A；本 RT 的核心是协议 schema/dispatch/return parity | `rt_18_catalog_parity.rs:220-481` |
| 跨进程 | N/A；现有测试覆盖 server dispatch 入口，不据此声明独立跨进程 conformance | `rt_18_catalog_parity.rs:151-219` |
| 时序与 Epoch | 部分覆盖；identity authorization fail closed 已覆盖，但没有完整输出 taint/lifecycle/epoch 语义 parity | `rt_18_catalog_parity.rs:352-408,432-481` |

- gaps：
  - **RT-18-G1**
    - 缺失边界：V3 要求的全部八个 parity 维度逐项、可审计地映射到测试断言，尤其是尚未由现有 catalog/schema/dispatch/authz/return 测试覆盖的 OutputSchema 与实际输出语义。
    - 现有证据为何不足：现有测试明确覆盖 published catalog、schema 对额外/缺失参数的拒绝、身份工具授权、unknown/Phase 2 tool deny，以及成功响应 envelope 的 `content`/`isError` 结构（`rt_18_catalog_parity.rs:220-481`）；但这些测试没有逐项证明八个 parity 维度全部具备独立断言。V3 对应要求位于 `architecture-freeze-v3-contract.md:1438-1470`。
    - 补测要求：建立八维 parity matrix，每一维分别绑定一条独立测试或独立断言；逐一对照 published input schema、dispatcher 参数校验、handler 行为、authorization、OutputSchema、实际 Return envelope、错误码/错误形状及 unknown-tool deny；每项都要包含一个正向和一个反向输入，并输出维度名称供 CI 检查。
  - **RT-18-G2**
    - 缺失边界：OutputTaintPolicy 与 EffectParity 的运行时一致性证明。
    - 现有证据为何不足：当前 return-shape 测试检查 JSON-RPC 结果结构、content 数组、text part 与 `isError` 类型（`rt_18_catalog_parity.rs:432-481`），不等于验证返回内容的 taint 策略与工具副作用语义；当前 authz parity 也不能替代 EffectParity 的逐工具验证。
    - 补测要求：新增 OutputTaintPolicy 测试：输入 clean、untrusted、redacted/hidden 等不同状态，断言输出不会丢失 taint 或错误暴露受限内容；新增 EffectParity 测试：逐个工具声明预期 effect class，分别对成功、拒绝、重复调用执行断言，验证实际副作用与 catalog/协议声明一致；将两组测试加入 RT-18 gate 并检查每个 case 至少执行一次。
- registry_status：contract **UNVERIFIED**（`command=[]`、`required_paths=[]`、`coverage_complete=false`；旧说明承认当前测试未覆盖完整八维 parity；`rt_contract.json` RT-18 项）；gates **PASSED**（`rt_gates.json` RT-18 项）。
- audit_reason：当前专用测试已经提供重要的 Phase 1 parity 证据：工具目录与 pinned catalog 比较、schema 与 dispatcher 参数一致性、身份工具 fail-closed、未知/Phase 2 工具拒绝、成功返回 envelope 结构。但 V3 的验收标准是八维完整 parity，而不是若干主要 dispatch 测试通过。OutputSchema 的结构检查也不能证明 OutputTaintPolicy 与 EffectParity。缺口因此限定为完整维度映射和两类运行时语义证明；gate PASSED 仅说明已登记目标通过，contract 仍 UNVERIFIED，故维持 PARTIAL。

#### RT-19 — Memory Compiler 不得依赖 SQLite Adapter 或 rusqlite

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PROVEN** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1 / BR-05 / NT-08
- umbrella_issues：#1868（Memory Compiler & Producer Publication）
- registered_test：`python -m pytest scripts/ci/test_rt_19_crate_layering.py -v`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-19 项；目标 `scripts/ci/test_rt_19_crate_layering.py`，按 pytest 文件执行。
- actual_test_files：
  - `scripts/ci/test_rt_19_crate_layering.py`
  - `scripts/ci/check_crate_layering.py`
  - `scripts/ci/rt19_pending_removal.json`
- actual_test_functions：
  - `test_layer_matrix_covers_the_workspace_exactly_once`（`:139`）
  - `test_every_exemption_still_reproduces`（`:146`）
  - `test_no_reverse_edge_outside_the_exemption_list`（`:160`）
  - `test_compiler_declares_no_banned_dependency_or_feature`（`:172`）
  - `test_actual_banned_edges_equal_the_registered_baseline`（`:199`）
  - `test_head_baseline_is_subset_of_base_branch_baseline`（`:219`）
  - `test_empty_baseline_turns_a_banned_edge_into_a_hard_failure`（`:249`）
  - `test_expanding_the_baseline_fails_even_if_actual_matches_it`（`:253`）
  - `test_rusqlite_is_declared_in_no_dependency_table`（`:261`）
  - `test_no_compiler_source_references_the_rusqlite_api`（`:280`）
  - `test_default_graph_activates_neither_the_adapter_nor_rusqlite`（`:288`）
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 已覆盖；检查 manifest、依赖表、all-features/default graph、源码引用、baseline ratchet 与反向依赖边 | `test_rt_19_crate_layering.py:139-306` |
| 并发 | N/A；RT-19 验收依赖图边界与 baseline ratchet | `test_rt_19_crate_layering.py:139-306` |
| 故障注入 | 已覆盖策略负例；注入新 banned edge、扩大 baseline、残留依赖声明时必须失败 | `test_rt_19_crate_layering.py:249-278` |
| 跨租户 | N/A；本 RT 不涉及租户数据访问 | `test_rt_19_crate_layering.py:172-217` |
| 物理落盘 | N/A；本 RT 验收 Cargo manifest、源码与依赖解析图 | `test_rt_19_crate_layering.py:172-306` |
| 跨进程 | N/A；Cargo metadata/tree 子进程用于解析依赖，不代表跨进程业务协议验收 | `test_rt_19_crate_layering.py:83-99,118-132` |
| 时序与 Epoch | 部分覆盖；head baseline 与 base branch baseline 的 subset ratchet 具有版本比较，但不涉及业务 Epoch | `test_rt_19_crate_layering.py:42-80,219-247` |

- gaps：N/A（本轮裁决无未覆盖的强制验收缺口）。
- registry_status：contract **PASS**（命令、目标路径和 `coverage_complete=true` 已登记；`rt_contract.json` RT-19 项）；gates **PASSED**（`rt_gates.json` RT-19 项）。
- audit_reason：RT-19 测试不只检查当前 Cargo 图，还检查 `memory-compiler` manifest 中 banned dependency/feature 不存在、源码不引用 rusqlite、default 与 all-features graph 不包含禁用依赖，并以 baseline ratchet 防止新增边或扩大豁免掩盖新边。测试还包含故意注入 banned edge、扩大 baseline 等负例，验证门禁确实会失败。contract 命令与 gate 目标均指向同一测试文件，且覆盖标记完整，故按矩阵判 PROVEN。

#### RT-20 — 十四个 Crate 与 brain-bench 依赖图及 NT-10 Runtime Stress

- verdict / evidence_commit_sha / v3_section / blocking_requirements（BR）/ normative_requirements（NT）：**PARTIAL** / `40afc35eb83761aa0f64dac893198bb064542a49` / §3.1、§3.3 / BR-05 / NT-08、NT-10
- umbrella_issues：#1874（Phase 1 Minimal Vertical Slice & Rust Reference Implementation）
- registered_test：`python -m pytest scripts/ci/test_rt_20_crate_graph.py -v`
- gates_target：`scripts/ci/rt_gates.json` 中 RT-20 项；目标 `scripts/ci/test_rt_20_crate_graph.py`，按 pytest 文件执行。NT-10 benchmark 位于 `benchmarks/brain-bench/benches/nt10.rs`，但不属于该 pytest 命令本身。
- actual_test_files：
  - `scripts/ci/test_rt_20_crate_graph.py`
  - `scripts/ci/check_crate_layering.py`
  - `benchmarks/brain-bench/benches/nt10.rs`
  - `crates/memory-storage-sqlite/tests/rt_12_online_forget.rs`
  - `crates/memory-storage-sqlite/tests/rt_13_maintenance_reader_contention.rs`
- actual_test_functions：
  - `Rt20DependencyGraphTests.test_workspace_membership_is_pinned`（`:44`）
  - `Rt20DependencyGraphTests.test_each_member_maps_to_its_physical_crate`（`:60`）
  - `Rt20DependencyGraphTests.test_layer_order_is_contiguous_and_each_layer_owns_members`（`:73`）
  - `Rt20DependencyGraphTests.test_no_cross_layer_reverse_edges`（`:83`）
  - `Rt20DependencyGraphTests.test_dependency_graph_is_acyclic`（`:98`）
  - `Rt20DependencyGraphTests.test_concurrent_metadata_resolution_matches_the_serial_baseline`（`:119`）
  - `Rt20DependencyGraphTests.test_concurrent_graph_derivation_is_deterministic_and_acyclic`（`:138`）
  - `Rt20DependencyGraphTests.test_dense_synthetic_graph_stays_acyclic_and_stable_under_stress`（`:162`）
  - NT-10 scenario functions：`long_read_transaction_wal`（`nt10.rs:298`）、`t2_physical_cleanup_latency`（`:349`）、`crash_recovery`（`:372`）；这些函数当前返回 `unsupported`，不计为已完成测试。
- 边界覆盖表：

| 边界 | 覆盖 | 证据（文件:行号 或 执行输出）|
|---|---|---|
| 断言完整性 | 部分覆盖；pytest 覆盖 workspace membership、layer ownership、reverse edge、acyclicity 与 concurrent graph derivation，但 NT-10 runtime scenarios 不完整 | `test_rt_20_crate_graph.py:44-184`；`nt10.rs:298-388` |
| 并发 | 部分覆盖；依赖 metadata 与图推导并发稳定性有测试，但不等价于 Forget/Read/Index 生产运行时压力测试 | `test_rt_20_crate_graph.py:119-184` |
| 故障注入 | 部分覆盖；合成图注入 cycle 并断言检测成功，但缺少 production crash-injection fixture | `test_rt_20_crate_graph.py:162-184`；`nt10.rs:372-388` |
| 跨租户 | 部分覆盖；NT-10 有 multi-tenant scan 场景函数，但它不弥补其他 runtime 场景未执行 | `nt10.rs:227-264` |
| 物理落盘 | 部分覆盖；RT-12/13 对 Forget/T2 物理状态有独立测试，但 NT-10 的长 reader WAL、T2 latency 与 crash recovery 场景未能执行 | `rt_12_online_forget.rs:320-414`；`rt_13_maintenance_reader_contention.rs:155-430`；`nt10.rs:298-388` |
| 跨进程 | 部分覆盖；NT-10 有 crash recovery scenario 声明，但缺少 crash injection harness 与 interrupted-transaction fixture | `nt10.rs:372-388` |
| 时序与 Epoch | 部分覆盖；NT-10 包含 T1 latency 与 idempotent retry 场景，但长 reader WAL/T2 cleanup latency/crash recovery 仍为 unsupported | `nt10.rs:328-388` |

- gaps：
  - **RT-20-G1**
    - 缺失边界：NT-10 长时间 production reader 持有期间的 WAL 增长与 checkpoint 行为。
    - 现有证据为何不足：`long_read_transaction_wal` 明确返回 unsupported，原因是 `SqliteMemoryStorage` 没有公开 read transaction/snapshot handle，也没有 WAL/checkpoint metrics（`nt10.rs:298-325`）。
    - 补测要求：在 production Storage API 提供受控 read snapshot 与 WAL/checkpoint metrics 后，新增 `nt10_long_reader_wal_growth` 测试；并发保持该 snapshot、执行 T1/T2，断言 WAL 增长、checkpoint busy 状态与 reader 释放后的恢复结果。
  - **RT-20-G2**
    - 缺失边界：NT-10 对 T2 物理清理延迟的可测量完成证明。
    - 现有证据为何不足：`t2_physical_cleanup_latency` 明确返回 unsupported；当前 public API 未暴露 production physical-cleanup job、completion receipt 或 reclamation watermark（`nt10.rs:349-369`）。不能用 benchmark fixture teardown 的文件删除时间代替生产 T2 SLA。
    - 补测要求：提供可观察的 T2 cleanup job、completion receipt 与 reclamation watermark；新增 `nt10_t2_physical_cleanup_latency` 测试，记录从已提交 T1 debt 到 T2 完成/Canary zero-hit 的时延，并断言达到 V3 规定的 SLA。
  - **RT-20-G3**
    - 缺失边界：真实 interrupted transaction 的 crash recovery。
    - 现有证据为何不足：`crash_recovery` 明确返回 unsupported，原因是缺少 crash-injection harness 与 interrupted-transaction recovery fixture；正常关闭后 reopen 不能代表崩溃恢复（`nt10.rs:372-392`）。
    - 补测要求：新增 `nt10_crash_recovery` 集成测试，使用受控子进程在事务提交边界前后注入 abrupt termination；重启后检查 D Fence、canonical projection、FTS、cleanup debt 与恢复报告的一致性，证明未提交事务回滚、已提交事务不丢失。
  - **RT-20-G4**
    - 缺失边界：NT-10 runtime scenario 的完整 CI 注册与验收结果汇总。
    - 现有证据为何不足：contract command 只运行 `test_rt_20_crate_graph.py`，`coverage_complete=false`，且该文件的八项测试主要证明 crate graph 与图算法并发稳定性（`rt_contract.json` RT-20 项；`test_rt_20_crate_graph.py:44-184`）。NT-10 的 benchmark scenario 需要单独执行；本基线的实测输出中 `long_read_transaction_wal`、`t2_physical_cleanup_latency`、`crash_recovery` 三项为 `SKIPPED ... unsupported`，不能由 pytest 的 PASS 或 Architecture Gates 的 20/20 代替。
    - 补测要求：建立独立 NT-10 CI job，显式运行 `cargo bench --offline -p brain-bench --bench nt10 -- --test`；将每个 scenario 的 executed/skipped/failed 状态写入机器可读报告；要求所有 V3 必测 scenario 均 executed，任何 unsupported/skipped 均使 RT-20 保持非完成状态。
- registry_status：contract **UNVERIFIED**（命令只覆盖 `test_rt_20_crate_graph.py`，`coverage_complete=false`，登记原因明确指出 concurrent stress coverage 缺失；`rt_contract.json` RT-20 项）；gates **PASSED**（`rt_gates.json` RT-20 项）。本基线 NT-10 实测另有三项 unsupported：`nt10/long_read_transaction_wal`、`nt10/t2_physical_cleanup_latency`、`nt10/crash_recovery`。
- audit_reason：RT-20 的 crate graph 半部并非没有覆盖：pytest 检查 14 个 layered packages 加 brain-bench 的 workspace membership、crate 目录归属、层级顺序、reverse edge、acyclicity，并对 metadata resolution 与图推导做并发压力验证；合成图还注入 cycle 验证算法能识别异常。但这不能代替 NT-10 的 production runtime stress。实测 NT-10 中三个 scenario 因生产 API 缺失而 unsupported；contract command 也只运行 graph pytest，不执行 NT-10。故本条保留四个可执行缺口：long-reader WAL、T2 latency、crash recovery，以及将 runtime scenarios 接入独立 CI 并要求完整执行。

## 4. 缺口索引（Gap Register）

| gap_id | gate | verdict | 缺失边界 | umbrella | 状态 | 补测入口（测试文件路径建议） |
|---|---|---|---|---|---|---|
| RT-01-G1 | RT-01 | PARTIAL | 七个 Ports 全部绑定同一 `ActiveWriteTx` 的端到端证明 | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` |
| RT-01-G2 | RT-01 | PARTIAL | 七个 Ports 联合故障回滚 | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs` |
| RT-02-G1 | RT-02 | PARTIAL | 生产可触达的 FTS 写入口全部受 D Authority 保护 | #1867 | OPEN | `crates/memory-storage-sqlite/tests/rt_02_fts_authority.rs` |
| RT-02-G2 | RT-02 | PARTIAL | contract exact selector 必须执行非零测试数 | #1867 | OPEN | `scripts/ci/test_check_rt_contract.py` |
| RT-06-G1 | RT-06 | PARTIAL | 专用 PermissionEpoch 测试必须完整绑定 gate case | #1872 | OPEN | `crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs` |
| RT-07-G1 | RT-07 | PARTIAL | generation 为零时必须保持 unknown | #1869 | OPEN | `crates/memory-runtime/tests/rt_07_watermark_conversion.rs` |
| RT-10-G1 | RT-10 | PARTIAL | 非 clean Trust/Taint 输入在三种 CachePolicy 下语义等价 | #1870 | OPEN | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` |
| RT-18-G1 | RT-18 | PARTIAL | 八维 parity 的逐项独立断言与 OutputSchema 映射 | #1873 | OPEN | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` |
| RT-18-G2 | RT-18 | PARTIAL | OutputTaintPolicy 与 EffectParity 运行时证明 | #1873 | OPEN | `crates/bmcp-server/tests/rt_18_catalog_parity.rs` |
| RT-20-G1 | RT-20 | PARTIAL | production long-reader snapshot 下 WAL 增长与 checkpoint 行为 | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G2 | RT-20 | PARTIAL | production T2 cleanup job 的 latency/receipt/watermark | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G3 | RT-20 | PARTIAL | interrupted transaction crash recovery | #1874 | OPEN | `benchmarks/brain-bench/benches/nt10.rs` |
| RT-20-G4 | RT-20 | PARTIAL | NT-10 scenario 独立 CI 注册及 unsupported 阻断规则 | #1874 | OPEN | `scripts/ci/test_rt_20_crate_graph.py`、`benchmarks/brain-bench/benches/nt10.rs` |

## 5. 注册器状态与独立判定的差异登记

本节将 contract registry 的执行/覆盖状态、gates 的实时执行报告状态与本台账基于源码和实测作出的 verdict 分开记录。**registry/执行报告状态不是 verdict 的替代物**：contract 的 `PASS` 只说明其登记命令满足 checker 条件；gates 的 `PASSED`（来自 `check_rt_gates.py --run` 及其 `rt-gates-report.json` 输出）只说明 gate 登记的目标已通过，不自动证明 V3 的全部覆盖要求。

### 5.1 全局状态

| 注册器 | 基线实测状态 | 含义 |
|---|---|---|
| `scripts/ci/rt_contract.json` + `check_rt_contract.py` | **3 PASS / 17 UNVERIFIED** | 仅 RT-12、RT-13、RT-19 达到 contract checker 的 PASS 条件；其余 17 条因空命令、缺失路径、覆盖不完整或 selector/预期标记不满足而保持 UNVERIFIED |
| `scripts/ci/rt_gates.json` + `check_rt_gates.py` | **20/20 PASSED（`rt-gates-report.json` artifact 背书，含 `commit_sha`）** | 20 个 gate 记录的目标通过；不表示 contract coverage 完整，也不表示 NT-10 所有 runtime scenarios 均已执行；注册器内已无 `status` / `evidence_run_url` 字段 |

### 5.2 逐条差异

| RT | contract | gates | 本台账 verdict | 差异原因 |
|---|---|---|---|---|
| RT-01 | UNVERIFIED | PASSED | PARTIAL | gate 通过现有 UoW 测试，但没有七个 Ports 同一 `ActiveWriteTx` 的联合成功/失败证明 |
| RT-02 | UNVERIFIED | PASSED | PARTIAL | contract exact selector 与真实函数名不匹配；实测 `running 0 tests`、`1 filtered out`、退出码 0；gate 使用真实 case 名，但生产可触达 raw FTS 写入口是否可绕过仍未闭合 |
| RT-03 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | 源码有并发 Forget/Read/Index 专用测试；contract 的空命令与旧说明未反映实际测试 |
| RT-04 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | Evidence 私有构造、serde 拒绝、篡改拒绝及正向验证有直接测试；contract 未登记命令 |
| RT-05 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | domain cursor/epoch 类型隔离及 runtime principal/tenant/scope replay rejection 已有直接测试 |
| RT-06 | UNVERIFIED（`command=[]`） | PASSED | PARTIAL | 专用测试独立执行 4/4，但 gate 的 `planned_test_paths` 未完整绑定专用文件四个函数 |
| RT-07 | UNVERIFIED（`command=[]`） | PASSED | PARTIAL | 专用测试独立执行 8/8，但 gate 声明的 zero-generation case 在源码中没有对应测试函数 |
| RT-08 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | Region Stage transition 与 User/Assistant history ordering 有专用测试 |
| RT-09 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | Thinking readback、digest invalidation、lifecycle/body-state 组合有专用测试 |
| RT-10 | UNVERIFIED（`command=[]`） | PASSED | PARTIAL | 三种 policy 的现有测试始终使用 clean taint，未验证非 clean Trust/Taint 差分等价 |
| RT-11 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | whole-ConversationTurn rotation 测试存在，且包含 ToolCall/ToolResult 完整性断言；contract 的“未注册”说明过期 |
| RT-12 | PASS | PASSED | PROVEN | contract 命令与 gate 均通过；另有专用 T1/T2 测试验证原子提交、旧 reader、幂等与 cleanup |
| RT-13 | PASS | PASSED | PROVEN | contract 命令、gate 六个 case 与专用测试文件相符 |
| RT-14 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | `rt_14_each_purge_artifact_is_audited_separately` 已存在；contract 的空命令及“无独立 matrix”说明过期 |
| RT-15 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | transport identity end-to-end 测试已存在；contract 的旧说明未反映专用测试 |
| RT-16 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | cross-tenant search/read、spoofing、no-disclosure 测试已存在；contract 的旧说明过期 |
| RT-17 | UNVERIFIED（`command=[]`） | PASSED | PROVEN | `ContentTrust`、`TaintSet`、`untrusted_source()` 均存在；`unverified_reason` 声称这些符号不存在，属于过期事实 |
| RT-18 | UNVERIFIED（`command=[]`） | PASSED | PARTIAL | gate 覆盖已测的 Phase 1 catalog/schema/authz/return 维度，但完整八维 parity、OutputTaintPolicy 与 EffectParity 仍缺证据 |
| RT-19 | PASS | PASSED | PROVEN | contract pytest、crate layering gate 与源码/依赖图断言对应 |
| RT-20 | UNVERIFIED（`coverage_complete=false`） | PASSED | PARTIAL | contract command 只执行 crate graph pytest，不执行 NT-10 benchmark；三项 NT-10 runtime scenario 实测 unsupported，第四项为 CI 注册/完整执行闭环 |

### 5.3 必须保留的注册器纠偏事实

1. **RT-02 零测试退出码 0**：contract 中登记的精确测试名为 `rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected`，源码实际函数名为 `rt02_d_fence_advanced_in_same_tx_fails_closed`。`--exact` 使用登记名时，输出 `running 0 tests`、`1 filtered out`，退出码仍为 0。checker 必须验证目标测试实际执行数量及测试标记，不能只依赖退出码。
2. **RT-17 `unverified_reason` 过期**：`ContentTrust`、`TaintSet`、`untrusted_source()` 已在 `crates/memory-domain/src/trust.rs:161,196,217` 定义；该条 UNVERIFIED 是 registry 内容陈旧，不是符号不存在。
3. **RT-03、RT-14、RT-18 `command=[]`**：三个 RT 均有专用测试文件并被 `rt_gates.json` 登记，但 contract 没有可执行命令。应补齐 contract 注册，不应将空命令解释为源码不存在。
4. **RT-20 command 不等同 NT-10**：`test_rt_20_crate_graph.py` 覆盖 crate graph、层级与图算法并发稳定性；NT-10 的长 reader WAL、T2 cleanup latency、crash recovery 是独立 runtime benchmark scenario。pytest PASS 和 gate PASSED 不能替代 NT-10 完整执行。
5. **gates 20/20 与 PARTIAL 并不矛盾**：gate 的 PASSED 是其当前登记目标的执行状态；PARTIAL 表示 V3 要求的证据集合仍存在明确缺口。RT-01、RT-02、RT-06、RT-07、RT-10、RT-18、RT-20 必须在对应 gap 全部关闭并重新核验后，才能重新裁决。

## 6. 双语同步与后续维护

1. 中文文件 `13-engineering-decisions/rt-evidence-ledger.md` 与英文文件 `13-engineering-decisions/rt-evidence-ledger.en.md` 必须保持同一证据基线 SHA、相同 RT verdict、相同 gap_id、相同 umbrella issue、相同 contract/gates 状态。翻译可以调整语序与术语表达，但不得改变证据结论或弱化缺口。
2. 每次更新任一语言版本时，必须同步更新另一版本，并逐项比对：
   - `evidence_commit_sha` 与 `Last verified` 必须为完整 40 位 SHA；
   - RT-01 至 RT-20 的 verdict 必须一致；
   - Gap Register 的 gap_id、数量、状态与补测入口必须一致；
   - umbrella issue 映射必须一致；
   - contract 与 gates 的逐条状态和差异原因必须一致。
3. V3 契约 `13-engineering-decisions/architecture-freeze-v3-contract.md` 是规范要求的来源；`scripts/ci/rt_contract.json` 是 contract checker 的可执行登记来源；`scripts/ci/rt_gates.json` 是 gate target 的登记来源（门禁状态仅由实时 `check_rt_gates.py --run` 及其 `rt-gates-report.json` 输出报告给出）。本台账是证据与裁决索引，不取代上述文件，也不具有修改其规范条款或门禁行为的效力。
4. 本台账不得通过修改 verdict 描述、Gap Register 或双语文字来改变任何门禁定义。若要改变 BR/NT 验收要求、contract command、required paths、coverage_complete、gate target 或 case selector，必须分别修改其权威源文件并按仓库流程审查；随后重新运行相应 checker/gates 并记录新 SHA。
5. 对任何 gap 的关闭，必须同时提供可定位的源码测试、实际执行记录、非零测试执行证明，以及与对应 BR/NT 条款的映射。仅新增测试函数但未纳入 gate/contract，或仅将 registry/报告状态标为 PASSED/PASS，均不足以关闭 gap。
6. 本次核验无法由源码行号或执行输出支持的细节必须标记 `UNVERIFIED-BY-ME`，不得以推断填补；后续维护者应在对应基线重新读取并补齐证据后再更新状态。

## 7. 结论

本基线裁决为 **13 PROVEN / 7 PARTIAL**；剩余关闭证据为 `RT-01-G1`、`RT-01-G2`、`RT-02-G1`、`RT-02-G2`、`RT-06-G1`、`RT-07-G1`、`RT-10-G1`、`RT-18-G1`、`RT-18-G2`、`RT-20-G1`、`RT-20-G2`、`RT-20-G3`、`RT-20-G4`。
