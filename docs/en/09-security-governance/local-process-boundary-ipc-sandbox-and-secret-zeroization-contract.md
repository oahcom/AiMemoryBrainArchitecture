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

# Local Process Boundary, OS-Native IPC Auth, Inference Worker Sandbox, and Volatile Secret Zeroization Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [09-security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract.md](../../../09-security-governance/local-process-boundary-ipc-sandbox-and-secret-zeroization-contract.md)
- Source revision: 3053694384bec4cefa234aefaf1c60895491adda

## 1. Scope and Non-Overlap Authority

This normative contract resolves `SEC19-05` (`I-13`, `I-20`, `I-22`, `I-23`, `I-24`; anchored to `C-DEC-005`, `ADR-TEC-007`, `ADR-TEC-009`) by hardening OS-native local IPC channels, isolating local inference workers against RCE lateral movement (`CVE-2026-126975`), and enforcing volatile key/plaintext memory zeroization. BMCP ingress workload identity is delegated to `SEC18-01 (#3554)` and telemetry redaction to `SEC18-04 (#3557)`. Planned Stage-2 anchors: `13-engineering-decisions/adr/ADR-TEC-009.md`, `13-engineering-decisions/adr/ADR-TEC-007.md`, and `07-agent-integration/README.md`.

## 2. `LocalIpcChannelSecurityContractV1`

1. `default_transport: OS_NATIVE_IPC`; binding `0.0.0.0` or unauthenticated localhost HTTP is strictly forbidden.
2. Optional HTTP bridge defaults to disabled; when enabled, it MUST enforce exact `Host` allowlisting, reject external `Origin` (`CVE-2026-34742` DNS-rebinding defense), and require per-boot random `>= 256-bit` bearer tokens `[TO_VALIDATE]`.
3. POSIX UDS requires `0700` owner-verified parent directory, `0600` socket mode, `O_NOFOLLOW`, and `SO_PEERCRED` / `LOCAL_PEERPID` peer checks.
4. Windows Named Pipes require `FILE_FLAG_FIRST_PIPE_INSTANCE` (anti-pipe-squatting), `PIPE_REJECT_REMOTE_CLIENTS`, `CURRENT_USER_SID` DACL, and `GetNamedPipeClientProcessId` verification.

## 3. `IsolatedInferenceWorkerSandboxProfileV1` and `VolatileSecretAndPlaintextZeroizationContractV1`

1. Local inference MUST run in a `DEDICATED_SUBPROCESS` physically separated from the authoritative storage backend and KMS/OS Keychain (`PR_SET_NO_NEW_PRIVS`, non-root, zero capabilities, sanitized env + `CLOEXEC`, `DEFAULT_DENY` filesystem accepting only read-only FD for 64-hex SHA-256 verified model artifacts, `DENY_ALL` network, `seccomp-bpf` blocking `execve`/`execveat`/`fork`/`vfork`/`clone`/`clone3`/`ptrace`), with `max_worker_rss_bytes: 8 GiB` and `max_inference_wall_ms: 60000` (`[TO_VALIDATE]`).
2. `CRYPTO_KEY_MATERIAL` MUST enforce OS-equivalent memory protection, dump exclusion, and explicit zeroization on drop with `max_resident_ttl_ms: 300000 [TO_VALIDATE]`: on Linux/POSIX, `mlock`, `MADV_DONTDUMP`, `PR_SET_DUMPABLE(0)`, `RLIMIT_CORE=0`, and `explicit_bzero`; on Windows, non-pageable locked memory via `VirtualLock`, encrypted-at-rest-in-RAM protection via `CryptProtectMemory` (when idle between cryptographic operations), crash-dump / Windows Error Reporting (WER) exclusion (e.g., `WerAddExcludedApplication` / `SetErrorMode(SEM_NOGPFAULTERRORBOX)` and disabling local minidump capture for the worker process), and explicit zeroization on drop via `SecureZeroMemory`.
3. `FORGET_FENCE_PLAINTEXT_BUFFER` requires `zeroize_on_forget_fence_commit_max_ms: 500 [TO_VALIDATE]` and `ZEROIZE_OR_RECYCLE_WORKER` (`max_worker_recycle_latency_ms: 1000 [TO_VALIDATE]`) on `ForgetFence` advance (`I-20`); `ForgetFence` completion and publication MUST fail closed and MUST remain blocked if plaintext zeroization, worker termination/recycle, or erasure acknowledgment fails or times out (returning `ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`).
4. Normative error codes: `ERR_LOCAL_IPC_WILDCARD_BIND_FORBIDDEN`, `ERR_LOCAL_IPC_DNS_REBINDING_REJECTED`, `ERR_LOCAL_IPC_DIR_PERM_OR_SYMLINK_VIOLATION`, `ERR_LOCAL_IPC_PIPE_SQUATTING_DETECTED`, `ERR_LOCAL_IPC_PEER_CRED_MISMATCH`, `ERR_SANDBOX_INIT_FAILED`, `ERR_SANDBOX_CREDENTIAL_BOUNDARY_BREACH`, `ERR_SANDBOX_DIGEST_OR_PATH_INVALID`, `ERR_SANDBOX_CORE_DUMP_DISABLE_FAILED`, `ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`.

## 4. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SEC19-05-01` | Binding `0.0.0.0` or sending forged `Host`/external `Origin` (`CVE-2026-34742`) returns `ERR_LOCAL_IPC_WILDCARD_BIND_FORBIDDEN` / `ERR_LOCAL_IPC_DNS_REBINDING_REJECTED`. |
| `GATE-SEC19-05-02` | Symlinked/`0755` UDS dir or pre-squatted Windows Pipe returns `ERR_LOCAL_IPC_DIR_PERM_OR_SYMLINK_VIOLATION` / `ERR_LOCAL_IPC_PIPE_SQUATTING_DETECTED`. |
| `GATE-SEC19-05-03` | Simulated RCE inside inference worker (`CVE-2026-126975`) cannot open the authoritative storage backend/Keychain or egress network, and `execve`, `execveat`, `fork`, `vfork`, `clone`, `clone3`, and `ptrace` are all killed by `seccomp`. |
| `GATE-SEC19-05-04` | Path traversal or non-64-hex digest model path returns `ERR_SANDBOX_DIGEST_OR_PATH_INVALID`. |
| `GATE-SEC19-05-05` | `ForgetFence` advance leaves `0` plaintext pages in worker memory within recycle SLA, blocks `ForgetFence` completion/publication fail-closed (`ERR_SANDBOX_MEM_LOCK_OR_ZEROIZE_FAILED`) if zeroization, worker termination, or erasure acknowledgment fails, and enforces core-dump / Windows WER dump exclusion and key-memory protection (`MADV_DONTDUMP`/`PR_SET_DUMPABLE(0)`/`RLIMIT_CORE=0` on Linux; `VirtualLock`/`CryptProtectMemory`/WER exclusion/`SecureZeroMemory` on Windows). |
| `GATE-SEC19-05-06` | Bilingual mirrors and Stage-2 anchor alignment pass (`I-23`, `I-24`). |
