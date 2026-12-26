# The 00:00 IST Ledger

**Unit Economics & Experiment Readout for Zippto Night Owl**

- **GitHub Repository:** https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger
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

### Current Implementation Status — All 5 Pages Live (M1–M7 Complete)
1. **Executive Overview:** 4 primary KPIs, dominant Night Margin Bridge, City Night CM chart, Weekly Novelty Decay, Order Lift vs Variable CM chart, and 2×2 Executive Decision Brief.
2. **Unit Economics & Cities (M2, Q6, Q7):** Night vs Day P&L, City × Hour Band margin build-up (`margin_by_city_hour_band.csv`), Orders/Store-Night vs Break-Even, and Q7 city reconciliation table.
3. **Experiment & Novelty (M4, Q12):** Randomization & balance checks, conversion (`+1.67%`, NS), frequency (`+12.97%`), user-clustered Night AOV (`+₹0.99`, `+0.21%`, NS), variable CM/user (`−30.96%`; `−33.13%` refund-adj), W9–W16 novelty decay, OLS-HC1 sensitivity, city forest plot, and daytime spillover check.
4. **Official vs Scenarios:** Strict separation of official `cost_sheet.json` baseline vs `−22%` / `−100%` refund sensitivities, Q9 `+6.0h` event-time sensitivity, and static-volume `₹25`-fee illustration (explicitly labeled **not** a demand forecast).
5. **Trends, Q1–Q12 & Audit (M1, M3, M5, M6, M7):** Live 4-dimension filtered explorer & drill-down (`City`, `Hour Band`, `Experiment Group`, `Weeks W9–W16` via deployment-safe `reports/dashboard_cube.csv`), all 12 SQL queries & verified answers ([docs/official_queries_and_answers.md](docs/official_queries_and_answers.md)), Phase 2 cleaning audit ([reports/cleaning_audit_summary.json](reports/cleaning_audit_summary.json)), 16-week & hourly IST trends, one-page CFO memo ([docs/cfo_memo.md](docs/cfo_memo.md)), and honest AI judgment log ([docs/ai_judgment.md](docs/ai_judgment.md)).

### Run Locally
```bash
git clone https://github.com/Lagnasha-Tripathy/zippto-0000-ist-ledger.git
cd zippto-0000-ist-ledger
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

The dashboard reads exclusively from committed verified JSON files under `reports/` (`business_metrics.json`, `unit_economics.json`, `experiment_results.json`, `eda_metrics.json`), so it runs identically locally and on Streamlit Community Cloud **without requiring raw or cleaned datasets**.

### Reproducing the Analytical Pipelines (Optional, requires raw data in `data/raw/`)
```bash
python3 src/clean_data.py           # Phase 2: Data cleaning & audit (17/17 checks)
python3 src/eda.py                  # Phase 3: EDA & SVG charts (16/16 checks)
python3 src/business_metrics.py     # Phase 4: Q1–Q5, Q8–Q11 (15/15 checks)
python3 src/unit_economics.py       # Phase 5A: Q6–Q7 (18/18 checks)
python3 src/experiment_analysis.py  # Phase 5B: Q12 (12/12 checks)
```

---

## Repository Structure

```text
.streamlit/config.toml              # Dark Midnight Ocean Streamlit theme config
app/
├── dashboard.py                    # Streamlit entrypoint (Executive Overview)
├── charts.py                       # Responsive Altair chart builders
├── components.py                   # KPI cards, geometric emblem, skyline & formatters
├── data_loader.py                  # Cached read-only loader for reports/*.json
└── theme.py                        # Palette tokens, CSS system & Altair theme
docs/                               # Inventory, cleaning audit, EDA & methodologies
reports/
├── *.json                          # Verified machine-readable outputs (cloud-ready)
└── figures/*.svg                   # Reproducible EDA vector figures
src/                                # Reproducible Python pipelines (Phases 2–5)
requirements.txt                    # Minimal cloud deployment dependencies
PROJECT_RULES.md                    # Governance & anti-hallucination rules
```

## Data Handling

Original competition files (`data/raw/`) and generated cleaned Parquet files (`data/cleaned/`), archives, local databases, virtual environments, secrets, and caches are excluded via `.gitignore`.
