---
document_metadata:
  steward: "I — Security / Auth / Isolation"
  domain: security-governance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "security-governance normative contract: local-process-boundary-ipc-sandbox-and-secret-zeroization-contract"
    canonical_scope_id: "security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract"
    canonical_scope_keywords:
      - "security-governance"
      - "local-process-boundary-ipc-sandbox-and-secret-zeroization-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract.md"
---

# 本机进程边界、OS 原生 IPC 认证、推理工作进程沙箱与易失性密钥清零契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [09-security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract.md](../../../09-security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract.md)
- Source revision: 3053694384bec4cefa234aefaf1c60895491adda

## 1. 范围与零重叠权威

本规范契约用于闭环 `SEC19-05`（`I-13`、`I-20`、`I-22`、`I-23`、`I-24`；锚定 `C-DEC-005`、`ADR-TEC-007`、`ADR-TEC-009`），专攻本机 OS 原生 IPC 通道加固、本地推理工作进程最小权限沙箱（阻断 `CVE-2026-126975` 横向提权）以及易失性密钥/已遗忘明文内存清零协议。BMCP 入口工作负载身份委托 `SEC18-01 (#3554)`，遥测脱敏委托 `SEC18-04 (#3557)`。计划 Stage-2 锚点：`13-engineering-decisions/adr/ADR-TEC-009.md`、`13-engineering-decisions/adr/ADR-TEC-007.md` 与 `07-agent-integration/README.md`。

## 2. `LocalIpcChannelSecurityContractV1`

1. `default_transport: OS_NATIVE_IPC`，严禁绑定 `0.0.0.0` 或无鉴权 localhost HTTP。
2. 可选 HTTP 桥接默认关闭；开启时 MUST 强制精确 `Host` 白名单、拒绝外部 `Origin`（防 `CVE-2026-34742` DNS rebinding），并要求每次启动随机生成 `>= 256-bit` 令牌 `[TO_VALIDATE]`。
3. POSIX UDS 强制 `0700` 属主校验父目录、`0600` socket、`O_NOFOLLOW` 及 `SO_PEERCRED` / `LOCAL_PEERPID` 校验。
4. Windows Named Pipe 强制 `FILE_FLAG_FIRST_PIPE_INSTANCE`（防 pipe squatting）、`PIPE_REJECT_REMOTE_CLIENTS`、`CURRENT_USER_SID` DACL 及 `GetNamedPipeClientProcessId` 校验。

## 3. `IsolatedInferenceWorkerSandboxProfileV1` 与 `VolatileSecretAndPlaintextZeroizationContractV1`

1. 本地推理 MUST 运行在独立 `DEDICATED_SUBPROCESS`，与权威存储后端及 KMS/OS Keychain 物理隔离（非 root、`PR_SET_NO_NEW_PRIVS`、零 Capabilities、环境变量清扫 + `CLOEXEC`、文件系统 `DEFAULT_DENY` 仅允许只读 FD 传入 64-hex SHA-256 校验模型、网络 `DENY_ALL`、`seccomp-bpf` 禁 `execve`/`execveat`/`fork`/`vfork`/`clone`/`clone3`/`ptrace`），上限 `max_worker_rss_bytes: 8 GiB`、`max_inference_wall_ms: 60000`（`[TO_VALIDATE]`）。
2. `CRYPTO_KEY_MATERIAL` MUST 在 `max_resident_ttl_ms: 300000 [TO_VALIDATE]` 约束下强制执行跨平台对等的内存保护、转储排除与释放时显式清零：在 Linux/POSIX 上采用 `mlock`、`MADV_DONTDUMP`、`PR_SET_DUMPABLE(0)`、`RLIMIT_CORE=0` 与 `explicit_bzero`；在 Windows 上采用 `VirtualLock` 锁定不可换页内存、`CryptProtectMemory` 对内存驻留密钥实施静态加密保护（密码学运算间隙）、崩溃转储 / Windows Error Reporting（WER）排除（如 `WerAddExcludedApplication` / `SetErrorMode(SEM_NOGPFAULTERRORBOX)` 并禁用工作进程本地 minidump 捕获）以及通过 `SecureZeroMemory` 在释放（drop）时显式清零。
3. `FORGET_FENCE_PLAINTEXT_BUFFER` 强制 `zeroize_on_forget_fence_commit_max_ms: 500 [TO_VALIDATE]`，并在 `ForgetFence` 推进时触发 `ZEROIZE_OR_RECYCLE_WORKER`（`max_worker_recycle_latency_ms: 1000 [TO_VALIDATE]`，`I-20`）；若明文清零、工作进程终止/回收或擦除确认失败或超时，`ForgetFence` 完成与发布 MUST Fail-Closed 且 MUST 保持阻塞（返回 `ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`）。
4. 显式错误码：`ERR_LOCAL_IPC_WILDCARD_BIND_FORBIDDEN`、`ERR_LOCAL_IPC_DNS_REBINDING_REJECTED`、`ERR_LOCAL_IPC_DIR_PERM_OR_SYMLINK_VIOLATION`、`ERR_LOCAL_IPC_PIPE_SQUATTING_DETECTED`、`ERR_LOCAL_IPC_PEER_CRED_MISMATCH`、`ERR_SANDBOX_INIT_FAILED`、`ERR_SANDBOX_CREDENTIAL_BOUNDARY_BREACH`、`ERR_SANDBOX_DIGEST_OR_PATH_INVALID`、`ERR_SANDBOX_CORE_DUMP_DISABLE_FAILED`、`ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`。

## 4. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SEC19-05-01` | 绑定 `0.0.0.0` 或发送伪造 `Host`/外部 `Origin`（`CVE-2026-34742`）返回 `ERR_LOCAL_IPC_WILDCARD_BIND_FORBIDDEN` / `ERR_LOCAL_IPC_DNS_REBINDING_REJECTED`。 |
| `GATE-SEC19-05-02` | UDS 目录植入 symlink/`0755` 或 Windows 预占同名 Pipe 返回 `ERR_LOCAL_IPC_DIR_PERM_OR_SYMLINK_VIOLATION` / `ERR_LOCAL_IPC_PIPE_SQUATTING_DETECTED`。 |
| `GATE-SEC19-05-03` | 推理子进程内触发 RCE（类 `CVE-2026-126975`）无法访问权威存储后端/Keychain/外网且 `execve`、`execveat`、`fork`、`vfork`、`clone`、`clone3` 与 `ptrace` 均被 `seccomp` 击杀。 |
| `GATE-SEC19-05-04` | 路径穿越或非 64-hex 摘要模型路径返回 `ERR_SANDBOX_DIGEST_OR_PATH_INVALID`。 |
| `GATE-SEC19-05-05` | `ForgetFence` 推进后在回收 SLA 内工作进程内存页保留 `0` 明文残余，若清零、工作进程终止或擦除确认失败则 Fail-Closed 阻塞 `ForgetFence` 完成/发布（`ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`），并强制执行 core-dump / Windows WER 转储排除与密钥内存保护（Linux：`MADV_DONTDUMP`/`PR_SET_DUMPABLE(0)`/`RLIMIT_CORE=0`；Windows：`VirtualLock`/`CryptProtectMemory`/WER 排除/`SecureZeroMemory`）。 |
| `GATE-SEC19-05-06` | 双语镜像与 Stage-2 锚点回链校验通过（`I-23`、`I-24`）。 |
