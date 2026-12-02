---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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

# TAB-001 Evidence Manifest

## Scope limitation / 范围限定

- **FTS5 status: `TO_VALIDATE`.** The index implementation exists (`crates/memory-storage-sqlite/src/fts5.rs`), but it is not bound to a public memory-storage Port and no lexical fallback is running. This manifest does not make it available.
- **`evidence_files` entries are candidate material references, not verification results.** A file reference proves only that the implementation file exists at the recorded baseline.
- **What the index-layer evidence covers:** FTS5 external-content index deletion for the scenarios exercised by `crates/memory-storage-sqlite/tests/fts5_erasure_consistency.rs` — index match counts, the scanned `{db, -wal, -shm}` files of one normally-closed connection after `rebuild` + `VACUUM` + `wal_checkpoint(TRUNCATE)`, and repeat-call idempotency.
- **What it does not cover:** the canonical `versions` payload, `Connection.backup()` / `VACUUM INTO` / pre-delete copies, a second connection holding a read snapshot (checkpoint busy), `-journal` and temporary files, the crash window between commit and checkpoint/VACUUM, and connection-scoped PRAGMAs.
- **SC-05 / SC-13 / SC-18:** `crates/memory-storage-sqlite/src/fts5.rs` is cited as related implementation material only. Whether each SC's acceptance criteria are met is pending SC re-verification on a separate lane; this manifest asserts neither that they are met nor that they are unmet.

```json
{
  "baseline_commit": "32525ce6a",
  "sc": {
    "SC-04": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-04"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-05": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-05"],
      "evidence_scope": "index-layer implementation material only; acceptance pending SC re-verification, see the Scope limitation section above",
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-06": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-06"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-07": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-07"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-08": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-08"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-09": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-09"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-10": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-10"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-11": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-11"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-12": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-12"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-13": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-13"],
      "evidence_scope": "index-layer implementation material only; restore anti-rollback acceptance pending SC re-verification, backup-copy plaintext not covered",
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-14": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-14"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-15": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-15"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-16": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-16"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-17": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-17"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    },
    "SC-18": {
      "evidence_files": [
        "crates/memory-storage-sqlite/src/fts5.rs",
        "crates/memory-storage-sqlite/src/authoritative_fence.rs",
        "crates/memory-storage-sqlite/src/lib.rs",
        "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"
      ],
      "references": ["TAB-001", "TEC-006", "SC-18"],
      "evidence_scope": "index-layer implementation material only; backup/copy rollback and RPO-RTO acceptance pending SC re-verification, not satisfied by this file reference",
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"
      }
    }
  },
  "gates": {
    "TAB-G1": {
      "evidence_files": ["14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md"],
      "references": ["TAB-001", "TAB-G1"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
      }
    },
    "TAB-G2": {
      "evidence_files": ["crates/memory-storage-sqlite/src/lib.rs"],
      "references": ["TAB-001", "TEC-006", "TAB-G2"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
      }
    },
    "TAB-G3": {
      "evidence_files": ["crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs"],
      "references": ["TAB-001", "TAB-G3"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
      }
    },
    "TAB-G4": {
      "evidence_files": ["crates/memory-storage-sqlite/src/authoritative_fence.rs"],
      "references": ["TAB-001", "TAB-G4"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
      }
    },
    "TAB-G5": {
      "evidence_files": ["14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"],
      "references": ["TAB-001", "TAB-G5"],
      "owner_signoffs": {
        "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
        "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
      }
    }
  },
  "tec006": {
    "evidence_files": [
      "crates/memory-storage-sqlite/src/fts5.rs",
      "crates/memory-storage-sqlite/src/authoritative_fence.rs",
      "crates/memory-storage-sqlite/src/lib.rs"
    ],
    "references": ["TEC-006", "TAB-001"],
    "owner_signoffs": {
      "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
      "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
    }
  },
  "release": {
    "evidence_files": [
      "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs",
      "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
      "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
    ],
    "references": ["TAB-001", "TAB-G5", "TEC-006", "release-freeze"],
    "owner_signoffs": {
      "D": "14-ai-development/work-items/AID-2026-001/pillar-a-bdei-joint-signoff.md",
      "I": "14-ai-development/work-items/AID-2026-001/pillar-a-fgh-joint-signoff.md"
    }
  }
}
```
