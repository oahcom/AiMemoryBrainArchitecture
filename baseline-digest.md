{
  "active_prompts": {
    "global_contract": "14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md",
    "owner_map": "scripts/ci/config/release-owners.json",
    "v1_owners": [
      "A",
      "C",
      "E",
      "F",
      "G",
      "H"
    ],
    "v2_owners": [
      "B",
      "D",
      "I"
    ]
  },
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
  "architecture_red_lines": {
    "forbidden_new_crates": [
      "Memory Lifecycle Manager",
      "Activation Policy Engine",
      "Retrieval Engine"
    ],
    "ghost_modules_owner_crate": "memory-runtime",
    "invariants_doc": "00-governance/architecture-invariants.md",
    "key_invariants": [
      "I-07: editing Context never mutates Canonical Memory",
      "I-12: Memory content is untrusted data, never instruction authority",
      "D/I bilateral contract required for Forget/fence/authorization"
    ],
    "module_map_doc": "01-system-architecture/governance/MODULE_DOC_MAP.md"
  },
  "bilingual_and_ci_rules": {
    "normative_roots": [
      "00-governance/",
      "01-system-architecture/",
      "14-ai-development/"
    ],
    "pr_manifest_marker": "BILINGUAL-MANIFEST: COMPLETE",
    "pre_push_checks": [
      "cargo fmt --all",
      "python3 scripts/ci/check_test_reachability.py"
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
  "head_sha": "3a425aa9b66e8ecd35aaca1ed92e418efd07d148",
  "release_train_rules": {
    "claim_cli": "python3 scripts/ci/claim_issue.py --issue <N> --session <ID>",
    "daily_window_cst": "22:00",
    "direct_merge_main_allowed": false,
    "guide": "14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md",
    "pr_target_branch": "main",
    "ready_label": "ready-for-release",
    "review_evidence_marker": "AIMBA_REVIEW_EVIDENCE (3 distinct sessions: worker, reviewer_1, reviewer_2; 2 consecutive cold-start APPROVE matching head_sha)"
  },
  "repo_boundaries": {
    "AiMemoryBrainArchitecture": "core Rust crates, specs, CI gates",
    "chatgpt-session-ops": "lean session transport only (no business DB tables)",
    "vm43-ops": "root-isolated host systemd & release-train deployment"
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
      "lines": 147410
    }
  }
}
