{
  "allowlist_entries": {
    "count": 1,
    "entries": [
      {
        "context": "Repository hygiene (hard gate)",
        "expires_on": "2026-12-17",
        "work_item_id": "#2180"
      }
    ]
  },
  "calibration_marker": {
    "by_directory": {
      "13-engineering-decisions": {
        "files": 2,
        "lines": 17
      },
      "14-ai-development": {
        "files": 13,
        "lines": 66
      },
      "benchmarks": {
        "files": 3,
        "lines": 24
      },
      "crates": {
        "files": 4,
        "lines": 9
      },
      "scripts": {
        "files": 2,
        "lines": 4
      }
    },
    "total_files": 24,
    "total_lines": 120
  },
  "format_version": 1,
  "head_sha": "b3ecd6167c55c0b9bde1c1941a7f25446c9ea016",
  "release_train_rules": {
    "claim_cli": "python3 scripts/ci/claim_issue.py --issue <N> --session <ID>",
    "daily_window_cst": "22:00",
    "direct_merge_main_allowed": false,
    "guide": "14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md",
    "pr_target_branch": "main",
    "ready_label": "ready-for-release",
    "review_evidence_marker": "AIMBA_REVIEW_EVIDENCE (3 distinct sessions: worker, reviewer_1, reviewer_2; 2 consecutive cold-start APPROVE matching head_sha)"
  },
  "required_contexts": [
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
    "crate-layering",
    "rt-gates",
    "rust-workspace-test"
  ],
  "rt_gates": {
    "gates": 20,
    "registered_pending": 0
  },
  "rust_snapshot": {
    "benchmarks/brain-bench": {
      "files": 7,
      "lines": 1751
    },
    "crates": {
      "files": 257,
      "lines": 147176
    }
  }
}
