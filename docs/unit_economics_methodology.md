# Phase 5A — Unit Economics Methodology (Q6 & Q7)

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Pipeline:** [`src/unit_economics.py`](../src/unit_economics.py)  
**Machine-readable results:** [`reports/unit_economics.json`](../reports/unit_economics.json)  
**Inputs:** Phase 2 cleaned Parquet tables (`data/cleaned/`) + official raw cost files (`cost_sheet.json`, `cost_rider_by_hour.csv`)  

---

## 1. Official Cost-Sheet Parameters & Formulas

From `cost_sheet.json` and `cost_rider_by_hour.csv`:
- **Gross margin on goods:** `22%` (`0.22`)
- **Packaging cost:** `₹7.00` per delivered order
- **Fixed night store cost:** `₹2,300.00` per night-enabled store per night (`00:00–03:59` IST) since launch
- **Hourly rider cost (`cost_rider_by_hour.csv`):**
  - Hours `00–03` (Night): **`₹58.00`** / order
  - Hours `04–05` & `22–23` (Day shoulder): **`₹42.00`** / order
  - Hours `06–21` (Day core): **`₹34.00`** / order

**Primary formula (literal `cost_sheet.json`):**
$$\text{Net Revenue} = 0.22 \times (\text{GMV} - \text{Discount}) + \text{Delivery Fee}$$
$$\text{Variable CM (before fixed)} = \text{Net Revenue} - \text{Rider Cost} - \text{Packaging Cost}$$
$$\text{Total CM}_{\text{Night}} = \sum \text{Variable CM}_{\text{Night}} - (\text{Eligible Store-Nights} \times ₹2,300)$$
$$\text{CM per Order} = \frac{\text{Total CM}}{\text{Delivered Orders}}$$

**Store-night calendar:** Full Cartesian grid of `16` `night_enabled` stores × `56` post-launch nights (`2026-09-28` through `2026-11-22` inclusive) = **`896` store-nights** → **`₹2,060,800.00`** total fixed night cost (`₹515,200.00` per city). Zero-order store-nights are explicitly included in the grid (`0` observed in this dataset).

---

## 2. Q6 Results — Night vs Day Unit Economics (Since Launch)

| Line Item | Night Total (INR) | Night / Order | Day Total (INR) | Day / Order |
|---|---:|---:|---:|---:|
| Delivered Orders | `29,343` | — | `144,383` | — |
| Gross GMV | `13,940,154.26` | `₹475.08` | `83,063,651.18` | `₹575.30` |
| Discounts | `−318,078.94` | `−₹10.84` | `−1,693,106.82` | `−₹11.73` |
| Goods Margin (`22%` after disc.) | `2,996,856.57` | `₹102.13` | `17,901,519.76` | `₹123.99` |
| Delivery Fee Revenue | `339,725.00` | `₹11.58` | `2,165,745.00` | `₹15.00` |
| **Net Revenue** | **`3,336,581.57`** | **`₹113.71`** | **`20,067,264.76`** | **`₹138.99`** |
| Rider Cost | `−1,701,894.00` | `−₹58.00` | `−5,026,270.00` | `−₹34.81` |
| Packaging Cost | `−205,401.00` | `−₹7.00` | `−1,010,681.00` | `−₹7.00` |
| **Variable CM (before fixed)** | **`1,429,286.57`** | **`₹48.71`** | **`14,030,313.76`** | **`₹97.17`** |
| Fixed Night Store Cost (`896` store-nights) | `−2,060,800.00` | `−₹70.23` | `0.00` | `₹0.00` |
| **Contribution Margin (Primary)** | **`−631,513.43`** | **`−₹21.52`** | **`14,030,313.76`** | **`₹97.17`** |

*(Overall post-launch across all `173,726` orders: total CM = `₹13,398,800.33`, CM/order = `₹77.13`.)*

### Refund-Adjusted Sensitivity Analysis (Separate from Primary)
| Scenario | Night Total CM (INR) | Night CM / Order | Day Total CM (INR) | Day CM / Order |
|---|---:|---:|---:|---:|
| **Primary (literal `cost_sheet.json`)** | `−631,513.43` | **`−₹21.52`** | `14,030,313.76` | **`₹97.17`** |
| Sensitivity A (`−22%` × refunded GMV) | `−714,893.05` | **`−₹24.36`** | `13,699,481.55` | **`₹94.88`** |
| Sensitivity B (`−100%` × refunded GMV stress test) | `−1,010,511.71` | **`−₹34.44`** | `12,526,531.01` | **`₹86.76`** |

- **Interpretation of refund sensitivities:** The `−22%` adjustment represents **gross margin lost** on refunded goods assuming the underlying goods value is recovered through resale or vendor credit. The `−100%` adjustment represents a conservative **full-GMV loss stress scenario**. For non-resellable fresh groceries, actual economic loss depends on actual COGS (implied `78%` at a `22%` gross margin) and any recovery rate.

### Breakeven & Shoulder-Hour Diagnostics
- **Night breakeven orders/store-night (current fee mix):** `₹2,300 / ₹48.71 =` **`47.22` orders/store-night** (vs current `32.75` avg).
- **By rider cost tier:**
  - `00:00–03:59` (`₹58`, Night): `29,343` orders → `−₹21.52`/order
  - `22:00–23:59` (`₹42`, Day shoulder; `0` orders in `04–05`): `14,656` orders → `+₹90.02`/order
  - `06:00–21:59` (`₹34`, Day core): `129,727` orders → `+₹97.98`/order
- **Night by experiment group (variable CM before fixed cost):**
  - `control` (`₹25` delivery fee, `13,589` orders): **`+₹61.99`/order** variable CM (static-volume breakeven ≈ `37.1` orders/store-night).
  - `free_delivery` (`₹0` delivery fee, `15,754` orders): **`+₹37.26`/order** variable CM (static-volume breakeven ≈ `61.7` orders/store-night).
  - **Descriptive allocation caveat:** Proportional order-share allocation of the `₹2,060,800` fixed night store cost across experiment groups (in `reports/unit_economics.json` → `supporting_diagnostics.night_by_experiment_group`) is **descriptive only, not causal** — fixed store costs do not rise when free delivery lifts order volume. The causally valid arm comparison uses **variable contribution margin before fixed costs**.
  - **Counterfactual `₹25`-fee scenario caveat:** Any hypothetical calculation applying a `₹25` delivery fee across all Night orders assumes **unchanged observed order volume** and is a static arithmetic illustration, **not** a demand forecast.

---

## 3. Q7 Results — City-Level Night Profitability (Worst to Best)

Each city operates `4` night-enabled stores × `56` nights = `224` store-nights (`₹515,200.00` fixed night cost per city; `0` zero-order store-nights).

| Rank (Worst→Best) | City | Night Orders | Avg / Store-Night | Net Revenue (INR) | Rider + Pkg (INR) | Variable CM (INR) | Fixed Cost (INR) | Total CM (INR) | CM / Order |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **1 (Worst)** | **Hyderabad** | `5,061` | `22.59` | `580,268.83` | `328,965.00` | `251,303.83` | `515,200.00` | **`−263,896.17`** | **`−₹52.14`** |
| 2 | Gurugram | `5,239` | `23.39` | `590,355.05` | `340,535.00` | `249,820.05` | `515,200.00` | `−265,379.95` | `−₹50.65` |
| 3 | Mumbai | `8,973` | `40.06` | `1,014,023.42` | `583,245.00` | `430,778.42` | `515,200.00` | `−84,421.58` | `−₹9.41` |
| 4 (Best) | Bengaluru | `10,070` | `44.96` | `1,151,934.28` | `654,550.00` | `497,384.28` | `515,200.00` | `−17,815.72` | `−₹1.77` |
| — | **Total (Q6)** | **`29,343`** | **`32.75`** | **`3,336,581.57`** | **`1,907,295.00`** | **`1,429,286.57`** | **`2,060,800.00`** | **`−631,513.43`** | **`−₹21.52`** |

- **Key insight:** Per-order **variable CM before fixed cost** is nearly identical across all 4 cities (`₹47.68`–`₹49.65`). **Hyderabad (`−₹52.14`)** and **Gurugram (`−₹50.65`)** lose heavily purely because low volume spreads `₹515,200` over ~`5k` orders (`₹98–₹102`/order fixed cost) instead of `~9–10k` orders (`₹51–₹57`/order in Bengaluru/Mumbai).

---

## 4. Assumptions, Limitations & Validation (`18 / 18` Passed)

- **Assumptions:** Primary uses literal `cost_sheet.json` formula (no refund deduction); sensitivity tables bracket refund impact (`22%` margin loss vs `100%` full-GMV stress scenario). All margins reported here are **contribution margins**, not company-level net profit or net loss: fixed night store costs apply only to Night Owl (`00:00–03:59` IST) per official wording, and unallocated overhead (corporate G&A, dark-store daytime rent, marketing) is excluded because it is not in the cost sheet.
- **Validation (`18 / 18` PASS):** Raw file SHA-256 unchanged, IST boundaries exact, `56` post-launch days, `896` store-nights, `₹2,060,800` fixed cost, zero duplicate `order_id`s, exact hourly rider cost mapping, zero double-counted refunds, city totals reconcile to Q6 on every line item (orders, revenue, rider cost, packaging, fixed cost, CM), ranking strictly ascending, Night+Day reconcile overall, zero `NaN`/`inf`.
