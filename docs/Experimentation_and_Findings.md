# What Drives Private Investment in Indian States?
**Full Experimentation Log, Recommended Model (`Core 6`), Historical 1995–2023 Validation, and Viva Q&A Defense**

> **The 30-second plain-English answer:**  
> We tested dozens of statistical models, machine learning algorithms, extra policy indicators, multi-year lags, and a unified 29-year state dataset (`1995–2023`). Across every test, **only one variable reliably predicts higher private investment in the following year: how productive each person is in a state's formal manufacturing sector (`prod` — factory value added per person).**  
> In our final clean model (`Core 6`) using official RBI Factory Capital Formation (`2005–2023`, `n = 360`), `prod` has coefficient **`+1.462` (`wild p < 0.001`)** and passes **all 19 leave-one-state-out checks**, COVID removal, outlier capping, and a 2-year lag. Government capital spending (`capex`), bank `credit`, fiscal `deficit`, `power` per person, and annual `growth` do **not** predict 1-year jumps reliably — **yet when we zoom out from annual zig-zags to 5–15 year state averages and long differences**, states with higher private investment clearly stand out for **higher factory productivity, faster sustained growth, cleaner fiscal discipline (lower deficits), and greater economic freedom (`EFSI`)**.

---

## 1. Where We Started: Benchmarking the Original 9-Variable Model

Our study began by reproducing Aarjav's baseline repository (`private-investment-india-states`), which tracked **19 major Indian states from 2005 to 2019** (`285` state-year observations) using **CMIE private project completions as a percentage of state GDP (`invest`)**. Every predictor was lagged by one year (`t-1`) and estimated with **Two-Way Fixed Effects (TWFE)** and **Wild Cluster Bootstrap** inference:

- **What Two-Way Fixed Effects means in plain English:** It is a strict *"state vs. itself"* comparison. Subtracting each state's own average removes permanent traits (coastline, geography, legacy industrial base), and subtracting each year's national average removes country-wide shocks (2008 financial crisis, 2016 demonetization, COVID-19). The regression asks: *when a state improves faster than its own history and the rest of India this year, does private investment jump next year?*
- **Why Wild Cluster Bootstrap matters:** With only 19 states, textbook standard errors can overstate confidence. Re-sampling state shocks 9,999 times via a wild bootstrap checks whether a result could happen by chance.

### Baseline Findings & Hidden Cracks (`results/fe_results.csv`, `results/outlier_results.csv`, `results/mundlak_results.csv`)

In the original 9-variable CMIE model (`capex`, `deficit`, `credit`, `growth`, `size`, `power`, `road`, `prod`, `wage`), **only `prod` reached statistical significance** (`coef = +1.163`, `p_clustered = 0.051`, `p_wild = 0.030`), while `size` (`log real GSDP`) looked strongly negative (`coef = -7.803`, `p_clustered = 0.010`, `p_wild = 0.066`). However, four structural problems appeared under stress checks:

1. **Noisy completion spikes:** CMIE books an entire refinery or power plant in the year it finishes. Within-state $R^2$ was only **`0.056`**, and taking `log(invest)` wiped out `prod` (`p_wild = 0.698`).
2. **A hidden GSDP denominator trap:** Because `invest = completed Rs / GSDP`, a booming state economy (`size`) mathematically enlarges the denominator, making larger GDP appear to *hurt* investment next year even if actual rupee investment never fell.
3. **Severe predictor overlap (multicollinearity):** Across states, factory productivity (`prod`) and factory wages (`wage`) correlated at **`r = +0.832`**, while `road` density correlated negatively with both (`r = -0.717` with `prod`, `r = -0.622` with `wage`). In Mundlak's between-state split, this overlap caused `prod_b` to flip negative (**`-0.367`**, `p_wild = 0.778`).
4. **Fragile outlier & state sensitivity:** Dropping states one by one broke significance in **5 out of 19** CMIE tests (`Bihar`, `Himachal Pradesh`, `Jharkhand`, `Odisha`, `Rajasthan`; `14/19` passed), and capping extreme top 5% spikes pushed `prod` slightly above 0.05 (`p_wild = 0.051`).

---

## 2. Full Experimentation Log: Everything We Tested

Before finalizing any simplification, we tested whether machine learning, alternative outcome definitions, extra policy variables, multi-year lags, or accumulated public capital stocks could extract more signal from the data (`code/07_robustness_and_extensions.R`).

### 2A. Machine Learning & Objective State Clusters (`results/exp_clusters_and_ml.csv`)

- **Can non-linear ML or shrinkage beat linear regression?** After removing state and year fixed effects from the 285 CMIE observations, we evaluated 5-fold cross-validated out-of-sample RMSE:
  - **Null (predict zero deviation):** `2.1824` (% of GSDP)
  - **Ridge (`lambda = 100`):** `2.1735` (barely `0.4%` improvement — shrinks noisy weights slightly)
  - **Linear OLS:** `2.1979`
  - **GAM Splines (`REML`):** `2.2189` (slightly overfits)
  - **CART Decision Tree (`rpart`):** `2.3722` (`+8.7%` worse error — splits chase random noise)
  - **Lesson:** The limitation is **not** missed non-linearities or secret interaction trees; year-to-year CMIE timing swings are genuinely noisy (`~2.18` pp of GSDP residual noise).
- **Unsupervised `k-means` (`k = 3`, blind to investment):** Grouping states solely on their economic profiles produced three sensible tiers:
  - *Cluster 1 (6 traditional / lower-factory states):* Assam, Bihar, Kerala, Punjab, Uttar Pradesh, West Bengal
  - *Cluster 2 (6 major industrial hubs):* Andhra Pradesh, Gujarat, Haryana, Karnataka, Maharashtra, Tamil Nadu
  - *Cluster 3 (7 fast-growing resource & hill states):* Chhattisgarh, Himachal Pradesh, Jharkhand, Madhya Pradesh, Odisha, Rajasthan, Uttarakhand
  - Interacting each focal variable with cluster membership confirmed `prod` works reliably inside Cluster 1 (`coef = +1.136`, `p_wild = 0.039`), whereas neither `credit` (`p = 0.150–0.476`) nor `capex` (`p = 0.523–0.851`) turned significant inside any tier.

### 2B. Proving the GSDP Denominator Trap & Smoothing CMIE (`results/exp_denominator_fix.csv`)

| Outcome Specification (`CMIE 9-var`, `t-1` unless noted) | `n` | Within $R^2$ | `size` Coef (`p_wild`) | `prod` Coef (`p_wild`) | Takeaway |
|---|---:|---:|---:|---:|---|
| Baseline: `completed / year-t GSDP` | 285 | `0.056` | `-7.80` (`0.066`) | `+1.16` (`0.030*`) | `size` looks big because GSDP sits in denominator |
| Divide by smooth **trend GSDP** | 285 | `0.053` | `-7.59` (`0.067`) | `+1.07` (`0.036*`) | Trend size still tracks `size` closely |
| Divide by **lagged GSDP (`t-1`)** | 285 | `0.066` | `-9.86` (`0.046*`) | `+1.31` (`0.035*`) | Still inside ratio denominator |
| **Pure Real Rs per person (level)** | 285 | `0.034` | **`-1472.8` (`0.540`)** | `+103.2` (`0.836`) | **Removing GSDP kills `size` completely** |
| **Log `(1 + real Rs per person)`** | 285 | `0.046` | **`-1.77` (`0.529`)** | `-0.06` (`0.902`) | **Confirms `size` was pure ratio arithmetic** |
| **Smoothed 2-yr avg `invest` (`t-2`)** | 266 | **`0.124`** | `-8.71` (`0.056`) | **`+1.06` (`0.022*`)** | Cutting completion spikes doubles Within $R^2$ |
| **Smoothed 3-yr avg `invest` (`t-3`)** | 247 | **`0.156`** | `-8.33` (`0.038*`) | **`+1.03` (`0.045*`)** | Triples Within $R^2$; `growth` emerges (`+0.057, p=0.004**`) |

### 2C. Extra Policy Variables Added (`results/exp_extra_vars.csv`)

Using clean public series under `data/extra/`, we tested five additional policy factors inside the baseline FE model:

- **State Own Tax Revenue (`sotr`, 2005–2019):** Zero year-to-year impact (`coef = +0.037`, `p_wild = 0.948`).
- **Electricity T&D Losses (`td_loss`, 2005–2017, `n = 247`):** Zero year-to-year impact (`p_wild = 0.950`).
- **National Highways & Rail Density (`nh_dens`, `rail_dens`, replacing broken state `road`):** Insignificant (`p_wild = 0.851` and `0.912`).
- **Ease of Doing Business (`BRAP` 2016–2018 vs. `EFSI` 2013):** `BRAP` only covers 3 years (`n = 57`), where checklist catch-up creates a noisy negative within-state slope (`-0.027`, `p_wild = 0.043` alone; `0.089` with controls). Over 15 years across states, **Economic Freedom (`EFSI 2013`)** correlates strongly and positively with CMIE private investment (**`r = +0.478`, `p = 0.039`**).

### 2D. Multi-Year Lags (`t-1` to `t-5`), Public Capital Stock (`PIM`), and No-Year-FE (`results/exp_lags_and_capex.csv`)

- **Lag sweep `t-1` through `t-5` (9-var CMIE):** `prod` leads at `t-1` (`p_wild = 0.030`), `deficit` briefly turns positive at `t-2` (`p_wild = 0.035`, `prod` `0.091`), `growth` turns significant at `t-3` (`p_wild = 0.034`), nothing substantive holds at `t-4` (beyond denominator `size`), and nothing passes `0.05` at `t-5`.
- **Public Capital Stock (`capstock`) via Perpetual Inventory Method (`5%` depreciation):** Replacing annual government `capex` flows with cumulative built public capital stock still produces zero short-run boost (`CMIE capstock p_wild = 0.729`; `Factory capstock p_wild = 0.605`), while `prod` in Factory jumps even stronger (`+1.784`, **`p_wild < 0.001`**).
- **3-Year Cumulative Investment (`t..t+2` on `t-1 Core 6`):** Factory responds cleanly (`prod = +4.436`, **`p_wild = 0.005`**), while lumpy CMIE weakens (`p_wild = 0.169`).
- **Dropping Year FE (`State FE only`):** Leaves `prod` significant (`p_wild = 0.021`) and brings out national bank `credit` (`p_wild = 0.009`), confirming why `credit` disappeared earlier: monetary and credit cycles are national, so Year Fixed Effects absorb them!

---

## 3. The Final Clean Model: `Core 6` + RBI Factory GFCF

Because the diagnostic audit proved that three original variables injected severe overlap and bias without helping year-to-year prediction, we built **`Core 6`** (`code/06_refined_model.R`, results in `results/refined_vif.csv` and `results/refined_results.csv`):

- **Dropped `wage`:** Correlates `r = +0.832` with `prod` across states (`between VIF = 8.07` for `prod` and `5.98` for `wage`). Keeping both distorted between-state slopes.
- **Dropped `road`:** Ends in 2020, suffers 14 statistical reclassifications `>30%/yr` (`data/extra/README_CODEBOOK.md`), and correlates `r = -0.717` with `prod` and `-0.622` with `wage`.
- **Dropped `size`:** Mechanically induces the GSDP denominator bias (`r = +0.725` with `credit`; vanishes when outcomes are in Rs/person).
- **Primary Outcome Upgrade — RBI Factory Capital Formation (`Table 130`, `2005–2023`, `n = 360`):** Official Annual Survey of Industries data covers registered industrial capital formation cleanly through `2023`, avoids lump-sum project timing distortions, and raises within-state $R^2$ from `0.019` (CMIE Core 6) to **`0.104`** (total $R^2$ **`0.698`** vs `0.385`). **CMIE (`2005–2019`, `n = 285`)** remains our companion check.

![Collinearity Reduction and Core 6 Results](figures/fig1_collinearity_and_core6.png)

### Final `Core 6` Regression Table (`results/refined_results.csv` & `results/refined_vif.csv`)

| Predictor (Lagged `t-1`) | VIF (Within / Between) | Factory Coef (2005–23) | Factory 1-SD Effect | Factory Wild *p* | CMIE Coef (2005–19) | CMIE Wild *p* |
|---|---:|---:|---:|---:|---:|---:|
| **`prod`** (Factory value added/person, log) | `1.14 / 1.44` | **`+1.462`** | **`+0.329`** pp | **`<0.001***`** | **`+0.983`** | **`0.022*`** |
| `power` (Power supply/person, log) | `1.11 / 2.62` | `+2.240` | `+0.219` pp | `0.230` | `-0.298` | `0.901` |
| `growth` (Real GSDP growth, %) | `1.09 / 1.87` | `+0.036` | `+0.112` pp | `0.520` | `-0.010` | `0.854` |
| `deficit` (Gross fiscal deficit, % GSDP) | `1.10 / 1.40` | `+0.074` | `+0.091` pp | `0.288` | `+0.111` | `0.372` |
| `capex` (Govt. capital outlay, % GSDP) | `1.10 / 2.82` | `-0.055` | `-0.036` pp | `0.913` | `-0.058` | `0.865` |
| `credit` (Bank credit, % GSDP) | `1.07 / 1.74` | `-0.009` | `-0.031` pp | `0.765` | `+0.056` | `0.362` |

> [!IMPORTANT]
> **Plain-English magnitude:** When a state raises formal factory output per resident by 1 within-state standard deviation (`+0.225` log points, roughly `~25%`), next year's private factory investment rises by **`+0.329` percentage points of state GDP** (`+0.223` SD of factory investment) — and completed CMIE projects rise by **`+0.221` percentage points**. Every other policy variable sits cleanly between `1.07` and `2.82` VIF and shows no reliable short-run effect (`p_wild >= 0.23`).

---

## 4. Stress-Testing & Historical Validation (29 Years: 1995–2023)

We subjected `Core 6` to extreme sensitivity checks (`code/06_refined_model.R`, `results/refined_loo.csv`) AND stitched RBI's older *Handbook of Statistics on Indian States (HSIS 2015–16 PDF)* with the `2024–25` RBI Excel tables (`code/08_long_panel_1995_2023.py`, `code/09_long_panel_models.R`) across **16 undivided major states from 1995 to 2023** (`n = 463` observations; `Core 5` omitting `power`, which starts later). Every single overlapping series in `2004–2014` verified at Pearson **`r = 1.000000`**.

![Leave-One-Out Stability](figures/fig2_leave_one_out.png)

- **Leave-One-Out State Robustness:**
  - **Factory GFCF (`2005–2023`):** **`19 / 19`** state drops remain significant (`p_wild = 0.0001` to `0.0063`).
  - **CMIE Core 6 (`2005–2019`):** **`15 / 19`** pass `< 0.05` (the 4 borderline drops — HP `0.0502`, UK `0.0511`, CG `0.0661`, OD `0.0803` — all stay positive between `0.05` and `0.08`).
  - **29-Year Unified RBI (`1995–2023`, 16 states):** **`16 / 16`** pass `< 0.05` (`p_wild = 0.0088` to `0.0345`).
- **Additional Robustness Tests (`results/refined_results.csv`, `results/long_1995_2023_results.csv`):**
  - **Balanced `2005–2022` Factory (`n = 342`):** `prod = +1.440`, `p_wild < 0.001`
  - **Excluding COVID `2020` (`n = 341`):** `prod = +1.370`, `p_wild = 0.0007`
  - **Adding Own Tax Revenue (`+SOTR`, `n = 360`):** `prod = +1.471`, `p_wild = 0.0007` (`sotr p = 0.852`)
  - **95th Percentile Outlier Cap:** Factory `p_wild = 0.0006`; CMIE **`p_wild = 0.032`** (fixed from `0.051` in original!)
  - **2-Year Lag (`t-2`):** Factory `prod = +1.454` (`p_wild = 0.017`); CMIE 2-yr smoothed `MA2` (`p_wild = 0.034`)
  - **Era Split in the 29-Year Panel (`long_1995_2023_results.csv`):** During the post-liberalization adjustment decade (`1995–2004`, `n = 160`), `prod` is weak (`+0.132`, `p_wild = 0.865`), whereas the **post-2005 modern industrial era (`2005–2023`, `n = 303`)** drives the full relationship (**`+1.589`, `p_wild = 0.029`**).

![Robustness Forest Plot Across 14 Specifications](figures/fig3_robustness_forest.png)

---

## 5. Moving Beyond Year-to-Year: Medium- & Long-Run Overview

Why restrict ourselves only to 1-year jumps? Two-Way Fixed Effects intentionally strips out steady multi-decade differences across states. To give a complete determinants overview over **5-year and 15-year horizons**, we ran three complementary models on `Core 6` (`results/exp_medium_long_run.csv` and `results/refined_mundlak.csv`):

| Horizon & Model | What Question It Answers | Key Significant Determinants (`p < 0.05` unless noted) |
|---|---|---|
| **Short Run (1-yr TWFE)** | When a state beats its own trend this year, what lifts investment next year? | **`prod`** only (`+1.462`, `p < 0.001` Factory; `+0.983`, `p = 0.022` CMIE) |
| **Medium Run (5-yr Blocks)** | Over 5-year policy cycles (with State + Era FE), what moves investment? | **`prod`** in Factory (`+4.657`, `p = 0.022`, Within $R^2 = 0.445$); **`growth`** in CMIE (`+0.307`, `p = 0.037`) |
| **Long Changes (14-yr Diffs, `2018–22` minus `2004–08`)** | Which states saw the biggest 14-year expansion in private investment? | **`prod`** (`+3.194`, `p = 0.002`) + **`growth`** (`+0.257`, `p = 0.012`), $R^2 = 0.772$ (`n = 19`) |
| **Cross-State Profile (Clean Mundlak & 19-State Means)** | Which states attract persistently higher private investment over 15–18 years? | **`prod`** (`r = +0.724`, `p < 0.001`; Mundlak `prod_b = +2.497`, `p = 0.007`), **`growth`** (`r = +0.579`, `p = 0.009`; `growth_b = +0.772`, `p = 0.016`), lower **`deficit`** (`r = -0.469`, `p = 0.043`), better **`EFSI 2013`** (`r = +0.478`, `p = 0.039` CMIE), lower `capex_b` (`-0.737`, `p = 0.046`) |

![Short Run vs Long Run Horizons](figures/fig4_horizons_and_long_run.png)

---

## 6. Progress Made Compared to the Original Repository

| Dimension | Original Baseline (`Aarjav243`) | Refined Study (`Core 6` + Extensions) |
|---|---|---|
| **Collinearity & Predictors** | 9 vars (`wage`+`prod` `r=0.832`; between VIF up to `8.07`) | **Clean `Core 6`** (dropped `wage`, `road`, `size`; between VIF **`1.40–2.82`**) |
| **Primary Dependent Variable** | CMIE completions (lumpy, ends 2019, Within $R^2 = 0.056$) | **RBI Factory GFCF through 2023** (clean census/ASI, Within $R^2 = 0.104$, `n=360`) + CMIE check |
| **GSDP Denominator Bias** | `size = -7.80` misread as big states deterring investment | **Diagnosed & proved mechanical** via Rs/person test (`size p = 0.540` → removed) |
| **Leave-One-Out Robustness** | `14/19` pass on CMIE; `95th` cap fails (`p = 0.051`) | **`19/19`** Factory; **`15/19`** CMIE; `95th` cap passes cleanly (`p < 0.001` & `0.032`) |
| **Long-Run Mundlak Accuracy** | `prod_b` flipped falsely negative (`-0.367`, `p = 0.778`) | **Restored:** `prod_b = +2.497` (`p = 0.007`) & `growth_b = +0.772` (`p = 0.016`) |
| **Historical Span** | 15 years (`2005–2019`), 19 states | **29 years (`1995–2023`)**, 16 states (`16/16` LOO, `p = 0.014`, `r = 1.000` splice) |
| **Methodological Scope** | Single 1-yr FE + fragile System GMM | Multi-horizon overview: 1-yr FE + ML/clusters + 5-yr blocks + 14-yr diffs (`R2 = 0.77`) |

---

## 7. Viva / Examiner Q&A Defense Guide

### Q1. How come ONLY factory productivity (`prod`) works consistently year after year?
Because private industrial capital formation in India responds quickly to **agglomeration and brownfield expansion** — factories adding machinery and assembly lines where skilled workers, supplier ecosystems, and profitable operations already exist. Higher formal manufacturing value added per capita (`prod`) directly reflects both firm profitability and local industrial capability, making it an immediate year-ahead signal (`p < 0.001` in ASI factories, `p = 0.022` in CMIE, `p = 0.014` across 29 years of RBI data).

### Q2. Why did government capital spending (`capex`) fail even with multi-year lags and Public Capital Stock (`PIM`)?
Four practical mechanisms explain why state budget `capex` does not move next-year private investment in a fixed-effects panel:
1. **Composition:** State capital outlay pools irrigation, rural housing, and administrative buildings together with industrial corridors.
2. **Counter-cyclical timing:** States often raise public works spending during economic slowdowns precisely when private investors hold back.
3. **Gestation lags:** Major highways and grids take 4–8 years from budget allocation to factory commissioning, smearing any single annual lag.
4. **Structural substitution across states:** Lower-private-investment states (like Assam, Bihar, or hill states) often run higher public capex relative to GSDP (`Mundlak capex_b = -0.737, p = 0.046`).

### Q3. Why did bank `credit`, fiscal `deficit`, `power`, and `growth` look quiet year-to-year — and where do they actually matter?
Two-Way Fixed Effects strips out national monetary policy (`RBI` repo rates and national credit waves) via **Year Fixed Effects**. Indeed, dropping Year FE immediately restores bank `credit` (`p = 0.009`). Meanwhile, state power figures aggregate subsidized agricultural electricity with industrial supply, masking factory reliability. Most importantly, macro fundamentals shape investment over **5-to-15-year trajectories rather than single-year zig-zags**: across our medium/long-run models, higher private investment goes hand in hand with **faster sustained GSDP growth** (`14-yr diff p = 0.012`; cross-state `r = +0.579`), **lower fiscal deficits** (`r = -0.469`, `p = 0.043`), and **stronger market freedom (`EFSI 2013`, `r = +0.478`, `p = 0.039`)**.

### Q4. How do you prove this isn't reverse causality or driven by Gujarat and Maharashtra?
All predictors are strictly lagged (`t-1`), `prod` stays significant at **`t-2`** (`p = 0.017` Factory; `p = 0.034` smoothed CMIE `MA2`) and predicts **3-year cumulative factory investment** (`p = 0.005`), and dropping **any** single state — Gujarat, Maharashtra, Tamil Nadu, Haryana, Odisha, or Bihar — leaves `prod` significant at `p < 0.01` across `19/19` Factory checks (`2005–2023`) and `p < 0.035` across `16/16` historical checks (`1995–2023`).

### Q5. Why didn't you use System GMM from the original repository as the main model?
With only `N = 19` states, Aarjav's System GMM used `20–22` instruments (more instruments than state clusters) alongside the collinear `wage`+`prod`+`road` bundle, pushing `prod` to `p = 0.805` while loading on collinear `wage` and `power`. Clean TWFE + wild bootstrap (for short-run within-state changes) paired with `Core 6` Mundlak, 5-year blocks, and 14-year differences (for long-run cross-state determinants) avoids finite-sample instrument bias completely.
