---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/supersedes-wave-a-4320-reconciliation-2026-12-20.md"
    en: "docs/en/14-ai-development/reports/supersedes-wave-a-4320-reconciliation-2026-12-20.md"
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
        - "14-ai-development/reports/supersedes-wave-a-4320-reconciliation-2026-12-20.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-20"
      last_verification_note: "Blob-SHA availability and identity reconciliation audit record for 7 Wave A PRs under empty #4320 (#3187, #3209, #3259, #3353, #3463, #3841, #3883) on release/2026-12-20."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Blob-SHA availability and identity reconciliation audit record for 7 Wave A PRs under empty #4320 (#3187, #3209, #3259, #3353, #3463, #3841, #3883) on release/2026-12-20."
    canonical_scope_id: "ai-development/supersedes-wave-a-4320-reconciliation-2026-12-20"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-20"
      - "wave-a"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Blob-SHA 替代对账记录 — 空提交 `#4320` 覆盖的 7 个 Wave A PR（`#3187`、`#3209`、`#3259`、`#3353`、`#3463`、`#3841`、`#3883`）于 `release/2026-12-20`

## 1. Blob-SHA 校验摘要

- 基线校验分支：`origin/release/2026-12-20`（`315b6920b11f23fe67dfb79f51588558fcd81096`）。
- 下述 7 个 Wave A `release-ejected` PR 此前仅由 `#4320`（`05236b9b02944363eb0686c38861289f6c737848`）声明替代。
- 在 Git 对象中，`#4320`（`05236b9b0294`）实际为 0 文件空提交（`tree == parent^1 tree == dd801742a8fc0ddefdf3fa54608467f41cf5f14b`），且仅含 HTML 注释标记、缺少 `Aimba-Supersedes-Commit:` trailer；其 3 个报告文件已被父提交 `#4325`（`78f1e914e9`，带 `release-ejected`，后由 `#4374` 替代）提前引入。
- 本非空三路径双语（根路径源文档 + `docs/en/` + `docs/zh-CN/`）对账记录以严格的 40 位小写十六进制 `Aimba-Supersedes-Commit:` trailer 及 HTML 注释标记补齐替代凭据，且不修改其他车道拥有的任何文件。

## 2. 逐 PR 审计矩阵

| PR | 被替代提交 SHA | 变更文件数 | 相对 `origin/release/2026-12-20`（`315b6920b11f`）状态 |
| --- | --- | --- | --- |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | 6 | 2 个完全一致，4 个前向演进（`#4378`、`#3865`），0 缺失 |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | 13 | 2 个完全一致，11 个前向演进（`#4002`、`#3983`、`#3865`、`#4378`），0 缺失 |
| `#3259` | `dee449a0c0aa676ce77725ca1186e21c4ae57a5d` | 3 | 0 个完全一致，3 个前向演进（`#4293`、`#4377`），0 缺失 |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | 6 | 2 个完全一致，4 个前向演进（`#4084`、`#3865`），0 缺失 |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | 6 | 0 个完全一致，6 个前向演进（`#3990`、`#4293`、`#4377`），0 缺失 |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | 13 | 3 个完全一致，10 个前向演进（`#3987`、`#3971`、`#4311`、`#4221`），0 缺失 |
| `#3883` | `0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7` | 3 | 0 个完全一致，3 个前向演进（`#4249`），0 缺失 |

## 3. 校验说明

- 校验脚本共检查 50/50 条 PR-文件记录（47 个唯一路径）：每个源路径在对应被替代提交中存在，每个目标路径在 release 基线上存在；其中 9 组源/目标 Blob SHA 字节完全一致，41 组 Blob SHA 不同。41 组不同的 Blob 按逐 PR 矩阵所列的已合并后继 PR 历史标注为前向演进。Blob SHA 不同仅证明字节内容不同；单凭 SHA 不同不能证明语义等价、语义零丢失或变更保留原意。
- 仅新增 3 个治理对账报告文件，未修改 `crates/**`、`scripts/**`、工作流或其他车道文件。
- `#4320` 的父提交 `#4325`（`78f1e914e9f5429d2a559d95fdfd137c176fdb38`）已由干净合并的 `#4374`（`cd17dd648671`）完成替代。

## 4. 可独立复现的逐文件 Git Blob 对比证据（50 条记录 / 47 个唯一路径）

以下 fail-closed 脚本检查源/目标路径是否存在，并比较被替代提交与 release 基线中的 Git Blob 对象 ID。SHA 不同只能证明字节内容不同；矩阵中的后继 PR 归因依据已合并的 release 历史，而非 SHA 不等本身。该检查本身不能证明语义等价或语义零丢失：

```bash
set -euo pipefail
BASE=315b6920b11f23fe67dfb79f51588558fcd81096
git rev-parse --verify "${BASE}^{commit}" >/dev/null
for sha in 46283e232ba6c43248e7d03e11c18b585fb9311b f57ed70c859b0d061adc09b797e630a065c19847 dee449a0c0aa676ce77725ca1186e21c4ae57a5d 7a301d4d15f9804f94898364c820860df6a7928f 3f63f546a4313f268290abcd1398d328d57a6cdd ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5 0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7; do
  git rev-parse --verify "${sha}^{commit}" >/dev/null
  git diff-tree --no-commit-id --name-status -r -m --first-parent "$sha" | while IFS=$'\t' read -r st p; do
    [ "${st#D}" != "$st" ] && continue
    if ! s=$(git rev-parse --verify "$sha:$p" 2>/dev/null); then
      echo "MISSING_SOURCE: $sha:$p"
      exit 1
    fi
    if ! d=$(git rev-parse --verify "$BASE:$p" 2>/dev/null); then
      echo "MISSING_TARGET: $BASE:$p"
      exit 1
    fi
    if [ "$s" = "$d" ]; then
      classification=identical
    else
      classification=evolved
    fi
    echo "$sha | $p | $s | $d | $classification"
  done || exit 1
done
```

| PR | `commit_sha` | 路径 | 源 Blob SHA | 目标 `release/2026-12-20` Blob SHA | 分类 |
| --- | --- | --- | --- | --- | --- |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` | `81382f45eedf92febf8c0ffd06d2bd3a69b8d452` | `68fb4aef5852cd948f5a98472ce282309d607dbb` | `evolved` |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `14-ai-development/work-items/AID-2027-106/manifest.yaml` | `895d281c8000b1b7a5d5fa56fd0a0b63461e113d` | `7ee892c80f6fb9c47a2d95b3611f3f64a4e6b176` | `evolved` |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `14-ai-development/work-items/AID-2027-106/prompt-v1.md` | `0e47e242d04c6e8b31d6cfff8b14b04735562d46` | `0e47e242d04c6e8b31d6cfff8b14b04735562d46` | `identical` |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `14-ai-development/work-items/AID-2027-106/session-evidence.md` | `8500172fdce1f46f909d18ab51ee18a75541c214` | `8500172fdce1f46f909d18ab51ee18a75541c214` | `identical` |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` | `e34e83e547697767d949055e3260ceb8488a6d07` | `67b6b853e226070eb059a47b76b860e5d6d1beca` | `evolved` |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | `docs/zh-CN/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` | `edb27b9b0a4d8bb952d585291efdb2d3d61687be` | `ff2fe51bf51c6475340d32a7fd8699761e8a6de5` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `02-domain-model/core-entities.md` | `e2a64196d246f65f44d09c44be62c7ff7206d14a` | `981218be91222be8bd32336eab22d3a0a8187254` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `02-domain-model/lifecycle-model.md` | `fdc9e8ff359bcb5976086f94df6c8a5cd0828f50` | `af76b41543b80c8b9b6a51902c2cf60cd66706d5` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `02-domain-model/relationships-and-provenance.md` | `6bdf7d9412785bae01a6ab4ede38ea5a98260973` | `5293fe7e941eb19a89b046613473aceaecf1585e` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `14-ai-development/work-items/AID-2026-345/carrier-data.yaml` | `4c17057037bd3a54c193489ae6cc7d7737672af3` | `3919fa949e16b3cbcd50ac5523817249eb72e2d1` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `14-ai-development/work-items/AID-2027-085/manifest.yaml` | `48cdeff8d43a1e325b98da2c6ac504fc1f0410c3` | `ef093d0d4997de245e57657b37a84eb0d772fac6` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `14-ai-development/work-items/AID-2027-085/prompt-v1.md` | `7e1a578d6dc699c60abce062b961be85a15ba69e` | `7e1a578d6dc699c60abce062b961be85a15ba69e` | `identical` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `14-ai-development/work-items/AID-2027-085/session-evidence.md` | `6c22e19882e58658a1c31087d3b1c88655ceda8b` | `6c22e19882e58658a1c31087d3b1c88655ceda8b` | `identical` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/en/02-domain-model/core-entities.md` | `72d9c2d242d54c08dc1206fecffeeb8985d042e9` | `e43ff843a021d7ee4cff06e9215f1464c2654aaf` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/en/02-domain-model/lifecycle-model.md` | `6e284a249acb6769fdb0be6eed75fe26ef84be85` | `7dbf36b32a06640ecfbd0620715aad1cb060e875` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/en/02-domain-model/relationships-and-provenance.md` | `3562a745e9d70986f60a085e0e341d2afec73fba` | `b6aa9c85710078570f1d5d8f96da6b1cac212726` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/zh-CN/02-domain-model/core-entities.md` | `1b794d13b6d99fa008fae82346cf62cff2343007` | `932e68c3f0f3b378cfa6993cbad94f6e6ee5dbb8` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/zh-CN/02-domain-model/lifecycle-model.md` | `1d0e9c93590c34bb5d9c5caab80091fdd2424e0a` | `166a64019ea95001f1b1967200b8d72954ee8898` | `evolved` |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | `docs/zh-CN/02-domain-model/relationships-and-provenance.md` | `410b96d6b84398ac6f17321573ce2d047eed6aa7` | `44f621940c4b129dad1ed6709ddc8fadab2c3c9c` | `evolved` |
| `#3259` | `dee449a0c0aa676ce77725ca1186e21c4ae57a5d` | `09-security-governance/scope-and-revocation-policy.md` | `0232e7da2f76a0e2d38a45f8fdf95861b55e0350` | `bde7189a640bd7e7050a70a6452be00e63a02c64` | `evolved` |
| `#3259` | `dee449a0c0aa676ce77725ca1186e21c4ae57a5d` | `docs/en/09-security-governance/scope-and-revocation-policy.md` | `e20880173d856618831ccc401d2d58d3d6555bc4` | `5d4fa9bbad533fc01a319d0dfd7fcea6d3519bd6` | `evolved` |
| `#3259` | `dee449a0c0aa676ce77725ca1186e21c4ae57a5d` | `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md` | `16e9cbc0748f68faa8d853eec06225aa190ef3bd` | `5fd1b9e67ab2c93432c480085056a7671f461fb4` | `evolved` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` | `02616810d8a6a85eb50b65d099558d5d63516995` | `30d32dcc7b26a75f25150a442730a62a9a69f06e` | `evolved` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `14-ai-development/work-items/AID-2027-110/manifest.yaml` | `52b7dfed1a18fe4991e2469fe832bcc913ecedb6` | `7f3e2ebc917c5ddf7673159c1ff015b990275e10` | `evolved` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `14-ai-development/work-items/AID-2027-110/prompt-v1.md` | `5bcc3b72274f72c5cd526fa50e28927610821594` | `5bcc3b72274f72c5cd526fa50e28927610821594` | `identical` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `14-ai-development/work-items/AID-2027-110/session-evidence.md` | `1866e152b278b49cbad26403991837ff56651eee` | `1866e152b278b49cbad26403991837ff56651eee` | `identical` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `docs/en/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` | `08741b579d213e14f01d0c514270e9ec613c734d` | `c41d9a49942f4f90c97181fed545ffd296518edc` | `evolved` |
| `#3353` | `7a301d4d15f9804f94898364c820860df6a7928f` | `docs/zh-CN/09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` | `a211ff9f733c4ba8362372e9e2bef1a8c400d78d` | `e7d30c30058d836ef7a9fd3ad84fc4e3cd0f1ff0` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `09-security-governance/forget-anti-rollback-recovery-addendum.md` | `e4a52f308fc297b2ac0bc900142bad1fbe68a269` | `6afa587d77d44072bd86c1ffca3af42c27a9c268` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `09-security-governance/scope-and-revocation-policy.md` | `51b15fe7abfa551e467e325177dee5433154e836` | `bde7189a640bd7e7050a70a6452be00e63a02c64` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `docs/en/09-security-governance/forget-anti-rollback-recovery-addendum.md` | `3669ca71942279e37e03635d3a1ee8e87f2d5644` | `9e884574e47f62edea0342ff7747b16b88c471bc` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `docs/en/09-security-governance/scope-and-revocation-policy.md` | `c8536b6c20e4bad6ae1e84a3ce3f347850d51933` | `5d4fa9bbad533fc01a319d0dfd7fcea6d3519bd6` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `docs/zh-CN/09-security-governance/forget-anti-rollback-recovery-addendum.md` | `ff7dc79a3c048af743527b0afe4862a0f1216f5b` | `878476f5f9017a3391f823d1ed370bdef1ba9fe4` | `evolved` |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md` | `07f3854747d4a17a41c3fe8b8c67e37836513ffa` | `5fd1b9e67ab2c93432c480085056a7671f461fb4` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `.governance/supersession-index.json` | `c4283bf2aeec0088dac1f3518c3b1e5a41574a28` | `2e6fff2926ee99cc1df396bf12a3016a95c86211` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `02-domain-model/domain-extension-boundary.md` | `076c1456ff19a6cf072ef6333aa44603dd81af39` | `138d32c44b541713a97ba30b3b8b5705590852d5` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `04-memory-compiler/README.md` | `2c05d4b1e4a1fd215a01a7b623cc9fb02c455042` | `4d3d03425258222c8ea02d3ee546691e7649d9ba` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `04-memory-compiler/event-store-contract.md` | `667a7a336c7e4c0f7d079fc6a56c69c2340822d9` | `e1f8e1b8fe600b425dd9d6a5903b44b6887cf2e0` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `14-ai-development/work-items/AID-2027-991/manifest.yaml` | `8d0fac24db9aaa91c2210956ad3eceb53c570329` | `8d0fac24db9aaa91c2210956ad3eceb53c570329` | `identical` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `14-ai-development/work-items/AID-2027-991/prompt-v1.md` | `50561f717bcbb98e2cdcb3040110cdc547f5c170` | `50561f717bcbb98e2cdcb3040110cdc547f5c170` | `identical` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `14-ai-development/work-items/AID-2027-991/session-evidence.md` | `68667c596559d4d4391e3fb4ff1218d5cfc95134` | `68667c596559d4d4391e3fb4ff1218d5cfc95134` | `identical` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/en/02-domain-model/domain-extension-boundary.md` | `8f5bf906017476ceb0839f5ee62a7a0af3595dd1` | `a9bf27376be568ec6d547b6c5f83874ed0dc1e71` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/en/04-memory-compiler/README.md` | `4947b3b3efdb9468e194574dc117309ac6b3eaa4` | `f7bbb381c7fec2d3b36ca822da3dc6fb493a5a6e` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/en/04-memory-compiler/event-store-contract.md` | `8e2509f3a4224659fdaa5145496cc68365964e66` | `1899b0ae733b42a3e364ff059e8fcb72f1681b9d` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/zh-CN/02-domain-model/domain-extension-boundary.md` | `093213a073092c1bd1fa2a56f3b6aed6d9dd9269` | `b1f76a2a73c887e5745b6030f6c3598fc60160a2` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/zh-CN/04-memory-compiler/README.md` | `d982b3b71529d64c95e25cc2ea7932a56816f46a` | `9849609947144196ef4b932d447ec6aa61d26af1` | `evolved` |
| `#3841` | `ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5` | `docs/zh-CN/04-memory-compiler/event-store-contract.md` | `e383a8850f9e52e7aa1ccf485bc4f7616369c7d6` | `8d50c42156f38e60928c3367f3f87c9b1b50a90e` | `evolved` |
| `#3883` | `0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7` | `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` | `31c4e6982608e82639743c7c27679baa7d25df7e` | `2bb15cba67e9ea658b1f69b2acef69d899595bee` | `evolved` |
| `#3883` | `0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7` | `docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` | `c96b894c693d26a19d8a700ba204d6ec369f6e15` | `5152b5de4134f918b7a9f7f1e8fd90416067f58b` | `evolved` |
| `#3883` | `0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7` | `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` | `94a20054b1402b0eabfd294209097fdc9196b2b2` | `eea33e615cd60a98a41c8f6d2aa5ee9e323b23d1` | `evolved` |
