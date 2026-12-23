# Phase 2 — Data Cleaning & Validation Audit Report

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Pipeline script:** `src/clean_data.py`  
**Raw input directory:** `data/raw/1797833337810-zippto_night_owl_v1.1/` (read-only; SHA-256 verified unchanged)  
**Cleaned output directory:** `data/cleaned/` (excluded from Git via `.gitignore`)  
**Scope note:** This report documents cleaning steps, reconciliation counts, refund linkage validation, checks passed, and assumptions only. Final competition KPIs and analytical answers are intentionally deferred to subsequent phases.

---

## 1. Cleaning Steps Performed

1. **Raw baseline snapshot & checksums:** Computed SHA-256 hashes of all 9 raw files before reading and verified identical hashes after writing outputs. Counted raw rows, UTC rows (`legacy_pos` / `Z` suffix), duplicate rows, test orders, statuses, and raw city spellings.
2. **Timestamp standardization (`Asia/Kolkata`):**
   - `legacy_pos` (`102,224` rows): validated `100%` end with `Z`, parsed strictly as `%Y-%m-%dT%H:%M:%SZ` UTC, and converted to timezone-aware `Asia/Kolkata` (`+05:30`).
   - `app` (`238,025` rows): validated `100%` have no `Z` suffix, parsed strictly as `%Y-%m-%d %H:%M:%S`, and localized as `Asia/Kolkata` (`+05:30`).
   - Confirmed `0` parse errors.
3. **Canonical city mapping (`stores.csv`):**
   - Stripped whitespace and mapped all `13` raw city spellings to the `4` canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`), verifying `0` unmapped strings.
   - Joined `stores.csv` on `store_id` (`many_to_one`), verifying `0` unmatched `store_id`s and `0` disagreements between normalized raw city strings and canonical `stores.city`.
   - Retained `city_raw` alongside canonical `city` for full auditability.
4. **Duplicate `order_id` validation & deterministic deduplication:**
   - Verified across all `3,702` duplicate `order_id` pairs that **0 substantive fields differ** (`customer_id`, `store_id`, `rider_id`, canonical `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`).
   - Confirmed only raw formatting fields differ: `city_raw` (`1,794` pairs), `created_at_raw` (`1,547` pairs), `source_system` (`1,547` pairs).
   - Deduplicated deterministically by sorting on `order_id`, `_source_priority` (`app` before `legacy_pos`), canonical raw city match, absence of whitespace padding, `created_at_raw`, and `city_raw`, keeping the first record.
5. **Test order exclusion (no silent drops):**
   - Verified `0` non-test rows carry `customer_id == 'C_TEST_QA'` or `order_id` prefix `T`.
   - Excluded `is_test == True` rows from business tables and preserved the `900` unique deduplicated test records in `data/cleaned/excluded_test_orders.parquet`.
6. **Table separation by lifecycle status:**
   - Split cleaned non-test records into `delivered_orders.parquet`, `cancelled_orders.parquet`, and `refunds.parquet`.
   - Verified `0` unexpected statuses and `0` overlap between `delivered` and `cancelled` `order_id`s.
7. **Refund linkage (`-R` suffix) & original-order timestamp attribution:**
   - Verified `100%` of refund `order_id`s end with `-R`, derived `original_order_id`, and left-joined to `delivered_orders` (`0` unmatched).
   - Attributed `order_created_at_ist`, `order_date_ist`, `order_hour_ist`, `is_night`, and `is_since_launch` from the **original delivered order**, while retaining `refund_created_at_ist`, `refund_date_ist`, `refund_hour_ist`, `refund_event_is_night`, `refund_event_is_since_launch`, and `refund_lag_hours` for audit transparency.
   - Note: pipeline logic explicitly writes any unmatched refunds to `data/cleaned/unmatched_refunds.parquet` rather than dropping them; none occurred (`0` unmatched).
8. **Derived fields:**
   - `order_date_ist` (IST calendar date)
   - `order_hour_ist` (integer `0–23` IST)
   - `is_night` (`order_hour_ist` in `{0, 1, 2, 3}`, i.e. `00:00` inclusive to `04:00` exclusive IST)
   - `is_since_launch` (`order_created_at_ist >= 2026-09-28 00:00:00+05:30`)
   - `is_on_time` (on `delivered_orders` only: `delivered_minutes <= promised_minutes`)
9. **Experiment customer preservation:**
   - Outer-joined `customers.csv` and `experiment_assignment.csv` (`validate="1:1"`, `0` unmatched), preserving **all `42,000` assigned customers** including those with zero orders (`has_any_order_event`, `has_any_delivered_order`).
10. **Typed Parquet outputs written to `data/cleaned/`:**
    - `delivered_orders.parquet`
    - `cancelled_orders.parquet`
    - `refunds.parquet`
    - `excluded_test_orders.parquet`
    - `customers_experiment.parquet`
    - `stores.parquet`
    - `riders.parquet`
    - `cost_rider_by_hour.parquet`
    - `cleaning_audit.json`

---

## 2. Before / After Row Counts & Reconciliation

| Stage / Table | Row Count | Notes |
|---|---:|---|
| Raw `orders.csv` | **340,249** | `321,328` `DELIVERED`, `10,128` `REFUNDED`, `8,793` `CANCELLED` |
| − Duplicate `order_id` rows removed | **−3,702** | `3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED` |
| = Deduplicated orders (incl. test) | **336,547** | Exact match to unique `order_id` count |
| − Unique test orders excluded (`is_test == True`) | **−900** | `870` `DELIVERED`, `30` `CANCELLED` (saved to `excluded_test_orders.parquet`) |
| = Clean non-test order events | **335,647** | Exact reconciliation |
| → `delivered_orders.parquet` | **316,981** | Includes `29,343` night orders (all post-launch, all night-enabled stores) |
| → `cancelled_orders.parquet` | **8,661** | Separated cleanly; no `is_on_time` column |
| → `refunds.parquet` | **10,005** | 100% matched to `delivered_orders` via `-R` suffix |
| Checksum sum (`3,702 + 900 + 316,981 + 8,661 + 10,005`) | **340,249** | Matches raw `orders.csv` exactly |

### Timestamp & City Baseline Counts (Raw)
- Raw UTC rows (`source_system == 'legacy_pos'`): **`102,224`**
- Raw UTC rows (`created_at` ending in `'Z'`): **`102,224`** (1-to-1 exact match)
- Raw `app` IST rows: **`238,025`**
- Raw distinct `city` strings: **`13`** (`20,665` whitespace-padded rows; `102,359` rows differing from canonical `stores.city`)
- Delivered orders IST span: **`2026-08-03 06:00:31+05:30`** to **`2026-11-22 23:59:33+05:30`** (`112` calendar days / 16 weeks)
- Since-launch delivered IST date span: **`2026-09-28`** to **`2026-11-22`** (`56` calendar days / 8 weeks)
- Night delivered IST span: **`2026-09-28 00:00:28+05:30`** to **`2026-11-22 03:58:17+05:30`** (`0` pre-launch; `0` on day-only stores)

---

## 3. Duplicate & Test Order Breakdown

| Metric | Count | Breakdown |
|---|---:|---|
| Exact full-row duplicates (`df.duplicated()`) | **1,133** | `1,053` `DELIVERED`, `42` `REFUNDED`, `38` `CANCELLED` |
| Duplicate `order_id` rows removed | **3,702** | `3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED` |
| — Non-test duplicate `order_id` rows | **3,685** | — |
| — Test duplicate `order_id` rows | **17** | Included in `3,702` total |
| Unique duplicated `order_id`s | **3,702** | Every duplicated ID appeared exactly twice |
| Substantive conflicts across duplicate pairs | **0** | Checked across all 13 substantive columns |
| Raw `is_test == True` rows | **917** | `886` `DELIVERED`, `31` `CANCELLED`, `0` `REFUNDED` |
| Unique `is_test == True` orders excluded | **900** | `870` `DELIVERED`, `30` `CANCELLED` (`917 - 17 = 900`) |
| Non-test `C_TEST_QA` / `T`-prefix leaks | **0** | Verified clean |

---

## 4. Refund Linkage & Attribution Validation

| Check | Value |
|---|---:|
| Unique refund rows (`refunds.parquet`) | **10,005** |
| Refunds missing `-R` suffix | **0** |
| Matched to `delivered_orders` | **10,005** (100%) |
| Unmatched to `delivered_orders` | **0** |
| Overlap with `cancelled_orders` | **0** |
| Multiple refunds per `original_order_id` | **0** (strictly 1-to-1) |
| `customer_id` / `store_id` / `rider_id` / `city` mismatches | **0** each |
| Non-negative `refund_gmv` rows | **0** (all negative) |
| Refunds exceeding original order GMV (beyond `0.01`) | **0** |
| Full refunds (within `0.01` of original GMV) | **66** |
| Partial refunds | **9,939** |
| Refund lag (hours after original order) | min **`6.0`**, median **`6.0`**, max **`6.0`** |
| Reclassified: refund-event Night → original-order **Day** | **2,946** |
| Reclassified: refund-event Day → original-order **Night** | **1,357** |
| Reclassified: refund-event post-launch → original-order **pre-launch** | **33** |

---

## 5. Experiment Customers Preserved

| Metric | Count |
|---|---:|
| Total assigned customers preserved (`customers_experiment.parquet`) | **42,000** |
| — `free_delivery` | **21,098** |
| — `control` | **20,902** |
| Customers with zero order events (all 16 weeks) | **1,598** |
| Customers with zero delivered orders (all 16 weeks) | **1,666** |
| `signup_date` range | `2025-06-30` to `2026-08-03` |
| `assigned_at` unique values | `2026-09-28` |

---

## 6. Automated Validation Checks Executed (17 / 17 Passed)

Re-read all persisted Parquet files from disk and verified:
1. `raw_files_unchanged_sha256`: **PASS**
2. `row_count_reconciliation`: **PASS**
3. `primary_keys_unique`: **PASS**
4. `no_overlap_delivered_cancelled`: **PASS**
5. `all_timestamps_tz_aware_ist`: **PASS**
6. `derived_night_flag_exact`: **PASS**
7. `derived_since_launch_exact`: **PASS**
8. `delivered_is_on_time_exact_no_nulls`: **PASS**
9. `zero_test_rows_in_clean_tables`: **PASS**
10. `canonical_city_matches_stores`: **PASS**
11. `referential_integrity_clean_tables`: **PASS**
12. `all_refunds_linked_to_delivered`: **PASS**
13. `all_assigned_customers_preserved`: **PASS**
14. `night_delivered_only_night_enabled_postlaunch`: **PASS**
15. `no_negative_gmv_in_delivered_or_cancelled`: **PASS**
16. `all_refund_gmv_negative`: **PASS**
17. `no_discount_gt_gmv_in_clean_orders`: **PASS**

---

## 7. Documented Assumptions & Unresolved Business Definitions

### Assumptions Applied in Phase 2
- **`is_on_time` boundary:** Interpreted *"delivered within the promised minutes"* as `delivered_minutes <= promised_minutes` (inclusive).
- **`app` timestamp timezone:** Treated naive `app` timestamps as IST (`Asia/Kolkata`), corroborated by `README.md` and `0 / 3,702` IST timestamp disagreements across cross-system duplicate pairs after UTC→IST conversion.
- **Deduplication tie-breaker:** Preferred `app` over `legacy_pos` and canonical city strings when dropping duplicate `order_id`s; verified `0` substantive differences on all other columns.
- **Refund attribution:** Used the parent delivered order's IST timestamp (`-R` suffix join) for `is_night` and `is_since_launch`, while preserving refund event timestamps alongside for comparison/sensitivity checks.
- **Currency unit:** Monetary fields are assumed to be INR consistently with `cost_sheet.json`.

### Unresolved Business Definitions to Confirm Before Phase 3 Analysis
1. **Q10 duplicate row count scope:** Confirm whether the competition expects `3,702` (all extra duplicate `order_id` rows removed across raw `orders.csv`, including `17` duplicate test rows) or `3,685` (excluding duplicate test rows).
2. **Refunds inside contribution margin (Q6, Q7):** `cost_sheet.json` notes `"Net revenue = 22% of (GMV - discount) + delivery fee"`. Confirm whether refunded GMV reduces net revenue / contribution margin in Q6–Q7 (and whether at 100% of refunded GMV or 22% gross margin impact), or whether Q6–Q7 follow the literal formula on delivered orders.
3. **Refunds in Q2 & Q9 sensitivity:** Phase 2 attributes refunds to their parent delivered order's IST cohort (reclassifying `2,946` night-event refunds to day, `1,357` day-event refunds to night, and `33` post-launch-event refunds to pre-launch). Confirm whether sensitivity comparison vs refund-event timestamp is also desired in the report.
4. **Night store-night calendar (Q6, Q7):** Confirm that the 56-night window `2026-09-28` through `2026-11-22` inclusive across all `16` night-enabled stores (`896` store-nights) is the intended fixed-cost base, including zero-order store-nights.
5. **Rider cost rate for shoulder hours (`4–5`, `22–23`):** Confirm applying `cost_rider_by_hour.csv` strictly by IST hour (₹42/order for hours 4–5 & 22–23, ₹34 for 6–21, ₹58 for 0–3) while classifying hours `0–3` as Night and `4–23` as Day.
