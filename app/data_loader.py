"""Read-only cached loader for verified Phase 3-5 JSON outputs.

Reads exclusively from committed summary JSON files under reports/.
Never reads raw data, never silently recalculates official metrics,
and raises explicit errors if required files or keys are missing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "reports"

REQUIRED_FILES = {
    "business_metrics": REPORTS_DIR / "business_metrics.json",
    "unit_economics": REPORTS_DIR / "unit_economics.json",
    "experiment_results": REPORTS_DIR / "experiment_results.json",
    "eda_metrics": REPORTS_DIR / "eda_metrics.json",
}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required verified report file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_verified_reports() -> dict[str, dict[str, Any]]:
    data = {name: _read_json(path) for name, path in REQUIRED_FILES.items()}

    # Validate top-level contracts & check that validations passed
    bm = data["business_metrics"]
    ue = data["unit_economics"]
    ex = data["experiment_results"]
    ed = data["eda_metrics"]

    if len(bm.get("completed_questions", [])) != 12:
        raise ValueError("business_metrics.json must contain all 12 completed questions.")
    for name, obj in [("business_metrics", bm), ("unit_economics", ue), ("experiment_results", ex), ("eda_metrics", ed)]:
        vals = obj.get("validations", {})
        if not vals or not all(vals.values()):
            failed = [k for k, v in vals.items() if not v]
            raise ValueError(f"Validation check(s) not passed in {name}.json: {failed}")

    return data
