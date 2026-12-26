# Competition Walkthrough Preparation — The 00:00 IST Ledger

Concise talking points anchored directly to verified project artifacts. Every figure below matches `reports/*.json` and the live 7-page dashboard.

---

## Q1 — Walk us through ONE key data-cleaning decision

**Chosen decision:** **Refund linkage (`−R` suffix) and parent-order timestamp attribution** (plus deterministic deduplication & UTC→IST normalization).

- **What we found:** `10,005` `REFUNDED` rows carried negative `gmv` values and an `order_id` ending in `-R`. Every single refund (`10,005 / 10,005`) matched a valid `DELIVERED` order, and **every single refund had an exact `+6.0h` timestamp lag** relative to the original order.
- **Why naive cleaning fails:** Using the refund event timestamp pushes evening orders (e.g., `19:00–21:59` IST) past midnight into `01:00–03:59` IST, artificially inflating the Night refund rate (Q9) from **`2.72%` → `3.71%`** (`+0.99 pp`) and misallocating Day refunds into Night!
- **Our rule:** Link all `10,005` refunds to parent orders via `-R` suffix, keep them logically separate (never double-count as order attempts!), and attribute them to the **parent order timestamp** as primary — while reporting event-time attribution explicitly as a sensitivity check.
- **Follow-up — What about duplicates (Q10)?** `3,702` duplicate `order_id` rows removed (`3,685` non-test + `17` test; `1,133` exact full-row duplicates and `2,569` cross-system `app`/`legacy_pos` pairs with differing city spelling or UTC/IST formatting). We validated **zero substantive numeric conflicts** before keeping `app` deterministically.
- **Follow-up — UTC rows (Q11)?** Exactly `102,224` raw rows (`100%` `legacy_pos`, suffix `Z`) were converted UTC → `Asia/Kolkata` before computing `is_night` (`00:00–03:59` IST) and `is_since_launch` (`2026-09-28 00:00` IST).

---

## Q2 — How was Contribution Margin computed?

- **Exact official formula (`cost_sheet.json` + `cost_rider_by_hour.csv`):**
  - `Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee`
  - `Variable CM = Net Revenue − Hourly Rider Cost − ₹7.00 Packaging`
  - `Night Contribution Margin = Variable CM − (₹2,300 × 896 eligible store-nights)`
- **Night per-order bridge (`29,343` orders, post-launch W9–W16):**
  - Goods margin (22% of GMV − discount): **`+₹102.13`**
  - Avg delivery fee revenue (`₹0` treatment / `₹25` control): **`+₹11.58`**
  - → **Net Revenue:** **`₹113.71`**
  - Less rider cost (`00–03` IST): **`−₹58.00`**
  - Less packaging: **`−₹7.00`**
  - → **Variable CM before fixed:** **`+₹48.71`**
  - Less fixed night-store cost (`₹20,60,800 ÷ 29,343`): **`−₹70.23`**
  - → **Night CM / Order:** **`−₹21.52`** (**`−₹6,31,513.43`** total)
- **Day per-order (`144,383` orders):** **`+₹97.17/order`** (**`+₹1,40,30,313.76`** total; no night fixed cost).
- **Break-even:** `₹2,300 ÷ ₹48.7096 = 47.22 orders/store-night` vs **`32.75`** actual (**`−14.47` short**). Zero-order store-nights were checked explicitly (`0` out of `896`).
- **Key nuance (CFO clarification):** `−₹21.52/order` is **contribution margin**, NOT company-level net loss (excludes corporate G&A, daytime dark-store rent, marketing).
- **Follow-up — Why is Hyderabad (`−₹52.14`) so much worse than Bengaluru (`−₹1.77`)?** Variable CM is flat (`₹47.68–₹49.65/ord`); **density dilutes fixed costs**. Bengaluru spreads `₹5.15L` over `10,070` orders (`₹51.16/ord`), Hyderabad over `5,061` orders (`₹101.80/ord`).
- **Follow-up — What about refunds in CM?** Literal `cost_sheet.json` formula is primary; refund-adjusted sensitivities are shown separately (`−₹24.36/ord` at `−22%` margin; `−₹34.44/ord` full-GMV stress test) so refunds are never double-counted.

---

## Q3 — Could the Experiment Result Be Wrong?

**Primary ITT result (all `42,000` assigned users, including zero-order users):** `free_delivery` `0.7467` vs `control` `0.6501` Night orders/user (**`+14.85%`**, Delta 95% CI `[+9.99%, +19.72%]`, Bootstrap `[+10.27%, +19.68%]`, `p = 1.64 × 10⁻¹⁰`).

**Five ways it could be wrong (and how we checked each):**
1. **Sample ratio mismatch or bad randomization?** SRM `p = 0.3389` (pass), city mix `p = 0.4925` (pass), fee compliance **`100%` exact** (`15,754 @ ₹0`, `13,589 @ ₹25`, `0` unassigned).
2. **Pre-treatment imbalance?** Signup tenure (`p = 0.0085`) and pre-launch active % (`p = 0.0439`) showed modest differences. Controlling for them via OLS-HC1 yields **`+14.89%` to `+14.93%`** — practically identical to unadjusted ITT (`+14.85%`).
3. **Novelty effect / transient surge?** **YES — this IS the main reason Growth's long-term thesis fails!** Lift fell from **`+36.57%` in W9** to **`+7.47%` in W15 (`p = 0.0619`)** and **`−0.03%` in W16 (`p = 0.9940` NS)**. Reporting only the 8-week average hides the decay!
4. **SUTVA / cross-user spillover?** Shared households holding one treatment and one control account cannot be observed in this dataset and could slightly attenuate or distort the estimate.
5. **Non-significant ≠ proof of zero & horizon limit:** W16 (`p = 0.9940`), conversion (`+1.67%`, `p = 0.3773`), and Night AOV (`+0.21%`, `p = 0.7081`) are statistically inconclusive rather than proven exact zeros; LTV beyond Week 16 is unobserved.

**Bottom line:** Even if the `+14.85%` order lift is unbiased, it **reduced 8-week Night variable CM by `−₹12.48/assigned user` (`−30.96%`, `p = 4.11 × 10⁻⁴⁸`; `−33.13%` refund-adjusted)** — proving free delivery destroys unit economics.

---

## Bonus Features — Why They Matter

1. **Bonus 1 (Night-to-Day Cohort Behaviour):** Checking ALL `42,000` customers avoids conditioning bias! Comparing only active Day-only users (`28,612`) against Night buyers (`8,968`) falsely made Night buyers look `−13.34%` lower because it excluded `4,420` inactive users while keeping `1,228` Night-only users. Across all `42,000` customers, Night buyers order **equally** during the day (`3.44` vs `3.44`, `+0.05%`, `p = 0.9602`) while adding `3.27` incremental night orders (observational, non-causal).
2. **Bonus 2 (4-Week Night Demand Forecast, W17–W20):** Expanding-window time-based CV (no leakage!) showed **Trailing 14-Day Mean** (`WAPE 3.34%`, `MAE 17.02/day`) beats linear trend (`4.44%`), forecasting **`14,210` orders** (`31.72/store-night`) — proving volume won't naturally grow to `47.22` break-even without intervention.
3. **Bonus 3 (Ask the Ledger):** Deterministic, zero-API, local lookup strictly grounded in verified JSON artifacts, returning exact source fields, time periods, and caveats—declining out-of-scope questions honestly rather than hallucinating.
