# Phase 5B — Experiment Analysis Methodology (Q12)

**Project:** The 00:00 IST Ledger: Unit Economics & Experiment Readout for Zippto Night Owl  
**Pipeline:** [`src/experiment_analysis.py`](../src/experiment_analysis.py)  
**Machine-readable results:** [`reports/experiment_results.json`](../reports/experiment_results.json)  
**Inputs:** Phase 2 cleaned `delivered_orders.parquet`, `cancelled_orders.parquet`, `customers_experiment.parquet`, `cost_sheet.json`, `cost_rider_by_hour.csv`  

---

## 1. Experimental Design & Primary Method

- **Randomization unit:** `customer_id` (`assigned_at = 2026-09-28`).
- **Treatment:** `free_delivery` (`₹0` delivery fee at Night, `00:00–03:59` IST; `₹15` during Day).
- **Control:** `control` (`₹25` delivery fee at Night, `00:00–03:59` IST; `₹15` during Day).
- **Primary estimator:** **Unadjusted Intention-to-Treat (ITT)** on **all `42,000` assigned customers**, including users with zero night orders (`16,556` in `free_delivery`, `16,476` in `control`).
- **Clustering / repeat orders:** Orders are aggregated to **1 row per assigned `customer_id`** before testing, fully accounting for within-user correlation from multiple orders.
- **Exact lift formula:**
  $$\text{\% Lift} = 100 \times \left(\frac{\bar{Y}_{\text{free\_delivery}}}{\bar{Y}_{\text{control}}} - 1\right)$$
- **Uncertainty methods:** Welch two-sample t-test (unequal variances, Satterthwaite df) with normal large-sample p-values (`df > 41,000`), Delta-method 95% CI for % lift, and deterministic user-level percentile bootstrap (`B = 2,000`, `seed = 42`).

---

## 2. Primary Q12 Result (Unadjusted ITT)

| Metric | `free_delivery` | `control` | Difference / Lift |
|---|---:|---:|---:|
| Assigned customers (`n`) | `21,098` | `20,902` | Total: `42,000` |
| Zero night-order customers | `16,556` (`78.47%`) | `16,476` (`78.82%`) | — |
| Total post-launch night orders | `15,754` | `13,589` | Total: `29,343` |
| **Night orders / assigned user** | **`0.746706`** | **`0.650129`** | **`+0.096577`** (`95% CI: [+0.0670, +0.1262]`) |
| Welch `t` (`df = 41,543.1`) | — | — | `t = 6.3914`, **`p = 1.64 × 10⁻¹⁰`** |
| **% Lift (relative to control)** | — | — | **`+14.85%`** |
| Delta-method 95% CI (% lift) | — | — | **`[+9.99%, +19.72%]`** |
| Bootstrap 95% CI (% lift, `B=2,000`) | — | — | **`[+10.27%, +19.68%]`** |

---

## 3. Randomization, Compliance & Balance Checks

- **SRM check (vs 50/50):** `χ² = 0.9147`, **`p = 0.3389`** → no Sample Ratio Mismatch.
- **Treatment fee compliance (post-launch Night):** `100%` clean — `15,754` `free_delivery` orders at `₹0.00` fee; `13,589` `control` orders at `₹25.00` fee.
- **Pre-launch covariate balance (all 42,000 assigned users):**
  - City mix: `χ² = 2.4062` (`df = 3`), `p = 0.4925` → balanced.
  - Pre-launch orders/user: `3.4076` vs `3.4141`, `t = −0.2202`, `p = 0.8257` → balanced.
  - Pre-launch GMV/user: `₹1,961.78` vs `₹1,972.91`, `t = −0.6223`, `p = 0.5337` → balanced.
  - Signup tenure (days): `253.62` vs `256.57`, `t = −2.6180`, **`p = 0.0088`** → modest gap (`−2.95` days).
  - Pre-launch active %: `86.82%` vs `85.77%`, `t = 3.1336`, **`p = 0.0017`** → modest gap (`+1.05 pp`).

---

## 4. Covariate-Adjusted Sensitivity (OLS + White HC1 Robust SEs)

| Model (pre-treatment covariates centered) | Adj. `treated` Coef | HC1 SE | `p`-value | Implied % Lift |
|---|---:|---:|---:|---:|
| **Primary Unadjusted ITT** | `+0.096577` | `0.015110` | `1.64 × 10⁻¹⁰` | **`+14.85%`** |
| Model 1: `pre_active` + `signup_tenure` | `+0.096808` | `0.015121` | `1.53 × 10⁻¹⁰` | **`+14.89%`** |
| Model 2: `pre_active` + `signup_tenure` + `pre_orders` | `+0.097036` | `0.015124` | `1.40 × 10⁻¹⁰` | **`+14.93%`** |

The modest pre-launch imbalance in `pre_active` and `signup_tenure` has virtually **zero** impact on the estimated lift (`+14.85%` vs `+14.89%`–`+14.93%`).

---

## 5. Novelty Effect Analysis (CRITICAL Finding)

| Week | `free_delivery` Orders | `control` Orders | % Lift | Delta 95% CI | `p`-value |
|---:|---:|---:|---:|---|---:|
| W9 (launch) | `2,287` | `1,659` | **`+36.57%`** | `[+26.61%, +46.54%]` | `5.44 × 10⁻¹⁷` |
| W10 | `2,117` | `1,649` | **`+27.19%`** | `[+17.88%, +36.49%]` | `1.29 × 10⁻¹⁰` |
| W11 | `2,012` | `1,779` | `+12.05%` | `[+3.85%, +20.25%]` | `0.0023` |
| W12 | `1,908` | `1,652` | `+14.42%` | `[+5.93%, +22.92%]` | `0.0004` |
| W13 | `1,863` | `1,675` | `+10.19%` | `[+1.93%, +18.45%]` | `0.0112` |
| W14 | `1,934` | `1,703` | `+12.51%` | `[+4.21%, +20.81%]` | `0.0017` |
| W15 | `1,856` | `1,711` | `+7.47%` | `[−0.66%, +15.59%]` | `0.0619` (NS) |
| W16 | `1,777` | `1,761` | **`−0.03%`** | `[−7.50%, +7.44%]` | `0.9940` (NS) |

- **Early half (W9–W12):** **`+22.37%`** lift (`95% CI: [+16.50%, +28.25%]`, `p = 2.19 × 10⁻¹⁶`).
- **Late half (W13–W16):** **`+7.46%`** lift (`95% CI: [+2.26%, +12.66%]`, `p = 0.0036`).
- **Implication:** Over the 8-week test window, the initial `+36.57%` surge decayed steadily to **statistically indistinguishable from zero (`−0.03%`) by Week 16** — a textbook novelty/pull-forward effect.

---

## 6. Mechanism, Spillover, City Lift & Profitability Reality Check

- **Extensive vs Intensive margin:**
  - Extensive (% placing ≥1 night order): `21.53%` vs `21.18%` (**`+1.67%`**, `p = 0.3773` — **not significant**).
  - Intensive (orders among night buyers): `3.47` vs `3.07` (**`+12.97%`**, `p = 1.37 × 10⁻²⁹` — **nearly all lift comes from repeat intensity among existing night buyers**).
- **City-level night order lift:** Gurugram `+21.88%` (`p = 0.0001`), Mumbai `+18.12%` (`p = 2.04 × 10⁻⁵`), Bengaluru `+10.74%` (`p = 0.0057`), Hyderabad `+10.47%` (`p = 0.0557`).
- **Daytime spillover check:** Post-launch Day orders/user `3.4539` vs `3.4213` (`+0.95%`, `p = 0.2752` — no evidence of daytime cannibalization).
- **Why order lift does NOT prove profitability improvement:**
  - Night gross GMV per assigned user increased **`+₹46.57`** (`₹355.09` vs `₹308.51`, `+15.10%`, `p = 3.44 × 10⁻¹⁰`).
  - **HOWEVER, 8-week Night variable contribution margin (before fixed store cost) per assigned user *FELL* by `−₹12.48`** (`₹27.82` vs `₹40.30`, **`−30.96%`**, `p = 4.11 × 10⁻⁴⁸`) because waiving the `₹25` delivery fee cost more variable contribution margin than the extra orders earned.
  - **Scope & sensitivity clarification:** This `−30.96%` figure measures **8-week Night variable contribution margin per assigned user** under the literal `cost_sheet.json` formula — **not** overall company profitability or company-level net profit/loss. Under a `22%` refund margin adjustment (sensitivity), the decline deepens slightly to approximately **`−33.13%`** and **`−₹12.73` per assigned user**. Any hypothetical `₹25` delivery-fee breakeven scenario assumes unchanged observed order volume and is **not** a demand forecast. Long-term customer lifetime value (LTV) beyond Week 16 lies **outside the experiment's observation window**.

---

## 7. Statistical Assumptions, Limitations & Validation (`12 / 12` Passed)

- **Assumptions & limitations:** Stable Unit Treatment Value Assumption (SUTVA — no cross-user spillover assumed, unmeasurable if households share accounts). Large-sample normal reference (`z`) used for p-values and 95% CIs (valid because `n > 20,000` per arm; `scipy`/`statsmodels` not installed). Experiment lasted 8 weeks; Week 16 shows lift converged near zero, so further post-W16 observation is unavailable in this dataset.
- **Validation (`12 / 12` PASS):** Raw file SHA-256 unchanged, all `42,000` assigned users preserved, zero-order users included (`33,032` total across arms), treatment+control reconcile to `42,000` users and `29,343` night orders, IST boundaries exact, zero duplicate IDs, exact lift formula verified, weekly novelty sums reconcile, city sums reconcile, `100%` fee compliance, zero `NaN`/`inf`.
