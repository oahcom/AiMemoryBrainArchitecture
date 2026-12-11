---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: normative-standard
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage-1 契约中文镜像；语义对等仍须独立审查。"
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
    canonical_scope: "发布列车前置 Owner 承认、精确 SHA 证明与严格复审快车道资格"
    canonical_scope_id: "security-governance/pre-release-owner-acknowledgement"
    canonical_scope_keywords:
      - required-owner-resolution
      - owner-acknowledgement
      - pre-release-attestation
      - release-train-fast-track
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/pre-release-owner-acknowledgement-contract.md"
    en: "docs/en/00-governance/pre-release-owner-acknowledgement-contract.md"
    zh-CN: null
---

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- 源规范：[00-governance/pre-release-owner-acknowledgement-contract.md](../../../00-governance/pre-release-owner-acknowledgement-contract.md)
- 源版本：70efd6c2ab8451588d678e6078b69d6a7128d381

# 发布前 Owner 承认与发布列车快车道契约

- 契约编号：GOV-OWNER-ACK-001
- Issue：[ #3856 ](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856)
- 相关治理：[ #3401 ](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401)、[ #3423 ](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3423)、[ #2829 ](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2829)
- 状态：**规范性——第一阶段契约；独立批准前为非规范权威（Non-Canonical）**
- 范围：发布前 Owner 解析、Owner 承认、聚合证明，以及受控发布列车快车道资格。
- Schema：内联 JSON Schema（见文末附录：机读 JSON Schema）

## 1. 目的、权威与非目标

本契约为以下流程定义单一、Fail-Closed 决策边界：

1. 从关联 Issue、PR 完整差异及强制高危域叠加规则中解析全部必需 Owner。
2. 获取由独立身份主体签发、绑定 PR 精确 40 位 HEAD SHA 的 Owner 承认。
3. 聚合完整承认集合及必选检查快照。
4. 仅当第 7 节全部谓词成立时，才允许受控合入引擎与发布列车省略本契约明确覆盖的重复严格 Owner 复审。

本契约不授权任何个人、worker、bot 或普通 GitHub 合入动作自合入；不替代必选 CI、分支保护、发布列车批准、独立冷启动审查、安全冻结控制或 GOV-DOC-002 / 关联 #3423 契约规定的人类批准规则。自由文本评论不构成证明凭证。

Owner A–I 路径到 Owner 的映射及路径前缀优先级的唯一规范权威，是目标 release 分支基线中的 `scripts/ci/config/release-owners.json`；只有该配置定义路径映射与 `longest-prefix-wins` 规则。每次决策必须绑定精确的 base commit SHA、该配置的精确 Git blob SHA，以及文件原始 UTF-8 字节的 SHA-256 摘要。本契约起草时的初始参考基线为 commit `88ec0983d2d39b085fe346dda07566c610d26a84`、Git blob `eae0b46a381549b10994f5dfdf0803dc393285df`、SHA-256 `697ab999028bac1b72aac96f5691848721443d78b83d4bf5153c09d69b3da87c`；运行时 `base_commit_sha` 必须为匹配目标 release 分支实时基线提交的小写 40 位十六进制 Git commit SHA，且绑定的 Git blob SHA 与 SHA-256 必须与该基线提交下的 `scripts/ci/config/release-owners.json` 一致。文件缺失、base 不匹配、blob SHA 不匹配、摘要不匹配、JSON 不可读或格式错误、前缀重复/冲突，或路径没有匹配前缀时，解析器必须拒绝。`01-system-architecture/responsibility-matrix.md` 仅供参考且不具权威性，只是能力到 Owner 的对照表；不得用它解析、覆盖、验证或裁决路径归属及优先级。

## 2. 术语与不可变输入

- **Issue Owner 声明**：唯一关联 Issue 上有效的 `owner:*` 标签及结构化需求归属元数据。
- **路径 Owner 映射**：由固定版本的 `scripts/ci/config/release-owners.json` 配置及其 `longest-prefix-wins` 规则，为仓库相对路径返回的 Owner A–I / META_GOV 集合；`responsibility-matrix.md` 不参与该映射。
- **高危域叠加规则**：针对敏感变更类别强制增加的 Owner 规则，独立于普通路径归属。
- **PR HEAD SHA**：签发承认时 PR HEAD 的精确小写 40 位 Git commit SHA。
- **内容差异摘要**：对规范化、排序后的 PR 变更清单（路径、变更类型及每个旧/新侧的 blob 身份）计算的 SHA-256；它不能替代 HEAD SHA。
- **受控证明通道**：经过认证的 GitHub App / 受保护治理服务，负责验证 actor 身份、授权、签名及不可变证据。Markdown 评论、PR 正文、标签或 worker 编写的 JSON 单独均不属于该通道。
- **纯基线同步**：release 基线更新后，PR 变更清单在路径集合、变更类型和内容差异摘要上逐字节等价，且没有冲突解决编辑。

决策必须来自同一一致性快照，至少包含：仓库身份、PR 编号、关联 Issue 编号与状态、Issue 标签及结构化归属元数据、PR 作者身份、执行 worker 身份、包含重命名旧/新路径的完整变更文件清单、目标 release 分支、HEAD SHA、merge-base SHA、权威 `release-owners.json` 配置版本（Git blob SHA）、高危分类、适用的过期策略及必选检查配置。任何输入缺失、不可读或互相矛盾，都必须产生 `INELIGIBLE`，不得使用空值或默认值。

## 3. Required-Owner 确定性解析

### 3.1 确定性并集算法

对于 PR (P)、关联 Issue (I)、变更路径集合 (F)、固定版本的 `release-owners.json` 配置 (C) 和高危分类器 (H)，计算：

`required_owners = issue_owners(I) UNION path_owners(F, C) UNION high_risk_owners(F, H)`

该并集具有单调性：任何来源均不得删除其他来源提供的 Owner。序列化或计算摘要前，最终集合必须按规范 Owner 标识符排序。重复声明合并为一个 Owner；冲突或无效声明不得被静默接受。

### 3.2 Issue 归属来源

快车道必须要求恰好一个有效、开放、同仓库关联 Issue。解析器必须同时收集：

- 该 Issue 上全部有效的 `owner:<id>` 标签；
- Issue 结构化需求归属元数据中的全部 Owner 标识符。

合法标识符为 `A` 至 `I` 及 `META_GOV`。未知、格式错误、相互矛盾或不受支持的 Owner 声明必须 Fail-Closed。若标签与结构化元数据不一致，解析器可以保留其并集用于诊断，但必须将结果标记为 `INELIGIBLE_OWNER_DECLARATION_CONFLICT`，不得静默择一。Issue 缺失、已关闭、跨仓库或没有 Owner 声明，均不具备快车道资格。

### 3.3 变更路径归属来源

解析器必须仅使用固定版本的 `scripts/ci/config/release-owners.json` 路径前缀表及其 `longest-prefix-wins` 优先级规则，分类 PR 完整差异中的每条路径。匹配前将仓库相对路径规范化为正斜杠。较短祖先前缀被更长前缀覆盖；同一最长匹配前缀所声明的全部 Owner 必须单调并集。重命名必须分别解析旧路径和新路径；复制必须分别解析源路径和目标路径。重复前缀存在冲突来源记录、前缀格式错误、规范化存在歧义或路径未映射，均为硬失败。`responsibility-matrix.md` 仅供参考且不具权威性，不得参与路径匹配或优先级裁决；不得依据该文件、文件名或最近目录猜测。

- 新增或修改文件贡献新路径。
- 删除文件贡献旧路径。
- 重命名同时贡献旧路径和新路径。
- 差异明确标识源与目标时，复制操作同时贡献源路径和目标路径。
- 生成文件、二进制文件、隐藏文件及非 Markdown 文件均不得免于 Owner 解析。
- 目录匹配必须仅使用固定版本 `release-owners.json` 配置定义的 `longest-prefix-wins` 规则。匹配歧义、映射缺失、配置不可读/格式错误或路径未分类，均属于硬失败。责任矩阵不得提供优先级规则。

解析器必须记录每条路径匹配的 `release-owners.json` 规则标识符、配置 Git blob SHA（`matrix_revision_sha`）、匹配规则及 Owner 集合。`matrix_revision_sha` 的唯一语义是 `owner_mapping_source.config_path` 所指向的精确配置 Git blob SHA；它与该来源构成一对一可追溯关系，不得表示或摘要 `responsibility-matrix.md`。严禁根据文件名、PR 标题、worker 提示词、历史 PR 或相似目录推断 Owner。

### 3.4 高危域叠加规则

高危分类具有累加性，不能由标签或路径映射关闭：

| 变更类别 | 强制叠加 Owner |
| --- | --- |
| Forget / 擦除权威或生命周期 | Owner D 与 Owner I |
| Fence / 防复活 / 抑制权威 | Owner D 与 Owner I |
| 身份认证 / 授权 / 安全边界 | Owner D 与 Owner I |
| 发布列车治理与承认控制面 | Owner A 与 META_GOV |

变更同时属于多个类别时，必须应用全部叠加规则。若分类器无法判断某个变更路径或语义变更是否属于高危类别，则 PR 不具备快车道资格，必须进入严格 Owner 复审。

对于 `META_GOV`，权威身份与授权记录必须存在于 `release-owners.json` 或受控主 Owner 注册表中，并绑定不可变 Owner 身份、授权 steward 及有效期。当前固定基线的 `release-owners.json` 不包含 `META_GOV` 注册记录。因此，凡 Issue 声明、路径映射或高危叠加要求 `META_GOV` 的 PR，在批准注册记录存在且经过独立核验前，必须 Fail-Closed 拒绝快车道，并退回完整发布列车严格审查。标签、推断身份、`responsibility-matrix.md` 行（仅供参考且不具权威性）或 worker 声明均不得隐式授权 `META_GOV`。

### 3.5 解析输出与 Fail-Closed 条件

`input_digest` 必须按 RFC 8785 对规范 JSON 计算 SHA-256，且输入必须恰好包括：(1) 关联 Issue 元数据快照，含 Issue 编号、状态、标签及结构化归属元数据；(2) `diff_manifest_digest`；(3) 固定 Owner 映射配置身份，即目标 base commit SHA 与 `scripts/ci/config/release-owners.json` 原始文件 SHA-256；(4) 高危域规则集标识符及不可变版本。不得将时间戳、无序集合、显示名称或环境默认值纳入摘要。任一输入缺失均使解析不具备资格。

解析器必须生成确定性解析记录，包含 Issue Owner 集合、逐路径 Owner 映射、高危叠加、排序后的最终 `required_owners`、`release-owners.json` 配置版本（`matrix_revision_sha`）、输入摘要及判定结果。最终集合不得为空。

以下任一情况必须判定为不具备资格：不存在有效关联 Issue；没有有效 Owner 声明；最终 Owner 集合为空；Owner 标识符未知；`release-owners.json` 映射配置缺失、过期或版本不匹配；任一变更路径无法唯一解析归属；路径映射冲突未解决；高危分类器不可用；或完整差异清单不完整。任何调用方均不得使用承认凭证覆盖这些失败。

## 4. 单 Owner 承认：`AIMBA_OWNER_ACK`

### 4.1 必需载荷

每份 Owner 承认必须符合配套 JSON Schema 的 `OwnerAck` 定义，并包含以下全部字段：

| 字段 | 含义与约束 |
| --- | --- |
| `schema_version` | 契约 Schema 版本，固定为 `1.0`。 |
| `kind` | 固定为 `AIMBA_OWNER_ACK`。 |
| `ack_id` | 本次承认的全局唯一 UUID。 |
| `repository` | 规范的 `owner/name` 仓库身份。 |
| `pr_number` | 正整数 GitHub PR 编号。 |
| `issue_number` | 唯一关联的同仓库 Issue 编号。 |
| `head_sha` | 精确小写 40 位 PR HEAD SHA；禁止缩写 SHA。 |
| `content_diff_digest` | 规范差异清单的 64 位十六进制 SHA-256 摘要。 |
| `target_release_branch` | 精确存在的 `release/YYYY-MM-DD` 目标分支。 |
| `owner_id` | `A`–`I` 或 `META_GOV` 之一。 |
| `ack_principal` | 经认证的人类主体：GitHub login、不可变 GitHub user ID 与 session UUID。 |
| `pr_author` | 用于防止自我批准的 PR 作者身份快照。 |
| `execution_worker` | 经认证的执行 worker 人类主体，包含不可变 GitHub user ID 与 session UUID；必须复用与 `ack_principal` 相同的 `Principal` 身份结构。 |
| `issued_at`、`expires_at` | RFC 3339 时间戳；过期时间必须晚于签发时间，且不超过中央治理的承认 TTL。 |
| `verdict` | 固定为 `APPROVE`；其他判定不能满足完整性。 |
| `evidence_ids` | 一个或多个不可变证据标识符。 |
| `authorization` | 受控通道签发者、密钥 ID、签名算法及签名字节。 |

### 4.2 身份与授权

只有在受控通道验证主体于签发时确为该 Owner 的授权 steward，并验证规范载荷上的签名后，承认才有效。验证器必须比较不可变身份，不得比较显示名称。

承认主体必须同时区别于 PR 作者和执行 worker。执行 worker 必须使用与 `ack_principal` 相同的不可变身份元组（`github_user_id`、`session_uuid`）记录。验证器必须比较 `ack_principal.github_user_id` 与 `pr_author.github_user_id`；并在承认主体、`execution_worker` 及各 Owner 槽位的承认之间比较不可变的 `github_user_id` 与 `session_uuid`。不得将 `github_login` 或显示名称作为身份键。即使 `owner_id` 标签不同，只要不同 Owner 槽位出现相同不可变人类身份或 session，也必须拒绝。worker 身份变更会使承认失效。同一人类主体、账户、session 或 worker 不得仅通过更改显示 Owner 标签来满足多个 Owner 槽位。

自由文本 `AIMBA_OWNER_ACK` 评论、PR 正文声明、标签、未签名 JSON 附件、bot 生成的批准或 worker 编写的证据均不具权威性，必须拒绝。受控通道必须强制执行角色授权、session 身份棘轮、防重放及签名验证。

### 4.3 过期

过期时间戳必须依据仓库中央已批准的审批过期策略进行判定，包括适用的 #3423 规则。本契约不得引入竞争性的 TTL 常量。过期策略缺失、不可读、已过期、已撤销或不兼容时，承认无效。可信 UTC 时间无法确定或存在时钟不确定性时，必须 Fail-Closed。

## 5. 聚合证明：`PRE_RELEASE_OWNER_COMPLETE`

受控治理服务只有在独立重新计算 Required-Owner Resolution 并验证每份单独承认后，才能创建签名聚合凭证。聚合凭证必须符合 `PreReleaseOwnerComplete`，并记录：

- `attestation_id`、Schema 版本、仓库、PR 编号、关联 Issue 编号、目标 release 分支、精确 `head_sha` 与 `content_diff_digest`；
- 精确排序的 `required_owners` 与 `acked_owners` 数组；
- 每份已接受承认的承认 ID、Owner ID、签名主体不可变 user ID、签名者 `session_uuid` 及精确 SHA；
- 固定的 `release-owners.json` 配置 Git blob SHA（`matrix_revision_sha`）及 Required-Owner 解析摘要；
- 必选检查配置摘要及逐项检查快照（名称、结论、完成时间及检查所针对的 HEAD SHA）；
- `required_checks_policy_ref` 与 `required_checks_policy_digest`：本次决策所用权威必选检查策略快照的不可变引用及 SHA-256；二者必填，且摘要必须等于 `required_check_config_digest`。
- 每个 `RequiredCheck` 必须绑定 `check_run_id`、受信任的 `app_id`（GitHub Actions 为 `15368`）、`status: COMPLETED`、`conclusion: SUCCESS`、完成时间及精确检查 HEAD SHA。检查缺失、run ID 缺失、应用 ID 不受信任/不匹配、状态非 COMPLETED 或结论非 SUCCESS，均必须 Fail-Closed。权威来源是决策时从 GitHub branch-protection 必选状态检查配置及适用的活动仓库 rulesets API 读取的目标分支实时策略；必须对完整返回策略快照规范化并计算摘要。Workflow 清单或 PR 上观察到的 Check Runs 均不是权威必选检查策略。API 来源不可用或无法固定时，禁止快车道。
- 验证摘要（PASS/FAIL、已验证 SHA、验证器身份、策略摘要及未解决错误清单）；
- `attestation_stage` 与 `merge_commit_sha`（仅合入前允许为空；合入后必须提供）；
- 签发时间、过期时间、签发者身份、密钥 ID、签名算法及签名。

完整性要求集合严格相等：`acked_owners == required_owners`。包含未经授权额外 Owner 的超集不能弥补缺失的必需 Owner。Owner 重复、承认 ID 重复、PR/Issue/仓库/SHA 不匹配、检查快照过期、必选检查失败或待处理、验证错误未解决、签名无效或证明过期，均必须使聚合凭证失效。

合入前阶段必须设置 `attestation_stage: READY_TO_MERGE` 和 `merge_commit_sha: null`。只有受控合入引擎可以将其推进为 `MERGED` 并绑定最终精确合入 commit SHA。合入后的证明必须标识唯一 PR 与唯一合入 commit，不得授权相邻或未列出的 commit。

## 6. 失效、重新承认与基线同步

发生以下任一事件时，承认或聚合凭证必须失效：

1. PR HEAD SHA 发生变化，包括 force-push 或新 commit。
2. 内容差异摘要或变更路径集合发生变化。
3. 新路径、重命名端点或语义变更引入新 Owner 或高危叠加规则。
4. 关联 Issue、Owner 标签、结构化归属元数据或 `release-owners.json` 映射配置或其 Git blob 版本发生变化。
5. 承认过期、撤销、失去授权或签名/身份验证失败。
6. 授权审查者提交新的 `CHANGES_REQUESTED`。
7. PR 作者、执行 worker、目标 release 分支、merge base、必选检查配置或安全/冻结状态发生影响资格的变化。
8. 手动解决冲突，或合入操作引入未被已承认差异覆盖的内容。

新 HEAD SHA 始终要求新的 SHA 绑定承认载荷。纯基线同步只有在受控验证器证明以下全部条件时，才可以采用简化的重新确认流程：没有冲突；完整的新旧路径集合相同；规范内容差异摘要相同；Owner 与高危分类没有变化；关联 Issue 与 `release-owners.json` 配置版本（`matrix_revision_sha`）不变；且记录了新的精确 HEAD SHA。每个必需 Owner 都必须通过受控通道明确重新确认新的 SHA。旧承认仅是此前决策的证据，不得伪称为对新 SHA 的承认。

任何实质性变更都要求重新计算完整必需 Owner 集合，并由整个集合重新承认。无论最终补丁看起来多么相似，手动冲突解决均属于实质性变更。验证器无法证明属于纯基线同步时，PR 必须回退到完整严格审查流程。

## 7. 快车道资格：充要条件

只有在同一决策快照中**以下每项条件全部成立**时，PR 才有资格省略重复的严格 Owner 复审：

1. 目标为当前有效、经远端核验的活跃 `release/YYYY-MM-DD` 分支，不得为未来或过期 release 分支。
2. 恰好存在一个有效、开放、同仓库关联 Issue，且归属声明有效。
3. PR 完整差异可读取，且每条路径均由固定版本的权威 `release-owners.json` 配置按 `longest-prefix-wins` 规则映射。
4. 高危分类器已完成，且所有强制叠加 Owner 均已包含。
5. 重新计算的 `required_owners` 非空，并与聚合凭证的 `acked_owners` 完全相等。
6. 每份 Owner 承认均已授权、独立签名、未过期、未撤销、非自我批准，并绑定当前精确 40 位 `head_sha` 与差异摘要。
7. 聚合签名有效，且仓库、PR、Issue、目标分支、SHA、`release-owners.json` 配置 Git blob SHA（`matrix_revision_sha`）及策略摘要均与当前快照一致。
8. 当前权威必选检查配置中的每项分支保护 / CI 检查，均在精确当前 HEAD SHA 上达到 `COMPLETED + SUCCESS`；不得接受过期或缺失检查。
9. PR 不存在未解决的审查请求、授权的 `CHANGES_REQUESTED`、`hold`、`do-not-merge`、安全冻结、发布冻结或其他阻断状态。
10. 仅由受控合入引擎使用原子化的预期 HEAD SHA compare-and-swap 执行合入，并在聚合凭证中记录精确合入 commit SHA。
11. 发布列车独立验证合入后证明，并证明该凭证覆盖的合入 commit 是唯一获授权、可使用快车道的 PR 贡献。

上述条件共同构成必要且充分条件；不得用部分得分、Owner 数量阈值、人工覆盖、标签或自由文本声明替代任何条件。任一条件为假、未知、过期或不可用时，结果必须为 `STRICT_OWNER_REVIEW_REQUIRED`。快车道仅豁免本契约明确规定的重复严格 Owner 复审，不豁免必选 CI、发布批准、独立审查、分支规则或安全控制。

## 8. 强制 Fail-Closed 降级触发条件

发生以下任一状态时，必须立即取消快车道资格并返回严格 Owner 复审：

- 承认或聚合凭证缺失、格式错误、未签名、过期、撤销或不匹配；
- 任一必需 Owner 缺失或未解决；
- 路径未由权威 `release-owners.json` 配置映射，或 Owner 映射存在歧义；
- 手动解决冲突，或同步后内容发生变化；
- SHA、差异摘要、Issue、`release-owners.json` 配置版本（`matrix_revision_sha`）、策略、merge-base 或必选检查快照漂移；
- `CHANGES_REQUESTED`、`hold`、`do-not-merge`、安全冻结或发布冻结；
- 必选检查缺失、待处理、取消、过期或失败；
- 直接推送、手动合入，或合入 commit 并非由受控合入引擎签发；
- 无法验证合入 commit 精确覆盖的 PR 范围。

对受影响快照的降级必须具有单调性：一旦失效，旧证明不得通过恢复标签或回滚字节而复活。必须重新解析并获取新承认。

## 9. L-01 至 L-07 对抗矩阵与验收向量

| 编号 | 攻击路径 | 强制防御 | 正 / 反例验收 |
| --- | --- | --- | --- |
| L-01 | 仅声明一个 Issue 标签，却修改其他域或高危路径，从而少报 Owner。 | 重新计算 Issue 声明、全部差异路径与叠加规则的并集；未映射路径 Fail-Closed。 | PASS：独立要求的 A + E + D + I 全部出现。FAIL：路径映射缺失或漏掉 I，阻断快车道。 |
| L-02 | Worker 伪造 Owner 评论，或一个主体占据多个 Owner 槽位。 | 受控签名、授权查询、不可变 `github_user_id` 与 `session_uuid` 比较，以及作者/worker 分离。 | PASS：不同且获授权的主体与 session 签名。FAIL：worker 自批、bot 评论、不同 Owner 槽位复用相同不可变人类 ID 或 session（即使 `owner_id` 标签不同），或载荷未签名。 |
| L-03 | 批准后推送新 commit（TOCTOU）。 | 每份 ACK 和聚合凭证绑定精确 40 位 SHA；合入采用预期 SHA CAS。 | PASS：精确 SHA 未变化。FAIL：哪怕一位 SHA 漂移或 force-push。 |
| L-04 | 未授权 commit 直接进入 release 分支，或隐藏手动冲突编辑。 | 单 PR / 单合入 commit 覆盖；仅受控引擎合入；列车核验精确合入 SHA。 | PASS：凭证覆盖精确 PR 合入 commit。FAIL：相邻 commit、直接推送或未列出的冲突编辑。 |
| L-05 | 将实质修改藏在 release 基线同步中。 | 比较完整路径集合与规范差异摘要；即使证明为纯基线同步，也须明确重新确认当前 SHA。 | PASS：无冲突且差异相同，重新确认后通过。FAIL：任一冲突或 blob 变化要求完整重新承认。 |
| L-06 | 必选检查失败时手动合入，或绕过受控引擎。 | 当前必选检查快照与仅受控引擎合入授权。 | PASS：配置中的全部必选检查在精确 SHA 上成功。FAIL：检查缺失、待处理、失败或手动合入。 |
| L-07 | 跨过期时间或跨 release 分支重放旧批准。 | 同时绑定并重新验证过期策略、目标 release 分支、精确 SHA 与策略版本。 | PASS：当前、未过期且同分支证明。FAIL：过期、撤销或跨 release 重放。 |

### 9.1 最小机器可读测试向量

| 向量 | 输入 | 预期结果 |
| --- | --- | --- |
| V-01 完整覆盖 | 必需 Owner 为 `[A, D, I, META_GOV]`；四份不同主体的有效承认绑定同一 SHA；全部检查成功。 | 在第 7 节所有条件成立时具备资格。 |
| V-02 缺少一个 Owner | 必需 Owner 为 `[A, D, I]`；承认为 `[A, D]`。 | 拒绝：Owner 集合不完整。 |
| V-03 SHA 漂移 | ACK HEAD SHA 与当前 PR HEAD 有一位十六进制字符不同。 | 拒绝：承认过期。 |
| V-04 自我批准 / 跨槽位身份冲突 | ACK 主体的不可变 `github_user_id` 与 PR 作者的不可变 `github_user_id` 匹配，或其不可变 `github_user_id` / `session_uuid` 与执行 worker 匹配，或不同 Owner 槽位的承认复用相同不可变人类身份/session。 | 拒绝：身份冲突；即使 `owner_id` 标签不同，跨 Owner 槽位复用也必须拒绝。 |
| V-05 范围扩大 | 在 A/D/I 承认后，新差异路径映射到 Owner E。 | 重新计算集合；实质性变更后要求 E 及完整集合重新承认。 |
| V-06 未映射路径 | 某条变更路径无法依据 `release-owners.json` 得到唯一 Owner 集合。 | 拒绝：Owner 解析不完整。 |
| V-07 过期 / 重放 | ACK 已过期，或签发于另一个 release 分支。 | 拒绝：过期或目标不匹配。 |
| V-08 纯基线同步 | 无冲突；路径集合和差异摘要相同；HEAD SHA 更新；每个 Owner 重新确认新 SHA。 | 只有新 SHA 承认及第 7 节所有检查完成后才具备资格。 |
| V-09 冲突解决 | 手动解决使任一最终 blob 发生变化。 | 拒绝旧 ACK；要求严格审查及完整重新承认。 |
| V-10 必选检查失败 | 当前必选检查有一项待处理、缺失或失败。 | 拒绝：CI 门禁未完成。 |
| V-11 CHANGES_REQUESTED | 承认后授权审查者提出新的变更请求。 | 立即降级至严格复审。 |
| V-12 伪造聚合 | 聚合 Owner 集合、PR 编号、签名或合入 SHA 与重新计算证据不符。 | 拒绝：聚合凭证无效。 |

## 10. 下游接口边界

- **#3857 — 验证器**：消费关联 Issue、完整差异、权威 `release-owners.json` 映射配置（不使用仅供参考的 `responsibility-matrix.md`）、高危分类器、身份证据、过期策略及当前必选检查配置；输出确定性解析与验证结果。不得签发人类 Owner 签名。
- **#3858 — 受控合入引擎**：消费有效的合入前聚合凭证，执行精确 HEAD compare-and-swap，仅合入获授权 PR，并绑定最终合入 commit SHA。必须拒绝过期 SHA 与绕过尝试。
- **#3859 — 发布列车验证器**：消费合入后聚合凭证，检查单 PR / 单合入 commit 覆盖范围及当前发布策略；仅在第 7 节全部成立时跳过严格 Owner 复审。任何未知或无效状态均必须返回严格复审。

这些接口是契约，不代表下游实现已经存在。本文件不得推断尚未实现的行为。

## 11. 不变量与仓库边界

本契约保留既有不变量集合 **I-01 至 I-24**，不定义、不暗示也不授权超出 I-24 之外的新不变量。变更仅限文档与 Schema：不包含 `crates/**`、Rust 源码、应用实现、CI 脚本、生成的 Work Item 索引或无关治理锚点。修改本契约及两个语言镜像时，必须在同一变更集中完成，并保持 I-23 / I-24 所要求的语义对等。

## 12. 规范性引用

- [架构文档管理条例](../../../00-governance/architecture-document-management-policy.md)及其元数据 Schema。
- [Issue #3856](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3856)：范围与验收要求。
- [Issue #3401](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401)：发布列车及高危 Owner D / Owner I 联合批准背景。
- [Issue #3423](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3423)：审批过期与人类证明分离；本契约不得重新定义其过期策略。

## 附录：机读 JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Pre-Release Owner Acknowledgement and Aggregate Attestation",
  "description": "Structural schema for AIMBA_OWNER_ACK and PRE_RELEASE_OWNER_COMPLETE. Identity authorization, signature verification, owner-set equality, expiry policy, and current GitHub state require semantic verification outside JSON Schema.",
  "oneOf": [
    {
      "$ref": "#/$defs/OwnerAck"
    },
    {
      "$ref": "#/$defs/PreReleaseOwnerComplete"
    }
  ],
  "$defs": {
    "OwnerId": {
      "type": "string",
      "enum": [
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "H",
        "I",
        "META_GOV"
      ]
    },
    "Sha1": {
      "type": "string",
      "pattern": "^[0-9a-f]{40}$",
      "description": "Exact lowercase 40-character Git commit SHA."
    },
    "Sha256": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$",
      "description": "Lowercase SHA-256 digest."
    },
    "Uuid": {
      "type": "string",
      "format": "uuid"
    },
    "Principal": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "github_login",
        "github_user_id",
        "session_uuid"
      ],
      "properties": {
        "github_login": {
          "type": "string",
          "minLength": 1
        },
        "github_user_id": {
          "type": "string",
          "pattern": "^[1-9][0-9]*$"
        },
        "session_uuid": {
          "$ref": "#/$defs/Uuid"
        }
      }
    },
    "Signature": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "channel",
        "issuer",
        "key_id",
        "algorithm",
        "value"
      ],
      "properties": {
        "channel": {
          "const": "controlled-github-attestation"
        },
        "issuer": {
          "type": "string",
          "minLength": 1
        },
        "key_id": {
          "type": "string",
          "minLength": 1
        },
        "algorithm": {
          "enum": [
            "Ed25519",
            "ECDSA-P256-SHA256",
            "RSA-PSS-SHA256"
          ]
        },
        "value": {
          "type": "string",
          "minLength": 32,
          "pattern": "^[A-Za-z0-9_+/=-]+$",
          "description": "Encoded signature bytes; verifier MUST verify against the canonical payload."
        }
      }
    },
    "OwnerAck": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "kind",
        "ack_id",
        "repository",
        "pr_number",
        "issue_number",
        "head_sha",
        "content_diff_digest",
        "target_release_branch",
        "owner_id",
        "ack_principal",
        "pr_author",
        "execution_worker",
        "issued_at",
        "expires_at",
        "verdict",
        "evidence_ids",
        "authorization"
      ],
      "properties": {
        "schema_version": {
          "const": "1.0"
        },
        "kind": {
          "const": "AIMBA_OWNER_ACK"
        },
        "ack_id": {
          "$ref": "#/$defs/Uuid"
        },
        "repository": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"
        },
        "pr_number": {
          "type": "integer",
          "minimum": 1
        },
        "issue_number": {
          "type": "integer",
          "minimum": 1
        },
        "head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "content_diff_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "target_release_branch": {
          "type": "string",
          "pattern": "^release/[0-9]{4}-[0-9]{2}-[0-9]{2}$"
        },
        "owner_id": {
          "$ref": "#/$defs/OwnerId"
        },
        "ack_principal": {
          "$ref": "#/$defs/Principal"
        },
        "pr_author": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "github_login",
            "github_user_id"
          ],
          "properties": {
            "github_login": {
              "type": "string",
              "minLength": 1
            },
            "github_user_id": {
              "type": "string",
              "pattern": "^[1-9][0-9]*$"
            }
          }
        },
        "execution_worker": {
          "$ref": "#/$defs/Principal"
        },
        "issued_at": {
          "type": "string",
          "format": "date-time"
        },
        "expires_at": {
          "type": "string",
          "format": "date-time"
        },
        "verdict": {
          "const": "APPROVE"
        },
        "evidence_ids": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/Uuid"
          }
        },
        "authorization": {
          "$ref": "#/$defs/Signature"
        }
      }
    },
    "PathOwnerEntry": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "path",
        "change_kind",
        "owner_ids",
        "matrix_rule_id"
      ],
      "properties": {
        "path": {
          "type": "string",
          "minLength": 1
        },
        "change_kind": {
          "enum": [
            "added",
            "modified",
            "deleted",
            "renamed-old",
            "renamed-new",
            "copied-source",
            "copied-destination"
          ]
        },
        "owner_ids": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "matrix_rule_id": {
          "type": "string",
          "minLength": 1,
          "description": "Identifier of the matched path-prefix rule from scripts/ci/config/release-owners.json; not an identifier from responsibility-matrix.md."
        }
      }
    },
    "OwnerResolution": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "issue_owner_ids",
        "path_owner_entries",
        "high_risk_overlays",
        "required_owners",
        "matrix_revision_sha",
        "diff_manifest_digest",
        "resolution_digest",
        "verdict",
        "input_digest",
        "owner_mapping_source"
      ],
      "properties": {
        "issue_owner_ids": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          },
          "minItems": 1
        },
        "path_owner_entries": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/PathOwnerEntry"
          }
        },
        "high_risk_overlays": {
          "type": "array",
          "uniqueItems": true,
          "items": {
            "enum": [
              "FORGET",
              "FENCE",
              "AUTH",
              "RELEASE_TRAIN_GOVERNANCE"
            ]
          }
        },
        "required_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "matrix_revision_sha": {
          "$ref": "#/$defs/Sha1",
          "const": "eae0b46a381549b10994f5dfdf0803dc393285df",
          "description": "Sole meaning: Git blob SHA of the exact scripts/ci/config/release-owners.json configuration version used for path-to-Owner mapping. MUST equal the blob SHA identified by owner_mapping_source.config_path at owner_mapping_source.base_commit_sha; it never identifies responsibility-matrix.md."
        },
        "diff_manifest_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "resolution_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "verdict": {
          "const": "PASS"
        },
        "input_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "owner_mapping_source": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "config_path",
            "base_commit_sha",
            "file_sha256"
          ],
          "properties": {
            "config_path": {
              "const": "scripts/ci/config/release-owners.json",
              "description": "The only normative path-to-Owner mapping and longest-prefix-wins precedence source."
            },
            "base_commit_sha": {
              "$ref": "#/$defs/Sha1",
              "description": "Exact lowercase 40-hex target release branch base commit SHA containing the authoritative release-owners.json configuration; MUST match the live target release branch base commit."
            },
            "file_sha256": {
              "const": "697ab999028bac1b72aac96f5691848721443d78b83d4bf5153c09d69b3da87c",
              "description": "SHA-256 of the raw UTF-8 bytes at config_path for base_commit_sha."
            }
          },
          "description": "One-to-one provenance for matrix_revision_sha: identifies the exact authoritative path-mapping configuration whose Git blob SHA is matrix_revision_sha. responsibility-matrix.md is informational/non-authoritative and is not a valid mapping source."
        }
      }
    },
    "RequiredCheck": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "check_name",
        "check_run_id",
        "app_id",
        "status",
        "conclusion",
        "completed_at",
        "checked_head_sha"
      ],
      "properties": {
        "check_name": {
          "type": "string",
          "minLength": 1
        },
        "conclusion": {
          "const": "SUCCESS"
        },
        "completed_at": {
          "type": "string",
          "format": "date-time"
        },
        "checked_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "check_run_id": {
          "type": "integer",
          "minimum": 1
        },
        "app_id": {
          "type": "integer",
          "const": 15368,
          "description": "Trusted GitHub Actions application identity."
        },
        "status": {
          "const": "COMPLETED"
        }
      }
    },
    "ValidationSummary": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "result",
        "validated_head_sha",
        "validated_at",
        "validator_id",
        "policy_digest",
        "unresolved_errors"
      ],
      "properties": {
        "result": {
          "enum": [
            "PASS",
            "FAIL"
          ]
        },
        "validated_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "validated_at": {
          "type": "string",
          "format": "date-time"
        },
        "validator_id": {
          "type": "string",
          "minLength": 1
        },
        "policy_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "unresolved_errors": {
          "type": "array",
          "items": {
            "type": "string"
          }
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "result": {
                "const": "PASS"
              }
            },
            "required": [
              "result"
            ]
          },
          "then": {
            "properties": {
              "unresolved_errors": {
                "maxItems": 0
              }
            }
          }
        }
      ]
    },
    "OwnerAckReference": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "ack_id",
        "owner_id",
        "ack_head_sha",
        "principal_user_id",
        "ack_blob_digest",
        "session_uuid"
      ],
      "properties": {
        "ack_id": {
          "$ref": "#/$defs/Uuid"
        },
        "owner_id": {
          "$ref": "#/$defs/OwnerId"
        },
        "ack_head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "principal_user_id": {
          "type": "string",
          "pattern": "^[1-9][0-9]*$"
        },
        "ack_blob_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "session_uuid": {
          "$ref": "#/$defs/Uuid"
        }
      }
    },
    "PreReleaseOwnerComplete": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "schema_version",
        "kind",
        "attestation_id",
        "repository",
        "pr_number",
        "issue_number",
        "target_release_branch",
        "head_sha",
        "content_diff_digest",
        "owner_resolution",
        "required_owners",
        "acked_owners",
        "owner_ack_refs",
        "required_check_config_digest",
        "required_check_snapshot",
        "validation_summary",
        "attestation_stage",
        "merge_commit_sha",
        "issued_at",
        "expires_at",
        "authorization",
        "required_checks_policy_ref",
        "required_checks_policy_digest"
      ],
      "properties": {
        "schema_version": {
          "const": "1.0"
        },
        "kind": {
          "const": "PRE_RELEASE_OWNER_COMPLETE"
        },
        "attestation_id": {
          "$ref": "#/$defs/Uuid"
        },
        "repository": {
          "type": "string",
          "pattern": "^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"
        },
        "pr_number": {
          "type": "integer",
          "minimum": 1
        },
        "issue_number": {
          "type": "integer",
          "minimum": 1
        },
        "target_release_branch": {
          "type": "string",
          "pattern": "^release/[0-9]{4}-[0-9]{2}-[0-9]{2}$"
        },
        "head_sha": {
          "$ref": "#/$defs/Sha1"
        },
        "content_diff_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "owner_resolution": {
          "$ref": "#/$defs/OwnerResolution"
        },
        "required_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "acked_owners": {
          "type": "array",
          "minItems": 1,
          "uniqueItems": true,
          "items": {
            "$ref": "#/$defs/OwnerId"
          }
        },
        "owner_ack_refs": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/OwnerAckReference"
          }
        },
        "required_check_config_digest": {
          "$ref": "#/$defs/Sha256"
        },
        "required_check_snapshot": {
          "type": "array",
          "minItems": 1,
          "items": {
            "$ref": "#/$defs/RequiredCheck"
          }
        },
        "validation_summary": {
          "$ref": "#/$defs/ValidationSummary"
        },
        "attestation_stage": {
          "enum": [
            "READY_TO_MERGE",
            "MERGED"
          ]
        },
        "merge_commit_sha": {
          "anyOf": [
            {
              "$ref": "#/$defs/Sha1"
            },
            {
              "type": "null"
            }
          ]
        },
        "issued_at": {
          "type": "string",
          "format": "date-time"
        },
        "expires_at": {
          "type": "string",
          "format": "date-time"
        },
        "authorization": {
          "$ref": "#/$defs/Signature"
        },
        "required_checks_policy_ref": {
          "type": "string",
          "minLength": 1
        },
        "required_checks_policy_digest": {
          "$ref": "#/$defs/Sha256"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "attestation_stage": {
                "const": "READY_TO_MERGE"
              }
            },
            "required": [
              "attestation_stage"
            ]
          },
          "then": {
            "properties": {
              "merge_commit_sha": {
                "type": "null"
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "attestation_stage": {
                "const": "MERGED"
              }
            },
            "required": [
              "attestation_stage"
            ]
          },
          "then": {
            "properties": {
              "merge_commit_sha": {
                "$ref": "#/$defs/Sha1"
              }
            }
          }
        }
      ]
    }
  }
}
```
