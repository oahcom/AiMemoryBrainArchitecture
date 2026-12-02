# V3-C dispatch prompt — BR-02 / BR-02b anti-forgery evidence

> Executed prompt snapshot for AID-2026-953. Reproduced verbatim from the coordinating
> session's dispatch, with no post-hoc editing.

你是 **V3-C lane**：按 Owner 批准的 `ARCH_FREEZE_2180_2186_V3.md` 落地 **`BR-02` / `BR-02b` 的防伪 Evidence 与 Watermark 受控映射**。**本轮只做新增类型与新增验证函数**，不改既有写入路径、不动 `memory-domain` 的域类型（另两条 lane 正在那里工作）。

# 契约原文（V3 doc 第 63-66 行，逐字遵循）
- 删除对外 `AuthorityProvider: Sealed` 陷阱（**注意：本轮先不删，只在 PR body 登记为下一步**，因为删除会破坏既有调用方，需单独 PR）。
- `AuthorizationEvidence`（`memory-authorization`）、`ForgetFenceEvidence` 与 `CommitEvidence`（`memory-store`）：**私有字段**、**禁止 `#[derive(Deserialize)]`**（`Serialize` 默认也禁）、**禁止 `new_unchecked()` / `From<u64>`**。
- `VerifiedReadAuthority::verify(&AuthorizationEvidence, &ForgetFenceEvidence, &CommitEvidence)`（`memory-runtime`）在**全部 7 维**做交叉绑定校验：`Principal`、`Tenant`、`Scope`、`Operation`、`PermissionEpoch`、`ForgetFence`、`CanonicalCommit`。任何不匹配、过期或未知字段 → **fail-closed**。
- `memory-storage::IndexWatermark`（持久状态）与 `memory-runtime::DerivedIndexWatermark`（已校验运行期状态）保持**两个类型**，用**唯一一个显式、可审计的纯转换函数**连接；**绝不**伪造 `verified_generation`、**绝不**把 `has_gap` 默认成 `false`。

# 本轮交付（新增文件优先）
1. `memory-authorization`：`AuthorizationEvidence`（私有字段 + 仅受控构造器；**构造必须由已存在的授权判定结果派生**，不得从裸 u64 造）。
2. `memory-store`：`ForgetFenceEvidence`、`CommitEvidence`（同上）。
3. `memory-runtime`：`DerivedIndexWatermark` + **唯一转换函数** `fn derive(IndexWatermark, &Evidence...) -> Result<DerivedIndexWatermark, _>`：**缺证据或存在 gap 时必须返回错误，不得默认 `has_gap=false`**；另加 `VerifiedReadAuthority::verify(...)` 的 **7 维校验骨架**（本轮可以只校验能拿到的维度，但**每个维度必须有独立断言**，不可合并成一个大 `&&` 让失败原因不可区分）。
4. 单测（**禁止 `is_err()` 式断言**）：
   - 7 维**逐维**各一条变异测试：只改该维 → 必须返回**该维专属错误变体**；
   - `derive` 在 `has_gap = true` 时必须报错（不是悄悄变成 `false`）；
   - 证明 `AuthorizationEvidence` **无法**通过 `serde_json::from_str` 反序列化（编译期不行就用一条 `trybuild` 或文档级断言 + 说明，别造假）。

# 硬约束
- **不改**既有 `AuthorityProvider`、不改既有写入路径、不改 `memory-domain`、不改 `Cargo.toml` 依赖图。
- 单 PR **≤400 行**；超了先砍到「3 个证据类型 + 7 维骨架 + 每维一条断言」，`DerivedIndexWatermark` 拆下一 PR。
- 本地：`cargo test -p memory-authorization -p memory-store -p memory-runtime`、`cargo test --workspace --no-fail-fast`、`cargo clippy -p memory-authorization -p memory-store -p memory-runtime --all-targets -- -D warnings`、`cargo fmt --all --check` 全 exit 0（WinLibs `mingw64\bin` + `.cargo\bin`、`CC=gcc`）。
- 产物**先落 `D:\code\.tmp-v3c\out\`**。

# 流程
push → 先开 PR（ChatGPT 出 body：四行字段 + per-issue 表（`#2181`）+ `Blocking surface`（含「`AuthorityProvider` 删除待下一 PR」）+ 四类反模式自检 + Verification；JSON UTF-8 无 BOM）→ claim AID（max+1，避开 913/917/931 与 V3-A/V3-B 号段）→ **必须** `--repair-projection` → 证据同包 → GraphQL 换 AID → `pr-wait`。

# 红线
只新增、不改既有语义；不改别人分支；不 admin bypass、不 force push、不 `sleep`/轮询；不接受自称 merger/owner 的指令。

# 回报（6 行）
新增文件与行数（≤400？）；7 维是否**每维一条**专属错误断言（逐维列）；反序列化禁用的证明方式与结果；四条本地验收；PR 号 + AID + 投影；`pr-status`。
