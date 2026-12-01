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

# Prompt v1 — PROTECTION-FIX-REBUILD (R1)

Executed prompt, verbatim, as delivered to the implementing session.

```
包名 `PROTECTION-FIX-REBUILD`（R1）。目标：在当前 `main` 上**重建** `#1840` 被丢掉的那个判据修复。

**抗中断纪律**：每完成一步立刻追加写入 `D:\code\_aimb\round\PROTECTION-FIX-REBUILD.md`。先读 `MERGE-TRAIN.md` §13/§14 与 `CLOSED-WORK-AUDIT.md`。

## 为什么需要重建（实测，不是推断）

`#1840` 在 `19:09` 被关闭、从未合入。`CLOSED-WORK-AUDIT` 在 **main 上离线跑真实脚本**（注入 fetcher，无网络无凭据）：

```
case LOOSENED-only   EXIT = 1   … 1 field(s) changed, 1 loosened, 0 tightened
case TIGHTENED-only  EXIT = 0   … 1 field(s) changed, 0 loosened, 1 tightened
```

**`TIGHTENED=1 → exit 0`。洞是活的。**

判据的真实位置：

```
git log -S "return 1 if loosened else 0" origin/main -- scripts/ci/check_protection_fingerprint.py
→ 唯一命中 2dc3d17e1，无后续修改
文件已从 610 行长到 875 行（#1860 加了 GraphQL 回退）
判据在 854 行，【有两个调用点】—— 849 与 853 —— 都把 changed 丢掉了
```

**这比当初更糟：新增了第二个丢弃点。**

## 裁定（已给过，不要重新请示方向）

> `CHANGED > 0` → exit 1。`CHANGED = 0` → exit 0。**不改变 `compare()` 对 TIGHTENED、LOOSENED 的分类。修改退出判据属于收紧，不属于违规。**

## 任务

1. **先验证前提**：`git fetch origin main`，读 `scripts/ci/check_protection_fingerprint.py` 的 845-860 行，**确认两个调用点仍然丢弃 `changed`**。若已修 → 立刻停止并报告。
2. **重建方式：不能 reopen `#1840`** —— `merge-tree` 冲突，且它的分支是 610 行无 GraphQL 版本，**照分支侧解冲突会删掉 main 的 GraphQL 回退**（第二个事故）。必须在新分支上、以当前 main 为底重建。
3. **最小改动**：只改那两个调用点，把 `changed` 接进退出码；**保留** `compare()` 的分类语义；**保留** GraphQL 回退。搬 `#1840` 的 6–7 个新测试（从 `refs/pull/1840/head` 取），并**登记新 AID**（走 `scripts/ci/claim_work_item.py`；**不要用 `new_work_item.py`**，它不在 main 上且一跑就崩）。
4. **前置条件：基线必须等于线上，否则一收紧立刻红。** 先做两件事：
   - `GET /branches/main/protection` 现读线上 contexts 数
   - 读 `scripts/ci/baselines/protection-fingerprint.json` 当前值
   - **两者不等就先报告，不要推**——把「基线 vs 线上」的差集交给我，由我决定是同步基线还是先修别的
5. **负向验证**（必须全部贴原始输出）：
   - `TIGHTENED-only` → **EXIT=1**（这是本次修复的全部意义）
   - `LOOSENED-only` → EXIT=1（不能退化）
   - `CHANGED=0` → EXIT=0
   - **不得**为了让检查器变绿而把指纹改成「什么都接受」
6. 不改 branch protection（要 PATCH body 交给我）；不调 `PUT /merge`（`handoff: merge-train`）；push 前 `merge --no-ff` + `is-ancestor=0`。

## 已知的坑

- **`MERGE-TRAIN.md` §11 曾经错误地写「case4 已修」，§13 已更正**——不要引用 §11 的旧结论
- `#1795` 已合入，基线在它合入后应为 19 条；但 `#1916` 又改过 fingerprint baseline，**以现读为准**
- required 今天从 `19→22→23` 变过两次，**自己现读**

## 操作提示

`powershell -File x.ps1` 的 stdout 会被宿主吞掉（返回 `clean — nothing to commit`）→ 用 `& x.ps1 2>&1 | Out-File -Encoding utf8 out.txt` + read 工具读；不要用 `>` 重定向（UTF-16）。Python 直连 api.github.com 会 `CERTIFICATE_VERIFY_FAILED`，用 `curl.exe`。`shell` 会吃掉 `$var`，PowerShell 逻辑写进 `.ps1` 再 `-File` 跑。REST 配额今天耗尽过两次。

## 交付

前提验证结果、基线 vs 线上差集、改动的两个调用点 diff、四个负向验证的原始输出、PR 号与 head、新 AID、未达标项。
```
