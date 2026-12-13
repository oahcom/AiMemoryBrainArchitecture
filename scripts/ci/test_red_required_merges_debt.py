from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_red_required_merges as detector


# Exact non-MISSING observations supplied by the operator.
# Do not edit, normalize, deduplicate, or regenerate these source rows.
OBSERVED_JSONL = r"""
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T14:40:43Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T14:38:48Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T14:41:09Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T14:38:13Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Merge group coverage", "completed_at": "2026-12-01T14:38:54Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T14:37:28Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Merge group payload dependencies", "completed_at": "2026-12-01T14:38:37Z", "conclusion": "failure", "merge_sha": "a52f851605373de9ea5d594496ae448a12764279", "merged_at": "2026-12-01T14:41:13Z"}
{"check_name": "Branch freshness vs base", "completed_at": "2026-12-01T14:04:22Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T14:03:00Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T14:00:17Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T14:05:17Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T14:04:31Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T14:04:42Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T14:02:12Z", "conclusion": "failure", "merge_sha": "5260bd48515faaa97ecb9e2aa7f43dfb44946398", "merged_at": "2026-12-01T14:12:55Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T13:17:32Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T13:15:17Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T13:14:52Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T13:17:18Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "Merge group coverage", "completed_at": "2026-12-01T13:19:16Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T13:16:16Z", "conclusion": "failure", "merge_sha": "4a4672ba8a3fed0fe51e8015bc89ce17e2af015b", "merged_at": "2026-12-01T14:14:28Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T13:32:01Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T13:34:08Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T13:30:56Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T13:33:35Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Merge group coverage", "completed_at": "2026-12-01T13:33:40Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T13:32:21Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "Merge group payload dependencies", "completed_at": "2026-12-01T13:34:55Z", "conclusion": "failure", "merge_sha": "8b85ab6de2f91023a8eb1f16c6b2b9f37be196ac", "merged_at": "2026-12-01T14:13:04Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T13:58:46Z", "conclusion": "failure", "merge_sha": "8eb23ac7a9fba3494cc51d096b1336b8391e07a5", "merged_at": "2026-12-01T14:14:14Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T13:57:07Z", "conclusion": "failure", "merge_sha": "8eb23ac7a9fba3494cc51d096b1336b8391e07a5", "merged_at": "2026-12-01T14:14:14Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T13:58:33Z", "conclusion": "failure", "merge_sha": "8eb23ac7a9fba3494cc51d096b1336b8391e07a5", "merged_at": "2026-12-01T14:14:14Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T13:58:22Z", "conclusion": "failure", "merge_sha": "8eb23ac7a9fba3494cc51d096b1336b8391e07a5", "merged_at": "2026-12-01T14:14:14Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T14:02:31Z", "conclusion": "failure", "merge_sha": "8eb23ac7a9fba3494cc51d096b1336b8391e07a5", "merged_at": "2026-12-01T14:14:14Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T14:34:41Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T14:34:53Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T14:33:54Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T14:34:37Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T14:34:21Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T14:34:16Z", "conclusion": "failure", "merge_sha": "b5c4eb54206801b19471ad0783ea944d99160714", "merged_at": "2026-12-01T14:36:54Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T11:53:42Z", "conclusion": "failure", "merge_sha": "e45e6a52b01c2bd0cb311436fcb7278d23e5be5f", "merged_at": "2026-12-01T14:14:00Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T12:28:51Z", "conclusion": "failure", "merge_sha": "e45e6a52b01c2bd0cb311436fcb7278d23e5be5f", "merged_at": "2026-12-01T14:14:00Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T11:53:33Z", "conclusion": "failure", "merge_sha": "e45e6a52b01c2bd0cb311436fcb7278d23e5be5f", "merged_at": "2026-12-01T14:14:00Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T11:52:49Z", "conclusion": "failure", "merge_sha": "e45e6a52b01c2bd0cb311436fcb7278d23e5be5f", "merged_at": "2026-12-01T14:14:00Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T14:09:23Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T14:08:44Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T14:11:23Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T14:08:44Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "Required context drift", "completed_at": "2026-12-01T14:08:05Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T14:07:32Z", "conclusion": "failure", "merge_sha": "8492044f7a861fc67a4173422878a657e7d6adfb", "merged_at": "2026-12-01T14:15:47Z"}
{"check_name": "GOV-DOC-002 metadata checks", "completed_at": "2026-12-01T13:31:07Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T13:24:35Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T13:23:50Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Work-item claim uniqueness", "completed_at": "2026-12-01T13:30:18Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Merge group coverage", "completed_at": "2026-12-01T13:23:52Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T13:25:10Z", "conclusion": "failure", "merge_sha": "14cd18886f7b0d4d3df36ee39763b553ae31f03f", "merged_at": "2026-12-01T13:37:24Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T10:55:57Z", "conclusion": "failure", "merge_sha": "7724550e81928938b08dd52666d6904b437048be", "merged_at": "2026-12-01T11:28:49Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T10:55:38Z", "conclusion": "failure", "merge_sha": "7724550e81928938b08dd52666d6904b437048be", "merged_at": "2026-12-01T11:28:49Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T09:33:03Z", "conclusion": "failure", "merge_sha": "b535a0a8d945231ea41ffd5b4d6041f3db92da30", "merged_at": "2026-12-01T11:28:12Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T10:54:31Z", "conclusion": "failure", "merge_sha": "f299f8221c7482af39edb6077bd115cbba80603c", "merged_at": "2026-12-01T11:13:00Z"}
{"check_name": "Claim authority drift", "completed_at": "2026-12-01T10:53:11Z", "conclusion": "failure", "merge_sha": "0a8d3a597fde21478772107cafc04c729f47b290", "merged_at": "2026-12-01T11:29:49Z"}
{"check_name": "GOV-DOC-001 structural checks", "completed_at": "2026-12-01T09:25:55Z", "conclusion": "failure", "merge_sha": "d448fd6f657c70e6748870745848e81989e65983", "merged_at": "2026-12-01T11:30:33Z"}
{"check_name": "Repository hygiene (hard gate)", "completed_at": "2026-12-01T09:28:42Z", "conclusion": "failure", "merge_sha": "d448fd6f657c70e6748870745848e81989e65983", "merged_at": "2026-12-01T11:30:33Z"}
{"check_name": "Session Evidence", "completed_at": "2026-12-01T09:27:19Z", "conclusion": "failure", "merge_sha": "d448fd6f657c70e6748870745848e81989e65983", "merged_at": "2026-12-01T11:30:33Z"}
""".strip()


EXPECTED_EVIDENCE_REFERENCE = (
    "operator token audit 2026-12-02; "
    "scripts/ci/check_red_required_merges.py "
    "--since 2026-11-29T10:57:57Z --limit 200"
)

EXPECTED_CANCELLED_2026_12_11_EVIDENCE_REFERENCE = (
    "historical cancelled runs 2026-12-11; gh run 49090236660; "
    "scripts/ci/check_red_required_merges.py "
    "--since 2026-11-29T10:57:57Z --limit 200"
)

ALLOWED_EVIDENCE_REFERENCES = frozenset({
    EXPECTED_EVIDENCE_REFERENCE,
    EXPECTED_CANCELLED_2026_12_11_EVIDENCE_REFERENCE,
})

# Exact 15 historical 2026-12-11 cancelled-run debt event keys.
HISTORICAL_CANCELLED_2026_12_11_KEYS: frozenset[tuple[str, str, str]] = frozenset({
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "BMCP conformance suite (hard gate)",
        "2026-12-11T05:37:05Z",
    ),
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "GOV-DOC-001 structural checks",
        "2026-12-11T05:37:05Z",
    ),
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "Test reachability",
        "2026-12-11T05:37:04Z",
    ),
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "crate-layering",
        "2026-12-11T05:37:05Z",
    ),
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "rt-gates",
        "2026-12-11T05:37:05Z",
    ),
    (
        "c2d4dbdb91a3364d2ea1a06531176c08bf860715",
        "rust-workspace-test",
        "2026-12-11T05:37:05Z",
    ),
    (
        "0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7",
        "GOV-DOC-001 structural checks",
        "2026-12-11T05:36:06Z",
    ),
    (
        "0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7",
        "Test reachability",
        "2026-12-11T05:36:06Z",
    ),
    (
        "ff11f2d15b10ad99aafe4eae9364679fe6a8c3f5",
        "BMCP conformance suite (hard gate)",
        "2026-12-11T05:37:05Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "BMCP conformance suite (hard gate)",
        "2026-12-11T05:11:23Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "GOV-DOC-001 structural checks",
        "2026-12-11T05:11:21Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "Test reachability",
        "2026-12-11T05:11:14Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "crate-layering",
        "2026-12-11T05:11:06Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "rt-gates",
        "2026-12-11T05:11:06Z",
    ),
    (
        "6c3920fec2f262f94f244b522cb6fb25adc3738a",
        "rust-workspace-test",
        "2026-12-11T05:11:16Z",
    ),
})

SHA_A = "a" * 40
SHA_B = "b" * 40
CHECK = "Session Evidence"
FAILURE_TS = "2026-12-01T10:55:57Z"
MERGE_TS = "2026-12-01T11:28:49Z"


def observed_rows() -> list[dict]:
    return [
        json.loads(line)
        for line in OBSERVED_JSONL.splitlines()
        if line.strip()
    ]


def event_key(row: dict) -> tuple[str, str, str]:
    return (
        row["merge_sha"],
        row["check_name"],
        row["completed_at"],
    )


def finding(
    *,
    merge_sha: str = SHA_A,
    check_name: str = CHECK,
    conclusion: str = "failure",
    completed_at: str = FAILURE_TS,
) -> detector.Finding:
    return detector.Finding(
        merge_sha=merge_sha,
        head_sha="c" * 40,
        context=check_name,
        conclusion=conclusion,
        completed_at=completed_at,
        merged_at=MERGE_TS,
    )


def record(
    *,
    merge_sha: str = SHA_A,
    check_name: str = CHECK,
    failure_timestamp: str = FAILURE_TS,
    merge_timestamp: str = MERGE_TS,
    debt_status: str = "active",
) -> dict:
    return {
        "merge_sha": merge_sha,
        "check_name": check_name,
        "failure_timestamp": failure_timestamp,
        "merge_timestamp": merge_timestamp,
        "debt_status": debt_status,
        "evidence_reference": EXPECTED_EVIDENCE_REFERENCE,
    }


def ledger(records: list[dict]) -> dict:
    return {
        "schema_version": 1,
        "_comment": "unit-test ledger",
        "records": records,
    }


def write_json(payload: object) -> str:
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".json",
        delete=False,
    )
    json.dump(payload, handle)
    handle.close()
    return handle.name


def write_text(value: str) -> str:
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".txt",
        delete=False,
    )
    handle.write(value)
    handle.close()
    return handle.name


class DebtLedgerTests(unittest.TestCase):
    def load_payload(self, payload: object) -> set:
        path = write_json(payload)
        self.addCleanup(
            lambda: os.path.exists(path) and os.unlink(path)
        )
        return detector.load_debt(path)

    def test_authoritative_inline_observations_are_exactly_62_unique(self):
        rows = observed_rows()
        keys = [event_key(row) for row in rows]

        self.assertEqual(len(OBSERVED_JSONL.splitlines()), 62)
        self.assertEqual(len(rows), 62)
        self.assertEqual(len(set(keys)), 62)
        self.assertTrue(
            all(row["conclusion"] == "failure" for row in rows)
        )

    def test_actual_ledger_is_exactly_equal_to_62_inline_observations(self):
        ledger_path = os.path.join(
            os.path.dirname(__file__),
            "baselines",
            "red-required-merges-debt.json",
        )
        with open(ledger_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)

        records = payload["records"]
        ledger_keys = [
            (
                item["merge_sha"],
                item["check_name"],
                item["failure_timestamp"],
            )
            for item in records
        ]
        observed_keys = [event_key(row) for row in observed_rows()]
        expected_keys = set(observed_keys) | HISTORICAL_CANCELLED_2026_12_11_KEYS

        self.assertEqual(len(HISTORICAL_CANCELLED_2026_12_11_KEYS), 15)
        self.assertTrue(set(observed_keys).isdisjoint(HISTORICAL_CANCELLED_2026_12_11_KEYS))
        self.assertEqual(len(records), 77)
        self.assertEqual(len(ledger_keys), 77)
        self.assertEqual(len(set(ledger_keys)), 77)
        self.assertEqual(set(ledger_keys), expected_keys)

    def test_actual_ledger_all_active_and_sorted(self):
        ledger_path = os.path.join(
            os.path.dirname(__file__),
            "baselines",
            "red-required-merges-debt.json",
        )
        with open(ledger_path, "r", encoding="utf-8") as handle:
            records = json.load(handle)["records"]

        self.assertTrue(
            all(item["debt_status"] == "active" for item in records)
        )
        self.assertTrue(
            all(
                item["evidence_reference"] in ALLOWED_EVIDENCE_REFERENCES
                for item in records
            )
        )
        observed_key_set = {event_key(row) for row in observed_rows()}
        for item in records:
            key = (
                item["merge_sha"],
                item["check_name"],
                item["failure_timestamp"],
            )
            if key in observed_key_set:
                self.assertEqual(
                    item["evidence_reference"], EXPECTED_EVIDENCE_REFERENCE
                )
            else:
                self.assertIn(key, HISTORICAL_CANCELLED_2026_12_11_KEYS)
                self.assertEqual(
                    item["evidence_reference"],
                    EXPECTED_CANCELLED_2026_12_11_EVIDENCE_REFERENCE,
                )

        sort_keys = [
            (item["merge_timestamp"], item["merge_sha"], item["check_name"])
            for item in records
        ]
        self.assertEqual(sort_keys, sorted(sort_keys))

    def test_merge_sha_is_the_anchor_not_head_sha(self):
        debt = self.load_payload(ledger([record()]))
        same_head_different_merge = finding(merge_sha=SHA_B)

        result = detector.classify_new_failures(
            [],
            debt,
            [same_head_different_merge],
        )

        self.assertEqual(len(result), 1)

    def test_conclusion_is_not_part_of_event_key(self):
        debt = self.load_payload(ledger([record()]))
        changed_conclusion = finding(conclusion="cancelled")

        self.assertEqual(
            detector.debt_key_for_finding(finding()),
            detector.debt_key_for_finding(changed_conclusion),
        )
        self.assertEqual(
            detector.classify_new_failures(
                [],
                debt,
                [changed_conclusion],
            ),
            [],
        )

    def test_same_sha_same_check_different_timestamp_is_new(self):
        debt = self.load_payload(ledger([record()]))
        later = finding(completed_at="2026-12-01T12:00:00Z")

        result = detector.classify_new_failures([], debt, [later])

        self.assertEqual(len(result), 1)

    def test_different_merge_sha_does_not_inherit_debt(self):
        debt = self.load_payload(ledger([record()]))

        result = detector.classify_new_failures(
            [],
            debt,
            [finding(merge_sha=SHA_B)],
        )

        self.assertEqual(len(result), 1)

    def test_different_check_does_not_inherit_debt(self):
        debt = self.load_payload(ledger([record()]))

        result = detector.classify_new_failures(
            [],
            debt,
            [finding(check_name="Claim authority drift")],
        )

        self.assertEqual(len(result), 1)

    def test_missing_is_not_a_debt_event_or_exemption(self):
        missing = finding(
            conclusion="MISSING",
            completed_at="MISSING",
        )

        with self.assertRaises(detector.Incomplete):
            detector.debt_key_for_finding(missing)

        self.assertEqual(
            detector.classify_new_failures([], set(), [missing]),
            [],
        )

    def test_retired_remains_an_exact_event_tombstone(self):
        debt = self.load_payload(
            ledger([record(debt_status="retired")])
        )

        self.assertEqual(
            detector.classify_new_failures([], debt, [finding()]),
            [],
        )
        self.assertEqual(
            len(
                detector.classify_new_failures(
                    [],
                    debt,
                    [finding(completed_at="2026-12-01T12:00:00Z")],
                )
            ),
            1,
        )

    def test_duplicate_ledger_event_is_rejected(self):
        duplicate = record()
        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([duplicate, duplicate]))

    def test_unknown_record_field_is_rejected(self):
        invalid = record()
        invalid["conclusion"] = "failure"

        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([invalid]))

    def test_missing_record_field_is_rejected(self):
        invalid = record()
        del invalid["merge_timestamp"]

        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([invalid]))

    def test_unknown_status_is_rejected(self):
        with self.assertRaises(detector.Incomplete):
            self.load_payload(
                ledger([record(debt_status="ignored")])
            )

    def test_invalid_sha_is_rejected(self):
        invalid = record()
        invalid["merge_sha"] = "not-a-sha"

        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([invalid]))

    def test_naive_timestamp_is_rejected(self):
        invalid = record(failure_timestamp="2026-12-01T10:55:57")

        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([invalid]))

    def test_failure_after_merge_is_rejected(self):
        invalid = record(
            failure_timestamp="2026-12-02T12:00:00Z",
            merge_timestamp="2026-12-01T11:28:49Z",
        )

        with self.assertRaises(detector.Incomplete):
            self.load_payload(ledger([invalid]))

    def test_top_level_comment_is_allowed(self):
        payload = ledger([record()])
        payload["_comment"] = "owner-maintained comment"

        self.assertEqual(len(self.load_payload(payload)), 1)

    def test_corrupt_json_fails_closed(self):
        path = write_text("{broken")
        self.addCleanup(os.unlink, path)

        with self.assertRaises(detector.Incomplete):
            detector.load_debt(path)

    def test_missing_optional_ledger_is_empty(self):
        path = os.path.join(
            tempfile.gettempdir(),
            "definitely-absent-red-required-merges-debt.json",
        )
        if os.path.exists(path):
            os.unlink(path)

        self.assertEqual(detector.load_debt(path), set())
        self.assertEqual(detector.load_debt(None), set())

    def test_corrupt_ledger_returns_cli_exit_code_2(self):
        baseline_path = write_text("")
        self.addCleanup(os.unlink, baseline_path)

        debt_path = write_text("{broken")
        self.addCleanup(os.unlink, debt_path)

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result = detector.main([
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--since",
                "2026-11-29T10:57:57Z",
                "--baseline",
                baseline_path,
                "--debt",
                debt_path,
                "--format",
                "text",
            ])

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE:", stderr.getvalue())

    def test_baseline_keeps_legacy_shrink_only_identity(self):
        baseline_finding = finding()
        baseline = [baseline_finding.as_failure()]

        # Completion time differs, but the old baseline identity deliberately
        # does not include completion time.
        later_same_legacy_finding = finding(
            completed_at="2026-12-01T12:00:00Z"
        )

        self.assertEqual(
            detector.classify_new_failures(
                baseline,
                set(),
                [later_same_legacy_finding],
            ),
            [],
        )

    def test_duplicate_baseline_identity_fails_closed(self):
        old = finding().as_failure()

        with self.assertRaises(detector.Incomplete):
            detector.classify_new_failures(
                [old, old],
                set(),
                [finding()],
            )

    def test_duplicate_observed_event_fails_closed(self):
        current = finding()

        with self.assertRaises(detector.Incomplete):
            detector.classify_new_failures(
                [],
                set(),
                [current, current],
            )

    def test_summary_counts_baselined_and_new_without_changing_contract(self):
        rows = observed_rows()
        findings = [
            finding(
                merge_sha=row["merge_sha"],
                check_name=row["check_name"],
                completed_at=row["completed_at"],
            )
            for row in rows
        ]
        debt = {
            (
                row["merge_sha"],
                row["check_name"],
                detector._debt_timestamp(
                    row["completed_at"],
                    "test completed_at",
                )[0],
            )
            for row in rows
        }

        new_failures = detector.classify_new_failures(
            [],
            debt,
            findings,
        )
        baselined_count = len(findings) - len(new_failures)

        self.assertEqual(len(findings), 62)
        self.assertEqual(baselined_count, 62)
        self.assertEqual(len(new_failures), 0)

        # Preserve the summary labels and their established order.
        summary = (
            "RED_REQUIRED_MERGES_SUMMARY "
            f"total=71 red=62 missing=9 baselined={baselined_count} "
            f"new={len(new_failures)} supersessions=35 "
            "filtered_out_of_window=19 unrecorded_inventories=0"
        )
        self.assertIn(" baselined=62 new=0 ", summary)
        self.assertLess(
            summary.index("baselined="),
            summary.index("new="),
        )

    def test_unrecorded_event_stays_new(self):
        result = detector.classify_new_failures(
            [],
            set(),
            [finding()],
        )
        self.assertEqual(len(result), 1)


if __name__ == "__main__":
    unittest.main()
