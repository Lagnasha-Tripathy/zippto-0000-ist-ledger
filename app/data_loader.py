"""Read-only cached loader for verified deployment-safe reports & docs.

Reads exclusively from committed summary files under reports/ and docs/.
Never reads raw data or order-level Parquet files, and raises explicit errors
if required artifacts are missing or fail validation checks.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "reports"
DOCS_DIR = REPO_ROOT / "docs"

REQUIRED_JSONS = {
    "business_metrics": REPORTS_DIR / "business_metrics.json",
    "unit_economics": REPORTS_DIR / "unit_economics.json",
    "experiment_results": REPORTS_DIR / "experiment_results.json",
    "eda_metrics": REPORTS_DIR / "eda_metrics.json",
    "dashboard_cube_meta": REPORTS_DIR / "dashboard_cube_meta.json",
    "cleaning_audit": REPORTS_DIR / "cleaning_audit_summary.json",
    "static_fee_scenarios": REPORTS_DIR / "static_fee_scenarios.json",
    "bonus_analyses": REPORTS_DIR / "bonus_analyses.json",
}

REQUIRED_CSVS = {
    "cube": REPORTS_DIR / "dashboard_cube.csv",
    "margin_m2": REPORTS_DIR / "margin_by_city_hour_band.csv",
}

REQUIRED_DOCS = {
    "cfo_memo": DOCS_DIR / "cfo_memo.md",
    "ai_judgment": DOCS_DIR / "ai_judgment.md",
    "official_queries": DOCS_DIR / "official_queries_and_answers.md",
}


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required verified report file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_verified_reports() -> dict[str, Any]:
    data: dict[str, Any] = {name: _read_json(path) for name, path in REQUIRED_JSONS.items()}

    for name, path in REQUIRED_CSVS.items():
        if not path.exists():
            raise FileNotFoundError(f"Required aggregate CSV not found: {path}")
        data[name] = pd.read_csv(path)

    for name, path in REQUIRED_DOCS.items():
        if not path.exists():
            raise FileNotFoundError(f"Required documentation file not found: {path}")
        data[name] = path.read_text(encoding="utf-8")

    # Validate top-level contracts & check that validations passed
    if len(data["business_metrics"].get("completed_questions", [])) != 12:
        raise ValueError("business_metrics.json must contain all 12 completed questions.")
    for name in ("business_metrics", "unit_economics", "experiment_results", "eda_metrics", "bonus_analyses"):
        vals = data[name].get("validations", {})
        if not vals or not all(vals.values()):
            failed = [k for k, v in vals.items() if not v]
            raise ValueError(f"Validation check(s) not passed in {name}.json: {failed}")
    if not all(data["cleaning_audit"].get("validation_checks", {}).values()):
        raise ValueError("cleaning_audit_summary.json has failed validation check(s).")

    return data
