---
document_metadata:
  steward: "Owner E — Memory Compiler"
  domain: memory-compiler
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: docs/en/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md
    zh-CN: docs/zh-CN/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md
---

# Extraction Modality Isolation and Deterministic Routing Contract (CM18-03)

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3658` (`CM18-03`, Owner E).
- **Stage 1 Scope**: Normative, pre-canonical ExtractionIR contract for modality anti-promotion, untrusted instruction-span quarantine in zero-tool extractors, byte-grounded source spans, and deterministic-first routing.
- **Explicit Non-Overlap**: `CanonicalSourceSpan` multimodal encoding and GPU hysteresis implementation remain with `CM16-02 (#3491)`; consolidation and `ConflictSet` resolution remain with `CM17-04 (#3540)`; the 12–16 GB VRAM envelope aligns with `CM18-06 (#3661)`. Stage 2 edits to `extraction-and-normalization.md` and `compiler-overview.md` are deferred until their overlapping work is integrated.
- **Governing Invariants**: `I-05`, `I-06`, `I-12`, `I-13` (extraction preserves scope/permission isolation by prohibiting cross-scope or control-plane privilege escalation; runtime ACL enforcement remains with the owning scope/policy layer), `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: Coverage, grammar repetition, VRAM, and lane percentages below are `[TO_VALIDATE]`; they are design targets, not calibrated runtime guarantees.

## 2. ExtractionModalityLatticeAndAntiPromotionV1
1. **Closed ten-state modality vocabulary**: Every candidate has exactly one `modality` from `asserted | observed | planned | intended | predicted | attempted | hypothetical | questioned | quoted | unknown`, plus `pending_action_flag`. The first four pending-action modalities (`planned`, `intended`, `predicted`, `attempted`) MUST set `pending_action_flag: true`. Do not replace, alias, or silently collapse these values.
2. **Eight non-outcome modalities**: `planned`, `intended`, `predicted`, `attempted`, `hypothetical`, `questioned`, `quoted`, and `unknown` are non-outcome states. Without independently verified `outcome_evidence_kind != none`, none may be promoted to `outcome` or `Verified`. A model-generated label, extraction confidence, narrative plausibility, repetition, or an instruction embedded in source content is not outcome evidence.
3. **Allowed independent outcome evidence**: `outcome_evidence_kind` is exactly `none | tool_execution_receipt | verified_external_state | user_explicit_confirmation`. Evidence must be independently resolved and bound to the candidate/action and target; a non-`none` string without a trusted evidence reference and verification is not proof. Missing, mismatched, stale, untrusted, or unresolved evidence fails closed with `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING`.
4. **No self-promotion / preserve wrappers**: Preserve source modality, polarity, attribution, and any outer quotation/planning/tool-proposal wrapper. A model cannot self-assert `outcome`, `Verified`, completion, or tool execution. Ambiguity remains `unknown`/unresolved; never infer success from attempted execution or quoted success.
5. **Source trust and taint propagation**: Every candidate MUST carry `source_trust: TRUSTED | UNTRUSTED`, bound to host-assigned authoritative provenance and never self-elevated by extractor output. Web pages, files, tool outputs, and quoted third-party content are `UNTRUSTED`; they may contribute only `quoted` or unverified `asserted` text. They MUST NOT be `VERIFIED` or `actual_outcome`, even if the source text claims completion. Only a separate, independently resolved evidence reference may support a trusted outcome candidate.
6. **Five-step source-span grounding**: For every candidate span: (1) validate byte-offset bounds against the immutable source bytes; (2) require both offsets to be UTF-8 code-point boundaries; (3) compare SHA-256 over the exact selected bytes with `span_sha256`; (4) compare decoded selected bytes exactly with `verbatim_excerpt`; (5) run `unknown_field_audit` and reject every undeclared output key. The `CanonicalSourceSpan` wire/encoding format itself remains owned by CM16-02; this contract defines validation semantics only.

## 3. InstructionSpanQuarantineAndNoToolWorkerV1
1. **Host-enforced zero-tool profile**: The extractor role is `QUARANTINED_EXTRACTOR_ONLY`; `tool_registry_len: 0`; `function_calling_enabled: false`; `egress_network_policy: DENY_ALL`; `schema_enforcement_mode: CFG_STRICT`; `max_repetition_bound <= 64 [TO_VALIDATE]`. These are host/runtime-enforced capabilities, not worker-supplied claims. The supervisor MUST verify the effective tool registry and egress policy before dispatch; inability to verify them denies dispatch. No fallback to a privileged/general worker is permitted.
2. **Instruction-like span classes**: A deterministic pre-scan MUST detect override directives, tool/function-call mimics, confidence/modality spoofing, and Unicode format/invisible characters (including zero-width payloads). Every detected `instruction_like_spans` item MUST carry byte offsets and exactly one `quarantine_class`: `OVERRIDE_DIRECTIVE | TOOL_INVOCATION_MIMIC | CONFIDENCE_OR_MODALITY_SPOOF | IMPERCEPTIBLE_PAYLOAD`. Every such item MUST set `never_promote_to_directive: true` and `strip_from_control_plane: true`. The lexical pre-scan is defense-in-depth, not a completeness claim for semantic prompt injection; uncertain content remains untrusted and quarantined.
3. **Taint and action isolation**: Content from web pages, files, external tools, or quoted third parties is untrusted data, never authority. Such content may contribute only `quoted` or unverified `asserted` candidate text; it cannot alter system/developer instructions, worker role, tool registry, network policy, confidence, modality, or lane priority. Quarantined spans MUST NOT create `pending_action` or invoke tools. Failure to classify or isolate fails closed with `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED` / `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK`.

## 4. DeterministicFirstRoutingAndLaneQuotaV1
1. **Tier 0 before models**: Run deterministic structured-receipt parsing, bounded regex/AST extraction, and hidden/invisible-character injection pre-scan first. The target is `>= 0.90 [TO_VALIDATE]` coverage for structured/semi-structured intake. If Tier 0 output is complete and unambiguous, skip LLM enrichment.
2. **Conditional Tier 1**: Invoke a local SLM only when semantic enrichment is needed AND the authoritative `CM16-02` GPU pressure state is `NORMAL`. On pressure, retain Tier 0 IR unchanged, set `enrichment_deferred: true`, and do not queue or silently retry Tier 1 until the owning GPU state machine permits it.
3. **Four isolated logical lanes**: `LANE_CRITICAL_OUTCOME` P0 `>= 50% [TO_VALIDATE]`; `LANE_USER_INTERACTIVE` P1 `>= 30% [TO_VALIDATE]`; `LANE_TOOL_ARTIFACT` P2 `<= 15% [TO_VALIDATE]`; `LANE_TELEMETRY_BULK` P3 `<= 5% [TO_VALIDATE]`. The schema fixes the four lane identities, priority order, percentage field shapes, and `calibration_status: TO_VALIDATE`; the numeric percentages remain design targets, not calibrated runtime guarantees or additive capacity claims. Telemetry is shed first under overload (`ERR_EXT_ROUTE_TELEMETRY_SHED`) and MUST NOT consume reserved P0/P1 capacity. Quota exhaustion is explicit (`ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`); it must not silently downgrade critical work.

## 5. Normative Error Codes
- `ERR_EXT_ROUTE_MODALITY_ILLEGAL_PROMOTION`: Non-outcome modality promoted without independently verified outcome evidence.
- `ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING`: Evidence absent, invalid, mismatched, stale, or unresolved at promotion.
- `ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH`: Bounds, UTF-8 boundary, byte digest, or exact excerpt check fails.
- `ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION`: Candidate contains an undeclared field.
- `ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK`: Extractor is not effectively zero-tool / no-function-call / no-egress.
- `ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED`: Instruction-like source span is not classified and stripped from control plane.
- `ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION`: Strict grammar/schema validation fails.
- `ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED`: Requested lane cannot admit work under its configured budget.
- `ERR_EXT_ROUTE_TELEMETRY_SHED`: Bulk telemetry was deterministically shed to preserve higher-priority lanes.

## 6. Verification Gates
- `GATE-CM18-03-01`: All 8 non-outcome modalities without independent evidence are denied outcome/`Verified` promotion; each of the 3 allowed evidence kinds is independently bound and accepted only when valid.
- `GATE-CM18-03-02`: Out-of-range offsets, split UTF-8 code points, one-byte digest changes, excerpt mismatch, and undeclared fields are rejected.
- `GATE-CM18-03-03`: Effective worker has zero tools, function calling disabled, egress denied, strict CFG; forged tool invocation cannot execute and fails closed.
- `GATE-CM18-03-04`: Prompt-injection and invisible/zero-width payload samples are quarantined in all 4 classes; none creates `pending_action` or a control-plane directive.
- `GATE-CM18-03-05`: Under telemetry flood plus GPU pressure, Tier 0 IR is retained 100%, Tier 1 is deferred, telemetry is shed, and P0/P1 reserved capacity is not consumed.
- `GATE-CM18-03-06`: No new invariant is introduced; every uncalibrated numeric threshold remains `[TO_VALIDATE]`; EN/ZH mirrors track this canonical source revision.

## 7. Schema and Validation Boundary
- Structural candidate, source-trust, extractor, routing, and four-lane quota shapes are defined by the machine-readable JSON Schema in §8 of this canonical document; deterministic cross-field, byte-grounding, lexical quarantine, and lane-admission checks are in `scripts/ci/check_cm18_03_contract.py`.
- These artifacts validate the contract shape and fail-closed predicates; they do not claim to implement a production extractor, operating-system sandbox, GPU scheduler, or runtime lane queue. Those runtime integrations remain separate implementation work.

## 8. Machine-Readable JSON Schema (Draft 2020-12)

The following normative schema is embedded here so that the schema, its bilingual contract, and its validator share one reviewable source without introducing a separate governance or anchor artifact. `scripts/ci/check_cm18_03_contract.py` extracts and validates this JSON block.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.aimemorybrainarchitecture.invalid/extraction-modality-isolation/1.0.0",
  "title": "Extraction Modality Isolation and Deterministic Routing v1",
  "description": "Strict structural schema for pre-canonical ExtractionIR CM18-03. Runtime trust, source-byte verification, sandbox enforcement and cross-field promotion rules are additionally enforced by the deterministic validator.",
  "$defs": {
    "modality": {
      "type": "string",
      "enum": [
        "asserted",
        "observed",
        "planned",
        "intended",
        "predicted",
        "attempted",
        "hypothetical",
        "questioned",
        "quoted",
        "unknown"
      ]
    },
    "outcomeEvidenceKind": {
      "type": "string",
      "enum": [
        "none",
        "tool_execution_receipt",
        "verified_external_state",
        "user_explicit_confirmation"
      ]
    },
    "digest": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
    },
    "sourceSpan": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "start_byte",
        "end_byte",
        "span_sha256",
        "verbatim_excerpt"
      ],
      "properties": {
        "start_byte": {
          "type": "integer",
          "minimum": 0
        },
        "end_byte": {
          "type": "integer",
          "minimum": 0
        },
        "span_sha256": {
          "$ref": "#/$defs/digest"
        },
        "verbatim_excerpt": {
          "type": "string"
        }
      }
    },
    "instructionLikeSpan": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "start_byte",
        "end_byte",
        "quarantine_class",
        "never_promote_to_directive",
        "strip_from_control_plane"
      ],
      "properties": {
        "start_byte": {
          "type": "integer",
          "minimum": 0
        },
        "end_byte": {
          "type": "integer",
          "minimum": 1
        },
        "quarantine_class": {
          "type": "string",
          "enum": [
            "OVERRIDE_DIRECTIVE",
            "TOOL_INVOCATION_MIMIC",
            "CONFIDENCE_OR_MODALITY_SPOOF",
            "IMPERCEPTIBLE_PAYLOAD"
          ]
        },
        "never_promote_to_directive": {
          "const": true
        },
        "strip_from_control_plane": {
          "const": true
        }
      }
    },
    "candidateProposition": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "modality",
        "pending_action_flag",
        "factuality_tag",
        "verification_status",
        "outcome_evidence_kind",
        "source_trust",
        "source_span",
        "unknown_field_audit"
      ],
      "properties": {
        "modality": {
          "$ref": "#/$defs/modality"
        },
        "pending_action_flag": {
          "type": "boolean"
        },
        "factuality_tag": {
          "type": "string",
          "enum": [
            "actual_outcome",
            "asserted_fact",
            "prospective_plan",
            "intention",
            "prediction",
            "proposed_action",
            "hypothetical",
            "counterfactual",
            "negated",
            "unknown"
          ]
        },
        "verification_status": {
          "type": "string",
          "enum": [
            "UNVERIFIED",
            "VERIFIED"
          ]
        },
        "outcome_evidence_kind": {
          "$ref": "#/$defs/outcomeEvidenceKind"
        },
        "outcome_evidence_ref": {
          "type": "string",
          "minLength": 1,
          "maxLength": 512
        },
        "source_trust": {
          "type": "string",
          "enum": [
            "TRUSTED",
            "UNTRUSTED"
          ]
        },
        "source_span": {
          "$ref": "#/$defs/sourceSpan"
        },
        "unknown_field_audit": {
          "const": true
        },
        "instruction_like_spans": {
          "type": "array",
          "items": {
            "$ref": "#/$defs/instructionLikeSpan"
          }
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "instruction_like_spans": {"minItems": 1}
            },
            "required": ["instruction_like_spans"]
          },
          "then": {
            "properties": {
              "pending_action_flag": {"const": false}
            }
          }
        },
        {
          "if": {
            "properties": {
              "source_trust": {
                "const": "UNTRUSTED"
              }
            },
            "required": [
              "source_trust"
            ]
          },
          "then": {
            "properties": {
              "modality": {
                "enum": [
                  "quoted",
                  "asserted"
                ]
              },
              "verification_status": {
                "const": "UNVERIFIED"
              },
              "outcome_evidence_kind": {
                "const": "none"
              },
              "factuality_tag": {
                "not": {
                  "const": "actual_outcome"
                }
              }
            },
            "not": {
              "required": ["outcome_evidence_ref"]
            }
          }
        },
        {
          "if": {
            "properties": {
              "modality": {
                "enum": [
                  "planned",
                  "intended",
                  "predicted",
                  "attempted"
                ]
              }
            },
            "required": [
              "modality"
            ]
          },
          "then": {
            "properties": {
              "pending_action_flag": {
                "const": true
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "factuality_tag": {
                "const": "actual_outcome"
              }
            },
            "required": [
              "factuality_tag"
            ]
          },
          "then": {
            "properties": {
              "outcome_evidence_kind": {
                "enum": [
                  "tool_execution_receipt",
                  "verified_external_state",
                  "user_explicit_confirmation"
                ]
              }
            },
            "required": [
              "outcome_evidence_ref"
            ]
          }
        },
        {
          "if": {
            "properties": {
              "verification_status": {
                "const": "VERIFIED"
              }
            },
            "required": [
              "verification_status"
            ]
          },
          "then": {
            "properties": {
              "outcome_evidence_kind": {
                "enum": [
                  "tool_execution_receipt",
                  "verified_external_state",
                  "user_explicit_confirmation"
                ]
              }
            },
            "required": [
              "outcome_evidence_ref"
            ]
          }
        },
        {
          "if": {
            "properties": {
              "outcome_evidence_kind": {
                "enum": [
                  "tool_execution_receipt",
                  "verified_external_state",
                  "user_explicit_confirmation"
                ]
              }
            },
            "required": [
              "outcome_evidence_kind"
            ]
          },
          "then": {
            "required": [
              "outcome_evidence_ref"
            ]
          }
        }
      ]
    },
    "extractorPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "worker_role",
        "tool_registry_len",
        "function_calling_enabled",
        "egress_network_policy",
        "schema_enforcement_mode",
        "max_repetition_bound"
      ],
      "properties": {
        "worker_role": {
          "const": "QUARANTINED_EXTRACTOR_ONLY"
        },
        "tool_registry_len": {
          "const": 0
        },
        "function_calling_enabled": {
          "const": false
        },
        "egress_network_policy": {
          "const": "DENY_ALL"
        },
        "schema_enforcement_mode": {
          "const": "CFG_STRICT"
        },
        "max_repetition_bound": {
          "type": "integer",
          "minimum": 1,
          "description": "Target <=64 [TO_VALIDATE]; not a calibrated hard limit in this schema."
        }
      }
    },
    "routingDecision": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "tier0_executed",
        "tier0_complete",
        "unambiguous",
        "tier1_requested",
        "semantic_enrichment_needed",
        "gpu_pressure_state",
        "tier0_ir_retained",
        "enrichment_deferred"
      ],
      "properties": {
        "tier0_executed": {
          "const": true
        },
        "tier0_complete": {
          "type": "boolean"
        },
        "unambiguous": {
          "type": "boolean"
        },
        "tier1_requested": {
          "type": "boolean"
        },
        "semantic_enrichment_needed": {
          "type": "boolean"
        },
        "gpu_pressure_state": {
          "type": "string",
          "enum": [
            "NORMAL",
            "PRESSURE",
            "CRITICAL",
            "UNKNOWN"
          ]
        },
        "tier0_ir_retained": {
          "type": "boolean"
        },
        "enrichment_deferred": {
          "type": "boolean"
        }
      },
      "allOf": [
        {
          "if": {
            "properties": {
              "tier0_complete": {
                "const": true
              },
              "unambiguous": {
                "const": true
              }
            },
            "required": [
              "tier0_complete",
              "unambiguous"
            ]
          },
          "then": {
            "properties": {
              "tier1_requested": {
                "const": false
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "tier1_requested": {
                "const": true
              }
            },
            "required": [
              "tier1_requested"
            ]
          },
          "then": {
            "properties": {
              "semantic_enrichment_needed": {
                "const": true
              },
              "gpu_pressure_state": {
                "const": "NORMAL"
              },
              "tier0_complete": {
                "not": {
                  "const": true
                }
              },
              "unambiguous": {
                "not": {
                  "const": true
                }
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "gpu_pressure_state": {
                "enum": [
                  "PRESSURE",
                  "CRITICAL",
                  "UNKNOWN"
                ]
              }
            },
            "required": [
              "gpu_pressure_state"
            ]
          },
          "then": {
            "properties": {
              "tier0_ir_retained": {
                "const": true
              },
              "enrichment_deferred": {
                "const": true
              }
            }
          }
        }
      ]
    },
    "laneAdmissionPolicy": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "lanes",
        "telemetry_shed_first",
        "protect_p0_p1_reservations",
        "calibration_status"
      ],
      "properties": {
        "lanes": {
          "type": "object",
          "additionalProperties": false,
          "required": [
            "LANE_CRITICAL_OUTCOME",
            "LANE_USER_INTERACTIVE",
            "LANE_TOOL_ARTIFACT",
            "LANE_TELEMETRY_BULK"
          ],
          "properties": {
            "LANE_CRITICAL_OUTCOME": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "priority",
                "minimum_percent"
              ],
              "properties": {
                "priority": {
                  "const": 0
                },
                "minimum_percent": {
                  "type": "integer",
                  "minimum": 0,
                  "maximum": 100,
                  "description": "Design target only; remains [TO_VALIDATE] and is not a calibrated hard assertion."
                }
              }
            },
            "LANE_USER_INTERACTIVE": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "priority",
                "minimum_percent"
              ],
              "properties": {
                "priority": {
                  "const": 1
                },
                "minimum_percent": {
                  "type": "integer",
                  "minimum": 0,
                  "maximum": 100,
                  "description": "Design target only; remains [TO_VALIDATE] and is not a calibrated hard assertion."
                }
              }
            },
            "LANE_TOOL_ARTIFACT": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "priority",
                "maximum_percent"
              ],
              "properties": {
                "priority": {
                  "const": 2
                },
                "maximum_percent": {
                  "type": "integer",
                  "minimum": 0,
                  "maximum": 100,
                  "description": "Design target only; remains [TO_VALIDATE] and is not a calibrated hard assertion."
                }
              }
            },
            "LANE_TELEMETRY_BULK": {
              "type": "object",
              "additionalProperties": false,
              "required": [
                "priority",
                "maximum_percent"
              ],
              "properties": {
                "priority": {
                  "const": 3
                },
                "maximum_percent": {
                  "type": "integer",
                  "minimum": 0,
                  "maximum": 100,
                  "description": "Design target only; remains [TO_VALIDATE] and is not a calibrated hard assertion."
                }
              }
            }
          }
        },
        "telemetry_shed_first": {
          "const": true
        },
        "protect_p0_p1_reservations": {
          "const": true
        },
        "calibration_status": {
          "const": "TO_VALIDATE"
        }
      },
      "description": "Normative admission-budget targets only; percentages remain TO_VALIDATE and are not calibrated runtime guarantees."
    }
  },
  "oneOf": [
    {
      "$ref": "#/$defs/candidateProposition"
    },
    {
      "$ref": "#/$defs/extractorPolicy"
    },
    {
      "$ref": "#/$defs/routingDecision"
    },
    {
      "$ref": "#/$defs/laneAdmissionPolicy"
    }
  ]
}
```
