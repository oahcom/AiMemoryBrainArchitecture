为 AMBA #3944 在 origin/release/2026-12-13 (858b0ca823d97bb715ff71c214cf31b658b41359) 上遗留的 3 项 fast-track workflow P1 缺陷建立干净 Issue (#4116) 与修复 PR：
1. .github/workflows/fast-track-automerge.yml 第 67-73 行 ${{ inputs.* }} 直接拼入 shell run: -> 通过 env: 隔离传递；
2. .github/workflows/fast-track-train-verify.yml 第 49-54 行调用 train_exempt_gate 缺少 --fail-on-strict -> 补齐 --fail-on-strict 并将 github.base_ref/head_ref 隔离至 env:；
3. .github/workflows/fast-track-train-verify.yml 第 56-61 行缺少 Owner ACK artifact 传递/校验步骤 -> 增加 owner_ack_validator 与 fast_track_ack_verdict.v1.json 校验步骤及 fast-track-owner-ack-verdict artifact 上传（保留 !cancelled()）；
4. 补充回归测试 tests/ci/fast_track/test_fast_track_workflows.py，确保 0 crates/**、全文件 < 1,000L，并通过本地全检。
