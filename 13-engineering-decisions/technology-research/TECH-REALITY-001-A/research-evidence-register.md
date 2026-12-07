
# Research Evidence Register / 研究证据登记表

- Task: `TECH-REALITY-001-A` | Owner A
- Research snapshot: `2026-11-17` (historical)
- V3 historical approved research baseline: `13-engineering-decisions/architecture-freeze-v3-contract.md` at source commit `40afc35eb83761aa0f64dac893198bb064542a49`, Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`. This approval is limited to that historical snapshot; it does not approve the current PR-base contract.
- Round 2 currentness: **UNVERIFIED**; the reported short commit `dd8a2f5854` was not resolvable through the available GitHub ref lookup in Round 3.
- Evidence policy: official source first; exact inspected source snapshot recorded; moving branches are not release pins.
- Brain prototype status in the historical research: **NOT RUN**.

## 1. Evidence hierarchy / 证据层级

Use this hierarchy without replacing or recalculating any original source pin:

| Level | Evidence type | What it can establish | What it cannot establish |
|---|---|---|---|
| V3-N (historical) | Historical approved V3 research baseline | Phase 1 architecture boundary and Phase 2 reservation as recorded in the exact approved historical snapshot | Approval of the current PR-base contract, implementation, RT gate completion, benchmark or production readiness |
| OWNER | Exact owner-owned contract/review | A domain decision or evidence claim within its exact version and authority | Other Owner approval or later-version currentness |
| SOURCE | Inspected external source tree / exact Blob | Behavior visible in the pinned source snapshot | Brain-specific integration or operational guarantee |
| DOC | Official technical documentation | The documented mechanism and its stated limits | Project-specific conformance |
| DERIVED | A's comparison/synthesis | Explicit cross-source reasoning and candidate trade-offs | A new architecture decision |
| UNVERIFIED | Missing, stale, inherited or not re-read evidence | A visible gap requiring re-verification | Any positive proof claim |

A pin remains byte-identical evidence identity. This revision does not delete, normalize, recalculate or silently replace any historical Blob SHA, source URL, version, tree SHA or evidence pin.

## 2. Project source register / 项目源码登记

| Project | Repo / release observed | Inspected source snapshot (tree SHA) | License / language | Core inspected source locations | Key finding / limitation |
|---|---|---|---|---|---|
| Mem0 | https://github.com/mem0ai/mem0 — v2.2.1 | `f1791daa86d469249c9b002f62644d58a1eb96a0` | Apache-2.0 / Python | `mem0/memory/main.py`, `mem0/memory/storage.py`, `mem0/vector_stores/*` | LLM extraction/update/delete, vector adapters, SQLite history; no cross-store canonical Forget proof |
| Graphiti | https://github.com/getzep/graphiti — v0.31.2 | `869c1b279e01a2767a464581e1cb657ce0e39271` | Apache-2.0 / Python | `graphiti_core/graphiti.py`, `nodes.py`, `edges.py`, `search/*`, `driver/*/operations/*` | Episode provenance, temporal edges, graph drivers and hybrid search; not Brain's full authority model |
| Letta Code | https://github.com/letta-ai/letta-code — v0.34.63 | `b622fb1bc0941981e08da5ec2b2736d897e9bde1` | Apache-2.0 / TypeScript | `src/agent/memory-filesystem.ts`, `src/agent/memory-git.ts`, agent context/memory modules | Agent-scoped memory filesystem, Git history/sync; not a general Brain canonical store |
| Hermes Agent | https://github.com/NousResearch/hermes-agent — v0.23.2+canary.20261117T064624Z | `7c9b019ab5620d4c64e7b0de4aa45cbc24dea963` | MIT / Python | `agent/memory_manager.py`, `agent/memory_provider.py`, `agent/memory_context.py`, `hermes_cli/backup_sqlite.py` | Provider isolation/profile binding/background drain; SQLite session backup; Agent-owned runtime, not Brain |
| LangGraph | https://github.com/langchain-ai/langgraph — 1.2.22 | `02f2c2e6c992ffccce9e9129781fdd04f015c6fa` | MIT / Python | `libs/checkpoint-postgres/langgraph/checkpoint/postgres/base.py`, checkpoint conformance tests | Checkpointer vs Store, versioned SQL migrations, pending writes; not Rust core or canonical memory |
| Temporal Rust SDK | https://github.com/temporalio/sdk-rust — v1.2.0 | `a5d7742e8c5b925351fff314c2662a316309583b` | MIT / Rust | `crates/client/src/worker.rs`, `workflow_handle.rs`, `crates/sdk-core/src/worker/workflow/managed_run.rs`, replay/state machines | Rust workflow replay/worker SDK; requires Temporal service; history is not canonical DB transaction |
| Restate Server | https://github.com/restatedev/restate — v1.8.1-hotfix.2 | `f0cfcae2b935cfe6f80de9a72a180f976da1c66c` | Repo license NOASSERTION in API / Rust | server Bifrost/loglet/workflow modules | Durable service infrastructure; adds another state authority |
| Restate Rust SDK | https://github.com/restatedev/sdk-rust — v0.12.1 | `9a08091654f1e6da905f71ffe09bdd4742ecc995` | MIT / Rust | `src/lib.rs`, `src/service.rs`, `Cargo.toml` | First-party Rust SDK; HEAD manifest 0.13.0, MSRV 1.90, ahead of latest tag |
| NATS Server | https://github.com/nats-io/nats-server — v2.15.3 | `99cd69546eedb8450157ff0d104ffcfb23c69ec3` | Apache-2.0 / Go | `server/jetstream.go` family and stream/consumer code | Durable streams/ACK/replay; exactly-once boundary is broker-scoped |
| Qdrant | https://github.com/qdrant/qdrant — v1.20.2 | `23065a0bf6857c3e5da45f6c8939cc746cc0580e` | Apache-2.0 / Rust | `lib/collection/src/collection_manager/segments_searcher/*`, `lib/collection/src/shards/*`, `lib/segment/src/index/hnsw_index/*` | HNSW, payload filtering, segments/shards; external service is not canonical truth |
| Tantivy | https://github.com/quickwit-oss/tantivy — 0.26.1 | `2ad36b4fd0c00ded047b12295423250d8d4d713b` | MIT / Rust | `src/index/*`, `src/indexer/*`, `src/query/*`, `src/directory/*` | Rust-native segmented lexical search; HEAD Cargo reports 0.27.0 |
| LanceDB | https://github.com/lancedb/lancedb — v0.42.0-beta.18 | `57b20fb11d907fd8948827370e7c4032d396c205` | Apache-2.0 / Rust + other SDKs | `rust/lancedb/src/connection.rs`, `query.rs`, `query/hybrid.rs`, `index/vector.rs` | Embedded/distributed retrieval DB and hybrid search; inspected release is beta |
| OpenFGA | https://github.com/openfga/openfga — v1.22.1 | `798149843737e264e64b8660baadb946528c02f0` | Apache-2.0 / Go | `internal/graph/*`, `pkg/server/check.go`, docs architecture | Zanzibar-like relationship authorization service + datastore |
| OPA | https://github.com/open-policy-agent/opa — v1.22.4 | `cb47e88514b31765d12fa774830cd6a8caa35440` | Apache-2.0 / Go | policy evaluator, server and Wasm integration docs/source | Rego policy service or Wasm; host owns data and runtime integration |
| Cedar | https://github.com/cedar-policy/cedar — CLI v4.15.0 | `6387cb449bbff5e7c7c9617c56e02b36310be733` | Apache-2.0 / Rust | Cedar SDK/core/validator source; public crate `cedar-policy` | Embedded Rust policy evaluator; identity/revocation remain project-owned |
| Rig | https://github.com/0xPlaygrounds/rig — v0.46.0 | `6428714f6be50fdc8c05eece015c6adebbcb7233` | MIT / Rust | `rig-core` provider/tool abstractions | Agent/LLM library, not durable workflow or Brain store |
| OpenTelemetry Rust | https://github.com/open-telemetry/opentelemetry-rust — opentelemetry-0.33.1 | `1e29b1fe1d03bde8e48eb564a3dee8ec9efed6a7` | Apache-2.0 / Rust | `opentelemetry`, `opentelemetry-sdk`, exporters, docs/design | Metrics/logs stable in official status page; tracing components beta in inspected docs |

### 中文索引说明

本表保留全部外部项目的原始 Repo URL、版本、Tree SHA、许可证/语言和源码路径。上述 Tree SHA 是 `2026-11-17` 历史检查快照，不表示当前最新版本；对 Brain 的适用性仍受 V3 及各 Owner 契约约束。

## 3. Official technical documentation / 官方技术文档

| Technology | Official source URL | Verified fact / boundary |
|---|---|---|
| SQLite isolation | https://www.sqlite.org/isolation.html | SQLite serializes writers; one writer at a time |
| SQLite WAL | https://www.sqlite.org/wal.html | Readers + writer can overlap; still one writer; same-host shared memory; not network filesystem |
| PostgreSQL MVCC | https://www.postgresql.org/docs/current/mvcc.html | MVCC, transaction isolation, explicit locks and serialization failure handling |
| SQLite FTS5 | https://www.sqlite.org/fts5.html | Tokenizers and BM25 ranking semantics |
| Tantivy | https://docs.rs/tantivy/ | Index segments, schema, IndexWriter, Searcher and Directory |
| Qdrant overview | https://qdrant.tech/documentation/overview/ | Client/server, HNSW, payload filtering and segments |
| Qdrant filtering | https://qdrant.tech/course/beginners/module-2/payload-filtering/ | Payload filters can constrain HNSW traversal |
| LanceDB | https://lance.org/quickstart/ | Embedded or distributed retrieval database and Lance tables |
| NATS JetStream | https://docs.nats.io/concepts/jetstream | Durable streams, stateful consumers, ACK/redelivery/replay |
| NATS exactly-once | https://docs.nats.io/nats-concepts/jetstream/README | Message ID deduplication + double ACK; bounded broker semantics |
| Temporal | https://docs.temporal.io/evaluate/understanding-temporal | Ordered Event History and workflow replay |
| Restate Rust SDK | https://docs.rs/restate-sdk/latest/restate_sdk/ | Services, Virtual Objects and Workflows |
| LangGraph persistence | https://docs.langchain.com/oss/python/langgraph/persistence | Checkpointer for thread state vs Store for cross-thread memory |
| Graphiti/Zep | https://help.getzep.com/v2/understanding-the-graph | Episodes, entity nodes and temporal fact edges |
| Mem0 architecture | https://github.com/mem0ai/mem0/blob/main/skills/mem0/references/architecture.md | SQL facts/metadata plus vector/entity stores |
| OpenFGA architecture | https://github.com/openfga/openfga/blob/main/docs/architecture/architecture.md | API service, datastore and graph permission evaluation |
| Cedar | https://docs.cedarpolicy.com/ | Policy language, validator and embedded authorization |
| OPA Wasm | https://www.openpolicyagent.org/docs/wasm | Rego to Wasm; host provides data/imports and SDK integration |
| OpenTelemetry Rust | https://opentelemetry.io/docs/languages/rust/ | Per-signal maturity status |

## 4. Rust crate evidence / Rust Crate 证据

| Crate | Version observed | Official source URL |
|---|---|---|
| tokio | 1.54.1 | https://docs.rs/tokio/latest/tokio/ |
| sqlx | 0.9.0 | https://docs.rs/sqlx/latest/sqlx/ |
| rusqlite | 0.43.0 | https://docs.rs/rusqlite/latest/rusqlite/ |
| tantivy | release 0.26.1; HEAD manifest 0.27.0 | https://docs.rs/tantivy/ |
| moka | 0.12.16 | https://docs.rs/moka/latest/moka/ |
| temporalio-sdk | 1.2.0 | https://docs.rs/temporalio-sdk/latest/ |
| restate-sdk | release 0.12.1; HEAD manifest 0.13.0 | https://docs.rs/restate-sdk/latest/restate_sdk/ |
| cedar-policy | docs.rs 4.14.1; repo CLI tag v4.15.0 | https://docs.rs/cedar-policy/latest/cedar_policy/ |
| ort | 2.0.0-rc.15 | https://docs.rs/ort/latest/ort/ |
| candle-core | 0.11.1 | https://docs.rs/candle-core/latest/candle_core/ |
| opentelemetry | 0.33.1 | https://docs.rs/opentelemetry/latest/opentelemetry/ |

## 5. Evidence quality labels and research limitations / 证据标签与研究限制

Original labels retained:

- **SOURCE INSPECTED:** exact public repository tree SHA and implementation paths were read.
- **OFFICIAL DOC INSPECTED:** official documentation was consulted for the cited mechanism.
- **RELEASE OBSERVED:** GitHub release or docs.rs crate version observed on `2026-11-17`.
- **NOT RUN:** no Brain build, integration, benchmark, race/fault test or security audit was executed for this research task.
- **NOT PROVEN:** public project behavior does not by itself prove Brain-specific contract satisfaction.

Limitations retained:

1. HEAD tree SHAs are source snapshots, not necessarily latest release commits. Use release tags for reproducible dependency pins.
2. Some projects publish multiple packages/SDKs with independent versions (e.g. Restate server vs Rust SDK; OpenTelemetry API vs exporters; Cedar CLI vs crate).
3. License entries reflect repository or crate metadata and are not a complete transitive license opinion.
4. No SBOM, `cargo-audit`, `cargo-deny`, SLSA/provenance verification or CVE review was run.
5. No Windows/Linux/macOS build matrix was run.
6. No Brain-specific prototype or performance measurement was run.

### Evidence currency rule

Historical `SOURCE INSPECTED`, `OFFICIAL DOC INSPECTED` and `RELEASE OBSERVED` labels describe the original research action. They must not be read as a claim that this Round 3 session re-fetched those sources. If currentness is not independently established, retain the pin and mark the present-day status **UNVERIFIED** rather than changing the original evidence identity.

## 6. Project Owner technology review evidence / 项目 Owner 技术审查证据

The following branch HEADs and TAR report Blobs were directly recorded in the historical `2026-11-17` package. They are preserved exactly and are not asserted as current in Round 3.

| Owner | Historical branch HEAD | TAR report Blob | Historical report disposition |
|---|---|---|---|
| B | `8f83e4b172bc6bb41df60de58c1884886b22e617` | `fd3e5723b81de10bed806896e4be71ceb7a1669b` | Conditional Pass; Fact/Claim ADR recorded blocked |
| C | `667bbf84b89dc1a54ddc02852477a74083d2d89b` | `ee42c7192561261789a0c7b5bd16d32c0eaaf14c` | Conditional Pass; final-submit/adapter/Applied unverified |
| D | `97e68fbd225bdf0ac71860c01077481afc162d50` | `97c049050d67dd12e0c64ef49b2b05795651608c` | Conditional Pass semantic architecture; Storage/JF-10 implementation blocked |
| E | `fdb4f67a83083d995930b88f93975b5ee36080f3` | `c94f6a8e64ba3138a27e6f316f10411ef33b7ab8` | Conditional Pass local durable compiler; publication/recovery blocked |
| F | `8d5ef89ce9b1ff1471ffd1a03fe4f289addb0af3` | `124cc9300442b0e3a1e83603910e1c332b4fae48` | Conditional Pass structured + FTS5 first; ANN conditional |
| G | `f9ca0ddc36e17f74041506f17039f0202d13042e` | `8b9ea4b4a63f7bbddbefdb0b14cf99943b3e7613` | Conditional Pass; Context transaction and Applied open |
| H | `f809be092a6c04db7982cc1bdbdd9c88787a4286` | `cb9d1d97604bdb71bc2f5bf47f6392e03f30ba99` | Conditional Pass; encoding/transport/security schema open |
| I | `28df608b075e619563c6367a8a1c171185c1faaf` | `c24f03aae6ce7bc76eaeb1ed33bb24fb7fcac624` | Conditional Pass architecture; deployable security/Global Forget blocked |
| Storage | `17be31915b06d98d7f822e6e5270b8cde39eb0bb` | No separate TAR-AI-001 report found | Historical direct Storage ADR/dossier review |

### Storage current exact artifacts in the historical package

| Artifact | Historical branch path | Blob SHA | Original evidence class |
|---|---|---|---|
| Serialization topology ADR (includes logical Option A addendum) | `reviews/storage-consistency/phase-3.8.2-storage-serialization-topology-adr.md` | `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` | Logical v1 serialization profile; physical topology/DB still open in that Storage package |
| PostgreSQL 18.7 Prepared-XID capability dossier | `reviews/storage-consistency/phase-3.6.2-postgres-18.7-prepared-xid-capability-dossier.md` | `0aabf66848dc97deee028c571183c0d7204008c0` | Bounded engine-level CI; Gate A PARTIAL PASS / OPEN |
| Atomic producer/dependency/visibility realization | `reviews/storage-consistency/phase-3.7-storage-atomic-producer-registration-dependency-visibility-realization.md` | `2ab899ee37a18ae6c8f2f64dbb82ad6499842060` | Proposed physical realization; not selected/implemented/conformance-verified |
| Visibility participant and atomic outcome contract | `reviews/storage-consistency/phase-3.8-storage-visibility-participant-and-atomic-outcome-contract.md` | `175ee7b1349cfdb79a19898b311a88391ed88010` | Contract semantics; no implementation proof |
| Restore high-water reference model evidence | `reviews/storage-consistency/phase-3.6.5-restore-highwater-reference-model-evidence.md` | `bf991a8a098bfdacc24bace53d452b8ccf2078e6` | 25/25 in-memory tests; no real service/DB restore |

The PostgreSQL 18.7 dossier records bounded CI PASS subtests for prepared-XID persistence/lock retention/hard restart/same-XID commit/rollback, two-node synchronous WAL replay/promotion, physical backup/restore, coordinator crash in participant-success/ACK gap, TCP ACK loss, standby-unavailable UNKNOWN/private and WAL PITR. It explicitly does not prove production Canonical Authority deployment, live D/I/COC integration, signed participant receipt trust, real read-path enforcement, production operator/runbook or RPO/RTO. Gate A remains PARTIAL PASS / OPEN; amended Gate B requires focused exact-owner re-review; Gate C is deferred to engineering; JF-10 runtime P0 remains OPEN.

### 中文说明

Storage 的 PostgreSQL 18.7 档案只证明固定 CI 测试档案中的有限引擎能力。它不能证明生产 Canonical Authority 部署、D/I/COC 实时集成、签名 Participant Receipt 信任、真实读路径、生产 Operator/Runbook 或 RPO/RTO。Gate A 仍为 PARTIAL PASS / OPEN；Gate B 需要精确 Owner 复审；Gate C 延后；JF-10 Runtime P0 OPEN。

## 7. Focused official-document verification / 官方文档重点核验补充

These are narrow claims recorded as verified against official documentation on `2026-11-17`. They supplement, but do not replace, source-tree inspection and do not upgrade any Brain capability to PROVEN.

| Topic | Official evidence URL | Verified boundary / engineering implication |
|---|---|---|
| PostgreSQL prepared transactions | https://www.postgresql.org/docs/18/sql-prepare-transaction.html ; https://www.postgresql.org/docs/18/two-phase.html ; https://www.postgresql.org/docs/18/sql-commit-prepared.html | Prepared state is durable and resolvable from another session; intended for external transaction managers; long-lived prepared transactions retain locks and impede VACUUM. Engine support does not supply Brain coordinator, GID mapping, receipt trust or recovery proof. |
| SQLite WAL | https://www.sqlite.org/wal.html | Readers and one writer can overlap; only one writer; same-host shared memory; no network filesystem across hosts. |
| Temporal replay | https://docs.temporal.io/workflows | Ordered Event History replay reconstructs workflow state; workflow code must be deterministic; external effects belong in Activities. Not a replacement for Canonical SQL commit or Forget fencing. |
| NATS JetStream | https://docs.nats.io/concepts/jetstream | At-least-once delivery and replay; duplicate publication/consumption remains possible; business idempotency required. |
| Qdrant filtered vector search | https://qdrant.tech/documentation/manage-data/indexing/ ; https://qdrant.tech/documentation/search-design/vector-search-filtering/ | HNSW and payload-index-aware filtering; filter fields and strict-filter recall require evaluation; vector ranking does not establish authorization or canonical visibility. |
| Cedar authorization | https://docs.cedarpolicy.com/auth/authorization.html | Principal/action/resource/context evaluation; default deny absent permit; identity issuance, entity freshness, revocation and Brain scope semantics remain host responsibilities. |
| OpenTelemetry Rust | https://opentelemetry.io/docs/languages/rust/ | Rust Traces Beta, Metrics and Logs Stable in the inspected status page; exporter and privacy policy remain deployment choices. |

### 7.1 中文核验结论

- PostgreSQL Prepared Transaction 是外部事务管理器可用的引擎原语；长时间停留在 Prepared 状态会持续持锁并妨碍 VACUUM。它不自动证明 Brain 的 GID、Receipt、COC/JF-10 桥接或恢复协议。
- SQLite WAL 允许 Reader 与单个 Writer 并行，但仍只有一个 Writer，且连接必须位于同一主机；不能将 WAL 放在跨主机网络文件系统上。
- Temporal 通过重放有序 Event History 恢复 Workflow 状态，Workflow 代码必须确定性；外部副作用由 Activity 执行。它不是 Canonical SQL Transaction 或 Forget Fence 的替代品。
- NATS JetStream 提供 At-least-once 和 Replay，不代表业务端天然 Exactly-once；仍需幂等键和重复处理测试。
- Qdrant HNSW 与 Payload Index 支持过滤向量检索，但严格过滤 Recall、索引时序和租户隔离必须实测；它不承担 Canonical Truth 或授权权威。
- Cedar 默认拒绝未被 Permit 明确允许的请求，但身份签发、实体数据新鲜度、撤销传播和 Brain Scope 语义仍由 Host/Owner 实现。
- OpenTelemetry Rust 的 Traces 为 Beta，Metrics/Logs 为 Stable；不得笼统声称所有 Signal 同等成熟。

These checks are desk verification only. No Brain prototype, integration, benchmark, concurrency/fault test, production runbook or security audit was run.

## 8. Late Storage / JF-10 evidence refresh — 2026-11-17 / Storage 与 JF-10 最新证据

Directly fetched in the historical Storage-branch refresh. The v3.2.3 body Blob below was recorded as a manifest pin; the original research explicitly did not claim an independent fetch of that body in that refresh.

| Artifact | Path | Blob SHA | Original recorded boundary |
|---|---|---|---|
| Storage v3.2.6 successor bundle manifest | `reviews/storage-consistency/phase-3.6.16-storage-v3.2.6-successor-exact-version-bundle-manifest.md` | `dbfa37617d109d5891a067769e858085e2ce547a` | Bundle bound; H 1.2.13 exact CI open; not jointly frozen; delegated Storage-role artifact, not independent human signature |
| Normative Storage technical body v3.2.3 | Path not separately surfaced in the v3.2.6 manifest readback | `5cee0d58575adc0fb3dd20a5c7ab68c2a2711792` | Exact Blob pinned by manifest; body not independently fetched in that refresh |
| COC companion §§15–17 | `reviews/storage-consistency/phase-3.6.3-coc-durable-log-and-recovery-protocol.md` (companion content pinned by manifest) | `5b950a3a29bd7a5276b92a49a9114d700718b987` | Batch-before-Manifest and recovery join ordering |
| PostgreSQL 18.7 capability dossier | `reviews/storage-consistency/phase-3.6.2-postgres-18.7-prepared-xid-capability-dossier.md` | `0aabf66848dc97deee028c571183c0d7204008c0` | Seven bounded CI subtests PASS; Gate A PARTIAL PASS / OPEN; production integration deferred |
| Storage deployment readiness | `reviews/storage-consistency/phase-3.6-deployment-selection-and-verification-readiness.md` | `ef4eff1708e4bd6072b86cc234340dd848bb5fbc` | Logical deployment profile selected; production Canonical Authority deployment not designated |

The seven dossier subtests cover: single-node prepared-XID/hard restart; synchronous standby replay/promotion; physical pg_basebackup restore with stale-control fail-closed fixture; coordinator crash in participant-success/ACK-checkpoint gap; TCP CommandComplete response loss; synchronous-standby-unavailable fail-closed PREPARE; WAL-archive PITR to explicit LSN. These are pinned CI fixture capabilities, not live Brain D/I/COC conformance or production deployment proof.

The successor manifest records these exact members:

| Successor artifact | Blob SHA |
|---|---|
| H Unified 1.2.13 / wire 1.3.0 | `8e7f6a6c9663388863db88548f9c37d0fdb1bd97` |
| H RecoveryJoin 1.0.2 | `4b664e3bce465499bcdfd93796349a4ba7074002` |
| H RecoveryCutoff 1.0.5 | `75cd1fedefd50a6ed570b5afaa2d1f9cc4c6a4c7` |
| H C 1.0.1 mapping | `32bf9b0fd42abe8b58749b858b1d5c9aef39c5fd` |
| CSubmitOutcome 1.0.1 schema | `a631bc7a519be7ce93fcfd7c548fa2ca8e8c1cda` |
| C exact review | `dd4fb61536bead57d5c8db0a58abae93b368b72e` |
| I exact review | `367a6002327134840b1d03d426bb4bcd864db4c9` |
| D exact review | `1f03f3a83dda3fc1cc364ae9d2d18a3f1b96b590` |

Original manifest evidence boundary:
- CSubmitOutcome 1.0.1 candidate CI run `44059935858`: SUCCESS, 19 tests.
- H 1.2.13 current source: 15 tests; exact-head CI NOT RUN / OPEN.
- Prior H 1.2.12 17-test run is a predecessor and does not transfer to H 1.2.13.
- I structural carriers and I P0 candidate only; L3 family vectors, production trust/key status and anti-rollback OPEN.
- D structural carrier candidate; lineage completeness, late-discovery and final release CAS OPEN.
- C exact C/H mapping candidate with enumerated blockers; provider idempotency, UNKNOWN recovery and runtime evidence OPEN.

**Gate interpretation retained:** Gate A = PARTIAL PASS / OPEN. Gate B = design-level Owner acceptance with enumerated exceptions for the earlier pinned revision; v3.2.6 successor bundle bound but **NOT JOINTLY FROZEN**, H exact CI open. Gate B implementation/conformance is NOT PASS and deferred to engineering. Gate C end-to-end distributed fault injection deferred and NOT RUN. JF-10 runtime P0 OPEN; production activation NOT AUTHORIZED; multi-PolicyDomain BLOCKED.

### 8.1 Source verification corrections / 源码核验补充

- Qdrant source path correction: `lib/collection/src/collection_manager/segments_searcher/mod.rs`, not a standalone `segments_searcher.rs`; source snapshot `23065a0bf6857c3e5da45f6c8939cc746cc0580e`; file Blob `c2108ce6ff1465e4172401e96369e5d84e65f915`.
- Mem0 `mem0/memory/main.py`, Graphiti `graphiti_core/graphiti.py`, Letta Code `src/agent/memory-filesystem.ts`, LangGraph PostgreSQL checkpointer, Temporal Rust worker, NATS JetStream and Tantivy IndexWriter paths were fetched at the exact source snapshot commits in §2.
- Hermes source re-fetch hit GitHub API rate limiting in that historical refresh; its prior pinned source claim was **NOT RE-READ IN THAT REFRESH**.
- PydanticAI durable-execution official documentation was added to `mature-project-research.md`; Python engine integrations are comparison evidence, not a Rust dependency.

### 中文补充

Qdrant 精确源码路径为 `segments_searcher/mod.rs`，文件 Blob 为 `c2108ce6ff1465e4172401e96369e5d84e65f915`。Mem0、Graphiti、Letta Code、LangGraph PostgreSQL Checkpointer、Temporal Rust Worker、NATS JetStream 和 Tantivy IndexWriter 按 §2 所列精确提交读取。Hermes 在该次刷新中因 GitHub API Rate Limit 未重新读取，不能将旧 Pin 说成本次新核验。PydanticAI 持久执行文档只是 Python 对比证据，不是 Rust 依赖。

## 9. Historical V3 baseline and current-base status / 历史 V3 基线与当前基线状态

The **historical approved V3 research baseline** is the exact source snapshot at commit `40afc35eb83761aa0f64dac893198bb064542a49`, Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`. Its approval applies only to that historical snapshot. The following decisions summarize that historical baseline; they must not be read as proof that a later/current contract revision is approved.

The **historical approved V3 research baseline** is the exact source snapshot at commit `40afc35eb83761aa0f64dac893198bb064542a49`, Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`. Its approval applies only to that historical snapshot. The following decisions summarize that historical baseline; they must not be read as proof that a later/current contract revision is approved.

The **historical original PR-base V3 contract** is `13-engineering-decisions/architecture-freeze-v3-contract.md` at commit `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`, Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a`. This revision is retained as historical evidence only and is not the current PR target base.

The **current PR target branch** is `release/2026-12-07`; base tip `9cef7e293b90c2988ae85461ed4df040abb5b8f8` is a readback observation as of `2026-12-07`, not a permanent pin; the V3 contract Blob is `9744edb5ce54e2d7099d3f0a6f856e87a63a5314` with metadata `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`.

The **current PR target-base V3 contract** is `13-engineering-decisions/architecture-freeze-v3-contract.md` at that base commit, Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`. Its recorded status is `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`. The historical approval above does not transfer to this current target-base Blob; reapproval of the current contract remains pending.

历史已批准的 V3 研究基线是精确源码快照 commit `40afc35eb83761aa0f64dac893198bb064542a49`，Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`。其批准仅适用于该历史快照。以下决策总结的是该历史基线，不得将其解释为后续或当前合约版本已经获得批准。

历史原始 PR 基线上的 V3 合约文件为 `13-engineering-decisions/architecture-freeze-v3-contract.md`，Commit `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`，Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a`。该版本仅作为历史证据保留，不是当前 PR 目标基线。

当前 PR 目标分支为 `release/2026-12-07`；截至 `2026-12-07` 的只读回读观察（非永久固定）显示 base tip 为 `9cef7e293b90c2988ae85461ed4df040abb5b8f8`；V3 合约 Blob 为 `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`，metadata 为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。

当前 PR 目标基线上的 V3 合约文件为 `13-engineering-decisions/architecture-freeze-v3-contract.md`，对应 Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`。其记录状态为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。上述历史批准不延伸至当前目标基线 Blob；当前合约仍需重新批准。

The historical baseline's relevant decisions are:

- Single physical `brain.sqlite` for Phase 1; one shared `SqliteUnitOfWork`; no Phase 1 multi-file SQLite layout.
- D Fence persistence authority and read verification boundaries as specified by V3.
- T1/T2 Forget lifecycle; plaintext SQLite assurance ceiling L3; L4 requires validated encryption + key destruction.
- `CachePolicy::Balanced` default; numeric runtime values remain to be measured.
- Phase 1 minimal time semantics and read-only BMCP; bitemporal query and BMCP writes/multi-Agent Principal Registry are Phase 2.
- BMCP 1.2.17 caller authentication, taint propagation and declarative consistency are in the normative scope.
- Approval is not acceptance: RT gates require implementation/test evidence.

This historical V3 baseline does not remove any historical source URL, source SHA, TAR Blob or Storage evidence pin above. It records how conflicting recommendations were ranked and interpreted in that approved historical snapshot; it does not supersede the current PR-base contract's Draft / Pending-Reapproval status.

**UNVERIFIED in Round 3:** current branch HEADs and changed source Blobs for the B–I owners; present status of TAR reviews; current CI status for H 1.2.13 and later successors; present-day status of the Storage bundle and JF-10 gates; and whether Round 2 changed any research-register text. The historical exact pins remain intact.


## 10. 完整中文版本 / Chinese Version

### 10.1 外部项目源码证据

| 项目 | 仓库/观察到的版本 | 源码 Tree SHA | 许可证/语言 | 检查的核心路径 | 主要发现 |
|---|---|---|---|---|---|
| Mem0 | mem0ai/mem0，v2.2.1 | `f1791daa86d469249c9b002f62644d58a1eb96a0` | Apache-2.0/Python | `mem0/memory/main.py`、`storage.py`、`vector_stores/*` | LLM 抽取/更新/删除，Vector Adapter，SQLite History；未证明跨存储 Forget 原子性 |
| Graphiti | getzep/graphiti，v0.31.2 | `869c1b279e01a2767a464581e1cb657ce0e39271` | Apache-2.0/Python | `graphiti.py`、`nodes.py`、`edges.py`、`search/*`、`driver/*` | Episode Provenance、Temporal Edge、Graph Driver、Hybrid Search |
| Letta Code | letta-ai/letta-code，v0.34.63 | `b622fb1bc0941981e08da5ec2b2736d897e9bde1` | Apache-2.0/TypeScript | `memory-filesystem.ts`、`memory-git.ts` | Agent 隔离文件系统、Git 历史/同步；不是 Brain Canonical Store |
| Hermes Agent | NousResearch/hermes-agent，v0.23.2 Canary | `7c9b019ab5620d4c64e7b0de4aa45cbc24dea963` | MIT/Python | `memory_manager.py`、`memory_provider.py`、`memory_context.py`、`backup_sqlite.py` | Provider 隔离、Profile 绑定、有界后台 Drain、SQLite 备份 |
| LangGraph | langchain-ai/langgraph，1.2.22 | `02f2c2e6c992ffccce9e9129781fdd04f015c6fa` | MIT/Python | Postgres Checkpointer、Conformance Test | Checkpoint 与长期 Store 分离；不是 Rust Canonical Memory |
| Temporal Rust SDK | temporalio/sdk-rust，v1.2.0 | `a5d7742e8c5b925351fff314c2662a316309583b` | MIT/Rust | Client Worker、Workflow Replay、State Machine | 真正 Rust Durable Workflow SDK；需外部 Temporal Service |
| Restate Server | restatedev/restate，v1.8.1-hotfix.2 | `f0cfcae2b935cfe6f80de9a72a180f976da1c66c` | API 元数据 NOASSERTION/Rust | Server Bifrost/Loglet/Workflow | Durable Service 基础设施，增加持久化权威 |
| Restate Rust SDK | restatedev/sdk-rust，v0.12.1 | `9a08091654f1e6da905f71ffe09bdd4742ecc995` | MIT/Rust | `src/lib.rs`、`src/service.rs`、`Cargo.toml` | 一方 Rust SDK；HEAD Manifest 0.13.0，MSRV 1.90 |
| NATS Server | nats-io/nats-server，v2.15.3 | `99cd69546eedb8450157ff0d104ffcfb23c69ec3` | Apache-2.0/Go | JetStream Stream/Consumer 实现 | Durable Stream、ACK/Redelivery/Replay；Exactly Once 仅 Broker 边界 |
| Qdrant | qdrant/qdrant，v1.20.2 | `23065a0bf6857c3e5da45f6c8939cc746cc0580e` | Apache-2.0/Rust | Collection/Segment/HNSW/Shard | HNSW、Payload Filter、Segment/Shard；不是 Canonical Truth |
| Tantivy | quickwit-oss/tantivy，0.26.1 | `2ad36b4fd0c00ded047b12295423250d8d4d713b` | MIT/Rust | `src/index`、`indexer`、`query`、`directory` | Rust 原生分段词法检索；HEAD Cargo 版本 0.27.0 |
| LanceDB | lancedb/lancedb，v0.42.0-beta.18 | `57b20fb11d907fd8948827370e7c4032d396c205` | Apache-2.0/Rust+其他 SDK | `rust/lancedb/src` | 嵌入/分布式检索 DB、Hybrid Search；当前版本 Beta |
| OpenFGA | openfga/openfga，v1.22.1 | `798149843737e264e64b8660baadb946528c02f0` | Apache-2.0/Go | `internal/graph`、`pkg/server/check.go` | Zanzibar 风格关系授权服务 |
| OPA | open-policy-agent/opa，v1.22.4 | `cb47e88514b31765d12fa774830cd6a8caa35440` | Apache-2.0/Go | Policy Evaluator、Server、Wasm | Rego 服务或 Wasm；Host 仍需提供数据和运行时 |
| Cedar | cedar-policy/cedar，CLI v4.15.0 | `6387cb449bbff5e7c7c9617c56e02b36310be733` | Apache-2.0/Rust | Cedar SDK/Core/Validator | 嵌入式 Rust Policy Evaluator；身份和撤销仍由项目实现 |
| Rig | 0xPlaygrounds/rig，v0.46.0 | `6428714f6be50fdc8c05eece015c6adebbcb7233` | MIT/Rust | `rig-core` Provider/Tool | Agent/LLM 库，不是 Durable Workflow 或 Brain Store |
| OpenTelemetry Rust | opentelemetry-rust，0.33.1 | `1e29b1fe1d03bde8e48eb564a3dee8ec9efed6a7` | Apache-2.0/Rust | API、SDK、Exporter | Metrics/Logs 与 Tracing 的成熟度需分信号核验 |

### 10.2 官方技术文档

- SQLite Isolation：确认 SQLite 写入串行化，同一时间只有一个 Writer。
- SQLite WAL：Reader/Writer 可并行，但仍只有一个 Writer；依赖同主机共享内存，不支持网络文件系统。
- PostgreSQL MVCC：使用 MVCC、事务隔离和显式锁；Serializable 冲突需要应用 Retry。
- SQLite FTS5：Tokenizer 与 BM25 排序机制。
- Tantivy：Segment、Schema、IndexWriter、Searcher 和 Directory。
- Qdrant：Client/Server、HNSW、Payload Filtering、Segment。
- LanceDB：嵌入式/分布式检索库与 Lance Table。
- NATS JetStream：Durable Stream、Consumer、ACK/Redelivery/Replay。
- Temporal：持久 Event History 和 Workflow Replay。
- Restate：Service、Virtual Object、Workflow。
- LangGraph：Thread Checkpointer 与跨 Thread Store 分离。
- Graphiti：Episode、Entity Node、Temporal Fact Edge。
- Cedar：Policy Language、Validator 和嵌入式授权。
- OPA Wasm：Rego 编译为 Wasm，Host 提供数据/Imports。
- OpenTelemetry Rust：各 Signal 独立成熟度状态。

### 10.3 Rust Crate 证据

Tokio 1.54.1、SQLx 0.9.0、rusqlite 0.43.0、Tantivy Release 0.26.1（HEAD 0.27.0）、Moka 0.12.16、Temporalio SDK 1.2.0、Restate SDK Release 0.12.1（HEAD 0.13.0）、Cedar Crate docs.rs 4.14.1（CLI Tag v4.15.0）、ort 2.0.0-rc.15、Candle Core 0.11.1、OpenTelemetry 0.33.1。具体 Crate 版本必须与 Server/CLI/Exporter 版本分别核对。

### 10.4 证据标签和限制

- **SOURCE INSPECTED：** 已检查精确公开仓库 Tree SHA 和实现路径。
- **OFFICIAL DOC INSPECTED：** 已读取官方文档。
- **RELEASE OBSERVED：** 2026-11-17 观察到 GitHub Release 或 docs.rs 版本。
- **NOT RUN：** 本任务没有运行 Brain Build、集成、基准、竞争/故障测试或安全审计。
- **NOT PROVEN：** 外部项目功能本身不能证明 Brain 特有契约满足。

Tree SHA 不一定等于最新 Release Commit；许可证信息不是完整传递依赖法律审查；本任务没有执行 SBOM、cargo-audit、cargo-deny、CVE 审查或 Windows/Linux/macOS 构建矩阵。
