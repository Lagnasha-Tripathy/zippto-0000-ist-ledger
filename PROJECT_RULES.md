# Project Rules — The 00:00 IST Ledger

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl
**Repository:** `zippto-0000-ist-ledger`

## 1. Project Objective

Build a transparent, reproducible financial analytics platform evaluating whether Zippto's midnight grocery delivery service (Night Owl) is economically sustainable and whether free delivery creates incremental demand.

## 2. Mandatory Competition Deliverables

1. Data-quality audit with before-and-after counts.
2. Unit economics by city and hour band.
3. All 12 business questions with corresponding SQL queries.
4. Experiment analysis with significance tests and confidence intervals.
5. Randomization checks and novelty-effect analysis.
6. Interactive dashboard with required filters and drill-down.
7. One-page CFO memo.
8. Honest AI judgment documentation.
9. Public GitHub repository.
10. Live dashboard and public report.

Bonus features are deferred until all mandatory requirements are complete.

## 3. Anti-Hallucination & Engineering Rules

1. Never fabricate data, filenames, columns, statistics, or conclusions.
2. Inspect actual files before making assumptions.
3. Never invent dataset values.
4. Never hardcode calculated business answers.
5. Never claim a test passed without executing it.
6. Never modify or delete original dataset files.
7. Clearly distinguish verified facts from assumptions.
8. Ask for clarification whenever business definitions are ambiguous.
9. Do not introduce unnecessary dependencies or features.
10. Do not commit, push, or upload anything without explicit approval.
11. Do not access or modify unrelated project directories.
12. Explain important decisions in beginner-friendly language.
13. Complete only the currently approved stage.
14. Never claim that analysis is complete when it is not.

## 4. Confirmed Business Definitions

- **Night:** `00:00` inclusive to `04:00` exclusive, IST.
- **Day:** All other times, IST.
- **Since launch:** 28 September 2026, `00:00` IST onward.
- **Order scope:** Business questions must use cleaned, delivered orders.
- **Cost & rule source:** Follow the official competition instructions and cost sheet once provided.
- **Zero-activity coverage:** Account for zero-order store-nights where required.
- **Experiment unit:** Experiment analysis must respect the original randomization unit.

## 5. Proposed Technology Stack

Install packages only when required and approved.

- Python
- Pandas
- DuckDB and SQL
- Streamlit
- Plotly
- SciPy
- Statsmodels
- Git and GitHub

## 6. Data Location & Git Guardrails

- **Raw data location:** Place all original competition files inside `data/raw/`. Never edit or delete files in `data/raw/`.
- **Version control exclusions:** `data/raw/`, ZIP/archive files, local databases, virtual environments, secrets, and caches are excluded via `.gitignore`. Approved derived CSV, Excel, or Parquet outputs are not globally ignored so they can be published if needed later.
- **Current stage:** Initialization (awaiting official dataset, instructions, and cost sheet).
- **Approval gate:** Review proposed changes before creating/editing files, installing packages, committing, or pushing.
