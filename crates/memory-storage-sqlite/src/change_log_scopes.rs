use crate::SqliteMemoryStorage;
use memory_domain::{OpaqueId, ScopeKind, ScopeRef};
use memory_storage::{ChangePage, ChangeRecord, CommitSequence, StorageError};
use rusqlite::{params, Connection};
use std::collections::HashSet;

pub(crate) const LIST_CHANGES_SQL: &str =
    "WITH req_scopes(scope_id, scope_kind, namespace_key) AS (
  SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]'), json_extract(value, '$[2]')
  FROM json_each(?1)
)
SELECT DISTINCT c.commit_sequence, c.memory_id, c.version_id, m.scope_json
FROM req_scopes rs
JOIN commit_log_scopes cls
  ON cls.scope_id = rs.scope_id
 AND cls.scope_kind = rs.scope_kind
 AND cls.namespace_key = rs.namespace_key
 AND cls.commit_sequence > ?2
JOIN commit_log c ON c.commit_sequence = cls.commit_sequence
JOIN memories m ON m.memory_id = c.memory_id
WHERE NOT EXISTS (
    SELECT 1 FROM canonical_forget_fences f
    WHERE (f.target_kind = 'Memory' AND f.target_id = c.memory_id)
       OR (f.target_kind = 'Version' AND f.target_id = c.version_id)
  )
  AND NOT EXISTS (
    SELECT 1 FROM authoritative_canonical_fences af
    WHERE (af.target_kind = 'Memory' AND af.target_id = c.memory_id)
       OR (af.target_kind = 'Version' AND af.target_id = c.version_id)
  )
ORDER BY c.commit_sequence ASC
LIMIT ?3";

pub(crate) fn scope_kind_label(kind: &ScopeKind) -> &'static str {
    match kind {
        ScopeKind::User => "User",
        ScopeKind::Project => "Project",
        ScopeKind::Agent => "Agent",
        ScopeKind::AgentInstance => "AgentInstance",
        ScopeKind::Task => "Task",
        ScopeKind::Session => "Session",
        ScopeKind::Environment => "Environment",
        ScopeKind::System => "System",
    }
}

pub(crate) fn encode_deduped_scopes_json(scope: &[ScopeRef]) -> Result<String, StorageError> {
    let mut seen: HashSet<(&str, &'static str, &str)> = HashSet::with_capacity(scope.len());
    let mut deduped: Vec<(&str, &'static str, &str)> = Vec::with_capacity(scope.len());
    for item in scope {
        let key = (
            item.scope_id.as_str(),
            scope_kind_label(&item.scope_kind),
            item.namespace_key.as_str(),
        );
        if seen.insert(key) {
            deduped.push(key);
        }
    }
    serde_json::to_string(&deduped).map_err(|_| StorageError::InvalidSchema)
}

pub(crate) fn insert_commit_log_scopes_in_tx(
    connection: &Connection,
    sequence: i64,
    scopes: &[ScopeRef],
) -> Result<(), StorageError> {
    let mut stmt = connection
        .prepare_cached(
            "INSERT OR IGNORE INTO commit_log_scopes(scope_id, scope_kind, namespace_key, commit_sequence)
             VALUES (?1, ?2, ?3, ?4)",
        )
        .map_err(|_| StorageError::TransactionUnavailable)?;
    for scope in scopes {
        stmt.execute(params![
            scope.scope_id.as_str(),
            scope_kind_label(&scope.scope_kind),
            scope.namespace_key.as_str(),
            sequence
        ])
        .map_err(|_| StorageError::TransactionUnavailable)?;
    }
    Ok(())
}

pub(crate) fn backfill_commit_log_scopes(connection: &Connection) -> Result<(), StorageError> {
    let tx = connection
        .unchecked_transaction()
        .map_err(|_| StorageError::TransactionUnavailable)?;

    // Prune historical dirty rows already covered by either fence table before backfilling.
    tx.execute(
        "DELETE FROM commit_log_scopes
         WHERE commit_sequence IN (
             SELECT c.commit_sequence FROM commit_log c
             WHERE EXISTS (
                 SELECT 1 FROM canonical_forget_fences f
                 WHERE (f.target_kind = 'Memory' AND f.target_id = c.memory_id)
                    OR (f.target_kind = 'Version' AND f.target_id = c.version_id)
             )
                OR EXISTS (
                 SELECT 1 FROM authoritative_canonical_fences af
                 WHERE (af.target_kind = 'Memory' AND af.target_id = c.memory_id)
                    OR (af.target_kind = 'Version' AND af.target_id = c.version_id)
             )
         )",
        [],
    )
    .map_err(|_| StorageError::TransactionUnavailable)?;

    let pending: Vec<(i64, String)> = {
        let mut stmt = tx
            .prepare(
                "SELECT c.commit_sequence, m.scope_json
                 FROM commit_log c
                 JOIN memories m ON m.memory_id = c.memory_id
                 WHERE NOT EXISTS (
                     SELECT 1 FROM commit_log_scopes s WHERE s.commit_sequence = c.commit_sequence
                 )
                   AND NOT EXISTS (
                     SELECT 1 FROM canonical_forget_fences f
                     WHERE (f.target_kind = 'Memory' AND f.target_id = c.memory_id)
                        OR (f.target_kind = 'Version' AND f.target_id = c.version_id)
                 )
                   AND NOT EXISTS (
                     SELECT 1 FROM authoritative_canonical_fences af
                     WHERE (af.target_kind = 'Memory' AND af.target_id = c.memory_id)
                        OR (af.target_kind = 'Version' AND af.target_id = c.version_id)
                 )
                 ORDER BY c.commit_sequence ASC",
            )
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let rows = stmt
            .query_map([], |row| {
                Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?))
            })
            .map_err(|_| StorageError::TransactionUnavailable)?;
        let mut collected = Vec::new();
        for row in rows {
            collected.push(row.map_err(|_| StorageError::TransactionUnavailable)?);
        }
        collected
    };

    for (sequence, scope_json) in pending {
        let scopes: Vec<ScopeRef> = SqliteMemoryStorage::decode(&scope_json)?;
        SqliteMemoryStorage::validate_scope_set(&scopes)?;
        insert_commit_log_scopes_in_tx(&tx, sequence, &scopes)?;
    }

    tx.commit()
        .map_err(|_| StorageError::TransactionUnavailable)
}

pub(crate) fn list_changes(
    connection: &Connection,
    after: Option<CommitSequence>,
    scope: &[ScopeRef],
    limit: usize,
) -> Result<ChangePage, StorageError> {
    SqliteMemoryStorage::validate_scope_set(scope)?;
    let start = match after {
        Some(c) => i64::try_from(c.0).map_err(|_| StorageError::InvalidSchema)?,
        None => 0,
    };
    if limit == 0 {
        return Ok(ChangePage {
            records: vec![],
            next_cursor: after,
        });
    }
    let scopes_json = encode_deduped_scopes_json(scope)?;
    let limit_i64 = i64::try_from(limit).unwrap_or(i64::MAX);
    let mut stmt = connection
        .prepare_cached(LIST_CHANGES_SQL)
        .map_err(|_| StorageError::TransactionUnavailable)?;
    let rows = stmt
        .query_map(params![scopes_json, start, limit_i64], |row| {
            Ok((
                row.get::<_, i64>(0)?,
                row.get::<_, String>(1)?,
                row.get::<_, String>(2)?,
                row.get::<_, String>(3)?,
            ))
        })
        .map_err(|_| StorageError::TransactionUnavailable)?;

    let mut records = Vec::new();
    for row in rows {
        let (sequence, memory_id, version_id, scope_json) =
            row.map_err(|_| StorageError::TransactionUnavailable)?;
        SqliteMemoryStorage::scope_allowed(&scope_json, scope)?;
        records.push(ChangeRecord {
            commit_sequence: CommitSequence(sequence as u64),
            memory_id: OpaqueId::new(memory_id).map_err(|_| StorageError::InvalidSchema)?,
            version_id: OpaqueId::new(version_id).map_err(|_| StorageError::InvalidSchema)?,
        });
    }
    let next_cursor = records.last().map(|r| r.commit_sequence);
    Ok(ChangePage {
        records,
        next_cursor,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::authoritative_fence::{AuthoritativeCanonicalFence, CanonicalFenceTargetKind};
    use memory_domain::{Memory, MemoryLifecycle, MemoryVersion};
    use memory_storage::{CommitRequest, MemoryStorage};

    fn id(value: &str) -> OpaqueId {
        OpaqueId::new(value).unwrap()
    }

    fn user_scope(name: &str) -> ScopeRef {
        ScopeRef {
            scope_id: id(name),
            scope_kind: ScopeKind::User,
            namespace_key: format!("user:{name}"),
        }
    }

    fn make_memory(mem_id: &str, scopes: Vec<ScopeRef>) -> Memory {
        Memory {
            memory_id: id(mem_id),
            memory_kind: "knowledge".into(),
            scope_refs: scopes,
            current_version_id: None,
            lifecycle_state: MemoryLifecycle::Candidate,
            retention_class: "default".into(),
            sensitivity: "normal".into(),
            created_at: "now".into(),
            updated_at: "now".into(),
        }
    }

    fn commit_ver(
        store: &mut SqliteMemoryStorage,
        mem_id: &str,
        ver_id: &str,
        n: u64,
        parent: Option<&str>,
        scopes: &[ScopeRef],
        idem: &str,
    ) -> CommitSequence {
        let new_version = MemoryVersion {
            memory_version_id: id(ver_id),
            memory_id: id(mem_id),
            version_number: n,
            parent_version_id: parent.map(id),
            created_at: "now".into(),
            author_kind: "test".into(),
            change_reason: "test".into(),
            claims: vec![],
            entity_refs: vec![],
            relation_refs: vec![],
            source_refs: vec![],
            provenance_refs: vec![],
            content_digest: format!("digest-{ver_id}"),
            schema_version: "1".into(),
        };
        store
            .commit_version(
                CommitRequest {
                    memory_id: id(mem_id),
                    expected_current_version: parent.map(id),
                    new_version,
                    idempotency_key: idem.into(),
                    request_digest: format!("d-{idem}"),
                },
                scopes,
            )
            .unwrap()
            .commit_sequence
    }

    fn create_and_commit(
        store: &mut SqliteMemoryStorage,
        mem_id: &str,
        ver_id: &str,
        scopes: &[ScopeRef],
        idem: &str,
    ) -> CommitSequence {
        store
            .create_memory(make_memory(mem_id, scopes.to_vec()), scopes)
            .unwrap();
        commit_ver(store, mem_id, ver_id, 1, None, scopes, idem)
    }

    fn assert_plan_uses_cls_pk(conn: &Connection, scope: &[ScopeRef], start: i64, limit: i64) {
        let scopes_json = encode_deduped_scopes_json(scope).unwrap();
        let sql = format!("EXPLAIN QUERY PLAN {LIST_CHANGES_SQL}");
        let mut stmt = conn.prepare(&sql).unwrap();
        let plan: Vec<String> = stmt
            .query_map(params![scopes_json, start, limit], |r| {
                r.get::<_, String>(3)
            })
            .unwrap()
            .map(|r| r.unwrap())
            .collect();
        assert!(
            plan.iter()
                .any(|l| l.contains("SEARCH cls USING PRIMARY KEY")),
            "expected primary-key search on cls, got plan: {plan:?}"
        );
        assert!(
            !plan
                .iter()
                .any(|l| l.contains("SCAN commit_log") || l.contains("SCAN c ")),
            "unexpected full scan of commit_log in plan: {plan:?}"
        );
    }

    fn temp_db_path(label: &str) -> std::path::PathBuf {
        let nanos = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!("msq_{label}_{}_{nanos}.db", std::process::id()))
    }

    fn remove_db_files(path: &std::path::Path) {
        for suffix in ["", "-wal", "-shm"] {
            let _ = std::fs::remove_file(format!("{}{}", path.display(), suffix));
        }
    }

    #[test]
    fn list_changes_supports_over_500_scopes_without_compound_select_limit() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        let scopes: Vec<ScopeRef> = (0..550).map(|i| user_scope(&format!("s_{i}"))).collect();
        let seq1 = create_and_commit(&mut store, "m_first", "v_first", &scopes[0..1], "k1");
        let seq2 = create_and_commit(&mut store, "m_last", "v_last", &scopes[549..550], "k2");

        assert_plan_uses_cls_pk(&store.connection, &scopes, 0, 10);

        let page = store.list_changes(None, &scopes, 10).unwrap();
        assert_eq!(page.records.len(), 2);
        assert_eq!(page.records[0].commit_sequence, seq1);
        assert_eq!(page.records[1].commit_sequence, seq2);
        assert_eq!(page.next_cursor, Some(seq2));
    }

    #[test]
    fn list_changes_no_false_partial_when_dirty_fenced_rows_precede_live_rows() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        let s1 = user_scope("s1");
        let s_ref = std::slice::from_ref(&s1);

        let mut fenced_seqs = Vec::new();
        for idx in 1..=3 {
            let mid = format!("m_dirty_{idx}");
            let seq = create_and_commit(
                &mut store,
                &mid,
                &format!("v_dirty_{idx}"),
                s_ref,
                &format!("d-{idx}"),
            );
            store
                .connection
                .execute(
                    "INSERT INTO canonical_forget_fences(target_kind, target_id, fence_sequence, reason_digest, recorded_at)
                     VALUES ('Memory', ?1, ?2, 'dirty-fence', '2026-12-08T00:00:00Z')",
                    params![mid, idx as i64],
                )
                .unwrap();
            fenced_seqs.push(seq);
        }
        // Re-insert dirty rows into commit_log_scopes as if triggers were bypassed.
        for seq in &fenced_seqs {
            insert_commit_log_scopes_in_tx(&store.connection, seq.0 as i64, s_ref).unwrap();
        }

        let live1 = create_and_commit(&mut store, "m_live_1", "v_live_1", s_ref, "live-1");
        let live2 = create_and_commit(&mut store, "m_live_2", "v_live_2", s_ref, "live-2");

        let p1 = store.list_changes(None, s_ref, 1).unwrap();
        assert_eq!(p1.records.len(), 1);
        assert_eq!(p1.records[0].commit_sequence, live1);
        assert_eq!(p1.next_cursor, Some(live1));

        let p2 = store.list_changes(None, s_ref, 2).unwrap();
        assert_eq!(p2.records.len(), 2);
        assert_eq!(p2.records[0].commit_sequence, live1);
        assert_eq!(p2.records[1].commit_sequence, live2);
        assert_eq!(p2.next_cursor, Some(live2));

        // Startup backfill also prunes the historical dirty fenced rows.
        backfill_commit_log_scopes(&store.connection).unwrap();
        let remaining: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log_scopes", [], |r| r.get(0))
            .unwrap();
        assert_eq!(remaining, 2);
    }

    #[test]
    fn list_changes_rejects_after_cursor_above_i64_max() {
        let store = SqliteMemoryStorage::in_memory().unwrap();
        let s1 = user_scope("s1");
        let s_ref = std::slice::from_ref(&s1);
        assert_eq!(
            store.list_changes(Some(CommitSequence((i64::MAX as u64) + 1)), s_ref, 10),
            Err(StorageError::InvalidSchema)
        );
        assert_eq!(
            store.list_changes(Some(CommitSequence(u64::MAX)), s_ref, 10),
            Err(StorageError::InvalidSchema)
        );
    }

    #[test]
    fn list_changes_pushes_scope_filter_to_index_without_full_commit_log_scan() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        let vis = user_scope("s1");
        let hid = user_scope("s_hidden");
        let vis_ref = std::slice::from_ref(&vis);
        let r1 = create_and_commit(&mut store, "m_vis_1", "v_vis_1", vis_ref, "vis-1");

        store
            .create_memory(
                make_memory("m_hidden", vec![hid.clone()]),
                std::slice::from_ref(&hid),
            )
            .unwrap();
        let hid_json = SqliteMemoryStorage::encode(&vec![hid]).unwrap();
        {
            let tx = store.connection.unchecked_transaction().unwrap();
            let mut vs = tx
                .prepare("INSERT INTO versions VALUES (?1, 'm_hidden', ?2, NULL, ?3, '{}', ?4)")
                .unwrap();
            let mut ls = tx
                .prepare("INSERT INTO commit_log VALUES (?1, 'm_hidden', ?2)")
                .unwrap();
            let mut is = tx.prepare("INSERT INTO commit_log_scopes VALUES ('s_hidden', 'User', 'user:s_hidden', ?1)").unwrap();
            for i in 1..=20_000_i64 {
                let seq = r1.0 as i64 + i;
                let vid = format!("v_hidden_{i}");
                vs.execute(params![vid, i, hid_json, seq]).unwrap();
                ls.execute(params![seq, vid]).unwrap();
                is.execute(params![seq]).unwrap();
            }
            tx.execute(
                "UPDATE canonical_commit_authority SET max_d_commit_cursor = ?1 WHERE singleton = 1",
                params![r1.0 as i64 + 20_000],
            )
            .unwrap();
            drop((vs, ls, is));
            tx.commit().unwrap();
        }

        let r2 = create_and_commit(&mut store, "m_vis_2", "v_vis_2", vis_ref, "vis-2");
        let r3 = commit_ver(
            &mut store,
            "m_vis_2",
            "v_vis_3",
            2,
            Some("v_vis_2"),
            vis_ref,
            "vis-3",
        );

        assert_plan_uses_cls_pk(&store.connection, vis_ref, 0, 2);

        let p1 = store.list_changes(None, vis_ref, 2).unwrap();
        assert_eq!(
            p1.records
                .iter()
                .map(|r| r.commit_sequence)
                .collect::<Vec<_>>(),
            vec![r1, r2]
        );
        assert_eq!(p1.next_cursor, Some(r2));

        let p2 = store.list_changes(p1.next_cursor, vis_ref, 2).unwrap();
        assert_eq!(
            p2.records
                .iter()
                .map(|r| r.commit_sequence)
                .collect::<Vec<_>>(),
            vec![r3]
        );
        assert_eq!(p2.next_cursor, Some(r3));

        let p3 = store.list_changes(p2.next_cursor, vis_ref, 2).unwrap();
        assert!(p3.records.is_empty());
        assert_eq!(p3.next_cursor, None);
    }

    #[test]
    fn list_changes_backfills_legacy_commit_log_scopes_idempotently() {
        let path = temp_db_path("legacy_backfill_idempotent");
        remove_db_files(&path);
        let s1 = user_scope("s1");
        let s2 = ScopeRef {
            scope_id: id("s2"),
            scope_kind: ScopeKind::Project,
            namespace_key: "project:s2".into(),
        };
        let multi_json = SqliteMemoryStorage::encode(&vec![s1.clone(), s2.clone()]).unwrap();
        let s1_json = SqliteMemoryStorage::encode(&vec![s1.clone()]).unwrap();
        let legacy_ddl = "CREATE TABLE memories (memory_id TEXT PRIMARY KEY, scope_json TEXT NOT NULL, current_version_id TEXT, memory_json TEXT NOT NULL);
             CREATE TABLE versions (version_id TEXT PRIMARY KEY, memory_id TEXT NOT NULL REFERENCES memories(memory_id), version_number INTEGER NOT NULL, parent_version_id TEXT, scope_json TEXT NOT NULL, version_json TEXT NOT NULL, commit_sequence INTEGER NOT NULL UNIQUE);
             CREATE TABLE commit_log (commit_sequence INTEGER PRIMARY KEY, memory_id TEXT NOT NULL REFERENCES memories(memory_id), version_id TEXT NOT NULL UNIQUE REFERENCES versions(version_id));";

        {
            let conn = Connection::open(&path).unwrap();
            conn.execute_batch(legacy_ddl).unwrap();
            conn.execute_batch("CREATE TABLE canonical_forget_fences (target_kind TEXT NOT NULL CHECK (target_kind IN ('Memory', 'Version')), target_id TEXT NOT NULL, fence_sequence INTEGER NOT NULL UNIQUE CHECK (fence_sequence > 0), reason_digest TEXT NOT NULL, recorded_at TEXT NOT NULL, PRIMARY KEY (target_kind, target_id));").unwrap();
            conn.execute("INSERT INTO memories VALUES ('m_live', ?1, 'v_live', '{}'), ('m_fenced', ?2, 'v_fenced', '{}')", params![multi_json, s1_json]).unwrap();
            conn.execute("INSERT INTO versions VALUES ('v_live', 'm_live', 1, NULL, ?1, '{}', 1), ('v_fenced', 'm_fenced', 1, NULL, ?2, '{}', 2)", params![multi_json, s1_json]).unwrap();
            conn.execute("INSERT INTO commit_log VALUES (1, 'm_live', 'v_live'), (2, 'm_fenced', 'v_fenced')", []).unwrap();
            conn.execute("INSERT INTO canonical_forget_fences VALUES ('Memory', 'm_fenced', 1, 'legacy-forget', '2026-12-08T00:00:00Z')", []).unwrap();
        }

        let store = SqliteMemoryStorage::open(&path).unwrap();
        assert_eq!(
            store
                .list_changes(None, std::slice::from_ref(&s1), 10)
                .unwrap()
                .records[0]
                .memory_id,
            id("m_live")
        );
        assert_eq!(
            store
                .list_changes(None, std::slice::from_ref(&s2), 10)
                .unwrap()
                .records[0]
                .memory_id,
            id("m_live")
        );
        let c1: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log_scopes", [], |r| r.get(0))
            .unwrap();
        assert_eq!(c1, 2);
        drop(store);

        let reopened = SqliteMemoryStorage::open(&path).unwrap();
        let c2: i64 = reopened
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log_scopes", [], |r| r.get(0))
            .unwrap();
        assert_eq!(c2, 2);
        drop(reopened);
        remove_db_files(&path);

        let corrupt = temp_db_path("legacy_backfill_corrupt");
        remove_db_files(&corrupt);
        {
            let conn = Connection::open(&corrupt).unwrap();
            conn.execute_batch(legacy_ddl).unwrap();
            conn.execute("INSERT INTO memories VALUES ('m_ok', ?1, 'v_ok', '{}'), ('m_bad', 'not-valid-json', 'v_bad', '{}')", params![s1_json]).unwrap();
            conn.execute("INSERT INTO versions VALUES ('v_ok', 'm_ok', 1, NULL, ?1, '{}', 1), ('v_bad', 'm_bad', 1, NULL, 'not-valid-json', '{}', 2)", params![s1_json]).unwrap();
            conn.execute(
                "INSERT INTO commit_log VALUES (1, 'm_ok', 'v_ok'), (2, 'm_bad', 'v_bad')",
                [],
            )
            .unwrap();
        }
        assert_eq!(
            SqliteMemoryStorage::open(&corrupt).err().unwrap(),
            StorageError::InvalidSchema
        );
        let check = Connection::open(&corrupt).unwrap();
        assert_eq!(
            check
                .query_row::<i64, _, _>("SELECT COUNT(*) FROM commit_log_scopes", [], |r| r.get(0))
                .unwrap(),
            0
        );
        drop(check);
        remove_db_files(&corrupt);
    }

    #[test]
    fn list_changes_deduplicates_multi_scope_memories_and_preserves_cursor() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        let s1 = user_scope("s1");
        let s2 = user_scope("s2");
        let both = [s1.clone(), s2.clone()];

        let r1 = create_and_commit(&mut store, "m1", "v1", &both, "multi-1");
        let r2 = commit_ver(&mut store, "m1", "v2", 2, Some("v1"), &both, "multi-2");
        let r3 = commit_ver(&mut store, "m1", "v3", 3, Some("v2"), &both, "multi-3");

        for q in [vec![s1.clone(), s2.clone()], vec![s1.clone(), s1.clone()]] {
            let p0 = store.list_changes(Some(r1), &q, 0).unwrap();
            assert!(p0.records.is_empty() && p0.next_cursor == Some(r1));
            let p1 = store.list_changes(None, &q, 2).unwrap();
            assert_eq!(
                p1.records
                    .iter()
                    .map(|r| r.commit_sequence)
                    .collect::<Vec<_>>(),
                vec![r1, r2]
            );
            assert_eq!(p1.next_cursor, Some(r2));
            let p2 = store.list_changes(p1.next_cursor, &q, 2).unwrap();
            assert_eq!(
                p2.records
                    .iter()
                    .map(|r| r.commit_sequence)
                    .collect::<Vec<_>>(),
                vec![r3]
            );
            assert_eq!(p2.next_cursor, Some(r3));
            let p3 = store.list_changes(p2.next_cursor, &q, 2).unwrap();
            assert!(p3.records.is_empty() && p3.next_cursor.is_none());
        }
    }

    #[test]
    fn list_changes_prunes_scope_index_on_forget_without_mutating_commit_log() {
        let mut store = SqliteMemoryStorage::in_memory().unwrap();
        let s1 = user_scope("s1");
        let s_ref = std::slice::from_ref(&s1);

        create_and_commit(&mut store, "m_mem", "v_mem_1", s_ref, "prune-mem-1");
        create_and_commit(&mut store, "m_ver", "v_ver_1", s_ref, "prune-ver-1");
        let r_survive = commit_ver(
            &mut store,
            "m_ver",
            "v_ver_2",
            2,
            Some("v_ver_1"),
            s_ref,
            "prune-ver-2",
        );
        create_and_commit(
            &mut store,
            "m_legacy",
            "v_legacy_1",
            s_ref,
            "prune-legacy-1",
        );

        let log_before: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log", [], |r| r.get(0))
            .unwrap();
        assert_eq!(log_before, 4);

        let fence = AuthoritativeCanonicalFence {
            target_kind: CanonicalFenceTargetKind::Memory,
            target_id: id("m_mem"),
            memory_id: id("m_mem"),
            d_fence_generation: 1,
            d_commit_cursor: 1,
            i_permission_epoch: 1,
            reason_digest: "sha256:test-d".into(),
        };
        store
            .apply_authoritative_forget_fence_inner(&fence, s_ref)
            .unwrap();
        store
            .forget_memory(&id("m_mem"), "reason-mem", s_ref)
            .unwrap();
        store
            .forget_version(&id("m_ver"), &id("v_ver_1"), "reason-ver", s_ref)
            .unwrap();
        store
            .connection
            .execute(
                "INSERT INTO canonical_forget_fences(target_kind, target_id, fence_sequence, reason_digest, recorded_at)
                 VALUES ('Memory', 'm_legacy', 99, 'reason-legacy', '2026-12-08T00:00:00Z')",
                [],
            )
            .unwrap();

        let log_after: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log", [], |r| r.get(0))
            .unwrap();
        assert_eq!(log_after, 4, "commit_log rows must remain untouched");
        let idx_after: i64 = store
            .connection
            .query_row("SELECT COUNT(*) FROM commit_log_scopes", [], |r| r.get(0))
            .unwrap();
        assert_eq!(idx_after, 1);

        let visible = store.list_changes(None, s_ref, 10).unwrap();
        assert_eq!(visible.records.len(), 1);
        assert_eq!(visible.records[0].commit_sequence, r_survive);
        assert_eq!(visible.records[0].version_id, id("v_ver_2"));
    }
}
