# One-Page CFO Memo — Zippto Night Owl (M6)

**To:** Chief Financial Officer, Zippto  
**From:** The 00:00 IST Ledger Analytics Team  
**Period Reviewed:** 28 September – 22 November 2026 IST (56 post-launch days; 16-week ledger from 03 August 2026)  
**Subject:** Night Owl Unit Economics & Free-Delivery Experiment Recommendation

---

## Decision

**Retain Night Owl selectively, END universal free delivery at night immediately, restore the `₹25` delivery fee, and right-size Hyderabad & Gurugram night-store capacity.**

Do **not** expand Night Owl to additional dark stores until existing night-enabled stores consistently exceed break-even volume.

---

## Three Pieces of Evidence

### 1. Night Owl fails to cover fixed night-store costs by `₹21.52/order` (`−₹6.32L` total)
- Under the official `cost_sheet.json` model, each delivered night order (`29,343` orders) earns **`+₹48.71`** in variable contribution margin (`₹113.71` net revenue − `₹58.00` rider − `₹7.00` packaging), which cannot cover the **`₹70.23/order`** fixed night-store cost (`₹2,300 × 896` store-nights = `₹20.61L`).
- By comparison, Day operations deliver **`+₹97.17/order`** (`+₹1.40 Cr` total contribution margin).
- Current-mix break-even requires **`47.22` orders/store-night** versus **`32.75`** actual (**`−14.47` orders short**). Under a `−22%` refund margin adjustment, Night contribution margin worsens to **`−₹24.36/order`** (`−₹34.44/order` full-GMV stress test).

### 2. Fixed-cost dilution separates near-profitable Bengaluru/Mumbai from Hyderabad/Gurugram
- Variable contribution margin before fixed costs is virtually identical across all four cities (**`₹47.68–₹49.65/order`**).
- **Bengaluru (`−₹1.77/order`, `44.96` orders/store-night)** and **Mumbai (`−₹9.41/order`, `40.06` orders/store-night)** approach break-even purely through volume density.
- **Hyderabad (`−₹52.14/order`, `22.59`/store-night, `−₹2.64L`)** and **Gurugram (`−₹50.65/order`, `23.39`/store-night, `−₹2.65L`)** carry nearly double the per-order fixed burden (`₹98–₹102/order`).

### 3. Free delivery is a margin-destroying novelty effect (`−30.96%` variable CM/user)
- Across all **`42,000`** assigned users (ITT, balanced on SRM `p = 0.3389`, city `p = 0.4925`, `100%` fee compliance), free delivery lifted 8-week night orders by **`+14.85%`** (`0.7467` vs `0.6501`, 95% CI `[+9.99%, +19.72%]`, `p = 1.64 × 10⁻¹⁰`; covariate-adjusted `+14.89%`–`+14.93%`).
- **However**, the lift came from **repeat intensity** (`+12.97%`, `p = 1.37 × 10⁻²⁹`), not new night buyers (`+1.67%`, `p = 0.3773`) or basket size (AOV **`+₹0.99`, `+0.21%`, `p = 0.7081`**).
- **Novelty decay eliminated the gain:** lift dropped from **`+36.57%` in Week 9** to **`+7.47%` in Week 15 (`p = 0.0619`)** and **`−0.03%` in Week 16 (`p = 0.9940`, NS)**.
- Waiving the `₹25` fee **cut 8-week Night variable contribution margin by `−₹12.48` per assigned user (`−30.96%`, `p = 4.11 × 10⁻⁴⁸`; `−33.13%` / `−₹12.73` under `−22%` refund sensitivity)**.

---

## Key Risks & Scope Limitations

1. **Demand elasticity on restoring the `₹25` fee:** Static-volume scenarios (`−₹8.10/order` overall Night; Bengaluru `+₹11.49`, Mumbai `+₹4.26`) assume unchanged volume and are **not** demand forecasts. Monitor post-reversal orders closely, even though Week 16 showed negligible lift.
2. **Contribution margin ≠ company net profit:** Calculations exclude corporate G&A, daytime dark-store rent, marketing spend, and fresh-grocery spoilage/write-offs (actual refund losses for non-resellable goods depend on `78%` implied COGS and recovery).
3. **Observation horizon & operational SLA:** Long-term LTV beyond Week 16 is unobserved. Night cancellations (`4.10%` vs `2.49%` Day) and Night refund rates (`2.72%` vs `1.81%` Day) remain elevated despite a looser `15`-min promise (`80.31%` on-time).

---

## Immediate 30-Day Action Plan

1. **Restore `₹25` night delivery fee** (replaces universal free delivery; cuts required break-even density from `61.9` to `37.0` orders/store-night at unchanged overall Night basket/discount mix).
2. **Consolidate low-density night stores** in Hyderabad and Gurugram (e.g., pilot 2 night-enabled hubs instead of 4 per city, cutting fixed cost by `₹2.58L`/city per 8 weeks).
3. **Invest in operational reliability** (target Night cancellation rate from `4.10%` toward `2.5%` Day baseline and investigate higher Night refund rate `2.72%` vs `1.81%`).
