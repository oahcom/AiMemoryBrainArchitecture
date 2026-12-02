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
      last_verification_note: "Downgraded 2026-12-02: 'Verified' implied the SC-04..SC-18 mapping was evidence-complete. It covered at most the FTS5 external-content index layer (crates/memory-storage-sqlite/src/fts5.rs) and did not cover WAL plaintext, backup copies or connection-level PRAGMA state. SC ID attribution for the fts5.rs-backed blocks is itself under review, so those blocks stay EVIDENCE_REQUIRED and their evidence scope awaits SC re-attribution."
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
      "evidence_scope_note": "crates/memory-storage-sqlite/src/fts5.rs is cited as an implementation reference only. It is not evidence that WAL plaintext removal, checkpoint truncation or replay consistency has been measured. This block stays EVIDENCE_REQUIRED; the exact evidence scope awaits SC re-attribution.",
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
      "evidence_scope_note": "crates/memory-storage-sqlite/src/fts5.rs is cited as an implementation reference only. It is not evidence that restore anti-rollback was measured, and it does not cover residual plaintext in backup copies. Code-file citation and verification result are tracked separately; this block stays EVIDENCE_REQUIRED and its evidence scope awaits SC re-attribution.",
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
      "evidence_scope_note": "crates/memory-storage-sqlite/src/fts5.rs is not sufficient evidence for backup and copy physical erasure or for RPO/RTO. Measured backup copies still retain recoverable forgotten tokens, so SC-18 remains unsatisfied rather than evidenced.",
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
