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
你的反对意见成立，我采纳。按你第 28-37 行给出的方案实施：

1. `VerifiedAuthorization::from_authority_decision` 保持私有（crate 内部，仅供 trait 内部默认方法使用）。
2. `pub trait AuthorizationAuthority: Send + Sync` 上：
   - 必须由实现者提供的是 `fn decide(&self, request: &AuthorizationRequest) -> Result<AuthorizationDecision, AuthorizationError>;`（原始决策，不含任何「已校验」包装）；
   - `fn authorize(&self, request: &AuthorizationRequest) -> Result<VerifiedAuthorization, AuthorizationError>` 改为 trait 默认方法，内部调用 `self.decide(request)?` 后用私有构造器封装。这样外部实现者既拿不到构造函数，也不能在 `authorize` 里注入自制凭证。
   - `revalidate`、`permission_epoch_high_watermark`、`is_decision_revoked`、`current_time` 保持现有签名与默认实现（默认仍 Err(AuthorityUnavailable)）。
3. 更新 `UnavailableAuthorizationAuthority`：`decide` 返回 `Err(AuthorityUnavailable)`，`authorize` 走默认方法即自然 fail-closed；其余方法不变。
4. 更新测试内 `TestAuthority`：`decide` 承载原来的 decision 构造逻辑；`authorize` 不覆盖（用默认）。既有 20+ 测试的断言值一个字都不许改。
5. 负向证据：
   a. 在 **pub** 的 `AuthorizationAuthority` trait 文档上挂 `compile_fail` doctest：外部 crate 无法 `memory_authorization::VerifiedAuthorization::from_authority_decision(...)`；
   b. 在 **pub** 的 `AuthorizationCapability` 文档上挂 `compile_fail` doctest：外部 crate 无法用结构体字面量构造 capability（字段私有）；
   c. 运行期负向测试 `caller_decision_alone_is_not_a_capability`：构造一个形状完美（Allow + authenticated=true + 合法 decision_ref）的 `AuthorizationDecision`，断言 `UnavailableAuthorizationAuthority.authorize(&request())` 仍是 `Err(AuthorizationUnavailable)`，并且无法经任何公开路径得到 `AuthorizationCapability`；再用 `TestAuthority` 走 `authorize()` 拿到 capability，断言 `validate_capability` 在 `UnavailableAuthorizationAuthority` 下 fail-closed 为 `Err(AuthorityUnavailable)`。
   d. 保留全部既有负向断言不变。
6. clippy -D warnings 必须过；doctest 里的代码若触发 unused/unsafe 警告要处理（例如用 `# fn main() {}`、`let _ = ...`），但 compile_fail 必须是因为目标 API 不可见而失败，而不是语法错误——请在注释里写明预期错误码 E0603/E0423/E0616 之类。

输出：第一块 4 反引号围栏给完整新文件全文（rust，无省略、无行号）；第二块 4 反引号围栏给 PR 正文 Markdown；最后 10 行内说明改动行区间与理由。不要反问。

