# AID-2027-097 Task Prompt Snapshot (Issue #3148 / PR #3235)

Deliver the Phase 2+ pure-architecture trilingual specification for Issue #3148
(`02-domain-model/belief-revision-and-evidence-retraction-protocol.md` plus `docs/en`
and `docs/zh-CN` mirrors) based on `origin/release/2026-12-09`.

Constraints:
- Touch only the 3 new `belief-revision-and-evidence-retraction-protocol.md` files and
  `14-ai-development/work-items/AID-2027-097/` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
- Keep total PR net additions strictly `<= 480` lines (never exceeding `+500`).
- Follow Owner B four-tier GRADE enum (`HIGH | MODERATE | LOW | INSUFFICIENT`),
  1:1:1 RFC 2119 token parity, and exact `Source revision` blob SHA matching.
- Record bare UUID `6b161711-fc50-83ec-8ed3-7d4c2155b9cc` as `implementing_ai_session`.
- Pass all 7 local governance/CI checks and wait for remote CI without merging or tagging.
