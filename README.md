# The 00:00 IST Ledger

**Unit Economics & Experiment Readout for Zippto Night Owl**

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20Cloud-29C5CF?style=for-the-badge)](https://zippto-0000-ist-ledger-9udhsv7romc3ltum9mxzbz.streamlit.app/)
[![GitHub Repository](https://img.shields.io/badge/GitHub-Repository-0B303D?style=for-the-badge)](https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger)
[![PDF Report](https://img.shields.io/badge/Public%20Report-7--Page%20PDF-E8BC83?style=for-the-badge)](reports/The_0000_IST_Ledger_Report.pdf)

> **Live Interactive Dashboard:** https://zippto-0000-ist-ledger-9udhsv7romc3ltum9mxzbz.streamlit.app/  
> **GitHub Repository:** https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger  
> **Analysis Period:** `28 Sep – 22 Nov 2026 IST` (56 post-launch days, W9–W16) · **Full Ledger:** `03 Aug – 22 Nov 2026 IST` (16 weeks, W1–W16)  
> **Night Owl Window:** `00:00` inclusive to `04:00` exclusive IST (`00:00–03:59 IST`) · **Streamlit Entrypoint:** `app/dashboard.py`

---

## Quick Submission Links

| Deliverable | Link |
|---|---|
| **Live Streamlit Dashboard** | [zippto-0000-ist-ledger-9udhsv7romc3ltum9mxzbz.streamlit.app](https://zippto-0000-ist-ledger-9udhsv7romc3ltum9mxzbz.streamlit.app/) |
| **Public PDF Report (7 Pages)** | [reports/The_0000_IST_Ledger_Report.pdf](reports/The_0000_IST_Ledger_Report.pdf) |
| **All 12 SQL Queries & Answers (`M3`)** | [docs/official_queries_and_answers.md](docs/official_queries_and_answers.md) |
| **One-Page CFO Decision Memo (`M6`)** | [docs/cfo_memo.md](docs/cfo_memo.md) |
| **AI Judgment & Error Log (`M7`)** | [docs/ai_judgment.md](docs/ai_judgment.md) |
| **Walkthrough Prep Guide** | [docs/walkthrough_prep.md](docs/walkthrough_prep.md) |
| **Data-Quality Audit (`M1`)** | [docs/cleaning_audit.md](docs/cleaning_audit.md) |
| **Unit Economics Methodology (`M2`)** | [docs/unit_economics_methodology.md](docs/unit_economics_methodology.md) |
| **Experiment Methodology (`M4`)** | [docs/experiment_methodology.md](docs/experiment_methodology.md) |

---

## 1. Introduction & Business Problem

Zippto launched **Night Owl**—midnight grocery delivery operating `00:00–03:59 IST` across 16 night-enabled dark stores (4 per city in Bengaluru, Mumbai, Gurugram, and Hyderabad, out of 28 total stores)—on **28 September 2026 IST**, paired with a randomized free-delivery experiment across **42,000** assigned customers (`21,098` `free_delivery`, `20,902` `control`).

**The core executive conflict:**
- **CFO view (cash burn):** Are midnight orders actually covering elevated night rider wages (`₹58`/order vs `₹34` Day Core) and fixed dark-store shift costs (`₹2,300`/store-night)?
- **Growth view (habit formation):** Does waiving the `₹25` delivery fee create durable incremental night demand, or is it merely subsidizing short-lived novelty orders?

**The 00:00 IST Ledger** provides a reproducible, audited, deployment-safe forensic analytics platform that reconciles raw operational logs, computes official unit economics under `cost_sheet.json`, answers all 12 competition questions with executable SQL, evaluates the free-delivery experiment via Intention-to-Treat (ITT), and extends the readout with all three bonus analyses—including a backtested four-week demand forecast and an embedded data-grounded assistant (**Ask Ledger**).

---

## 2. Project Objectives & Competition Requirements (`M1–M7` + Bonus `1–3`)

| Req | Requirement | Status | Primary Evidence |
|---|---|---|---|
| **M1** | Data-quality audit with before/after counts | Complete | [src/clean_data.py](src/clean_data.py), [docs/cleaning_audit.md](docs/cleaning_audit.md), [reports/cleaning_audit_summary.json](reports/cleaning_audit_summary.json) (`17/17` checks) |
| **M2** | Unit economics by city & hour band (incl. zero-order store-nights) | Complete | [src/unit_economics.py](src/unit_economics.py), [docs/unit_economics_methodology.md](docs/unit_economics_methodology.md), [reports/margin_by_city_hour_band.csv](reports/margin_by_city_hour_band.csv) (`18/18` checks) |
| **M3** | All 12 business questions with executable SQL queries | Complete | [src/business_metrics.py](src/business_metrics.py), [docs/official_queries_and_answers.md](docs/official_queries_and_answers.md), [reports/business_metrics.json](reports/business_metrics.json) (`17/17` checks) |
| **M4** | Experiment readout (ITT, balance, CIs, novelty decay) | Complete | [src/experiment_analysis.py](src/experiment_analysis.py), [docs/experiment_methodology.md](docs/experiment_methodology.md), [reports/experiment_results.json](reports/experiment_results.json) (`12/12` checks) |
| **M5** | Interactive dashboard with verified metrics & drill-down | Complete (full-dataset view) | [app/dashboard.py](app/dashboard.py), [reports/dashboard_cube.csv](reports/dashboard_cube.csv) *(see Section 5 & Limitations regarding sidebar filters)* |
| **M6** | One-page CFO memo (decision, 3 evidence points, risks) | Complete | [docs/cfo_memo.md](docs/cfo_memo.md) + Page 5 tab |
| **M7** | Honest AI judgment (help, verification, real error) | Complete | [docs/ai_judgment.md](docs/ai_judgment.md) + Page 5 tab |
| **Bonus 1** | Night-to-Day ordering behaviour cohort analysis | Complete | [src/bonus_analyses.py](src/bonus_analyses.py), Page 6 |
| **Bonus 2** | Four-week Night Owl demand forecast (W17–W20) | Complete | [src/bonus_analyses.py](src/bonus_analyses.py), [reports/bonus_analyses.json](reports/bonus_analyses.json), Page 6 |
| **Bonus 3** | **Ask Ledger** data-grounded Q&A assistant | Complete | [app/ask_ledger.py](app/ask_ledger.py), floating widget on all 6 pages |

---

## 3. End-to-End Methodology

```text
Raw Competition Files (data/raw/, read-only, SHA-256 verified)
  └─► 1. Data Inventory       → docs/dataset_inventory.md
  └─► 2. Cleaning & Audit     → src/clean_data.py (17/17 checks) → data/cleaned/ (gitignored)
  └─► 3. Exploratory Analysis → src/eda.py (16/16 checks) → docs/eda_report.md + 7 SVGs
  └─► 4. Business Metrics     → src/business_metrics.py (17/17 checks) → Q1–Q5, Q8–Q11 + SQL
  └─► 5. Unit Economics (M2)  → src/unit_economics.py (18/18 checks) → Q6, Q7, break-even
  └─► 6. Experiment ITT (M4)  → src/experiment_analysis.py (12/12 checks) → Q12, SRM, novelty
  └─► 7. Bonus Analyses       → src/bonus_analyses.py (6/6 checks) → Cohort + W17–W20 Forecast
  └─► 8. Safe Aggregates      → src/build_dashboard_aggregates.py → reports/*.json & *.csv
  └─► 9. Dashboard & PDF      → app/dashboard.py (Streamlit) + src/build_pdf_report.py (7-page PDF)
```

### Key Data Cleaning & Reconciliation Summary (`M1`)
- **Raw orders:** `340,249` rows (`336,547` unique `order_id`s); raw SHA-256 preserved unchanged.
- **Mixed UTC/IST timestamps:** `102,224` `legacy_pos` rows stamped in UTC (`Z` suffix) converted to timezone-aware `Asia/Kolkata` (IST); `238,025` app rows localized as IST.
- **Duplicates removed:** `3,702` duplicate `order_id` rows removed deterministically (`3,685` non-test + `17` test; `1,133` exact full-row duplicates), verified `0` substantive field conflicts.
- **City standardization:** `13` raw city variants (`102,359` mismatches vs store mapping; `20,665` whitespace-padded rows) mapped to canonical `stores.city` (`0` post-fix mismatches).
- **Test orders excluded:** `917` raw test rows (`900` unique test `order_id`s after deduplication) excluded from analysis and saved separately for audit.
- **Refund linkage:** `10,005` unique refund rows linked `100%` via `-R` suffix to delivered parent orders (`0` unmatched, `0` customer/store/rider/city mismatches), consistently `6.0` hours after parent order time, and attributed to parent order timestamp (`2,946` reclassified event-night → order-day, `1,357` event-day → order-night, `33` post-launch → pre-launch).
- **Post-cleaning totals:** **`316,981`** delivered orders + **`8,661`** cancelled orders + **`10,005`** refund rows = **`335,647`** clean non-test events (`336,547` incl. `900` unique test orders).
- **Experiment cohort:** All **`42,000`** assigned customers retained (including `1,598` with zero order events / `1,666` with zero delivered orders).

### Official Unit Economics Formula (`cost_sheet.json`)
- **Net Revenue per Order** = `22% × (GMV − discount) + delivery_fee`
- **Variable Costs per Order** = hourly rider cost (`₹58` for `00:00–03:59`, `₹42` for `04:00–05:59` & `22:00–23:59`, `₹34` for `06:00–21:59` IST) + `₹7.00` packaging
- **Fixed Night Store Cost** = `₹2,300` per night-enabled store per night across all **`896`** eligible store-nights (`16 × 56`, `0` zero-order store-nights) = `₹20,60,800`
- **Contribution Margin** = `Net Revenue − Rider Cost − Packaging Cost − Fixed Night Store Cost`

---

## 4. Verified Q1–Q12 Results & Executive Findings

| Q | Metric | Verified Answer |
|---:|---|---|
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **`316,981`** |
| **Q2** | Net GMV by city since launch (ranked) | 1. **Bengaluru** `₹32,123,771.74` · 2. **Mumbai** `₹29,164,027.49` · 3. **Gurugram** `₹17,017,372.66` · 4. **Hyderabad** `₹16,815,852.52` (**Total:** `₹95,121,024.41`) |
| **Q3** | Night order share since launch (`00:00–03:59 IST`) | **`16.89%`** (`29,343 / 173,726`) |
| **Q4** | Average Order Value (gross GMV) since launch | Night: **`₹475.08`** · Day: **`₹575.30`** |
| **Q5** | On-time % (`delivered_minutes <= promised_minutes`) | Night (`15` min SLA): **`80.31%`** · Day (`10` min SLA): **`66.58%`** |
| **Q6** | Contribution margin / order (`cost_sheet.json`) | Night: **`−₹21.52`** (`−₹631,513.43` total) · Day: **`+₹97.17`** (`+₹14,030,313.76` total) |
| **Q7** | Most negative city (Night CM / order) | **`Hyderabad` (`−₹52.14`/order)** |
| **Q8** | Night repeat rate (`≥2` orders among `≥1` buyers) | **`85.72%`** (`7,687 / 8,968`) |
| **Q9** | Refund rate (parent-order cohort, refunded GMV / GMV) | Night: **`2.72%`** · Day: **`1.81%`** |
| **Q10** | Duplicate raw `order_id` rows removed | **`3,702`** total (`3,685` non-test + `17` test) |
| **Q11** | Raw rows stamped in UTC (`legacy_pos` / `Z` suffix) | **`102,224`** |
| **Q12** | Night orders / assigned user (ITT, `n = 42,000`) | `free_delivery`: **`0.7467`** · `control`: **`0.6501`** · **`+14.85%` lift** (Delta 95% CI `[+9.99%, +19.72%]`, `p = 1.64 × 10⁻¹⁰`) |

### City-Level Night Unit Economics (Q7, `224` Store-Nights / City)

| Rank (Worst → Best) | City | Night Orders | Orders / SN | Variable CM / Ord | Fixed Cost / Ord | Total Night CM | CM / Ord |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | **Hyderabad** | `5,061` | `22.59` | `+₹49.65` | `₹101.80` | `−₹263,896.17` | **`−₹52.14`** |
| 2 | **Gurugram** | `5,239` | `23.39` | `+₹47.68` | `₹98.34` | `−₹265,379.95` | **`−₹50.65`** |
| 3 | **Mumbai** | `8,973` | `40.06` | `+₹48.01` | `₹57.42` | `−₹84,421.58` | **`−₹9.41`** |
| 4 | **Bengaluru** | `10,070` | `44.96` | `+₹49.39` | `₹51.16` | `−₹17,815.72` | **`−₹1.77`** |
| — | **Total (Q6)** | **`29,343`** | **`32.75`** | **`+₹48.71`** | **`₹70.23`** | **`−₹631,513.43`** | **`−₹21.52`** |

### Key Executive Takeaways
- **Fixed costs—not variable margins—drive the Night loss:** Variable CM before fixed costs is positive (`+₹48.71/order`), but fixed dark-store costs (`₹70.23/order`) push Night CM to `−₹21.52/order`. Current-mix break-even is **`47.22` orders/store-night** versus **`32.75`** actual (`−14.47` short).
- **Density separates near-profitable hubs from lagging hubs:** Per-order variable CM is nearly flat across cities (`₹47.68–₹49.65`). Bengaluru and Mumbai are close to break-even; Hyderabad and Gurugram carry ~`2×` the fixed burden per order.
- **Free delivery lift was transient and margin-negative:** Lift decayed from **`+36.57%` in W9** to **`+7.47%` in W15** (`p = 0.0619`) and **`−0.03%` in W16** (`p = 0.9940`, NS). Nearly all `+14.85%` lift came from repeat intensity (`+12.97%`, `p = 1.37 × 10⁻²⁹`), not new night buyers (`+1.67%`, `p = 0.3773`) or AOV (`+₹0.99`, `+0.21%`, `p = 0.7081`). Eight-week Night variable CM fell **`−₹12.48` per assigned user (`−30.96%`, `p = 4.11 × 10⁻⁴⁸`)**; under `−22%` refund sensitivity it fell `−₹12.73` (`−33.13%`).
- **Sensitivity separation:** Under `−22%` refund margin adjustment, Night CM worsens to **`−₹24.36/order`** (`−₹34.44/order` full-GMV stress test). A static-volume `₹25` fee scenario (**not** a demand forecast) narrows overall Night CM to **`−₹8.10/order`** (Bengaluru `+₹11.49`, Mumbai `+₹4.26`).

---

## 5. Interactive Dashboard Architecture (6 Pages + Floating Ask Ledger)

The live dashboard uses a dark **Midnight Ocean** theme (`#041C27` canvas, `#0B303D` sidebar/panels, `#164955` cards, `#29C5CF` / `#83DCE0` cyan accents, `#E8BC83` warm gold highlights, `#F0786A` negative values) with **15 unique Altair charts** and zero repeated visualizations across pages.

### Redesigned Sidebar (Full-Dataset View)
Previously deployed global sidebar slice filters were removed to ensure clean, reliable operation on Streamlit Community Cloud. Every page explicitly labels its **full available dataset** scope, and the redesigned sidebar provides:
1. **Project Branding:** Geometric Night Owl emblem, **The 00:00 IST Ledger**, subtitle **Zippto Night Owl | Business Intelligence**
2. **Page Navigation:** Styled radio selector for all 6 dashboard pages
3. **Project Overview:** Concise summary of the unit economics, ITT experiment, and forecast scope
4. **Dataset Coverage:** Dynamically loaded verified metrics (`03 Aug – 22 Nov 2026`, `28 Sep – 22 Nov 2026`, `316,981` clean orders, `173,726` post-launch orders, `29,343 / 144,383` Night/Day, `4 · 16/28 night` cities/stores, `896 (0 zero)` store-nights, `42,000 users`)
5. **Official Model · Locked:** `cost_sheet.json`, `00:00–03:59 IST`, `Active view: Full dataset`
6. **Subtle Footer:** Project identity & deployment-safety note (`Verified aggregates · Zero raw data`)

### All 6 Dashboard Pages
1. **Executive Overview:** 4 headline KPIs, CFO recommendation callout (cash burn vs habit), compact Night vs Day per-order summary chart, business health micro-strip (Q3 share, Q5 on-time SLA, Q9 refund rate), and 2×2 key findings & risks brief.
2. **Unit Economics & Cities (`M2`, `Q6`, `Q7`):** Unit-economics KPIs, Night revenue-to-CM waterfall bridge, City × Hour-Band margin heatmap, Fixed vs Variable cost-stack chart, Orders/Store-Night vs Break-Even chart, Q7 reconciliation table, M2 full table, and an **in-page City Financial Drill-Down** selector (`p2_city_drill`).
3. **Experiment & Novelty (`M4`, `Q12`):** Conversion, frequency, AOV, and W16 residual KPIs; W9–W16 weekly novelty decay chart; Order Lift vs GMV vs Variable CM chart; city-level lift forest plot; 10-row randomization, fee-compliance, and balance check table; causal interpretation & limitations.
4. **Official vs Scenarios:** Strict separation of locked official answers vs `−22%` / `−100%` refund sensitivities and static-volume `₹25`-fee counterfactuals (**explicitly labeled not a demand forecast**), overall & city delta charts, and Q9 `+6.0h` refund event-time attribution table.
5. **Trends, Q1–Q12 & Audit (`M1`, `M3`, `M5`, `M6`, `M7`):**
   - *Explorer & Drill-Down (`M5`):* Full post-launch dataset KPI summary & complete **192-row** `City × Week × Hour-Band × Group` aggregate table
   - *Q1–Q12 & SQL (`M3`):* Complete SQL queries & verified answers table
   - *Cleaning Audit (`M1`):* Raw-to-clean reconciliation, exact affected row counts incl. missing values, and check summary
   - *Demand Trends (EDA):* 16-week Night vs Day trend & hourly IST demand distribution
   - *CFO Memo (`M6`):* One-page executive memo
   - *AI Judgment (`M7`):* Honest AI contribution, verification, and documented real error log
6. **Growth Intelligence & Forecast (Bonus 1 & 2):** Night-to-Day customer cohort comparison across all `42,000` customers (selection-bias diagnostics + DiD + OLS-HC1 checks) and the W17–W20 Night Owl demand forecast with 4-fold rolling-origin backtest comparison and 80%/95% prediction intervals.

---

## 6. Bonus Analyses & Forecast Validation

### Bonus 1 — Night-to-Day Ordering Behaviour
- **Cohorts (all `42,000` customers, avoiding active-day conditioning bias):** Night buyers (`n = 8,968`, ≥1 delivered Night order in W9–W16) vs Non-night customers (`n = 33,032`, incl. `4,420` inactive).
- **Finding:** Daytime ordering is virtually identical (**`3.44` vs `3.44` orders/customer**, `+0.05%`, `p = 0.9602` NS; Day GMV `₹1,976.54` vs `₹1,978.02`, `p = 0.9458` NS). Higher total orders (`6.71` vs `3.44`, `+3.27` orders) come from Night orders stacking on top.
- **Causal caveat:** Observational self-selection only; do **not** claim Night ordering causes Day demand. Randomized Q12 daytime spillover check: `+0.95%` (`p = 0.2752`, NS).

### Bonus 2 — Four-Week Night Demand Forecast (W17–W20: `23 Nov – 20 Dec 2026 IST`)
- **Validation method:** Expanding-window rolling-origin CV (**4 weekly 7-day-ahead folds: W13–W16**) plus **14-day holdout (W15–W16)**; zero random splitting and zero future-data leakage.
- **Model selection rule:** Lowest 4-fold 7-day-ahead WAPE.

| Model | 4-Fold CV MAE (ord/day) | 4-Fold CV WAPE | 4-Fold Bias (ord/day) | 14d Holdout WAPE (W15–W16) |
|---|---:|---:|---:|---:|
| **Trailing 14-Day Mean (Selected)** | **`17.02`** | **`3.34%`** | `+4.79` | **`2.86%`** |
| Trailing 28-Day Mean | `17.87` | `3.50%` | `+12.73` | `3.37%` |
| Seasonal Naive (`t − 7d`) | `18.64` | `3.66%` | `+0.79` | `3.81%` |
| OLS Linear Trend | `22.66` | `4.44%` | `−15.14` | `4.40%` |

- **Forecast output (unchanged 50/50 policy continuity baseline):** **`14,210`** total Night orders across W17–W20 (`3,552.5`/week, `507.5`/day, **`31.72` orders/store-night**—still `15.50` below `47.22` break-even).
- **Total 4-week 95% PI:** `[13,927, 14,493]` (weekly 80% / 95% PIs widen conservatively via $\sqrt{1 + 0.25 \times h}$).

| Week | Dates (IST) | Forecast Orders | 80% PI | 95% PI | Ord / Store-Night |
|---:|---|---:|---:|---:|---:|
| **W17** | `23 Nov – 29 Nov 2026` | `3,552.5` | `[3,473.6, 3,631.4]` | `[3,431.8, 3,673.2]` | `31.72` |
| **W18** | `30 Nov – 06 Dec 2026` | `3,552.5` | `[3,464.2, 3,640.8]` | `[3,417.5, 3,687.5]` | `31.72` |
| **W19** | `07 Dec – 13 Dec 2026` | `3,552.5` | `[3,455.8, 3,649.2]` | `[3,404.6, 3,700.4]` | `31.72` |
| **W20** | `14 Dec – 20 Dec 2026` | `3,552.5` | `[3,448.1, 3,656.9]` | `[3,392.8, 3,712.2]` | `31.72` |

### Bonus 3 — Ask Ledger Floating Assistant
- Collapsed-by-default floating bottom-right pop-up present on **all 6 pages** (`app/ask_ledger.py` + `app/components.py`), positioned to clear Streamlit Cloud's bottom-right `"Manage app"` control.
- Deterministic, zero-hallucination Q&A powered strictly by committed deployment-safe aggregates under `reports/` (no API keys, no LLM hallucinations, no raw customer IDs, no technical metadata clutter).
- Features auto-collapsing suggested questions, clean conversational bubbles, honest handling when a requested metric is unavailable (e.g., distinct refund customers vs refund rate), and session persistence across page switches.

---

## 7. Final CFO Recommendation & 30-Day Action Plan

> **Decision:** **Retain Night Owl selectively, END universal free delivery at night immediately, restore the `₹25` delivery fee, and right-size Hyderabad & Gurugram night-store capacity.** Hold store expansion until existing hubs consistently clear break-even volume.

1. **Restore `₹25` night delivery fee:** Replaces universal free delivery (cuts required break-even density from `61.9` to `37.0` orders/store-night at unchanged overall Night basket/discount mix).
2. **Consolidate low-density night stores:** Pilot 2 night-enabled hubs instead of 4 per city in Hyderabad and Gurugram (cutting fixed night cost by `₹2.58L`/city per 8 weeks).
3. **Improve operational reliability:** Bring Night cancellation rate (`4.10%`) toward the Day baseline (`2.49%`) and investigate the elevated Night refund rate (`2.72%` vs `1.81%`).

---

## 8. Technology Stack & Repository Structure

**Stack:** Python `3.12` · Streamlit `1.69.0` · Altair `5.5.0` · Pandas `2.3.3` · NumPy `2.5.1` · PyArrow `>=25.0.1,<26` (pinned in [requirements.txt](requirements.txt) to avoid the `pyarrow 25.0.0` `mimalloc` crash and Pillow build failure on Linux). Analytical scripts additionally use standard Python libraries (DuckDB/SQL, SciPy, Statsmodels, and ReportLab where applicable when reproducing pipelines locally).

```text
.streamlit/
└── config.toml                         # Dark Midnight Ocean Streamlit theme config
app/
├── ask_ledger.py                       # Bonus 3: Deterministic, data-grounded Q&A lookup
├── charts.py                           # 15 unique responsive Altair chart builders
├── components.py                       # KPI cards, footer, glossary & floating Ask Ledger
├── dashboard.py                        # Streamlit entrypoint (6 pages, full-dataset view)
├── data_loader.py                      # Cached read-only loader for reports/ & docs/
└── theme.py                            # Palette tokens, CSS system & Altair theme
docs/
├── ai_judgment.md                      # M7: AI help, verification & real error log
├── business_metrics_methodology.md     # Q1–Q5, Q8–Q11 formulas & definitions
├── cfo_memo.md                         # M6: One-page CFO decision memo
├── cleaning_audit.md                   # M1: Before/after reconciliation & checks
├── dataset_inventory.md                # Read-only raw dataset schema inventory
├── eda_report.md                       # Phase 3 exploratory analysis report
├── experiment_methodology.md           # M4: ITT, SRM, balance & novelty methodology
├── official_queries_and_answers.md     # M3: All 12 official answers & executable SQL
├── unit_economics_methodology.md       # M2: Official cost_sheet.json & sensitivity specs
└── walkthrough_prep.md                 # Competition walkthrough talking points
reports/
├── The_0000_IST_Ledger_Report.pdf      # Standalone 7-page public competition PDF report
├── bonus_analyses.json                 # Bonus 1 & 2 verified results + W17–W20 forecast
├── business_metrics.json               # Verified Q1–Q12 machine-readable answers
├── cleaning_audit_summary.json         # M1 counts & 17/17 validation flags
├── dashboard_cube.csv                  # 192-row W9–W16 deployment-safe aggregate cube
├── dashboard_cube_meta.json            # Precomputed exact repeat rates & M4 supplements
├── eda_metrics.json                    # Verified temporal, city & operational metrics
├── experiment_results.json             # M4 ITT, CIs, balance, spillover & novelty JSON
├── margin_by_city_hour_band.csv        # 12-row M2 City × Hour-Band table
├── static_fee_scenarios.json           # Hypothetical ₹25-fee counterfactuals (not forecasts)
├── unit_economics.json                 # M2/Q6/Q7 official P&L & refund sensitivities
└── figures/*.svg                       # 7 reproducible EDA vector figures (01–07)
src/
├── bonus_analyses.py                   # Bonus 1 & 2 (6/6 checks)
├── build_dashboard_aggregates.py       # Safe aggregate cube & static-fee builder
├── build_pdf_report.py                 # 7-page public PDF report generator
├── clean_data.py                       # Phase 2 cleaning & validation (17/17 checks)
├── eda.py                              # Phase 3 EDA & SVGs (16/16 checks)
├── business_metrics.py                 # Phase 4 business metrics (17/17 checks)
├── experiment_analysis.py              # Phase 5B ITT experiment analysis (12/12 checks)
└── unit_economics.py                   # Phase 5A Q6/Q7 unit economics (18/18 checks)
PROJECT_RULES.md                        # Governance & anti-hallucination rules
requirements.txt                        # Pinned cloud deployment dependencies
```

---

## 9. Local Installation & Execution

### Run the Dashboard (No Raw Data Required)
```bash
git clone https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger.git
cd zippto-0000-ist-ledger
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

The dashboard loads exclusively from committed, deployment-safe aggregates under `reports/` and markdown documents under `docs/`, so it runs identically locally and on Streamlit Community Cloud **without requiring `data/raw/` or `data/cleaned/`**.

### Reproduce Analytical Pipelines (Requires Original Competition Dataset in `data/raw/`)
```bash
python3 src/clean_data.py                 # Phase 2: Data cleaning & audit (17/17 checks)
python3 src/eda.py                        # Phase 3: EDA & SVG charts (16/16 checks)
python3 src/business_metrics.py           # Phase 4: Q1–Q5, Q8–Q11 (17/17 checks)
python3 src/unit_economics.py             # Phase 5A: Q6–Q7 (18/18 checks)
python3 src/experiment_analysis.py        # Phase 5B: Q12 (12/12 checks)
python3 src/build_dashboard_aggregates.py # Phase 6: Deployment-safe aggregates & M2/M5 cubes
python3 src/bonus_analyses.py             # Bonus 1 & 2: Night-to-Day & W17–W20 forecast (6/6 checks)
python3 src/build_pdf_report.py           # Standalone 7-page public PDF report
```

---

## 10. Data Handling, Reproducibility, Assumptions & Limitations

### Data Privacy & Git Hygiene
- Original competition datasets (`data/raw/`) and generated order-level Parquet files (`data/cleaned/`), archives, virtual environments, secrets, and caches are excluded via `.gitignore`. Zero raw or customer-level records are committed to Git.
- Original raw orders file SHA-256 (`edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a`) is verified unchanged across pipelines.

### Key Assumptions & Analytical Limitations
- **Contribution margin ≠ company net profit:** All margins exclude corporate G&A, daytime dark-store rent, marketing, and unrecorded spoilage/write-offs.
- **Refund treatment:** Official Q6/Q7 answers follow `cost_sheet.json` literally; refund-adjusted sensitivities (`−22%` margin assuming goods recovery; `−100%` GMV full loss stress test) are reported separately and never mixed into official headlines.
- **Static `₹25`-fee scenarios are not demand forecasts:** They hold observed order volume constant to illustrate fee-reversal math only.
- **Short forecast history:** Only 8 post-launch weeks (`56` days) exist, with no holiday, weather, or competitor covariates; W17–W20 assumes 50/50 free-delivery policy continuity.
- **Dashboard scope note:** Interactive global sidebar filters were intentionally removed to ensure stable cloud deployment; the dashboard displays the full verified dataset with an in-page **City Financial Drill-Down** on Page 2 and the complete **192-row** aggregate table on Page 5.
- **Long-term LTV & experiment caveats:** Customer lifetime value beyond Week 16 is unobserved, and SUTVA assumes no cross-account household sharing.
