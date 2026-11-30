from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable


CLASSIFICATIONS = (
    "VERIFIED",
    "MISMATCH",
    "PATH_MISSING",
    "UNRESOLVED",
    "NON_BLOB",
    "UNCLASSIFIED",
)


@dataclass(frozen=True)
class Finding:
    manifest: str
    field: str
    classification: str
    reason: str
    declared: str
    actual: str
    path: str = ""
    object_type: str = ""
    algorithm: str = ""

    def __post_init__(self) -> None:
        algorithm = self.algorithm
        if not algorithm:
            value = self.declared.strip().lower()
            if len(value) == 64 and all(
                c in "0123456789abcdef" for c in value
            ):
                algorithm = "sha256"
            elif len(value) == 40 and all(
                c in "0123456789abcdef" for c in value
            ):
                algorithm = "git"
            elif value.isdecimal():
                algorithm = "bytes"
            else:
                algorithm = "unknown"
            object.__setattr__(self, "algorithm", algorithm)

        if (
            algorithm in {
                "sha256",
                "prompt-history-sha256",
                "prompt-history-bytes",
                "bytes",
            }
            and not self.object_type
        ):
            object.__setattr__(self, "object_type", "not_queried")

    def render_body(self) -> str:
        parts = [
            f"manifest={self.manifest}",
            f"field={self.field}",
            f"classification={self.classification}",
            f"reason={self.reason}",
            f"declared={self.declared}",
            f"actual={self.actual}",
        ]

        if self.algorithm:
            parts.append(f"algorithm={self.algorithm}")

        if self.path:
            parts.append(f"path={self.path}")

        if self.object_type:
            parts.append(f"object_type={self.object_type}")

        return " ".join(parts)

    def render(self) -> str:
        return f"{self.classification} {self.render_body()}"

    def render_line(self) -> str:
        if self.classification == "UNRESOLVED":
            return "INCOMPLETE UNRESOLVED(" + self.render_body() + ")"

        return self.render()

    def failure_key(self) -> tuple:
        return (
            self.classification,
            self.manifest,
            self.field,
            self.path,
            self.reason,
        )


@dataclass
class Tally:
    verified: int = 0
    mismatch: int = 0
    path_missing: int = 0
    unresolved: int = 0
    non_blob: int = 0
    unclassified: int = 0
    ledger_violations: int = 0

    def add(self, finding: Finding) -> None:
        classification = finding.classification

        counters = {
            "VERIFIED": "verified",
            "MISMATCH": "mismatch",
            "PATH_MISSING": "path_missing",
            "UNRESOLVED": "unresolved",
            "NON_BLOB": "non_blob",
            "UNCLASSIFIED": "unclassified",
        }

        attribute = counters.get(classification)

        if attribute is None:
            self.unclassified += 1
        else:
            setattr(self, attribute, getattr(self, attribute) + 1)

    @property
    def candidate_instances(self) -> int:
        return (
            self.verified
            + self.mismatch
            + self.path_missing
            + self.unresolved
            + self.non_blob
            + self.unclassified
        )

    def conservation(self) -> str:
        total = self.candidate_instances

        return (
            f"conservation_classifications={total}="
            f"{self.verified}+"
            f"{self.mismatch}+"
            f"{self.path_missing}+"
            f"{self.unresolved}+"
            f"{self.non_blob}+"
            f"{self.unclassified}"
        )

    def summary_fields(self) -> list[str]:
        return [
            f"candidate_instances={self.candidate_instances}",
            f"verified={self.verified}",
            f"mismatch={self.mismatch}",
            f"path_missing={self.path_missing}",
            f"unresolved={self.unresolved}",
            f"non_blob={self.non_blob}",
            f"unclassified={self.unclassified}",
        ]


@dataclass
class Integrity:
    silent: int = 0
    unclassified: int = 0
    duplicate_classifications: int = 0
    duplicate_occurrence_ids: int = 0
    _occurrence_counts: Counter[tuple[str, str, str]] = field(
        default_factory=Counter,
        repr=False,
        compare=False,
    )

    def add_occurrence(
        self,
        manifest: str,
        field: str,
        algorithm: str,
    ) -> None:
        identity = (manifest, field, algorithm)
        self._occurrence_counts[identity] += 1

        if self._occurrence_counts[identity] > 1:
            self.duplicate_occurrence_ids += 1

    def summary_fields(self) -> list[str]:
        return [
            f"silent={self.silent}",
            f"unclassified={self.unclassified}",
            f"duplicate_classifications={self.duplicate_classifications}",
            f"duplicate_occurrence_ids={self.duplicate_occurrence_ids}",
        ]


def check_occurrence_identity(findings: Iterable[Finding]) -> list[str]:
    counts: Counter[tuple[str, str, str]] = Counter()

    for finding in findings:
        identity = (
            finding.manifest,
            finding.field,
            finding.algorithm,
        )
        counts[identity] += 1

    duplicates = sorted(
        identity
        for identity, count in counts.items()
        if count > 1
    )

    return [
        "duplicate occurrence identity: "
        f"manifest={manifest} field={field} algorithm={algorithm}"
        for manifest, field, algorithm in duplicates
    ]


def is_unresolved_line(line: str) -> bool:
    return line.startswith("INCOMPLETE UNRESOLVED(")
