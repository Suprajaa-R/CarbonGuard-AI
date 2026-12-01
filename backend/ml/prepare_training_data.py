"""Validate human-adjudicated, project-level MRV labels before classifier training.

CCN observations are scientific references for retrieval and carbon analysis; they
are not ground-truth labels for whether an MRV project is complete or contradictory.
This command deliberately refuses to manufacture labels from CCN rows or templates.

Input: backend/ml/data/mrv_labeled_projects.jsonl
Required keys per line: project_id, text, label, source_ids, annotator_id,
adjudication_reason. See backend/ml/README.md for the annotation contract.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


DATA_FILE = Path(__file__).parent / "data" / "mrv_labeled_projects.jsonl"
LABEL_NAMES = ("complete", "incomplete", "contradictory", "satellite_mismatch")
REQUIRED_FIELDS = {
    "project_id", "text", "label", "source_ids", "annotator_id", "adjudication_reason"
}


def load_and_validate(path: Path = DATA_FILE) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ValueError(
            f"No adjudicated training set found at {path}. Add human-reviewed project records; "
            "CCN rows and synthetic templates cannot be used as MRV outcome labels."
        )

    records: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    with path.open(encoding="utf-8") as stream:
        for line_no, raw in enumerate(stream, start=1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Line {line_no}: invalid JSON: {exc.msg}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Line {line_no}: each record must be a JSON object")
            missing = REQUIRED_FIELDS - record.keys()
            if missing:
                raise ValueError(f"Line {line_no}: missing fields: {', '.join(sorted(missing))}")

            project_id = str(record["project_id"]).strip()
            text = re.sub(r"\s+", " ", str(record["text"])).strip()
            label = str(record["label"]).strip().lower()
            source_ids = record["source_ids"]
            annotator_id = str(record["annotator_id"]).strip()
            reason = str(record["adjudication_reason"]).strip()
            if not project_id or len(text) < 40:
                raise ValueError(f"Line {line_no}: project_id is required and text must be at least 40 characters")
            if label not in LABEL_NAMES:
                raise ValueError(f"Line {line_no}: unsupported label '{label}'; expected {', '.join(LABEL_NAMES)}")
            if not isinstance(source_ids, list) or not source_ids or not all(str(item).strip() for item in source_ids):
                raise ValueError(f"Line {line_no}: source_ids must identify at least one reviewed source")
            if not annotator_id or not reason:
                raise ValueError(f"Line {line_no}: annotator_id and adjudication_reason are required")

            normalized = (project_id, text.casefold())
            if normalized in seen:
                raise ValueError(f"Line {line_no}: duplicate text for project {project_id}")
            seen.add(normalized)
            records.append({**record, "project_id": project_id, "text": text, "label": label})

    if not records:
        raise ValueError("The adjudicated training set is empty")

    by_label = Counter(record["label"] for record in records)
    projects_by_label: dict[str, set[str]] = defaultdict(set)
    for record in records:
        projects_by_label[record["label"]].add(record["project_id"])
    missing_classes = set(LABEL_NAMES) - by_label.keys()
    if missing_classes:
        raise ValueError(f"Training set is missing classes: {', '.join(sorted(missing_classes))}")
    too_few_projects = [name for name in LABEL_NAMES if len(projects_by_label[name]) < 5]
    if too_few_projects:
        raise ValueError(
            "At least five distinct projects per class are required for project-grouped "
            f"train/validation/test evaluation; insufficient: {', '.join(too_few_projects)}"
        )

    print(f"Validated {len(records)} human-adjudicated project records")
    for name in LABEL_NAMES:
        print(f"  {name}: {by_label[name]} records across {len(projects_by_label[name])} projects")
    return records


def main() -> None:
    load_and_validate()


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(f"[DATA BLOCKED] {exc}") from exc
