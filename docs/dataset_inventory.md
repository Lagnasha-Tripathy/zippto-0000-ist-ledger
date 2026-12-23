# Read-Only Dataset Inventory — Zippto Night Owl v1.1

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Source directory:** `data/raw/1797833337810-zippto_night_owl_v1.1/`  
**Verification status:** Read-only inspection executed via Python/Pandas. No raw files were modified, and no cleaning or analysis was performed during inventory.

---

## 1. Dataset Files (Names, Formats & Sizes)

All **9 files** in the dataset folder are locally accessible and readable.

| Filename | Format | Size (bytes) | Size (human-readable) | Role |
|---|---|---:|---:|---|
| `orders.csv` | CSV | 36,922,116 | 35.21 MB | Fact table (order & refund events) |
| `experiment_assignment.csv` | CSV | 1,260,629 | 1.20 MB | Experiment randomization mapping |
| `customers.csv` | CSV | 1,172,579 | 1.12 MB | Customer dimension |
| `riders.csv` | CSV | 4,094 | 4.00 KB | Rider dimension |
| `stores.csv` | CSV | 628 | 0.61 KB | Store dimension |
| `cost_rider_by_hour.csv` | CSV | 208 | 0.20 KB | Hourly rider cost lookup |
| `cost_sheet.json` | JSON | 324 | 0.32 KB | Unit-economics cost parameters & notes |
| `questions.md` | Markdown | 1,811 | 1.77 KB | Official 12 business questions & definitions |
| `README.md` | Markdown | 810 | 0.79 KB | Dataset documentation (v1.1) |

*(An OS metadata file `.DS_Store`, 6,148 bytes, exists in the parent `data/raw/` directory.)*

---

## 2. Row and Column Counts

| File | Data Rows | Raw File Lines (incl. header) | Columns |
|---|---:|---:|---:|
| `orders.csv` | 340,249 | 340,250 | 15 |
| `customers.csv` | 42,000 | 42,001 | 3 |
| `experiment_assignment.csv` | 42,000 | 42,001 | 3 |
| `riders.csv` | 240 | 241 | 2 |
| `stores.csv` | 28 | 29 | 3 |
| `cost_rider_by_hour.csv` | 24 | 25 | 2 |
| `cost_sheet.json` | 4 top-level keys | 6 | N/A (JSON object) |
| `questions.md` | N/A | 22 | N/A (text doc) |
| `README.md` | N/A | 11 | N/A (text doc) |

---

## 3. Columns and Data Types

*(Data types shown as inferred by Pandas `read_csv(..., low_memory=False)` and JSON parsing.)*

### `orders.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `order_id` | `object` (string) | 336,547 |
| `customer_id` | `object` (string) | 40,403 |
| `store_id` | `object` (string) | 28 |
| `rider_id` | `object` (string) | 240 |
| `city` | `object` (string) | 13 |
| `created_at` | `object` (string — timestamp) | 333,070 |
| `source_system` | `object` (string) | 2 (`app`, `legacy_pos`) |
| `status` | `object` (string) | 3 (`DELIVERED`, `REFUNDED`, `CANCELLED`) |
| `gmv` | `float64` | 105,242 |
| `discount` | `float64` | 5,120 |
| `delivery_fee` | `float64` | 3 (`0.0`, `15.0`, `25.0`) |
| `promo_code` | `object` (string) | 2 (`SAVE15`, `NIGHT15`) |
| `promised_minutes` | `int64` | 2 (`10`, `15`) |
| `delivered_minutes` | `float64` | 24 (`4.0`–`27.0`) |
| `is_test` | `bool` | 2 (`False`, `True`) |

### `customers.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `customer_id` | `object` (string) | 42,000 |
| `city` | `object` (string) | 4 |
| `signup_date` | `object` (string — date) | 400 |

### `stores.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `store_id` | `object` (string) | 28 |
| `city` | `object` (string) | 4 |
| `night_enabled` | `bool` | 2 (`False`, `True`) |

### `riders.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `rider_id` | `object` (string) | 240 |
| `city` | `object` (string) | 4 |

### `experiment_assignment.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `customer_id` | `object` (string) | 42,000 |
| `experiment_group` | `object` (string) | 2 (`free_delivery`, `control`) |
| `assigned_at` | `object` (string — date) | 1 (`2026-09-28`) |

### `cost_rider_by_hour.csv`
| Column | Data Type | Distinct Non-Null Values |
|---|---|---:|
| `hour` | `int64` | 24 (`0`–`23`) |
| `rider_cost_per_order` | `float64` | 3 (`34.0`, `42.0`, `58.0`) |

### `cost_sheet.json`
| Key | JSON Type | Exact Value |
|---|---|---|
| `gross_margin_on_goods` | number (float) | `0.22` |
| `packaging_cost_per_order` | number (float) | `7.0` |
| `night_store_cost_per_store_per_night_inr` | number (float) | `2300.0` |
| `notes` | string | `"Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."` |

---

## 4. Missing Values & Duplicate Records

### Missing Values & Whitespace Check (all CSV tables)
- **Nulls across `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`:** **0** in every column.
- **Empty strings (`""` or whitespace-only) across all 6 CSVs:** **0** in every column.
- **Nulls in `orders.csv`:**
  - `promo_code`: **280,899** nulls (`82.56%` of rows). Exactly matches the `280,899` rows where `discount == 0.0` (`0` mismatches either way).
  - `delivered_minutes`: **18,921** nulls (`5.56%` of rows). **100%** of nulls are non-delivered rows (`8,793` `CANCELLED` + `10,128` `REFUNDED`). All `321,328` `DELIVERED` rows have non-null `delivered_minutes`.
  - All other 13 columns in `orders.csv`: **0** nulls.
- **Leading/trailing whitespace:**
  - `orders.city`: **20,665** rows (`bengaluru `: `11,624`; `hyderabad `: `9,041`).
  - All other string columns across all 6 CSVs: **0**.

### Duplicate Records
| File | Exact Duplicate Full Rows | Duplicate Candidate PK Rows |
|---|---:|---:|
| `orders.csv` | **1,133** (`1,053` `DELIVERED`, `42` `REFUNDED`, `38` `CANCELLED`; `1,127` non-test + `6` test) | **3,702** extra rows on `order_id` (`3,477` `DELIVERED`, `123` `REFUNDED`, `102` `CANCELLED`; `3,685` non-test + `17` test) |
| `customers.csv` | 0 | 0 (`customer_id`) |
| `stores.csv` | 0 | 0 (`store_id`) |
| `riders.csv` | 0 | 0 (`rider_id`) |
| `experiment_assignment.csv` | 0 | 0 (`customer_id`) |
| `cost_rider_by_hour.csv` | 0 | 0 (`hour`) |

**Key finding on `orders.csv` duplicates:**
- Every duplicate `order_id` appears **exactly twice** (`3,702` unique duplicated IDs).
- Zero duplicate `order_id` pairs have mixed `status` or mixed `is_test`.
- Columns that differ across non-exact duplicate pairs: `city` (`1,794` pairs), `created_at` (`1,547` pairs), `source_system` (`1,547` pairs). All other fields match identically.
- After converting `legacy_pos` UTC timestamps to IST and treating `app` timestamps as IST, **0 of 3,702** duplicate `order_id` pairs differ in `ist_dt`.

---

## 5. Primary Keys & Table Relationships

### Primary Keys
- **Confirmed unique (0 nulls, 0 duplicates):**
  - `customers.customer_id` (42,000)
  - `stores.store_id` (28)
  - `riders.rider_id` (240)
  - `experiment_assignment.customer_id` (42,000)
  - `cost_rider_by_hour.hour` (24)
- **Logical key requiring deduplication:**
  - `orders.order_id` (`336,547` unique across `340,249` raw rows)

### Verified Relationships
- **`customers.customer_id` ↔ `experiment_assignment.customer_id`**: Exact **1-to-1** match (`0` unmatched in either direction).
- **`orders.store_id` → `stores.store_id`**: Many-to-one, **0 orphan rows** (all 28 stores appear in `orders.csv`).
- **`orders.rider_id` → `riders.rider_id`**: Many-to-one, **0 orphan rows** (all 240 riders appear in `orders.csv`).
- **`orders.customer_id` → `customers.customer_id` (and `experiment_assignment.customer_id`)**: Many-to-one, **917 orphan rows** — 100% are `is_test == True` with `customer_id = 'C_TEST_QA'`. Conversely, **1,598 customers** have zero raw rows in `orders.csv`.
- **Self-relationship inside `orders.csv` (`REFUNDED` → `DELIVERED`):**
  - All `10,128` `REFUNDED` rows have `order_id` ending in **`-R`** (e.g., `O0306630-R` → `O0306630`).
  - Stripping `-R` links **10,128 / 10,128** refund rows (`10,005` unique base IDs) to **`DELIVERED`** orders (`0` match `CANCELLED`, `0` match `is_test == True`).
- **`orders` IST hour → `cost_rider_by_hour.hour`**: Lookup join on extracted IST hour (`0`–`23`) once timestamps are standardized.
- **Cross-table city consistency (verified):**
  - `stores.city` vs `customers.city` (matched customers): **0 mismatches**.
  - `stores.city` vs `riders.city`: **0 mismatches**.
  - Normalized `orders.city` vs `stores.city`: **0 mismatches**.

---

## 6. Business Meaning of Each Dataset & Column

- **`orders.csv`**: Transactional ledger of order placements, cancellations, and post-delivery refunds over 16 weeks (starting 3 August 2026).
  - `order_id`: Unique order identifier (`O*` normal, `T*` QA test, `O*-R` refund adjustment record).
  - `customer_id`: Customer placing the order (`C_TEST_QA` for test rows).
  - `store_id`: Dark store fulfilling the order.
  - `rider_id`: Delivery partner assigned to the order.
  - `city`: Reported city name (unstandardized raw text).
  - `created_at`: Event timestamp (order timestamp for `DELIVERED`/`CANCELLED`; refund event timestamp for `REFUNDED`).
  - `source_system`: Upstream system that emitted the row (`app` or `legacy_pos`).
  - `status`: Lifecycle/event type (`DELIVERED`, `CANCELLED`, `REFUNDED`).
  - `gmv`: Gross merchandise value (positive for orders; negative refund amount for `REFUNDED` rows).
  - `discount`: Promotional discount amount applied to the order (`0.0` on refunds and non-promo orders).
  - `delivery_fee`: Fee charged to the customer (`0.0`, `15.0`, or `25.0`).
  - `promo_code`: Promo identifier (`SAVE15`, `NIGHT15`, or null).
  - `promised_minutes`: SLA target delivery time (`10` for observed day delivered orders; `15` for observed night delivered orders).
  - `delivered_minutes`: Actual delivery time in minutes (populated only for `DELIVERED`).
  - `is_test`: Boolean flag identifying QA test orders.
- **`customers.csv`**: Master list of registered customers (`customer_id`, canonical `city`, `signup_date`).
  - Distribution by city: Bengaluru `14,374`, Mumbai `12,641`, Gurugram `7,527`, Hyderabad `7,458`.
- **`stores.csv`**: Master list of dark stores (`store_id`, canonical `city`, `night_enabled` flag — 4 `True` + 3 `False` per city = 16 night-enabled, 12 day-only).
- **`riders.csv`**: Master list of delivery riders (`rider_id`, canonical `city` — 60 riders per city).
- **`experiment_assignment.csv`**: Randomization table assigning every customer to `free_delivery` (`21,098`) or `control` (`20,902`) on `assigned_at = 2026-09-28`.
- **`cost_rider_by_hour.csv`**: Hourly variable rider delivery cost (`hour` `0–23`, `rider_cost_per_order`: ₹58 for 0–3, ₹42 for 4–5 and 22–23, ₹34 for 6–21).
- **`cost_sheet.json`**: Global unit-economics rules (`gross_margin_on_goods = 0.22`, `packaging_cost_per_order = 7.0`, `night_store_cost_per_store_per_night_inr = 2300.0`, plus `notes` defining net revenue and night store cost allocation).
- **`questions.md`**: Official 12 competition questions and baseline definitions.
- **`README.md`**: Dataset provenance and file overview.

---

## 7. Timestamp Columns & Timezones

| Table.Column | Observed Format | Regex Match Rate | Explicit Timezone Marker? | Verified / Documented Timezone | Observed Range |
|---|---|---:|---|---|---|
| `orders.created_at` (`legacy_pos`) | `YYYY-MM-DDTHH:MM:SSZ` | `102,224 / 102,224` (100%) | **Yes** (`Z`) | **UTC** (verified by `Z` suffix and `README.md`) | `2026-08-03T00:30:34Z` to `2026-11-22T23:33:47Z` |
| `orders.created_at` (`app`) | `YYYY-MM-DD HH:MM:SS` | `238,025 / 238,025` (100%) | **No** (naive string) | **IST (`UTC+05:30`)** — corroborated by `README.md` and `0 / 3,702` timestamp mismatches on cross-system duplicate `order_id`s after UTC→IST conversion | `2026-08-03 06:00:31` to `2026-11-23 04:33:26` |
| `customers.signup_date` | `YYYY-MM-DD` (len 10) | 100% | No | Date only (no time component) | `2025-06-30` to `2026-08-03` |
| `experiment_assignment.assigned_at` | `YYYY-MM-DD` | 100% | No | Date only (no time component) | `2026-09-28` (single value) |

- Converted IST range for all `orders.created_at` rows: **`2026-08-03 06:00:31+05:30` to `2026-11-23 05:03:47+05:30`** (`0` parse errors).
- All `DELIVERED` night orders (`00:00–03:59 IST`): **`2026-09-28 00:00:28+05:30` to `2026-11-22 03:58:17+05:30`**.

---

## 8. Fields Relevant to Core Analytical Domains

- **Unit economics & profitability:** `orders.{gmv, discount, delivery_fee, status, created_at, source_system, store_id, city, is_test}`, `stores.night_enabled`, `cost_rider_by_hour.{hour, rider_cost_per_order}`, `cost_sheet.json` (`gross_margin_on_goods`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr`).
- **Experiment analysis:** `experiment_assignment.{customer_id, experiment_group, assigned_at}` joined to `orders.{order_id, customer_id, created_at, source_system, status, delivery_fee, gmv, discount, is_test}` and `customers.{customer_id, city, signup_date}` (for randomization/balance checks and novelty trends over time).
- **Orders & operations / SLA:** `orders.{order_id, status, store_id, rider_id, city, created_at, source_system, promised_minutes, delivered_minutes, is_test}`, `stores.{store_id, city, night_enabled}`, `riders.{rider_id, city}`.
- **Customer behavior:** `orders.{customer_id, order_id, created_at, gmv, discount, promo_code, delivery_fee, status}`, `customers.{customer_id, city, signup_date}` (repeat rate, order frequency, basket size, promo usage, zero-order customers).

---

## 9. Potential Data-Quality Issues Highlighted (Unmodified Raw Data)

1. **Cross-system & city-variant duplicates (`3,702` vs `1,133`):** Exact-row deduplication removes only `1,133` rows and leaves `2,569` duplicate `order_id` rows caused by differing `city` spelling (`1,794`), `created_at` format/TZ (`1,547`), or `source_system` (`1,547`). Test orders also include `17` duplicate `order_id` rows (`917` rows across `900` unique test IDs).
2. **Mixed timestamp timezones/formats:** `102,224` `legacy_pos` rows are UTC (`Z`) while `238,025` `app` rows are naive IST strings. Analyzing raw hours without converting UTC→IST will misclassify night vs day and launch boundaries.
3. **13 raw city spellings mapping to 4 cities:**
   - `Bengaluru` (`80,300`), `bengaluru ` (`11,624`), `Bangalore` (`11,578`), `BLR` (`11,501`)
   - `Mumbai` (`72,839`), `Bombay` (`15,687`), `mumbai` (`15,577`)
   - `Gurugram` (`42,640`), `Gurgaon` (`9,228`), `gurugram` (`9,088`)
   - `Hyderabad` (`42,111`), `hyderabad ` (`9,041`), `Hyd` (`9,035`)
   - `102,359` raw rows do not match `stores.city`; `0` mismatch after normalization.
4. **Test orders (`is_test == True`):** `917` rows (`886` `DELIVERED`, `31` `CANCELLED`, `0` `REFUNDED`), all using `customer_id = 'C_TEST_QA'` and `order_id` prefix `T` (`254` in `legacy_pos`). All `171` rows where `discount > gmv` are test orders (`gmv = 1.0`, `discount` up to `75.0`).
5. **Refund linkage (`-R` suffix) and `+6.0` hour timestamp shift:** All `10,128` `REFUNDED` rows append `-R` to their parent `DELIVERED` `order_id` and are stamped **exactly 6.0 hours after** the parent order (`min = median = max = 6.0`). Consequence:
   - `1,473` pre-launch rows in `00:00–03:59 IST` are **100% `REFUNDED` rows** from evening day orders.
   - `640` post-launch rows in `00:00–03:59 IST` at `night_enabled == False` stores are **100% `REFUNDED` rows** (`0` `DELIVERED`, `0` `CANCELLED`).
6. **Non-delivered rows & missing `delivered_minutes`:** `8,793` `CANCELLED` + `10,128` `REFUNDED` rows account for 100% of the `18,921` null `delivered_minutes`.
7. **Partial refunds & zero fee/discount on refund rows:** Of `10,005` unique refunded orders, `9,939` are partial refunds (`|gmv_ref| < gmv_del`), `66` are full refunds (within `0.01`), and `0` exceed parent GMV. All refund rows record `discount = 0.0` and `delivery_fee = 0.0`.
8. **Structural SLA difference by time band:** Observed `DELIVERED` night orders have `promised_minutes = 15` (`100%`, `29,752` raw rows); day orders have `promised_minutes = 10` (`100%`, `291,576` raw rows).

---

## Verified Facts vs Assumptions

### Verified Facts
- Every count, byte size, dtype, null count, whitespace count, duplicate breakdown, regex match rate, foreign-key result, `-R` refund mapping, `+6.0`h refund lag, city mismatch count, and `0 / 3,702` cross-system timestamp mismatch check above was computed directly from the raw files.
- `cost_sheet.json` parameters, `cost_rider_by_hour.csv` rates, and `questions.md` definitions were read verbatim.

### Assumptions / Open Definitions Requiring Explicit Decision Before Cleaning
- **Refund cohort attribution (Q2, Q9):** Attributing `REFUNDED` rows to their parent `DELIVERED` order's IST timestamp vs the refund row's own `+6h` timestamp has not yet been assumed; it should be confirmed before modeling.
- **Refunds inside contribution margin (Q6, Q7):** `cost_sheet.json` defines `Net revenue = 22% of (GMV - discount) + delivery fee`; whether refunds adjust GMV/margin in Q6–Q7 needs confirmation.
- **Duplicate count scope (Q10):** Whether Q10 reports `3,702` (all extra duplicate `order_id` rows) or `3,685` (excluding `17` duplicate test rows) needs confirmation.
- **Store-night calendar span (Q6, Q7):** Exact inclusive launch-to-end date span across the `16` night-enabled stores should be confirmed.
- **Zero-order customers & experiment window (Q12):** Whether to evaluate all `42,000` assigned users (intention-to-treat, including `1,598` zero-order customers) should be confirmed.
- **Currency unit:** INR is explicitly named in `cost_sheet.json` (`night_store_cost_per_store_per_night_inr`); other monetary fields (`gmv`, `discount`, `delivery_fee`, `rider_cost_per_order`) are assumed to be INR by consistency with `cost_sheet.json` (not separately unit-tagged in the CSVs).
- **Environment check note:** `pandas`, `numpy`, and `streamlit` are installed in the local Python `3.12.10` environment; `duckdb`, `plotly`, `scipy`, and `statsmodels` are not yet installed.
