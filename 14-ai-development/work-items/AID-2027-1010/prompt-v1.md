Execute Batch-105 on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-11:

1. Create branch fix/pr-issue-lifecycle-github-token off origin/release/2026-12-11.
2. Add GITHUB_TOKEN: "${{ secrets.GITHUB_TOKEN }}" to the env: block of Validate PR-Issue linkage with trusted validator in .github/workflows/pr-issue-lifecycle.yml (matching sync-issue-lifecycle). Do not make unrelated edits.
3. Claim unused AID-2027-1010 and create 14-ai-development/work-items/AID-2027-1010/{manifest.yaml,prompt-v1.md,session-evidence.md} with AI-assisted work: YES and legacy umbrella #1865.
4. Run local validators and open PR targeting release/2026-12-11 with no-issue-required label.
