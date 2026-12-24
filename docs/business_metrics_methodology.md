# Phase 4 — Business Metrics Methodology & Official Question Mapping

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Script:** [`src/business_metrics.py`](../src/business_metrics.py)  
**Full-precision JSON output:** [`reports/business_metrics.json`](../reports/business_metrics.json)  
**Primary inputs:** Phase 2 cleaned Parquet tables in `data/cleaned/` (+ read-only verification on `data/raw/1797833337810-zippto_night_owl_v1.1/orders.csv` for Q10 and Q11)  

> **Scope note:** Phase 4 computes and validates **Q1, Q2, Q3, Q4, Q5, Q8, Q9, Q10, and Q11**. Questions **Q6, Q7** (contribution margin / unit economics) and **Q12** (experiment readout & lift) are explicitly **reserved for Phase 5** with `value: null` in JSON (no fabricated or preliminary answers).

---

## Global Official Definitions (`questions.md`)

- **Timezone:** `Asia/Kolkata` (IST, `UTC+05:30`).
- **Night:** `00:00` inclusive to `04:00` exclusive IST (`order_hour_ist ∈ {0, 1, 2, 3}`). Everything else is **Day**.
- **Since launch:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` (week 9 onward; observed span `2026-09-28` to `2026-11-22` IST = 56 days).
- **Cleaned population:** Deduplicated on `order_id`, test orders (`is_test == True`) excluded, city names standardized via canonical `stores.city`, timestamps converted to IST, `status = 'DELIVERED'` for order metrics.
- **Refund linkage:** Refunds are separate negative rows (`refund_gmv < 0`) with `-R` suffix linked 1-to-1 to their parent delivered `order_id`, attributed to the parent order's IST timestamp in primary reporting.

---

## Summary Table of All 12 Official Questions

| Q | Official Wording (`questions.md`) | Status | Primary Result (formatted; full precision in JSON) | Unit |
|---:|---|---|---|---|
| **Q1** | How many **delivered orders** are there after cleaning (all 16 weeks)? | Completed | **`316,981`** | orders |
| **Q2** | What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities. | Completed | **1. Bengaluru:** `₹32,123,771.74` · **2. Mumbai:** `₹29,164,027.49` · **3. Gurugram:** `₹17,017,372.66` · **4. Hyderabad:** `₹16,815,852.52` (Total: `₹95,121,024.41`) | INR |
| **Q3** | What **share of orders** since launch are night orders (%)? | Completed | **`16.89%`** (`29,343 / 173,726`; Day: `83.11%`) | % |
| **Q4** | What is the **average order value** (GMV) of night orders and of day orders since launch? | Completed | **Night:** `₹475.08` · **Day:** `₹575.30` (Overall: `₹558.37`) | INR |
| **Q5** | What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch? | Completed | **Night (15 min SLA):** `80.31%` · **Day (10 min SLA):** `66.58%` | % |
| **Q6** | What is the **contribution margin per order** for night and for day orders since launch (...)? | **Reserved (Phase 5)** | `null` | INR/order |
| **Q7** | Which **city** has the most negative contribution margin per night order? | **Reserved (Phase 5)** | `null` | city |
| **Q8** | What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more? | Completed | **`85.72%`** (`7,687 / 8,968`) | % |
| **Q9** | What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch? | Completed | **Night:** `2.72%` · **Day:** `1.81%` (Overall: `1.94%`) | % |
| **Q10** | How many **duplicate order rows** did you remove? | Completed | **`3,702`** total (`3,685` non-test + `17` test) | rows |
| **Q11** | How many **raw rows** have timestamps stamped in UTC? | Completed | **`102,224`** (`legacy_pos` / `Z` suffix) | rows |
| **Q12** | Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift? | **Reserved (Phase 5)** | `null` | orders/user, % |

---

## Detailed Question-by-Question Specifications

### Q1 — Total Cleaned Delivered Orders (All 16 Weeks)
- **Exact wording:** *"How many **delivered orders** are there after cleaning (all 16 weeks)?"*
- **Dataset:** `data/cleaned/delivered_orders.parquet`
- **Formula:** `COUNT(DISTINCT order_id)`
- **Date/time scope:** `2026-08-03` to `2026-11-22` IST (all 16 weeks, all hours).
- **Inclusion / exclusion:** Includes deduplicated, non-test `DELIVERED` orders only. Excludes duplicates (`3,702`), test orders (`900` unique), `CANCELLED` (`8,661`), and `REFUNDED` (`10,005`) rows.
- **Ambiguity:** None.
- **Computed value:** **`316,981` orders**.

### Q2 — Net GMV by City Since Launch (Ranked)
- **Exact wording:** *"What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities."*
- **Datasets:** `delivered_orders.parquet` left-joined 1-to-1 to `refunds.parquet` on `order_id = original_order_id`.
- **Formula:** `net_gmv = SUM(delivered.gmv) + SUM(COALESCE(refunds.refund_gmv, 0))` (equivalently `gross_gmv - SUM(ABS(refund_gmv))`, verified zero double-subtraction).
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST.
- **Inclusion / exclusion:** Cleaned `DELIVERED` orders since launch minus linked refunds; excludes discounts (GMV is before discounts per definition), `CANCELLED`, test orders, and pre-launch orders.
- **City breakdown (primary — parent-order refund attribution):**
  | Rank | City | Delivered Orders | Gross GMV (INR) | Refunded GMV (INR) | Net GMV (INR) | Refund Orders |
  |---:|---|---:|---:|---:|---:|---:|
  | 1 | Bengaluru | 58,749 | 32,768,928.70 | 645,156.96 | **32,123,771.74** | 1,918 |
  | 2 | Mumbai | 53,326 | 29,750,190.00 | 586,162.51 | **29,164,027.49** | 1,780 |
  | 3 | Gurugram | 31,009 | 17,351,666.92 | 334,294.26 | **17,017,372.66** | 1,003 |
  | 4 | Hyderabad | 30,642 | 17,133,019.82 | 317,167.30 | **16,815,852.52** | 976 |
  | — | **Total** | **173,726** | **97,003,805.44** | **1,882,781.03** | **95,121,024.41** | **5,677** |
- **Ambiguity & sensitivity (event-time refund attribution):** Using `refund_created_at_ist >= 2026-09-28 00:00 IST` captures `33` extra refunds whose parent orders were placed pre-launch (27 Sep evening). City rankings remain **identical** (`1–4`); net GMV shifts slightly lower by `₹2,871.63` to `₹3,882.99` per city (Bengaluru `₹32,119,888.75`, Mumbai `₹29,161,024.59`, Gurugram `₹17,013,914.02`, Hyderabad `₹16,812,980.89`).

### Q3 — Share of Orders Since Launch That Are Night Orders (%)
- **Exact wording:** *"What **share of orders** since launch are night orders (%)?"*
- **Dataset:** `delivered_orders.parquet`
- **Formula:** `100 × COUNT(order_id where is_since_launch AND is_night) / COUNT(order_id where is_since_launch)`
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST; Night = hours `00:00–03:59` IST.
- **Inclusion / exclusion:** Cleaned `DELIVERED` orders only (refund rows and cancelled rows are not order attempts).
- **Ambiguity:** None.
- **Computed value:** **`29,343 / 173,726 = 16.8904%`** (Day share: `144,383 / 173,726 = 83.1096%`).

### Q4 — Average Order Value (GMV) of Night vs Day Orders Since Launch
- **Exact wording:** *"What is the **average order value** (GMV) of night orders and of day orders since launch?"*
- **Dataset:** `delivered_orders.parquet`
- **Formula:** `SUM(gmv) / COUNT(order_id)` computed separately for `is_night = True` and `is_night = False`.
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST.
- **Inclusion / exclusion:** Cleaned `DELIVERED` orders, gross `gmv` **before** discounts and refunds (matches exact wording `(GMV)`).
- **Ambiguity:** None (gross GMV explicitly specified in question).
- **Computed values:**
  - **Night:** `₹13,940,154.26 / 29,343 =` **`₹475.08`** (`475.075972...`)
  - **Day:** `₹83,063,651.18 / 144,383 =` **`₹575.30`** (`575.300771...`)
  - *(Overall since launch: `₹558.37`)*

### Q5 — On-Time % for Night vs Day Orders Since Launch
- **Exact wording:** *"What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?"*
- **Dataset:** `delivered_orders.parquet`
- **Formula:** `100 × COUNT(delivered_minutes <= promised_minutes) / COUNT(order_id)`
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST.
- **Inclusion / exclusion:** Cleaned `DELIVERED` orders (`0` null `delivered_minutes` or `promised_minutes`). Note structural SLA difference: Night `promised_minutes = 15`, Day `promised_minutes = 10`.
- **Computed values (primary `<=`):**
  - **Night:** `23,566 / 29,343 =` **`80.3122%`** (`5,777` late; `2,539` at exact `15`-min boundary)
  - **Day:** `96,136 / 144,383 =` **`66.5840%`** (`48,247` late; `15,823` at exact `10`-min boundary)
- **Ambiguity & sensitivity (`<` strict):** Interpreting *"within"* strictly as `<` lowers Night to `71.6593%` and Day to `55.6250%`. Inclusive `<=` is standard SLA practice and matches Phase 2/3.

### Q6 — Contribution Margin per Order (Night vs Day) — *Reserved for Phase 5*
- **Exact wording:** *"What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?"*
- **Required datasets:** `delivered_orders.parquet`, `stores.parquet`, `cost_rider_by_hour.csv`, `cost_sheet.json` (plus `refunds.parquet` for sensitivity).
- **Planned formula (literal `cost_sheet.json` primary):** `Net revenue = 0.22 × (GMV − discount) + delivery_fee`; subtract `rider_cost_per_order` (by IST hour), `packaging_cost_per_order` (`₹7`), and `night_store_cost` (`₹2,300 × 16 night-enabled stores × 56 nights`, allocated across night orders).
- **Ambiguity for Phase 5:** Refund treatment (literal formula vs deducting 22% margin loss or 100% refunded GMV).

### Q7 — City with Most Negative Contribution Margin per Night Order — *Reserved for Phase 5*
- **Exact wording:** *"Which **city** has the most negative contribution margin per night order?"*
- **Required datasets:** Same as Q6, grouped by `city` across `is_since_launch AND is_night` (with `4` night-enabled stores × `56` nights = `224` store-nights per city).
- **Ambiguity for Phase 5:** Same refund-treatment sensitivity as Q6.

### Q8 — Night Repeat Rate
- **Exact wording:** *"What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?"*
- **Dataset:** `delivered_orders.parquet` filtered to `is_since_launch AND is_night`.
- **Formula:** `100 × COUNT(customer_id with >= 2 night orders) / COUNT(customer_id with >= 1 night order)`
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST, hours `00:00–03:59` IST.
- **Inclusion / exclusion:** Cleaned `DELIVERED` night orders only; excludes day-only orders, cancellations, and test orders.
- **Ambiguity:** None.
- **Computed value:** **`7,687 / 8,968 = 85.7159%`** (`1,281` customers placed exactly `1` night order).

### Q9 — Refund Rate (Refunded GMV as % of GMV) — Night vs Day Since Launch
- **Exact wording:** *"What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?"*
- **Datasets:** `delivered_orders.parquet` + `refunds.parquet` linked 1-to-1 on `order_id = original_order_id`.
- **Formula:** `100 × SUM(ABS(refunds.refund_gmv)) / SUM(delivered.gmv)` separately for `is_night = True` and `is_night = False`.
- **Date/time scope:** `order_created_at_ist >= 2026-09-28 00:00:00+05:30` IST (parent delivered order cohort).
- **Inclusion / exclusion:** Gross delivered GMV in denominator; absolute refunded GMV of matched refunds in numerator. Refunds are **not** added to order counts.
- **Computed values (primary — parent-order attribution):**
  - **Night:** `₹378,998.28 / ₹13,940,154.26 =` **`2.7188%`** (`1,357` refunded orders; order-count share diagnostic: `4.6246%`)
  - **Day:** `₹1,503,782.75 / ₹83,063,651.18 =` **`1.8104%`** (`4,320` refunded orders; order-count share diagnostic: `2.9920%`)
  - *(Overall since launch: `1.9409%`)*
- **Ambiguity & sensitivity (event-time refund attribution):** Because every refund is stamped **`+6.0` hours after** its parent order, using `refund_created_at_ist` shifts `2,946` evening Day refunds into Night hours (`00:00–03:59 IST`), distorting rates substantially:
  - Event-time Night: `₹517,112.52 / ₹13,940,154.26 =` **`3.7095%`** (`+0.99 pp` / `+36.4%` relative inflation!)
  - Event-time Day: `₹1,378,884.67 / ₹83,063,651.18 =` **`1.6600%`**

### Q10 — Duplicate Order Rows Removed
- **Exact wording:** *"How many **duplicate order rows** did you remove?"*
- **Dataset:** Raw `orders.csv` (`340,249` rows), verified against Phase 2 `cleaning_audit.json`.
- **Formula:** `COUNT(*) - COUNT(DISTINCT order_id)` on raw `orders.csv` (with deterministic dedup keeping 1 row per `order_id`).
- **Date/time scope:** All 16 weeks (raw dataset).
- **Computed values:**
  - **Primary (total duplicate `order_id` rows removed):** **`3,702`** (`3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED`)
  - **Non-test duplicate `order_id` rows:** **`3,685`**
  - **Test duplicate `order_id` rows:** **`17`**
  - **Exact full-row duplicates (subset across all 15 cols):** **`1,133`**
  - **Cross-format / city-variant duplicates:** **`2,569`**
- **Ambiguity:** Whether the official rubric expects **`3,702`** (all raw duplicate `order_id` rows) or **`3,685`** (excluding `17` duplicate test rows). Both are explicitly reported.

### Q11 — Raw Rows with Timestamps Stamped in UTC
- **Exact wording:** *"How many **raw rows** have timestamps stamped in UTC?"*
- **Dataset:** Raw `orders.csv` (`340,249` rows), read-only.
- **Formula:** `COUNT(*)` where `created_at` ends with `'Z'` (verified 1-to-1 match with `source_system == 'legacy_pos'`).
- **Date/time scope:** All 16 weeks, **raw** rows (explicitly includes duplicates, cancelled, refunded, and test rows).
- **Ambiguity:** None.
- **Computed value:** **`102,224` rows** (`96,584` `DELIVERED`, `2,996` `REFUNDED`, `2,644` `CANCELLED`; includes `254` test rows). Remaining `238,025` rows are `app` IST rows.

### Q12 — Experiment Lift (Night Orders per Assigned User) — *Reserved for Phase 5*
- **Exact wording:** *"Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?"*
- **Required datasets:** `customers_experiment.parquet` (`42,000` assigned users preserved, incl. zero-order users) + `delivered_orders.parquet` (`is_since_launch AND is_night`).
- **Ambiguity for Phase 5:** Report unadjusted ITT as primary alongside covariate-adjusted sensitivity checks (given the modest `pre_launch_active_pct` and `signup_tenure_days` baseline differences identified in Phase 3).

---

## Automated Validation Checks (`15 / 15` Passed)

- `raw_orders_unchanged_sha256`
- `reconciles_q1_with_phase2_and_phase3`
- `reconciles_q3_counts_with_phase3`
- `reconciles_q10_with_phase2` (including `exact_full_row_duplicates == 1,133`)
- `reconciles_q11_with_phase2`
- `reconciles_assigned_users_preserved` (`42,000`)
- `ist_boundaries_exact`
- `question_date_ranges_exact`
- `no_duplicate_order_or_refund_ids`
- `refund_attribution_exact_no_double_subtraction`
- `city_totals_reconcile_with_overall`
- `night_plus_day_reconcile_overall`
- `q8_denominator_matches_phase3_buckets`
- `no_missing_or_invalid_metric_values`
- `reserved_questions_have_null_value`
