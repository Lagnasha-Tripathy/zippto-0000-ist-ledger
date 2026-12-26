# The 00:00 IST Ledger

**Unit Economics & Experiment Readout for Zippto Night Owl**

- **GitHub Repository:** https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger
- **Public PDF Report:** [reports/The_0000_IST_Ledger_Report.pdf](reports/The_0000_IST_Ledger_Report.pdf)
- **Walkthrough Prep:** [docs/walkthrough_prep.md](docs/walkthrough_prep.md)
- **SQL Answer Table:** [docs/official_queries_and_answers.md](docs/official_queries_and_answers.md)
- **Live Dashboard URL:** `<ADD_STREAMLIT_CLOUD_URL_HERE>`
- **Streamlit Entrypoint:** `app/dashboard.py`
- **Analysis Period:** `28 Sep – 22 Nov 2026 IST` (56 post-launch days) · Full ledger: `03 Aug – 22 Nov 2026 IST` (16 weeks)

---

## Key Verified Findings (Official Competition Answers, Q1–Q12)

| Q | Metric | Verified Result |
|---:|---|---|
| **Q1** | Cleaned delivered orders (all 16 weeks) | **`316,981`** |
| **Q2** | Net GMV by city since launch (ranked) | 1. **Bengaluru** `₹32,123,771.74` · 2. **Mumbai** `₹29,164,027.49` · 3. **Gurugram** `₹17,017,372.66` · 4. **Hyderabad** `₹16,815,852.52` (Total: `₹95,121,024.41`) |
| **Q3** | Night order share since launch (`00:00–03:59` IST) | **`16.89%`** (`29,343 / 173,726`) |
| **Q4** | Average Order Value (gross GMV) since launch | Night: **`₹475.08`** · Day: **`₹575.30`** |
| **Q5** | On-time % (`delivered_minutes <= promised_minutes`) | Night (`15` min SLA): **`80.31%`** · Day (`10` min SLA): **`66.58%`** |
| **Q6** | Contribution margin / order (`cost_sheet.json`) | Night: **`−₹21.52`** (`−₹631,513.43` total) · Day: **`+₹97.17`** (`+₹14,030,313.76` total) |
| **Q7** | Most negative city (Night CM / order) | **`Hyderabad` (`−₹52.14`/order)** |
| **Q8** | Night repeat rate (`≥2` orders among `≥1` buyers) | **`85.72%`** (`7,687 / 8,968`) |
| **Q9** | Refund rate (parent-order cohort, refunded GMV / GMV) | Night: **`2.72%`** · Day: **`1.81%`** |
| **Q10** | Duplicate `order_id` rows removed | **`3,702`** total (`3,685` non-test + `17` test) |
| **Q11** | Raw rows stamped in UTC (`legacy_pos` / `Z` suffix) | **`102,224`** |
| **Q12** | Experiment night orders / assigned user (ITT, `n = 42,000`) | `free_delivery`: **`0.7467`** · `control`: **`0.6501`** · **`+14.85%` lift** (Delta 95% CI: `[+9.99%, +19.72%]`, `p = 1.64 × 10⁻¹⁰`) |

### Headline Executive Takeaways
- **Night Owl does not yet cover its fixed night-store costs:** Variable contribution margin before fixed costs is `+₹48.71/order`, short of the `₹70.23/order` fixed night-store burden (`₹2,300 × 896` store-nights ÷ `29,343` orders). Current-mix break-even is **`47.22` orders/store-night** (vs **`32.75`** actual).
- **City density drives profitability:** Variable CM/order is nearly identical across all four cities (`₹47.68–₹49.65`). **Bengaluru (`−₹1.77`)** and **Mumbai (`−₹9.41`)** sit closest to break-even; **Hyderabad (`−₹52.14`)** and **Gurugram (`−₹50.65`)** carry roughly half the per-store volume.
- **Free delivery lift is transient and margin-negative:** Weekly lift decayed from **`+36.57%` (W9)** to **`−0.03%` (W16, `p = 0.9940`, NS)** while reducing 8-week night variable CM by **`−₹12.48` per assigned user (`−30.96%`, `p = 4.11 × 10⁻⁴⁸`)** under the official cost sheet (`−33.13%` / `−₹12.73` under `−22%` refund sensitivity).
- *Note:* All reported margins are **contribution margins**, not company-level net profit or loss (corporate overhead, daytime store rent, and marketing are excluded). Long-term LTV beyond Week 16 is outside the observation window.

---

## Dashboard Status & Setup

### Current Implementation Status — 6 Dashboard Pages + Floating Ask Ledger (M1–M7 + Bonus 1–3 Complete)
1. **Executive Overview:** 4 headline KPIs, CFO decision callout (answering cash burn vs habit), compact Night vs Day per-order summary chart, business health strip, and 2×2 key findings & risks brief.
2. **Unit Economics & Cities (M2, Q6, Q7):** 4 unit-economics KPIs, Night margin waterfall bridge, City × Hour-Band margin heatmap, Fixed vs Variable cost-stack chart, Orders/Store-Night vs Break-Even, interactive city drill-down, M2 & Q7 reconciliation tables.
3. **Experiment & Novelty (M4, Q12):** Conversion/frequency/AOV/W16 KPIs, W9–W16 novelty decay curve, Order Lift vs GMV vs Variable CM chart, city-level lift forest plot, 10-row randomization & fee-compliance check table, and causal caveats.
4. **Official vs Scenarios:** Official baseline vs `−22%` / `−100%` refund sensitivities and static-volume `₹25`-fee scenario (explicitly labeled **not** a demand forecast), city & overall delta visuals, and Q9 `+6.0h` event-time attribution table.
5. **Trends, Q1–Q12 & Audit (M1, M3, M5, M6, M7):** Live 4-dimension filtered explorer & drill-down (`City`, `Hour Band`, `Experiment Group`, `Weeks W9–W16` via `reports/dashboard_cube.csv`), all 12 SQL queries & verified answers ([docs/official_queries_and_answers.md](docs/official_queries_and_answers.md)), Phase 2 cleaning audit with missing-value counts, 16-week & hourly IST trends, compact CFO memo ([docs/cfo_memo.md](docs/cfo_memo.md)), and honest AI judgment log ([docs/ai_judgment.md](docs/ai_judgment.md)).
6. **Growth Intelligence & Forecast (Bonus 1 & 2):** Night-to-Day customer cohort comparison across all 42,000 customers (avoiding active-day conditioning bias) + Weeks 17–20 Night demand forecast validated with 4-fold rolling-origin time-based backtesting (`reports/bonus_analyses.json`).
- **Floating Ask Ledger Assistant (Bonus 3, every page):** Collapsed-by-default bottom-right pop-up (`app/ask_ledger.py`) providing concise, data-grounded answers with zero technical metadata clutter, auto-closing suggestions, honest handling of unavailable metrics, and session persistence across page switches.

### Run Locally
```bash
git clone https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger.git
cd zippto-0000-ist-ledger
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

The dashboard reads exclusively from committed deployment-safe summary artifacts under `reports/` (`business_metrics.json`, `unit_economics.json`, `experiment_results.json`, `eda_metrics.json`, `cleaning_audit_summary.json`, `dashboard_cube_meta.json`, `static_fee_scenarios.json`, `bonus_analyses.json`, `dashboard_cube.csv`, `margin_by_city_hour_band.csv`) and `docs/` (`cfo_memo.md`, `ai_judgment.md`, `official_queries_and_answers.md`), so it runs identically locally and on Streamlit Community Cloud **without requiring raw or cleaned datasets**.

### Reproducing the Analytical Pipelines (Optional, requires raw data in `data/raw/`)
```bash
python3 src/clean_data.py                # Phase 2: Data cleaning & audit (17/17 checks)
python3 src/eda.py                       # Phase 3: EDA & SVG charts (16/16 checks)
python3 src/business_metrics.py          # Phase 4: Q1–Q5, Q8–Q11 (17/17 checks)
python3 src/unit_economics.py            # Phase 5A: Q6–Q7 (18/18 checks)
python3 src/experiment_analysis.py       # Phase 5B: Q12 (12/12 checks)
python3 src/build_dashboard_aggregates.py # Phase 6: Deployment-safe aggregates & M1–M5 cubes
python3 src/bonus_analyses.py            # Bonus 1 & 2: Night-to-Day & 4-week forecast (6/6 checks)
python3 src/build_pdf_report.py          # Standalone 7-page public PDF report
```

---

## Repository Structure

```text
.streamlit/config.toml              # Dark Midnight Ocean Streamlit theme config
app/
├── ask_ledger.py                   # Bonus 3: Concise data-grounded Q&A lookup
├── charts.py                       # 15 unique responsive Altair chart builders
├── components.py                   # KPI cards, footer, floating widget & helpers
├── dashboard.py                    # Streamlit entrypoint (6 pages + floating Ask Ledger)
├── data_loader.py                  # Cached read-only loader for reports/ & docs/
└── theme.py                        # Palette tokens, CSS system & Altair theme
docs/
├── ai_judgment.md                  # M7: AI help, verification & real error log
├── cfo_memo.md                     # M6: One-page CFO decision memo
├── official_queries_and_answers.md # M3: All 12 official answers & SQL queries
├── walkthrough_prep.md             # Competition walkthrough talking points
└── ...                             # Inventory, cleaning audit, EDA & methodologies
reports/
├── The_0000_IST_Ledger_Report.pdf  # Standalone 7-page public competition report
├── *.json                          # Verified machine-readable outputs (cloud-ready)
├── *.csv                           # Deployment-safe aggregates (cube & M2 table)
└── figures/*.svg                   # Reproducible EDA vector figures
src/                                # Reproducible Python pipelines (Phases 2–6 + Bonus)
requirements.txt                    # Cloud deployment deps (pyarrow>=25.0.1,<26)
PROJECT_RULES.md                    # Governance & anti-hallucination rules
```

## Data Handling

Original competition files (`data/raw/`) and generated cleaned Parquet files (`data/cleaned/`), archives, local databases, virtual environments, secrets, and caches are excluded via `.gitignore`.
