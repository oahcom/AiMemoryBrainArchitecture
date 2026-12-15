主控派活（#3856 统一契约落地 + 本地门禁 + 推分支 + 建 PR）：
RMC 已恢复！请立刻在 `oachom-local` 上接管 `/tmp/wt-ft-3856`（分支 `feat/fast-track-3856`，起点 `88ec0983d2d39b085fe346dda07566c610d26a84`），完成 `#3856` 最终统一版交付闭环：
1. 先只读读取 `/tmp/wt-ft-3857/scripts/ci/fast_track/owner_ack_validator.py`、`/tmp/wt-ft-3858/scripts/ci/fast_track/receipt_signer.py`、`/tmp/wt-ft-3859/scripts/ci/fast_track/train_commit_verifier.py` 的实际 schema 字段与版本：
   - `#3857` Verdict：`schema_version: "fast_track_ack_verdict.v1"`（含 `fast_track_eligible`, `fast_track_status`, `required_owners`, `approved_owners`, `missing_owners`, `acks`, `ack_ttl_hours: 168`, `bound_head_sha`, `head_sha` 等）
   - `#3857` ACK：`<!-- AIMBA_OWNER_ACK {...} -->`（支持 `owner`/`owner_role`, `head_sha`, `verdict`, `SessionIdentityRatchetContext`）
   - `#3858`/`#3859` Receipt：`schema_version: "aimba.fast_track.receipt.v1"`（含 `repo`, `base_branch`, `pr_number`, `head_sha`, `merge_commit_sha`, `expected_patch_id`, `worker_session_id`, `required_owners`, `acks`, `automerge_actor_id`, `issued_at`, `expires_at`, `payload_sha256`, `hmac_sha256`）
2. 在 `/tmp/wt-ft-3856` 写入（严禁创建 `scripts/ci/fast_track/__init__.py`）：
   - `00-governance/release-fast-track-preapproval-contract.md`（规范源文档，完整 `document_metadata:` frontmatter，使用真实 AIMBA A–I 权威目录映射矩阵，覆写/吸收你之前 L-01–L-07 的 6 项加固结论并与 `#3857`–`#3859` 100% 对齐）
   - `docs/en/00-governance/release-fast-track-preapproval-contract.md` 与 `docs/zh-CN/00-governance/release-fast-track-preapproval-contract.md`（精确绑定源文档 `git hash-object` blob SHA，过 `check_source_revision_pointers.py`）
   - `scripts/ci/fast_track/schemas/{owner_ack.v1.schema.json,fast_track_ack_verdict.v1.schema.json,fast_track_receipt.v1.schema.json}`（Draft 2020-12，用 `jsonschema` 验证能 100% 通过 `#3857`/`#3858`/`#3859` 真实输出对象！）
   - `14-ai-development/work-items/AID-2027-501/{manifest.yaml,prompt-v1.md,session-evidence.md}`（严格对齐你已验证过 0 violations 的 `AID-2027-911` schema 格式，`#1873` + `#3856`）
3. 实跑本地门禁全绿：`jsonschema` 元校验 + 真实对象校验、`check_source_revision_pointers.py`、`check_work_item_manifest_schema.py --workspace --strict`、`check_work_item_documentation_links.py --baseline 88ec0983...`、`check_document_management.py --require-changed 88ec0983...`（新增文件 0 报错）。
4. Commit 并推送 `feat/fast-track-3856`（如遇 `schannel` 错误用 `-c http.sslBackend=gnutls` 或 Windows `git.exe`），调用 Windows `"/mnt/c/Program Files/GitHub CLI/gh.exe" pr create --repo oahcom/AiMemoryBrainArchitecture --base release/2026-12-10 --head feat/fast-track-3856 ...` 创建 PR（`Refs #3855`, `Closes #3856`, `AID-2027-501`）。
5. 顺手解锁并清理废弃的 `/tmp/wt-issue-3856-track1`。返回 PR 编号、URL、`head_sha` 与门禁结果！
