你是 oahcom/AiMemoryBrainArchitecture 治理收敛泳道「FTS5-ERASURE」的内容作者。你产出逐字补丁文本与 PR 正文，执行方只做落盘、验证、开 PR。仓库 Windows PowerShell，禁用 WSL。

## 已实测事实（不得推翻，不得要求重测）

基线：origin/main = c98d1d9c63552e52811d9914355da7bbc89bb664。

1. 本仓库 SQLite 构建**不支持** FTS5 的 `secure-delete=1` 表级选项。执行 `INSERT INTO memories_fts(memories_fts) VALUES('secure-delete=1')` 返回 `SQL logic error` / `parse error`。代码注释已钉住这一点（forget.rs:214-219 原文见下）。
2. 实际清零机制（已实现且有测试）：`PRAGMA secure_delete = ON`（作用于 FTS5 的 shadow tables，它们是普通表）+ 逐文档 `INSERT INTO memories_fts(memories_fts, rowid, content_text) VALUES('delete', rowid, content_text)` + 内容表 DELETE + `PRAGMA wal_checkpoint(TRUNCATE)` + `VACUUM` + canary 字节扫描必须 0 命中。
3. `erase_and_reindex()`（fts5.rs:158-198）**不**调用 `'rebuild'`；`erase_and_reindex_in_tx()`（fts5.rs:726-764）只做逐文档 `'delete'`。真正带 `'rebuild'` 的只有 `rebuild_fts5_index_in_tx()`（fts5.rs:605 起，`INSERT INTO memories_fts(memories_fts) VALUES('rebuild')` 在 695 行），而 forget 路径不调用它。因此 forget.rs:217-219 注释里“`erase_and_reindex` 内部的 `'rebuild'` 会从清空的内容表重写 segment index”与代码不符。
4. T1（`forget_t1`）在同一个写事务里做：D fence + memories 生命周期改 Forgotten + 向量索引失效 + FTS5 逐文档 `'delete'` + payload tombstone + 入队 cleanup task + COMMIT；不做 VACUUM / wal_checkpoint / rebuild。
5. T2（`forget_t2`）要求先有 T1 fence，否则 `InvalidReference`；顺序为 secure_delete=ON → 逐文档 delete → payload tombstone → wal_checkpoint(TRUNCATE) → 标记 cleanup done → canary 扫描；不做 VACUUM（VACUUM 在 `erase_and_reindex` 路径里，而 `forget_t2` 调用的是 `erase_and_reindex`… 注意：`forget_t2` 第 224 行调用 `self.erase_and_reindex(...)`，该函数内部包含 checkpoint + VACUUM + checkpoint，见 fts5.rs:158-198）。
6. 现有测试证据（全部在 crates/memory-storage-sqlite/tests/）：
   - `forget_t1_t2.rs::t1_fences_projects_and_enqueues_without_reclaiming`（T1 不清字节、入队 pending）
   - `forget_t1_t2.rs::t2_reclaims_canary_across_db_wal_and_shm`（T2 后 canary_hits == 0，跨 db/wal/shm）
   - `forget_t1_t2.rs::t2_without_t1_is_rejected`
   - `forget_t1_t2.rs::t1_without_d_authority_singleton_fails_closed_and_writes_nothing`
   - `sc_fts5_erasure.rs::fts5_forget_erasure_purges_index_and_payload`（Forget 后 rebuild + checkpoint + VACUUM，压实文件里不含 token）
   - `fts5_erasure_consistency.rs::fts5_external_content_forget_erasure_is_physical_and_idempotent`
   - `sc_fts5_erasure.rs::fts5_index_is_external_content`（断言 DDL 含 `content='fts5_documents'`）
7. 已知缺口（刻意保留，不得删除、不得改成通过）：`sc_fts5_erasure.rs` 第 192-197 行在 Forget 后显式调用 `rebuild_fts5_index` 并断言 0 命中，是刻意钉住的回归锚点；第 256-259 行注释声明“erasure consistency 另在 tests/fts5_erasure_consistency.rs 证明”。这两处都保持原样。
8. 治理门禁约束（必须满足）：
   - `scripts/check_bilingual_docs.py`：`13-engineering-decisions/X.md` 的配对件是 `13-engineering-decisions/X.en.md`（side-by-side），改一个必须同 PR 改另一个。`14-ai-development/adr/` 属 PAIR_EXEMPT_PREFIXES，不需配对。
   - `scripts/check_document_management.py` DM-10：Approved 文档改正文后，frontmatter 必须 `modification_status: Pending-Reapproval` 且 `approval_applicability: Not-Applicable-To-Current-Version`。`architecture-freeze-v3-contract.md` 与 `.en.md` 当前**已经**是这两个值（正文早已漂移、待重批），所以改正文不会再触发新的 DM-10 错误。
   - `OWNER-RULING-2026-12-02-V3-APPROVED.md` 是 `scheme: git`、`Applicable-To-Current-Version`、`modification_status: Unchanged` 的 Owner 裁决记录；改它的正文会强制把它降级为 Pending-Reapproval/Not-Applicable，等于作废裁决记录。
   - 禁止修改 baseline / 允许集 / 豁免 / 门禁阈值。

## 待判定的规范声明（原文逐字）

### S1 — `13-engineering-decisions/architecture-freeze-v3-contract.md`（zh，Normative，冻结决策一 T2）
300: - `memory-runtime::DerivedIndexWatermark`：经过验证的运行时状态。
301: 
302: 两者之间只能通过一个明确、可审计的纯转换函数关联。
303: 
304: 该转换函数绝不能伪造 `verified_generation`，也不得将 `has_gap` 默认设为 `false`。
305: 
306: ### 验收门禁
307: 
308: `RT-01`、`RT-02`、`RT-03`、`RT-04`、`RT-05`、`RT-06`、`RT-07`，以及 `NT-01`、`NT-05`、`NT-06`。
309: 
310: ## 3.3 `#2182` — Two-Stage Forget（`T1`/`T2`）、`L1`–`L4` Assurance 与强制 Lexical Fallback
311: 
312: ### 冻结决策一：严格区分 T1 / T2 生命周期（`BR-04`）
313: 
314: **T1（Online Forget Completion — ms target）**
315: 
316: T1 是在线 Forget 完成阶段，必须在单一事务中原子执行以下操作：
317: 
318: 1. 更新 D Fence。
319: 2. 更新 Storage Fence Projection。
320: 3. 执行 Index invalidation。
321: 4. 持久化 enqueue cleanup task。
322: 5. 执行 `COMMIT`。
323: 
324: `COMMIT` 之后，所有后续读取和写入必须立即 fail-closed。
325: 
326: T1 **MUST NOT** 等待以下操作完成：
327: 
328: - `VACUUM`
329: - WAL checkpoint `TRUNCATE`
330: - global connection close
331: 
332: **T2（Offline Maintenance-Window Purge — async SLA）**
333: 
334: T2 是独立的、持久化的离线维护工作阶段，由独立 durable worker 执行以下操作：
335: 
336: 1. 对 external-content FTS5 执行 `'delete'`，必须使用准确的 original rowid 和 indexed column values。
337: 2. 执行 `'rebuild'`，但 **ONLY after canonical Forget state committed**。
338: 3. 执行 `PRAGMA secure_delete=ON`。
339: 4. 设置并验证 FTS5 `'secure-delete'=1`，要求运行时检查 `SQLite >= 3.42.0`。
340: 5. 执行 WAL checkpoint。
341: 6. 执行 `VACUUM`，绝不得在 active transaction 内执行。
342: 7. 执行 pool 和 handle maintenance。
343: 8. 清理 backup 和 snapshot。
344: 9. 执行 Canary byte-scan zero-hit proof。
345: 
346: 长时间运行的 reader 阻塞 T2 时，必须触发 retry/alert，不得回滚 T1。
347: 
348: T1 与 T2 必须保持独立的完成条件、执行窗口和 SLA，不得将 T2 物理清理完成作为 T1 Forget 生效的前置条件。

### S2 — `13-engineering-decisions/architecture-freeze-v3-contract.en.md`（en 配对件，同一段）
285: 
286: Neither type may be substituted for the other, and a persisted watermark alone must not be treated as proof of verified index freshness.
287: 
288: ## #2182 — Two-Stage Forget, Physical Erasure and Lexical Fallback
289: 
290: ### 1. T1 — Atomic Logical Suppression and Invalidation
291: 
292: T1 must execute within one transaction. The following operations must be committed atomically:
293: 
294: 1. Advance the authoritative D Fence.
295: 2. Synchronize the corresponding read-only Storage Fence projection.
296: 3. Record index invalidation.
297: 4. Enqueue durable physical-cleanup work.
298: 
299: Only after this transaction commits may the operation be considered T1-complete. From that point onward, all affected reads and writes must fail closed immediately.
300: 
301: T1 MUST NOT wait for `VACUUM`, WAL checkpoint `TRUNCATE`, or global connection closure. Physical cleanup is not part of the online atomic suppression path.
302: 
303: ### 2. T2 — Durable Asynchronous Physical Purge
304: 
305: T2 is performed by a durable maintenance worker. It must be retryable, independently auditable, and must not weaken the T1 guarantee.
306: 
307: The worker must cover the following operations:
308: 
309: - **External-content FTS5 cleanup:** Delete the exact original `rowid` and indexed values. Rebuild is permitted ONLY after the canonical Forget transaction has committed.
310: - **Secure deletion:** Verify `PRAGMA secure_delete=ON` and FTS5 `secure-delete=1`. The runtime SQLite version must be at least `3.42`.
311: - **WAL maintenance:** Perform the applicable WAL checkpoint after the required cleanup.
312: - **VACUUM:** Never run inside an active transaction.
313: - **Connection and handle maintenance:** Perform the required pool and handle maintenance as part of the physical cleanup process.
314: - **Backup and snapshot purge:** Include the explicitly governed backup and snapshot scope.
315: - **Canary verification:** Perform a byte scan and require zero hits for the purged material.
316: 
317: If a long-running reader blocks maintenance, T2 must retry and alert. Such blocking must not roll back or delay the already committed T1 logical suppression.

### S3 — `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` #2182 冻结决策
231: ### `#2182` — Two-Stage Forget (`T1`/`T2`), `L1`–`L4` Assurance & Mandatory Lexical Fallback
232: **Frozen Decisions**:
233: 1. **Strict T1 / T2 Lifecycle Separation (`BR-04`)**:
234:    - **T1 (Online Forget Completion — ms target)**: Atomic single-tx update of D Fence + Storage Fence Projection + Index invalidation + durable cleanup task enqueue -> `COMMIT`. After `COMMIT`, ALL subsequent reads/writes fail-closed immediately. T1 **MUST NOT wait for `VACUUM`, WAL checkpoint `TRUNCATE`, or global connection close**.
235:    - **T2 (Offline Maintenance-Window Purge — async SLA)**: Independent durable worker executes external-content FTS5 `'delete'` (exact original rowid + indexed column values) / `rebuild` (ONLY after canonical Forget state committed) / `PRAGMA secure_delete=ON` + FTS5 `'secure-delete'=1` verification (`SQLite >= 3.42.0` runtime check) / WAL checkpoint / `VACUUM` (never inside active tx) / pool & handle maintenance / backup & snapshot purge / Canary byte-scan zero-hit proof. Long-reader blocking triggers retry/alert without rolling back T1.
236: 2. **`L1`–`L4` Assurance Levels**:
237:    - `L1 Logical Suppression`, `L2 Index Erasure`, `L3 SQLite Artifact Purge` (controlled SQLite DB + WAL/SHM/Journal artifacts; excludes OS snapshots/SSD wear-leveling/unmanaged backups unless included), `L4 Media-Level Irrecoverability` (requires validated encryption + key destruction; **plaintext SQLite MUST NEVER claim L4**).
238: 3. **Unified Production Retrieval Default**: Until FTS5 clears `SC-04..18`, `TAB-G1..G5`, and erasure gates, **ALL production search paths MUST use `Lexical Fallback`** (FTS5 allowed ONLY for offline/shadow eval, NEVER returning results or participating in admission via feature/flag/env).
239: 4. **Bounded Lexical Fallback (`NT-05`)**: Must bound max scan bytes, max versions, max tokens, max candidates, timeout (`[待实测校准]`), enforce Scope/Lifecycle/D Fence/Epoch filtering, deterministic ordering & tie-breaker, and **re-verify authority snapshot before returning results** (abort/fail-closed if Epoch/Fence moved mid-scan).
240: 
241: **Gates**: `RT-01`, `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` (+ `NT-04`, `NT-05`, `NT-06`, `NT-10`).

### S4 — `10-storage-consistency/storage-physical-consistency-contract.md` §10 Owner Ruling 升格条件
369: ## 10. Owner Ruling — Logical Fence/Cursor Authority and FTS5 Admission (2026-12-01)
370: 
371: This section records the OWNER DECIDED ruling effective 2026-12-01 and is authoritative for logical Fence/Cursor issuance and FTS5 admission.
372: 
373: | Decision area | Authoritative ruling | Status |
374: | --- | --- | --- |
375: | Logical Fence/Cursor authority | D is the sole logical Fence/Cursor issuer. Local SQLite auto-increment sequence divergence is prohibited. | `DECIDED` |
376: | FTS5 | FTS5 remains an external-content index candidate and may be merged with concurrent tests. | `TO_VALIDATE` |
377: 
378: FTS5 is admitted for merge only as an external-content index with concurrent tests. Its status is automatically upgraded from `TO_VALIDATE` to `DECIDED` once all of the following conditions pass:
379: 
380: 1. `SC-04..18` pass.
381: 2. `TAB-G1..G5` pass.
382: 3. Forget-erasure consistency passes.
383: 
384: All three promotion conditions are mandatory. Until all three pass, FTS5 retains `TO_VALIDATE` status. Implementation claims or partial evidence do not independently authorize promotion.
385: 
386: The logical Fence/Cursor authority ruling is `DECIDED` immediately and does not depend on FTS5 validation or promotion.

### S5 — 同文件状态表
408: | D is the sole logical Fence/Cursor issuer; Storage only projects D-issued authority | DECIDED; Storage holds only a projection of D-issued authority | NONE | Owner Ruling 2026-12-01; crates/memory-storage-sqlite/src/authoritative_fence.rs: AuthoritativeCanonicalFence |
409: | Physical commit and receipt require atomic persistence | Storage exposes commit and receipt abstractions; backend durability conformance is unverified | PARTIAL | crates/memory-storage/src/lib.rs: CommitRequest, CommitReceipt |
410: | Forget Fence projection must prevent rollback and unauthorized visibility | Event-store exposes projection, namespace fencing, and restore gate | PARTIAL | crates/memory-event-store-sqlite/src/authoritative_fence.rs: is_namespace_fenced, restore_backup_with_gate |
411: | FTS5 search backend remains TO_VALIDATE pending full checkpoint closure | TO_VALIDATE; no conformance evidence for SC-04..SC-18, TAB-G1..G5 or Forget erasure consistency | PARTIAL | NOT VERIFIED |
412: | Canonical commit and admission participate in publication control | Canonical commit validation and publication gates are exposed | PARTIAL | crates/memory-domain/src/canonical_commit.rs: CanonicalCommitData; crates/memory-compiler/src/admission.rs: final_publication_gate |
413: 
414: ## Unimplemented items
415: 
416: FTS5 remains unaccepted until every specified checkpoint and Forget erasure consistency condition is validated.
417: 
418: | Item | Why not implemented | Owner of the gap | Blocking milestone |
419: |---|---|---|---|
420: | FTS5 conformance validation across SC-04..SC-18 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
421: | FTS5 conformance validation across TAB-G1..G5 | No verified test or acceptance evidence supplied | Architecture Owner | MO-4 |
422: | FTS5 Forget erasure consistency validation | No verified evidence of complete erasure across indexed and persisted representations | D | MO-4 |
423: | Backend crash-recovery, power-loss, restore, and production durability acceptance | Document explicitly remains Candidate; backend conformance is not established | CRATES/Pillar A | MO-4 |

## 代码事实（原文逐字）

### forget.rs
1: //! Two-stage Forget plus the default retrieval mode.
2: //!
3: //! T1 ??one `ActiveWriteTx`: D fence + storage projection + index
4: //!      invalidation + durable cleanup task enqueue, then COMMIT. No
5: //!      `VACUUM`, no index `rebuild`, no `wal_checkpoint`. T1 is the fast
6: //!      path: visibility changes here, reclaim happens later.
7: //!
8: //! T2 ??separate, opt-in entry point: tombstone the payload, delete the FTS5
9: //!      rows, `PRAGMA secure_delete=ON`, `VACUUM`,
10: //!      `wal_checkpoint(TRUNCATE)`, then byte-level canary verification over
11: //!      `<db>`, `<db>-wal` and `<db>-shm`.
12: //!
13: //! Retrieval default is a bounded, fail-closed lexical fallback (NT-05).
14: //! FTS5 is never the default: callers must pass [`RetrievalMode::Fts5`].
15: 
...
205:         if !fenced {
206:             return Err(StorageError::InvalidReference);
207:         }
208: 
209:         // Order matters: scrub the index while the content rows still exist so
210:         // FTS5 gets a proper 'delete' per document, then drop the payload, then
211:         // truncate the WAL. secure_delete is on for every step so no freed cell
212:         // keeps its old bytes.
213:         //
214:         // FTS5 exposes no table-level `secure-delete` switch in this SQLite
215:         // build (`INSERT ... VALUES('secure-delete=1')` fails with a SQL logic
216:         // error). The shadow tables are ordinary tables, so `PRAGMA
217:         // secure_delete` is what zeroes them; the `'rebuild'` inside
218:         // `erase_and_reindex` then rewrites the segment index from the emptied
219:         // content table.
220:         self.connection
221:             .execute_batch("PRAGMA secure_delete = ON;")
222:             .map_err(|_| StorageError::TransactionUnavailable)?;
223: 
224:         let erased_documents = self.erase_and_reindex(std::slice::from_ref(memory_id))?;
225: 
226:         self.tombstone_payload(memory_id)?;
227: 
228:         self.connection
229:             .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
230:                 Ok((
231:                     row.get::<_, i64>(0)?,
232:                     row.get::<_, i64>(1)?,
233:                     row.get::<_, i64>(2)?,
234:                 ))
235:             })
236:             .map_err(|_| StorageError::TransactionUnavailable)?;
237: 
238:         self.connection
239:             .execute(
240:                 "UPDATE forget_cleanup_tasks SET state = 'done' WHERE memory_id = ?1",
241:                 params![memory_id.as_str()],
242:             )
243:             .map_err(|_| StorageError::TransactionUnavailable)?;
244: 
245:         let canary_hits = self.canary_hits(canary)?;
246: 
247:         Ok(ForgetT2Outcome {
248:             erased_documents,
249:             canary_hits,
250:         })
251:     }

### fts5.rs
155:         tx.commit()
156:     }
157: 
158:     pub fn erase_and_reindex(&mut self, memory_ids: &[OpaqueId]) -> Result<usize, StorageError> {
159:         // T2 requires overwritten content to be zeroed, not merely unlinked.
160:         self.connection
161:             .execute_batch("PRAGMA secure_delete = ON;")
162:             .map_err(|_| StorageError::TransactionUnavailable)?;
163: 
164:         let authority = SqliteDAuthority;
165:         let mut tx = SqliteUnitOfWork::begin(&mut self.connection)?;
166:         let erased = erase_and_reindex_in_tx(&mut tx, &authority, memory_ids)?;
167:         tx.commit()?;
168: 
169:         // T2 maintenance only: VACUUM and WAL checkpoint never run inside the
170:         // T1 transaction.
171:         // Checkpoint busy results are SQLite status values, not SQL errors.
172:         // The checkpoint itself must still execute successfully.
173:         self.connection
174:             .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
175:                 Ok((
176:                     row.get::<_, i64>(0)?,
177:                     row.get::<_, i64>(1)?,
178:                     row.get::<_, i64>(2)?,
179:                 ))
180:             })
181:             .map_err(|_| StorageError::TransactionUnavailable)?;
182: 
183:         self.connection
184:             .execute_batch("VACUUM")
185:             .map_err(|_| StorageError::TransactionUnavailable)?;
186: 
187:         self.connection
188:             .query_row("PRAGMA wal_checkpoint(TRUNCATE)", [], |row| {
189:                 Ok((
190:                     row.get::<_, i64>(0)?,
191:                     row.get::<_, i64>(1)?,
192:                     row.get::<_, i64>(2)?,
193:                 ))
194:             })
195:             .map_err(|_| StorageError::TransactionUnavailable)?;
196: 
197:         Ok(erased)
198:     }
199: 
200:     pub fn fts5_indexed_match_count(&self, query: &str) -> Result<usize, StorageError> {
...
724: /// Erase the FTS documents of forgotten or fenced memories inside the
725: /// caller's single `ActiveWriteTx`. Physical maintenance stays outside.
726: pub fn erase_and_reindex_in_tx(
727:     tx: &mut ActiveWriteTx<'_>,
728:     authority: &dyn DAuthorityPort,
729:     memory_ids: &[OpaqueId],
730: ) -> Result<usize, StorageError> {
731:     let connection = tx.connection();
732:     let mut erased = 0usize;
733: 
734:     for memory_id in memory_ids {
735:         let id = memory_id.as_str();
736: 
737:         let memory_json: Option<String> = connection
738:             .query_row(
739:                 "SELECT memory_json FROM memories WHERE memory_id = ?1",
740:                 params![id],
741:                 |row| row.get(0),
742:             )
743:             .optional()
744:             .map_err(|_| StorageError::TransactionUnavailable)?;
745: 
746:         let forgotten = match memory_json {
747:             Some(json) => {
748:                 let memory: Memory = SqliteMemoryStorage::decode(&json)?;
749:                 memory.lifecycle_state == MemoryLifecycle::Forgotten
750:             }
751:             None => false,
752:         };
753: 
754:         let fenced = authority.is_fenced(connection, CanonicalFenceTargetKind::Memory, id)?;
755: 
756:         if !forgotten && !fenced {
757:             continue;
758:         }
759: 
760:         erased = erased.saturating_add(erase_documents_in_tx(connection, memory_id, None)?);
761:     }
762: 
763:     Ok(erased)
764: }
765: 
766: /// Erase the FTS5 documents of one memory, or of one of its versions, on the
767: /// caller's transaction connection. `version_id: None` means the whole memory.
768: ///
769: /// No `optimize` here: segment merging is global physical maintenance and does
770: /// not belong to a visibility-changing (T1) transaction.
771: pub(crate) fn erase_documents_in_tx(
772:     connection: &Connection,
773:     memory_id: &OpaqueId,
774:     version_id: Option<&OpaqueId>,
775: ) -> Result<usize, StorageError> {
776:     let version = version_id.map(OpaqueId::as_str);
777: 
778:     let documents: Vec<(i64, String)> = {
779:         let mut stmt = connection
780:             .prepare(
781:                 "SELECT doc_id, content_text
782:                  FROM fts5_documents
783:                  WHERE memory_id = ?1 AND (?2 IS NULL OR version_id = ?2)",
784:             )
785:             .map_err(|_| StorageError::TransactionUnavailable)?;
786: 
787:         let rows = stmt
788:             .query_map(params![memory_id.as_str(), version], |row| {
789:                 Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
790:             })
791:             .map_err(|_| StorageError::TransactionUnavailable)?;
792: 
793:         rows.collect::<Result<Vec<_>, _>>()
794:             .map_err(|_| StorageError::TransactionUnavailable)?
795:     };
796: 
797:     for (doc_id, content_text) in &documents {
798:         connection
799:             .execute(
800:                 "INSERT INTO memories_fts(memories_fts, rowid, content_text)

## 你要交付的内容（一次给全，不要反问）

1. **判定表**：S1..S5 每条给 CREATED（代码已满足声明）/ CONTRADICTED（代码与声明冲突）/ UNVERIFIED（无证据可判），一句话理由，引用上面的行号。
2. **修法判定**：对每条 CONTRADICTED，明确选「修声明使其与实测一致」还是「修代码使其满足声明」，给理由。不得为让声明成立而伪造测试通过；不得删除已知缺口测试。
3. **逐字补丁**：给出你要改的每个文件的**完整替换段落原文**（不是 diff，是可直接替换的精确文本），用下列标记包裹，保证执行方可以逐字节粘贴：
   <<<FILE: 相对路径>>>
   <<<OLD>>>
   原文（与仓库现有字节完全一致，含缩进）
   <<<NEW>>>
   新文
   <<<END>>>
   若某文件不改，明确写 `<<<FILE: 路径>>> SKIP`。
   中文段落用中文，英文配对件用英文，两者语义必须等价。
4. **PR 正文**：markdown 全文，必须含以下小节且标题逐字一致：`Work Item ID`、`Related issue(s)`、`AI-assisted work`、`Session evidence reference(s)`，并在文末给出 `BILINGUAL-MANIFEST: COMPLETE`（若动了双语文档）。Work Item ID 用 `AID-2026-FTS5-ERASURE`。Related issue(s) 引用 #2182、#2180、#2181。正文要说明改动只收敛文档与注释、未改任何门禁阈值/baseline、已知缺口测试保持原样。

只输出上述四部分，不要额外解释。
