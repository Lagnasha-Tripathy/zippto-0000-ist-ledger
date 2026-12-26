# Honest AI Judgment & Verification Log (M7)

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl

---

## 1. Where AI Helped

- **Data reconnaissance & schema verification:** Rapidly profiled all 9 raw files (`340,249` raw `orders.csv` rows), surfaced the `−R` refund linkage pattern, the exact **`+6.0h` refund timestamp lag** across midnight/launch boundaries, `13` raw city spelling variants, and cross-system `app`/`legacy_pos` duplicate pairs.
- **Reproducible engineering:** Structured modular Python pipelines (`src/clean_data.py`, `src/eda.py`, `src/business_metrics.py`, `src/unit_economics.py`, `src/experiment_analysis.py`, `src/build_dashboard_aggregates.py`) with automated assertions at every phase.
- **Statistical & BI implementation:** Built pure-NumPy Welch t-tests, Delta-method + deterministic bootstrap (`B = 2,000`) CIs, White HC1 OLS covariate-adjusted sensitivities, cluster-robust AOV ratio variance estimators, and the 5-page Midnight Ocean Streamlit/Altair dashboard without unnecessary package bloat.
- **Documentation & executive synthesis:** Drafted structured audit reports, SQL-to-answer mappings, and the one-page CFO memo strictly anchored to computed JSON artifacts.

---

## 2. How Outputs Were Independently Verified

- **Raw-file immutability:** SHA-256 checksums captured before and after Phase 2/4/5 runs confirmed zero byte changes to `data/raw/`.
- **Automated phase gates (all passed):** Phase 2 (`17/17`), Phase 3 (`16/16`), Phase 4 (`15/15`, then `17/17` post-Phase 5 merge), Phase 5 Unit Economics (`18/18`), Phase 5 Experiment (`12/12`).
- **Independent from-scratch audit:** Phase 5 results (Q6, Q7, Q12, `−30.96%` variable CM/user decline, city rankings, refund sensitivities) were independently recalculated directly from raw CSV/JSON files without reusing `data/cleaned/` or Phase 5 code — exact match to 6 decimal places.
- **Reproducibility & deployment safety:** `app/data_loader.py` verifies validation pass flags before rendering, reads exclusively from committed aggregate files under `reports/`, and never publishes raw or order-level data.

---

## 3. Documented Real Errors Caught & Fixed During This Project

### Real Error #1 (Analytical Bug) — `usecols` Dropped Columns Before `duplicated()` Check
- **Where:** `src/business_metrics.py` (Phase 4 initial run).
- **What went wrong:** When independently checking Q10's exact full-row duplicate subset on raw `orders.csv`, the script initially loaded only 5 columns (`usecols=["order_id", "created_at", "source_system", "status", "is_test"]`) and ran `raw_orders.duplicated()`. Because differing `city` spellings were excluded, it falsely reported **`2,155`** exact full-row duplicates instead of the true **`1,133`** across all 15 columns.
- **How caught:** Cross-check against Phase 2's `cleaning_audit.json` (`1,133`) immediately flagged the discrepancy.
- **Fix:** Loaded all 15 columns of `orders.csv` and added an explicit assertion (`q10_exact_row_dups == audit_p2["duplicates"]["exact_full_row_duplicates"]`). Confirmed exact match: **`1,133`** exact full-row + **`2,569`** cross-format/city-variant = **`3,702`** total duplicates.

### Real Error #2 (Visualization Layout Defect) — SVG Legend-to-Footer Overlap
- **Where:** `src/eda.py` generating `reports/figures/06_refund_cancellation_patterns.svg` (Phase 3).
- **What went wrong:** Panel B's legend (`y=418`, `x=558..970`) sat only **8 px** above the long source footer (`y=426`, extending past `x=750`), causing visual collision.
- **How caught:** Read-only XML coordinate inspection during the Phase 3 final quality review.
- **Fix:** Increased canvas height in `src/eda.py` (`440 → 470` px) and shifted the legend left (`x=538`, `x=794`), restoring a clean **38 px** vertical gap (and similarly expanded Chart 07 `410 → 440` px).

### Real Error #3 (Interactive Chart Defect) — Alphabetical X-Axis Waterfall Sorting
- **Where:** `app/charts.py` → `chart_night_margin_bridge()` (Phase 6 initial build).
- **What went wrong:** Layered Altair connector rules (`x2`) caused Vega-Lite to override the intended bridge order and sort bars **alphabetically** (`Delivery Fee`, `Fixed Store`, `Goods Margin`, `Night CM`, ...), breaking the waterfall visual narrative.
- **How caught:** Real browser visual QA on `http://127.0.0.1:8501`.
- **Fix:** Applied explicit `scale=alt.Scale(domain=step_order)` on every layer and placed `bars` before `conn_rules`, verified both in the compiled Vega-Lite JSON spec and in the live browser at `1280×800`.

### Additional Minor Catches Resolved
- Altair 5.5 schema errors (`nested alt.condition` in `chart_city_night_cm` and unsupported `align` encoding in `chart_lift_vs_margin`) caught by automated `.to_dict()` smoke tests before shipping.
- Split `<div class="panel-card">` Streamlit tags replaced with native `st.container(border=True)` so charts sit genuinely inside themed card containers.
- Streamlit `SIGSEGV` (`exit code 139`) on macOS `arm64` initially misattributed to sandboxing — macOS `.ips` crash reports traced both sandboxed and unsandboxed crashes to a `pyarrow 25.0.0` bundled `mimalloc` bug (`GH-50471`/`GH-50428`) during short-lived worker-thread serialization (`mi_thread_init` → `mi_heap_main`). Resolved by upgrading to `pyarrow 25.0.1`, pinning `pyarrow>=25.0.1,<26` in `requirements.txt`, and verifying in a fresh Python 3.12 virtual environment (`pip check`: no broken requirements).

---

## 4. Human Judgment & Guardrails Maintained

- **Business definitions never silently guessed:** Ambiguities (Q10 `3,702` vs `3,685`, Q6/Q7 literal formula vs refund sensitivities, Q2/Q9 parent-order vs event-time attribution, Q12 unadjusted ITT vs covariate-adjusted, static `₹25` counterfactual vs demand forecast) were explicitly documented and surfaced side-by-side.
- **Contribution margin vs net profit:** Strictly avoided calling `−₹21.52/order` a "company net loss" or claiming order lift implies profitability.
