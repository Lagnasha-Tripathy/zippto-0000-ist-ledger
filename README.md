# The 00:00 IST Ledger

**Unit Economics & Experiment Readout for Zippto Night Owl**

**Repository:** https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger

## Overview

This repository will house a reproducible financial analytics platform evaluating two core questions for Zippto's midnight grocery delivery service (Night Owl):

1. Is midnight delivery economically sustainable?
2. Does free delivery create incremental demand?

## Current Status

**Stage: Initialization**

- Repository workspace created and initialized with Git on branch `main` (no commits yet).
- Project rules (`PROJECT_RULES.md`), `.gitignore`, and this `README.md` are initialized.
- **Official dataset status:** The official dataset is not yet present in this workspace.
- **Analysis status:** Analysis has not started. No data cleaning, SQL modeling, unit economics, experiment readout, dashboard development, or CFO memo drafting has been performed.

## Planned Deliverables

- Data-quality audit with before-and-after counts
- Unit economics by city and hour band
- Answers to all 12 business questions with corresponding SQL queries
- Experiment analysis with significance tests and confidence intervals
- Randomization checks and novelty-effect analysis
- Interactive dashboard with required filters and drill-down
- One-page CFO memo
- Honest AI judgment documentation
- Public GitHub repository, live dashboard, and public report

## Confirmed Business Definitions

- **Night:** `00:00` inclusive to `04:00` exclusive (IST)
- **Day:** All other times (IST)
- **Since launch:** 28 September 2026, `00:00` IST onward
- **Order scope:** Cleaned, delivered orders (accounting for zero-order store-nights where required)
- **Experiment analysis:** Must respect the original randomization unit
- **Cost methodology:** Governed by the official competition instructions and cost sheet

## Proposed Technology Stack

- Python, Pandas
- DuckDB and SQL
- Streamlit, Plotly
- SciPy, Statsmodels
- Git and GitHub

*(Dependencies are not yet installed and will only be added when required and approved.)*

## Data Handling

`data/raw/` is the designated location for all original competition files. Original files will never be modified or deleted. `data/raw/`, ZIP/archive files, local databases, virtual environments, secrets, and caches are excluded from version control via `.gitignore`. Approved derived CSV, Excel, and Parquet outputs are not globally ignored so they can be published if approved later.
