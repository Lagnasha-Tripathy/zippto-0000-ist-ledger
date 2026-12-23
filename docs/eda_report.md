# Phase 3 — Exploratory Data Analysis (EDA) Report

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Script:** [`src/eda.py`](../src/eda.py)  
**Machine-readable metrics:** [`reports/eda_metrics.json`](../reports/eda_metrics.json)  
**Charts directory:** [`reports/figures/`](../reports/figures/)  
**Input data:** Phase 2 cleaned Parquet tables in `data/cleaned/` (reproduced from `data/raw/1797833337810-zippto_night_owl_v1.1/`; raw data untouched, Phase 2 cleaning logic unchanged)  

> **Scope guardrail:** Phase 3 is strictly exploratory. It **does not** finalize the 12 official competition answers, **does not** calculate contribution margins or unit economics, and **does not** calculate causal experiment lift or treatment-effect conclusions. Those belong to later phases after open business definitions are confirmed.

---

## Executive Summary of Key Exploratory Findings

1. **Clean, complete 16-week window in IST:** `316,981` delivered orders span exactly `112` calendar days (`2026-08-03` to `2026-11-22` IST), split cleanly into `56` pre-launch days (`143,255` delivered orders) and `56` post-launch days (`173,726` delivered orders: `144,383` Day + `29,343` Night).
2. **Sharp launch step-up, mild post-launch Night fade, and a 2-hour dark gap:** Daytime demand is flat across all 16 weeks (~`2,558` pre-launch vs `2,578` post-launch orders/day). Night Owl adds ~`524` delivered orders/night from `2026-09-28` onward, peaking in launch **Week 9 (`3,946` orders)** and easing to **`3,538` orders in Week 16 (−10.3% vs Week 9)**. **Zero orders** exist in hours `04:00–05:59 IST`.
3. **Strong city scale divergence per store-night:** All `896` night-enabled store-nights (`16` stores × `56` nights) have active orders (`0` zero-order store-nights; `min = 10`, `median = 31`, `max = 66`), but **Bengaluru (`44.96`/store-night)** and **Mumbai (`40.06`/store-night)** run near **2× the night volume per store** of **Gurugram (`23.39`)** and **Hyderabad (`22.59`)**.
4. **Night baskets are systematically smaller than Day baskets:** Post-launch Night GMV (`mean ₹475.08`, `median ₹429.37`) sits roughly **₹100 below** post-launch Day GMV (`mean ₹575.30`, `median ₹519.79`) across the entire distribution (`p05` to `p99`), and `mean_gmv` is nearly identical across all 4 cities.
5. **Material operational differences between Night and Day:**
   - **Cancellations:** Night attempts show `4.10%` cancelled (`1,253 / 30,596`) vs `2.49%` post-launch Day (`3,684 / 148,067`) and `2.53%` pre-launch Day (`3,724 / 146,979`).
   - **Delivery speed vs promise:** Night orders take longer in absolute minutes (`mean 12.51 min`, `p90 17.0 min`) than Day orders (`mean 9.12 min`, `p90 14.0 min`), **yet** Night operates under a `15`-minute promise while Day operates under a `10`-minute promise (`5,777` late Night orders vs `48,247` late post-launch Day orders).
   - **Refund timing artifact:** Every refund event occurs exactly `6.0` hours after its parent delivered order, reclassifying `2,946` refund rows from event-time Night to order-time **Day**, `1,357` from event-time Day to order-time **Night**, and `33` from post-launch event time to **pre-launch**.
6. **Experiment randomization looks well-behaved on volume/city/SRM, with two subtle pre-launch signals to inspect in Phase 5:**
   - **SRM check:** `free_delivery` `21,098` (`50.23%`) vs `control` `20,902` (`49.77%`), `χ² = 0.9147`, `p = 0.3389` (no SRM).
   - **Treatment fee compliance:** Post-launch Night shows `100%` `₹0` fee for `free_delivery` (`15,754`) and `100%` `₹25` fee for `control` (`13,589`); post-launch Day shows `100%` `₹15` fee for both groups.
   - **Pre-launch baseline flag:** Mean pre-launch orders/user (`3.4076` vs `3.4141`, `p = 0.8257`), mean pre-launch GMV/user (`₹1,961.78` vs `₹1,972.91`, `p = 0.5337`), and city mix (`χ² = 2.4062`, `df = 3`, `p = 0.4925`) are balanced — **however**, `pre_launch_active_pct` (`86.82%` vs `85.77%`, `z = 3.1338`, `p = 0.0017`) and `signup_tenure_days` (`253.62` vs `256.57` days, `t = −2.618`, `p = 0.0088`) differ modestly and should be checked via covariate adjustment / sensitivity tests in Phase 5.

---

## A. Dataset Overview

| Table / Segment | Record Count | Notes |
|---|---:|---|
| `delivered_orders.parquet` | **316,981** | Pre-launch: `143,255`; Post-launch: `173,726` (`144,383` Day + `29,343` Night) |
| `cancelled_orders.parquet` | **8,661** | Pre-launch: `3,724`; Post-launch: `4,937` (`3,684` Day + `1,253` Night) |
| `refunds.parquet` | **10,005** | Attributed by parent order: Pre-launch `4,328`; Post-launch `5,677` (`4,320` Day + `1,357` Night) |
| `customers_experiment.parquet` | **42,000** | All assigned customers preserved (`free_delivery`: `21,098`; `control`: `20,902`) |
| `stores.parquet` | **28** | `16` night-enabled + `12` day-only (`4` + `3` per city) |
| `riders.parquet` | **240** | `60` riders per city |

- **Date span (IST):** `2026-08-03` to `2026-11-22` (`112` days = `16` full Mon–Sun weeks).
- **Pre-launch window:** `2026-08-03` to `2026-09-27` (`56` days, Weeks 1–8).
- **Post-launch window:** `2026-09-28` to `2026-11-22` (`56` days, Weeks 9–16).
- **Delivered `source_system`:** `app` `222,378`, `legacy_pos` `94,603`.
- **Delivered `promo_code`:** `NONE` `259,991` (null), `SAVE15` `51,673`, `NIGHT15` `5,317`.
- **Delivered `delivery_fee`:** `₹0.00`: `15,754`, `₹15.00`: `287,638`, `₹25.00`: `13,589`.
- **Missing values (cleaned tables):**
  - `delivered_orders`: only `promo_code` (`259,991` nulls = no promo used).
  - `cancelled_orders`: `promo_code` (`7,079` nulls) and `delivered_minutes` (`8,661` nulls = not delivered).
  - `refunds`: `promo_code` (`10,005` nulls = refund rows do not record promo codes).

---

## B. Temporal Analysis

![Daily Delivered Order Volume](../reports/figures/01_daily_order_trend.svg)

- **Daily volume range:** `2,463` to `3,277` delivered orders/day across all 16 weeks.
- **Pre- vs Post-launch daily averages:**
  - Pre-launch total (all Day): **`2,558.12`** orders/day.
  - Post-launch total: **`3,102.25`** orders/day (**`2,578.27`** Day + **`523.98`** Night).
  - Daytime demand barely shifted (`+20.15` orders/day, `+0.79%`), suggesting Night Owl primarily added late-night demand rather than visibly cannibalizing aggregate daytime volume (note: causal cannibalization cannot be inferred from aggregate means alone).

![Weekly Delivered Orders: Night Owl vs Daytime](../reports/figures/04_weekly_night_vs_day.svg)

| Week | Week Start (IST) | Total | Day | Night | Gross GMV (INR) |
|---:|---|---:|---:|---:|---:|
| 1–8 (avg) | `2026-08-03`–`2026-09-21` | 17,906.9 | 17,906.9 | 0 | 10,328,425.10 |
| 9 (launch) | `2026-09-28` | 21,954 | 18,008 | **3,946** | 12,243,752.16 |
| 10 | `2026-10-05` | 21,909 | 18,143 | 3,766 | 12,242,259.73 |
| 11 | `2026-10-12` | 21,968 | 18,177 | 3,791 | 12,227,993.53 |
| 12 | `2026-10-19` | 21,657 | 18,097 | 3,560 | 12,101,153.49 |
| 13 | `2026-10-26` | 21,422 | 17,884 | 3,538 | 11,949,647.08 |
| 14 | `2026-11-02` | 21,794 | 18,157 | 3,637 | 12,142,107.49 |
| 15 | `2026-11-09` | 21,548 | 17,981 | 3,567 | 12,084,413.90 |
| 16 | `2026-11-16` | 21,474 | 17,936 | **3,538** | 12,012,478.06 |

- **Novelty hint:** Night orders declined from `3,946` in Week 9 to `3,538`–`3,637` in Weeks 12–16 (**`−10.3%`** Week 9→16). Detailed novelty analysis by experiment group is deferred to Phase 5.

![Hourly Delivered Order Demand — Post-Launch (IST)](../reports/figures/02_hourly_demand_ist.svg)

- **Hourly pattern (IST):**
  - Peak evening window: `19:00` (`13,255` post-launch orders) and `20:00` (`13,008`).
  - Secondary lunch peak: `11:00` (`8,763`) and `12:00` (`8,742`).
  - Night Owl tapers steeply after midnight: `00:00` (`12,281`) → `01:00` (`8,796`) → `02:00` (`5,303`) → `03:00` (`2,963`).
  - **Zero-order hours:** `04:00` and `05:00` IST (`0` orders across all 16 weeks).
  - Mean GMV by hour is flat within each band: `₹473.46–₹477.45` across hours `00–03` vs `₹569.06–₹581.49` across hours `06–23`.
- **Weekday vs Weekend (daily averages):**
  - Pre-launch: weekday `2,562.68` (`40` days) vs weekend `2,546.75` (`16` days).
  - Post-launch Day: weekday `2,566.85` vs weekend `2,606.81`.
  - Post-launch Night: weekday **`524.20`** vs weekend **`523.44`** (essentially flat — no weekend surge).

---

## C. City and Store Analysis

![City-Wise Delivered Order Volume — Post-Launch (IST)](../reports/figures/03_city_order_volume.svg)

| City | Post-Launch Total | Post-Launch Day | Post-Launch Night | GMV Mean (Post) | GMV Median (Post) | Store-Nights | Zero-Order Store-Nights | Mean Orders / Store-Night (Min–Max) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Bengaluru | 58,749 | 48,679 | 10,070 | ₹557.78 | ₹504.20 | 224 | 0 | **44.96** (24–66) |
| Mumbai | 53,326 | 44,353 | 8,973 | ₹557.89 | ₹502.10 | 224 | 0 | **40.06** (21–61) |
| Gurugram | 31,009 | 25,770 | 5,239 | ₹559.57 | ₹505.77 | 224 | 0 | **23.39** (10–35) |
| Hyderabad | 30,642 | 25,581 | 5,061 | ₹559.14 | ₹504.11 | 224 | 0 | **22.59** (12–34) |

*(Note: Table shows exploratory delivered volume and gross order-value distributions only — **not** Q2 net GMV ranking.)*

- **Store-level demand variation:** Across all `28` stores (7 per city: 4 night-enabled, 3 day-only):
  - Within each city and `night_enabled` tier, store volumes are remarkably uniform (e.g., Bengaluru night-enabled stores span `9,451–9,562` post-launch orders; day-only span `6,892–7,007`).
  - Night-enabled stores show slightly lower all-period `mean_gmv` (~`₹558–₹563`) than day-only stores (~`₹573–₹582`), reflecting mix shift from smaller Night Owl baskets — **no anomalous outlier store** was identified.
  - Across all `896` night-enabled store-nights (`16 × 56`), **`0` store-nights recorded zero orders** (`p25 = 23`, `median = 31`, `mean = 32.75`, `p75 = 42`, `max = 66`).

---

## D. Customer Behaviour

- **Active delivered-order customers:**
  - All 16 weeks: **`40,334`** unique customers (`1,666` of `42,000` assigned customers placed zero delivered orders).
  - Post-launch (8 weeks): **`37,580`** unique customers (`4,420` placed zero delivered orders post-launch).
- **Post-launch customer segment overlap (42,000 total):**
  - Day-only customers: **`28,612`** (`68.12%`)
  - Both Day & Night customers: **`7,740`** (`18.43%`)
  - Night-only customers: **`1,228`** (`2.92%`)
  - Zero delivered orders post-launch: **`4,420`** (`10.52%`)
  - Total customers with ≥1 Night delivered order: **`8,968`** (`21.35%` of all assigned users).
- **Order frequency distribution (all 16 weeks, active customers):**
  - `min = 1`, `p25 = 4`, `median = 7`, `mean = 7.86`, `p75 = 11`, `p90 = 15`, `max = 52`.
  - Buckets: `1`: `2,723` | `2`: `3,286` | `3–5`: `10,594` | `6–10`: `13,357` | `11–20`: `8,948` | `21+`: `1,426`.
- **Post-launch Night order frequency buckets** (`8,968` active night customers — exploratory distribution only; Q8 answer not finalized here):
  - `1`: `1,281` | `2`: `2,056` | `3`: `2,060` | `4–5`: `2,646` | `6–10`: `918` | `11+`: `7`.

---

## E. Order Value (GMV) Analysis

![Order Value (GMV) Distribution — Post-Launch Day vs Night Owl](../reports/figures/05_gmv_distribution.svg)

| Segment | n | Mean (INR) | Std | Min | P01 | P05 | P25 | Median | P75 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All 16 Weeks | 316,981 | ₹566.69 | ₹271.29 | ₹53.51 | ₹177.44 | ₹242.38 | ₹376.34 | ₹511.17 | ₹694.10 | ₹1,078.96 | ₹1,472.09 | ₹4,088.40 |
| Pre-Launch Day | 143,255 | ₹576.79 | ₹275.11 | ₹73.73 | ₹181.86 | ₹247.95 | ₹383.64 | ₹520.60 | ₹705.66 | ₹1,094.47 | ₹1,499.26 | ₹4,088.40 |
| Post-Launch Day | 144,383 | ₹575.30 | ₹272.45 | ₹74.60 | ₹182.09 | ₹248.10 | ₹383.89 | ₹519.79 | ₹703.98 | ₹1,091.42 | ₹1,478.10 | ₹3,625.27 |
| Post-Launch Night | 29,343 | **₹475.08** | ₹225.95 | ₹53.51 | ₹150.21 | ₹205.79 | ₹315.94 | **₹429.37** | ₹581.78 | ₹902.12 | ₹1,231.40 | ₹3,368.80 |

- **Right-skewed distribution:** Mean exceeds median by ~`₹46`–`₹56` across every segment.
- **City-level uniformity:** Mean GMV varies by `< ₹2.50` across all 4 cities (both post-launch and all-16-week views), indicating basket differences are driven by **time band (Day vs Night)** rather than geography.
- **Outliers retained (not trimmed):** `3,170` orders exceed `p99` (`₹1,472.09`), `430` orders are `≥ ₹2,000`, and `3,168` orders fall below `p01` (`₹177.44`). No extreme orders appear corrupted (min `₹53.51`, max `₹4,088.40`).
- **Discounts:** `56,990` delivered orders (`17.98%`) carry a discount; max discount is `₹75.00` and max discount share is `15.0%` of GMV.

---

## F. Operational Analysis

![Operational Patterns: Cancellations & Refund Timestamp Shift](../reports/figures/06_refund_cancellation_patterns.svg)

### Cancellations (relative to attempts = delivered + cancelled)
| Segment | Cancelled | Delivered | Attempts | Cancel % of Attempts |
|---|---:|---:|---:|---:|
| Pre-Launch Day | 3,724 | 143,255 | 146,979 | 2.53% |
| Post-Launch Day | 3,684 | 144,383 | 148,067 | 2.49% |
| Post-Launch Night | 1,253 | 29,343 | 30,596 | **4.10%** |

### Refunds (original-order cohort attribution)
- Cohort counts: Pre-launch Day `4,328`, Post-launch Day `4,320`, Post-launch Night `1,357` (total `10,005`).
- Refund share of parent order GMV (`|refund_gmv| / orig_gmv`): `min 0.20`, `p25 0.40`, `median 0.60`, `p75 0.80`, `p95 0.96`, `max 1.00`.
- **Critical `+6.0h` refund lag impact (visualized above right):** Attributing refunds by event timestamp instead of parent order timestamp shifts `2,946` Day-order refunds into Night hours (`00:00–03:59 IST`), `1,357` Night-order refunds into Day hours (`06:00–09:59 IST`), and `33` pre-launch refunds across the launch boundary.

### Delivery Timeliness (exploratory; Q5 answer not finalized here)
| Segment | n | Promised Min | Mean Delivered Min | Median Min | P90 Min | Max Min | Mean Delay vs Promise | Late Count | On-Time Count |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pre-Launch Day | 143,255 | 10 | 9.12 | 9.0 | 13.0 | 25.0 | −0.88 | 47,971 | 95,284 |
| Post-Launch Day | 144,383 | 10 | 9.12 | 9.0 | 14.0 | 25.0 | −0.88 | 48,247 | 96,136 |
| Post-Launch Night | 29,343 | **15** | **12.51** | 13.0 | 17.0 | 27.0 | −2.49 | 5,777 | 23,566 |

- **Key operational insight:** Night orders are **~`3.4` minutes slower in raw delivery time**, yet meet SLA far more often solely because the Night SLA target (`15` min) is `50%` longer than the Day target (`10` min). City-level mean delivery minutes are virtually identical (`9.10–9.15` Day; `12.50–12.56` Night).

---

## G. Experiment Exploration (Randomization & Balance — No Causal Lift Yet)

![Experiment Randomization & Balance Exploration](../reports/figures/07_experiment_group_overview.svg)

- **Assigned customers (`n = 42,000`, assigned `2026-09-28`):**
  - `control`: **`20,902`** (`49.77%`)
  - `free_delivery`: **`21,098`** (`50.23%`)
  - **SRM check (vs 50/50):** `χ² = 0.9147`, **`p = 0.3389`** → no evidence of sample ratio mismatch.
- **Pre-launch covariate balance checks (descriptive randomization diagnostics):**

| Pre-Launch Covariate | `control` | `free_delivery` | Test Statistic | Approx. p-value | Note |
|---|---:|---:|---:|---:|---|
| City mix (`χ²`, `df = 3`) | B 34.06%, M 29.92%, G 18.17%, H 17.85% | B 34.39%, M 30.27%, G 17.67%, H 17.67% | `χ² = 2.4062` | `0.4925` (exact `df = 3`) | Balanced |
| Pre-launch orders / assigned user | `3.4141` | `3.4076` | `t = −0.2202` | `0.8257` | Balanced |
| Pre-launch GMV / assigned user | `₹1,972.91` | `₹1,961.78` | `t = −0.6223` | `0.5337` | Balanced |
| Signup tenure (days before launch) | `256.57` | `253.62` | `t = −2.6180` | **`0.0088`** | Small diff (`−2.95` days, ~1.1%) — flag for Phase 5 |
| Pre-launch active % (≥1 delivered order) | `85.77%` | `86.82%` | `z = 3.1338` | **`0.0017`** | `+1.05 pp` gap — flag for Phase 5 covariate adjustment |

- **Post-launch fee compliance (manipulation check):**
  - Night `control`: `13,589` orders — **100% `₹25.00`** delivery fee.
  - Night `free_delivery`: `15,754` orders — **100% `₹0.00`** delivery fee.
  - Day `control`: `71,512` orders — **100% `₹15.00`**; Day `free_delivery`: `72,871` orders — **100% `₹15.00`**.
- **Post-launch active users (≥1 delivered order, Day or Night):** `control`: `18,698`; `free_delivery`: `18,882`.
- *Final experiment lift (`night orders per assigned user`), confidence intervals, significance tests, and novelty-effect regression belong to Phase 5.*

---

## Metric Definitions, Limitations & Unresolved Business Definitions

### Definitions Used in EDA
- **IST timezone:** `Asia/Kolkata` (`UTC+05:30`).
- **Night Owl:** `order_hour_ist` ∈ `{0, 1, 2, 3}` (`00:00` inclusive to `04:00` exclusive IST); Day = all other hours (observed orders appear only in `06:00–23:59`).
- **Post-launch:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30`.
- **Refund attribution:** Parent delivered order timestamp (`-R` linkage), keeping refund-event timestamp for lag diagnostics.
- **Cancellation %:** `cancelled / (delivered + cancelled)`.
- **On-time rule (exploratory counts):** `delivered_minutes <= promised_minutes` on delivered orders.

### Analytical Limitations
- Visual library note: `matplotlib`, `seaborn`, `plotly`, `scipy`, and `statsmodels` are not yet installed in this Python environment. Charts were generated deterministically as crisp, validated vector SVGs (`src/eda.py`) with zero extra dependencies; large-sample normal/chi-square approximations were used for baseline balance checks only (exact `scipy`/`statsmodels` tests will be used once approved in Phase 5).
- No contribution margin, packaging cost, rider cost, or night-store fixed-cost allocations are calculated here.
- No causal claims are made regarding free delivery or Week 9–16 fade until formal Phase 5 modeling.

### Official Competition Requirements (Confirmed from Dataset Docs)
- **Eligible store-nights (`Q6–Q7`):** All **`896`** eligible night-enabled store-nights (`16` night-enabled stores × `56` nights from `2026-09-28` through `2026-11-22` inclusive) must be included in fixed-cost calculations (`0` zero-order store-nights observed).
- **Rider costs by IST hour (`cost_rider_by_hour.csv`):** Apply rider costs strictly by IST hour according to the official cost sheet (`₹58` for hours `0–3`; `₹42` for hours `4–5` and `22–23`; `₹34` for hours `6–21`) while classifying `00:00–03:59` IST as Night and all other hours as Day.

### Remaining Ambiguities & Planned Sensitivity Analyses
1. **Q10 duplicate scope:** Primary = **`3,702`** total duplicate `order_id` rows removed across raw `orders.csv` (including **`17`** test duplicates); document `3,685` non-test duplicates alongside for transparency.
2. **Q6–Q7 refund treatment:** Primary = follow the literal `cost_sheet.json` formula (`Net revenue = 22% of (GMV - discount) + delivery fee`) on delivered orders; document refund-adjusted sensitivity analysis.
3. **Q2 & Q9 refund timestamp attribution:** Primary = parent delivered order attribution (`-R` linkage); document event-time (`+6.0h` lag) sensitivity analysis.
4. **Q12 experiment estimator:** Primary = unadjusted intention-to-treat across all `42,000` assigned users; document covariate-adjusted analysis as sensitivity given the modest `pre_launch_active_pct` (`p = 0.0017`) and `signup_tenure_days` (`p = 0.0088`) baseline differences.

---

## Validation Summary (16 / 16 Checks Passed)

All automated checks in `src/eda.py` executed and passed:
- Exact reconciliation with Phase 2 audit counts (`delivered`: `316,981`, `cancelled`: `8,661`, `refunds`: `10,005`, `customers`: `42,000`).
- Zero duplicate IDs across delivered, cancelled, refund, and customer tables.
- All timestamps verified timezone-aware `Asia/Kolkata`.
- Daily, weekly, hourly, city, and store sums all equal `316,981`; post-launch Day + Night = `173,726`; experiment city crosstab = `42,000`.
- All 7 SVG charts validated as well-formed XML and verified to match underlying computed series sums.
