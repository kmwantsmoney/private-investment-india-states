# Research Methodology & Supporting Literature
**From-Scratch Econometric Explanation of the Year-to-Year (TWFE) and Averaged-Out (Mundlak Between–Within) Models, Inference Strategy, and Academic Literature Support**

---

## 1. Study Design, Data Scope & Variable Selection (`Core 6`)

### 1.1 Empirical Setting and Outcome Measures
This study investigates the state-level determinants of private capital formation across **19 major Indian states** (`Andhra Pradesh [merged with Telangana after 2014]`, `Assam`, `Bihar`, `Chhattisgarh`, `Gujarat`, `Haryana`, `Himachal Pradesh`, `Jharkhand`, `Karnataka`, `Kerala`, `Madhya Pradesh`, `Maharashtra`, `Odisha`, `Punjab`, `Rajasthan`, `Tamil Nadu`, `Uttar Pradesh`, `Uttarakhand`, `West Bengal`) using annual state-year panel data:

1. **Primary Dependent Variable — Registered Factory Capital Formation (`factory`, 2005–2023, `n = 360`):**  
   Official gross fixed capital formation (GFCF) in registered factories from the Reserve Bank of India (*Handbook of Statistics on Indian States*, Table 130, sourced from the Annual Survey of Industries), expressed as a percentage of nominal Gross State Domestic Product (`% of GSDP`). This series avoids single-year lumpy project completion spikes, spans continuously through 2023–24, and produces substantially cleaner within-state signal ($R^2_{\text{within}} = 0.104$, $R^2_{\text{total}} = 0.698$).
2. **Secondary Validation Outcome — CMIE Completed Private Projects (`invest`, 2005–2019, `n = 285`):**  
   Value of private investment projects reported as completed in the Centre for Monitoring Indian Economy (CMIE) CapEx database (`% of GSDP`), serving as a broad cross-sector robustness check beyond registered manufacturing.
3. **29-Year Historical Check (`1995–2023`, `n = 463`):**  
   Unified series across **16 undivided states** (excluding Chhattisgarh, Jharkhand, and Uttarakhand, which separated in 2000), stitched from RBI historical PDFs (*HSIS 2015–16*) and *2024–25* Excel handbooks (with `r = 1.000000` overlap across all six stitched series during 2004–2014).

### 1.2 Clean Explanatory Variables (`Core 6`) & Multicollinearity Screening
Every explanatory predictor $X_{k,i,t-1}$ is lagged by one year (`t-1`) to reduce same-year simultaneity:

| Variable | Exact Definition & Source | Why Included / Tested |
|---|---|---|
| **`prod`** | `log(NVA / Persons Engaged)` — real/per-capita formal factory Net Value Added (RBI Tables 123 & 127) | Captures formal industrial productivity, profitability, and local manufacturing agglomeration |
| **`growth`** | Annual percentage growth rate of constant-price GSDP (`%`, RBI Table 22 / HSIS) | Flexible accelerator / local market demand expansion |
| **`capex`** | State government capital outlay (`% of GSDP`, RBI Table 174) | Tests whether public infrastructure outlays crowd in or substitute for private investment |
| **`deficit`** | State gross fiscal deficit (`% of GSDP`, RBI Table 164) | Measures fiscal discipline vs. government borrowing pressure |
| **`credit`** | Scheduled commercial bank credit outstanding (`% of GSDP`, RBI Table 156, aligned cleanly) | Captures financial depth and regional bank credit availability |
| **`power`** | `log(Power consumption / availability per person)` (RBI Table 138, pop-weighted AP/TS) | Measures core energy infrastructure availability |

#### Why Three Original Variables Were Excluded (`Core 6` Refinement)
Before selecting `Core 6`, we screened Variance Inflation Factors ($VIF_j = 1 / (1 - R_j^2)$) separately within states (over time) and between states (cross-state averages):
- **Excluded `wage` (`log factory pay per person`):** Shared the same employment denominator (`Persons Engaged`) and correlated at **`r = +0.832`** with `prod` across the 19 states, pushing `prod`'s between-state VIF to **`8.072`** (`wage` VIF = `5.976`) and distorting Mundlak between-state slopes (`prod_b` flipped negative to `-0.367`).
- **Excluded `road` (`log state road density`):** Series ends in 2019–20, suffers 14 statistical reclassifications exceeding `30%` in single years, and correlates negatively with `prod` (`r = -0.717`) and `wage` (`r = -0.622`).
- **Excluded `size` (`log real GSDP`):** Mechanically shares the GSDP denominator with `Investment / GSDP`. Replacing the outcome with real rupees per person drove `size` from `-7.80` (`p_clustered = 0.010`) to completely insignificant (`p_wild = 0.540`), proving the negative coefficient was pure ratio arithmetic (`r = +0.725` with `credit`).
- **Result:** Under `Core 6`, **within-state VIFs drop to `1.07–1.14`** and **between-state VIFs drop to `1.40–2.82`** (well below the conservative threshold of `5.0`).

---

## 2. Estimation Strategy: Both Final Models From Scratch

Using panel data ($N = 19$ states over $T = 15\text{–}18$ years) mixes two completely distinct sources of information:
1. **Within-state time variation:** How a single state changes from year to year relative to its own average.
2. **Between-state cross-sectional variation:** Why certain states persistently average 3–4% private investment over 15–18 years while others average ~1%.

Running a naive pooled OLS regression forces a single slope across both dimensions and confounds time-varying policies with permanent geography (ports, resource endowments, historical institutions) and national macro cycles (2008 global crisis, RBI monetary tightening, COVID-19). Our methodology cleanly separates both dimensions using two complementary specifications.

---

### Model 1 (Year-to-Year Dynamics): Two-Way Fixed Effects (TWFE) with Lagged Predictors

#### Intuitive Logic
Ask strictly: *"Comparing each state only against its own multi-year trajectory, and after stripping out national shocks shared across India in that year, does a rise in predictor $X$ this year predict higher private investment next year?"*

#### Mathematical Specification
$$Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}$$

Where:
- $i \in \{1,\dots,19\}$ indexes states and $t$ indexes fiscal years (`2005–2023` Factory; `2005–2019` CMIE).
- **$\alpha_i$ (State Fixed Effects):** Captures all unobserved **time-invariant state heterogeneity** (coastline, terrain, colonial industrial legacy, permanent demographic/cultural baselines). Every state gets its own baseline intercept.
- **$\gamma_t$ (Year Fixed Effects):** Captures all unobserved **nationwide shocks** hitting all states simultaneously in year $t$ (national interest rate changes by the RBI, global commodity booms/busts, national tax reforms like GST, demonetization, COVID-19).
- **$X_{k,i,t-1}$ (1-Year Lagged `Core 6` Regressors):** Predetermined by one period (`t-1`) so contemporaneous shocks to investment in year $t$ do not directly pollute right-hand regressors.
- **$\beta_k$ (Within-State Parameter):** The average short-run response of $Y_{i,t}$ when $X_{k,i,t-1}$ deviates above its state mean and year average.

#### Estimation Mechanics ("Within Transformation" / Double Demeaning)
In `fixest::feols(y ~ x1 + ... + x6 | state + year)`, parameters $\beta_k$ are estimated identically to removing both $\alpha_i$ and $\gamma_t$ by double-demeaning every variable (subtracting state means and year means via alternating projections):
$$\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}$$
Notice the trade-off: **because $\alpha_i$ removes each state's multi-year mean completely, Model 1 cannot estimate slow-moving structural differences between states.**

---

### Model 2 (Averaged-Out Multi-Year Profile): Mundlak Correlated Random Effects (Within–Between Decomposition)

#### Intuitive Logic
How do we recover the long-run differences across India's 19 states ($\alpha_i$ territory) *without* re-introducing omitted-variable bias or invalid Random Effects assumptions?  
Traditional Random Effects assumes unobserved state traits are completely uncorrelated with covariates ($\operatorname{Cov}(\alpha_i, X_{i,t}) = 0$) — almost always false in state data because richer, coastal, well-governed states simultaneously have higher productivity, lower deficits, and deeper credit markets.

**Mundlak (1978)** and **Bell & Jones (2015)** solve this elegantly by splitting every predictor into its **multi-year state average (`_b`)** and its **annual within-state deviation (`_w`)**, estimating both inside one unified equation.

#### Mathematical Decomposition
For each predictor $k \in \{1,\dots,6\}$ in a balanced panel (`2005–2022` Factory, `n = 342`; `2005–2019` CMIE, `n = 285`; `1995–2022` RBI, `n = 448`), compute two orthogonal components:

1. **Between Component (State Multi-Year Average):**
   $$\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1}$$
2. **Within Component (Year-to-Year Deviation From State Mean):**
   $$X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}$$

#### Mathematical Specification
Replacing arbitrary state dummies $\alpha_i$ with $\alpha_i = \sum_k \delta_k \bar{X}_{k,i} + \eta_i$ gives the **Correlated Random Effects / Within–Between equation** (retaining Year Fixed Effects $\gamma_t$):

$$Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_{k}^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_{k}^{\text{between}} \bar{X}_{k,i} + u_{i,t}$$

#### Exact Algebraic Equivalence Properties (Verified Directly in Our Pipeline)
1. **Within Equivalence (`Model 2 Within == Model 1 TWFE`):** Because $\left(X_{k,i,t-1} - \bar{X}_{k,i}\right)$ is strictly orthogonal to $\bar{X}_{k,i}$ on balanced panels (**Wooldridge, 2019; Bell & Jones, 2015**), $\hat{\beta}_{k}^{\text{within}}$ in Model 2 is **mathematically identical** to $\hat{\beta}_k$ in Model 1's TWFE regression (`prod_w = +1.4398` in Balanced Factory `2005–22` in both `refined_results.csv` and `refined_mundlak.csv`).
2. **Between Equivalence (`Model 2 Between == 19-State Cross-Sectional OLS`):** Simultaneously, $\hat{\beta}_{k}^{\text{between}}$ equals the **exact slope coefficients obtained by averaging the dataset down to 19 state means and estimating a 19-observation multiple OLS regression** (`lm(mean_Y ~ mean_Core6)`): e.g., Factory `prod_b = +2.4969`, `growth_b = +0.7722`, `capex_b = -0.7373` ($R^2 = 0.8345$, Adjusted $R^2 = 0.7518$).
3. **Why Estimate Mundlak on Balanced Panels Instead of Only Standalone 19-Row OLS:** Keeping all $N \times T$ observations (`342` or `285`) allows state-clustered and Wild Cluster Bootstrap *p*-values on the between coefficients rather than relying on fragile small-sample homoskedastic OLS (`df = 12`) — catching false positives like `credit` (naive 19-row OLS `p = 0.035` vs. Mundlak wild `p = 0.294`).
4. **Auxiliary Cross-State Checks:** For slow/single-year indicators that consume scarce degrees of freedom in a 19-state regression (e.g., `EFSI 2013`), we supplement Model 2 with 19-state pairwise correlations, **5-year blocks**, and **14-year long differences** (`2018–22` minus `2004–08`, $R^2 = 0.772$).

---

### 2.3 Cluster-Robust Inference & 9,999-Draw Wild Cluster Bootstrap (`p_wild`)

In state-year panels, residuals within the same state are serially correlated over time, violating i.i.d. OLS standard errors. Clustering at the state level (`cluster = ~state`) fixes within-state serial correlation asymptotically — **however, standard asymptotic cluster-robust standard errors assume the number of clusters $G \to \infty$.**

With only **$G = 19$ states** (and `16` in the 1995–2023 panel), asymptotic cluster *p*-values systematically over-reject true nulls (**Cameron, Gelbach, & Miller, 2008**). Therefore, every specification reports **`p_wild`** computed via the **restricted Wild Cluster Bootstrap-*t* (9,999 draws, Rademacher weights)**:

1. **Null-restricted estimation:** To test hypothesis $H_0: \beta_j = 0$, drop variable $j$ from the demeaned regression (`y0 ~ X0[, -j]`) and obtain restricted fitted values $\hat{f}_0$ and restricted residuals $\hat{r}_0$.
2. **Cluster-level sign flips (preserving state dependence):** Draw an independent Rademacher weight $w_i \in \{-1, +1\}$ with probability $0.5$ *for each state $i = 1,\dots,G$* (multiplying every year in state $i$ by the exact same $+1$ or $-1$). Construct bootstrap outcome $Y^* = \hat{f}_0 + w_i \hat{r}_0$.
3. **Recalculate full-model $t$-statistics:** Re-estimate the unrestricted model on $Y^*$ and store the cluster-robust test statistic $|t^*_b|$ across $B = 9,999$ draws.
4. **Empirical *p*-value:** $p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}(|t^*_b| \ge |t_{\text{actual}}|)}{B + 1}$. We require $p_{\text{wild}} < 0.05$ across both datasets and stress tests (leave-one-state-out, outlier winsorization, lag extensions).

---

### 2.4 Summary Comparison & Identification Scope

| Dimension | **Model 1: Year-to-Year (TWFE)** | **Model 2: Averaged Out (Mundlak CRE)** |
|---|---|---|
| **Fixed Effects** | State FE ($\alpha_i$) + Year FE ($\gamma_t$) | Year FE ($\gamma_t$) + State Means ($\bar{X}_{k,i}$) |
| **Source of Variation** | Annual within-state surprises (`X - state mean - year effect`) | *Both* annual surprises (`_w`) and 15–18 yr cross-state levels (`_b`) |
| **Strength** | Eliminates all permanent unobserved state differences ($\alpha_i$) | Recovers slow long-run determinants without invalid RE bias; gives identical within slopes on balanced panels |
| **Limitation** | Discards long-run cross-state differences; absorbs slow policies | Between terms ($\bar{X}_i$) reflect equilibrium co-evolution rather than exogenous shocks |
| **Causal Interpretation** | **Strong temporal precedence & conditional predictability** (predetermined `t-1` / `t-2` lags after removing fixed state/national factors; not RCT causality) | **Descriptive long-run structural alignment** across states (`R² = 0.835` Factory) |

> **Methodological honesty note on causation:** Because states do not receive policies or productivity shocks through randomized lotteries or external instrumental variables, **neither model proves strict experimental causality**. Model 1 establishes that **formal factory productivity (`prod`) consistently precedes and predicts higher private investment** even after stripping out permanent state traits, national macro cycles, linear time trends, COVID-19 shocks, and single-state outliers — while ruling out reliable short-run triggers from `capex`, `credit`, or annual policy changes. Model 2 maps the persistent **multi-year equilibrium traits** shared by high-investing states (`prod`, sustained `growth`, lower `deficit`, and `EFSI`).

---

## 3. Supporting Economic Literature

### 3.1 Econometric & Statistical Method Citations
1. **Mundlak, Y. (1978).** *"On the Pooling of Time Series and Cross Section Data."* *Econometrica*, 46(1), 69–85.  
   - **Link to our study:** Introduces the exact correlated random effects device ($\alpha_i = \bar{x}_i'\gamma + \eta_i$) that lets Model 2 cleanly test cross-state averages alongside within-state slopes without inconsistent Random Effects bias.
2. **Bell, A., & Jones, K. (2015).** *"Explaining Fixed Effects: Random Effects Modeling of Time-Series Cross-Sectional and Panel Data."* *Political Science Research and Methods*, 3(1), 133–153.  
   - **Link to our study:** Argues directly against relying on fixed-effects regressions in isolation (which erase between-unit variation) and demonstrates how the **Within–Between (Mundlak)** framework preserves exact FE `within` parameters while simultaneously uncovering long-run `between` relationships.
3. **Wooldridge, J. M. (2019).** *"Correlated Random Effects Models with Unbalanced Panels."* *Journal of Econometrics*, 211(1), 131–150.  
   - **Link to our study:** Formalizes Mundlak algebraic equivalence under balanced vs. unbalanced subpanels — motivating our use of strictly balanced windows (`2005–2022` Factory, `2005–2019` CMIE, `1995–2022` long RBI) in Model 2.
4. **Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008).** *"Bootstrap-Based Improvements for Inference with Clustered Errors."* *The Review of Economics and Statistics*, 90(3), 414–427.  
   - **Link to our study:** Documents severe false-positive over-rejection when asymptotic cluster-robust standard errors are applied to few clusters ($G < 30$) and establishes the **wild cluster bootstrap-*t*** (our `p_wild`) as the gold-standard small-cluster correction for $G = 19$ Indian states.
5. **MacKinnon, J. G., & Webb, M. D. (2017).** *"Wild Bootstrap Inference for Wildly Different Cluster Sizes."* *Journal of Applied Econometrics*, 32(2), 233–254.  
   - **Link to our study:** Reinforces why Rademacher wild cluster bootstrap verification across leave-one-state-out samples protects inference when Indian states vary widely in economic scale.

### 3.2 Empirical & Theoretical Literature Supporting Our Key Variables

#### A. Why Formal Factory Productivity (`prod`) Drives Short- and Long-Run Investment
- **Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014).** *"Spatial Determinants of Entrepreneurship in India."* *Regional Studies*, 48(6), 1071–1089.  
  - Examining Indian manufacturing and services using establishment microdata, the authors prove strong **agglomeration economies** and the **"Chinitz effect"**: incumbent formal supplier ecosystems, input–output linkages, local workforce capabilities, and physical infrastructure strongly predict subsequent manufacturing entry and investment expansion. This directly explains why higher formal manufacturing output per resident (`prod`) triggers immediate next-year brownfield and cluster investment (`p < 0.001` Factory, `p = 0.022` CMIE, `p = 0.014` 1995–2023).
- **Marshallian Externalities (Sharing, Matching, Learning):** High formal manufacturing value added per capita signals pooled skilled labor, thick intermediate supplier chains, and higher expected return on capital — reducing coordination uncertainty for private firms expanding capacity.

#### B. Why Real Economic Growth (`growth`) Dominates Medium- and Long-Run Investment
- **Blejer, M. I., & Khan, M. S. (1984).** *"Government Policy and Private Investment in Developing Countries."* *IMF Staff Papers*, 31(2), 379–403.  
- **Greene, J., & Villanueva, D. (1991).** *"Private Investment in Developing Countries: An Empirical Analysis."* *IMF Staff Papers*, 38(1), 33–58.  
  - Both foundational developing-country studies adapt the **flexible accelerator framework**: private capital formation adjusts gradually toward desired capacity driven by **sustained real output growth (`growth`)** and higher per-capita income levels, while macroeconomic instability and debt burdens suppress investment. This aligns closely with our findings: `growth` does not produce noisy 1-year responses under TWFE (`t-1`), yet becomes a powerful co-driver over **5-year CMIE blocks (`p = 0.037`)**, **14-year state trajectories (`p = 0.012`)**, and **19-state averages (`Mundlak growth_b p = 0.016`; `1995–2022 growth_b p = 0.038`)**.

#### C. Why State Government `capex` Fails Short-Run FE & Shows Negative Cross-State Correlation
- **Blejer, M. I., & Khan, M. S. (1984)** *(op. cit.)* distinguish **infrastructure public capital** (which crowds in private firms over time) from **non-infrastructure / compensatory public capital spending** (which can substitute for or displace private capital).
- **Bahal, G., Raissi, M., & Tulin, V. (2018).** *"Crowding-out or crowding-in? Public and private investment in India."* *World Development* (initially IMF WP/15/264, 2015).  
  - Using CMIE CapEx data in a structural VECM framework, the authors show that crowding-in vs. crowding-out in India operates through **long-run cointegrating dynamics** and structural reform regimes rather than 1-year contemporaneous jumps.
- **Chakraborty, P., & co-authors (NIPFP Sub-National Fiscal Policy Literature):** Analyze Indian state-level capital outlay composition, FRBM fiscal rules, and regional inequality in fiscal capacity. States with weaker private industrial bases and lower revenue capacity run higher public capex-to-GSDP ratios as compensatory development expenditure — directly explaining both why short-run `capex` fails (`1–5` year lags & `PIM` capital stock) and why Mundlak **`capex_b = -0.737` (`p = 0.046`)** turns negative across states. Meanwhile, states maintaining tighter **fiscal discipline** correlate with higher private factory investment (`deficit r = -0.469, p = 0.043` across 19 states, consistent with **Greene & Villanueva, 1991**).

#### D. Why Economic Freedom (`EFSI 2013`) Aligns Across States While Short Checklist Rankings (`BRAP`) Do Not
- **Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013).** *Economic Freedom of the States of India 2013* (Academic Foundation / Cato Institute framework).  
  - Adapting Fraser Institute freedom metrics to Indian states, this work shows that states with stronger rule of law, lighter regulatory friction, and market-friendly governance sustain higher growth and private capital attraction — matching our cross-state correlation (`EFSI r = +0.478, p = 0.039` with CMIE investment), while modern RBI/CSEP project-tracking work explains why short-window administrative checklist rankings (like 2016–18 `BRAP`) lag behind ground-level project realization.

---

## 4. Complete Reference List

- Bahal, G., Raissi, M., & Tulin, V. (2018). Crowding-out or crowding-in? Public and private investment in India. *World Development*, 109, 323–333. (IMF Working Paper WP/15/264, 2015).
- Bell, A., & Jones, K. (2015). Explaining fixed effects: Random effects modeling of time-series cross-sectional and panel data. *Political Science Research and Methods*, 3(1), 133–153.
- Blejer, M. I., & Khan, M. S. (1984). Government policy and private investment in developing countries. *IMF Staff Papers*, 31(2), 379–403.
- Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. *The Review of Economics and Statistics*, 90(3), 414–427.
- Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013). *Economic Freedom of the States of India 2013*. New Delhi: Academic Foundation.
- Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014). Spatial determinants of entrepreneurship in India. *Regional Studies*, 48(6), 1071–1089.
- Greene, J., & Villanueva, D. (1991). Private investment in developing countries: An empirical analysis. *IMF Staff Papers*, 38(1), 33–58.
- MacKinnon, J. G., & Webb, M. D. (2017). Wild bootstrap inference for wildly different cluster sizes. *Journal of Applied Econometrics*, 32(2), 233–254.
- Mundlak, Y. (1978). On the pooling of time series and cross section data. *Econometrica*, 46(1), 69–85.
- Wooldridge, J. M. (2019). Correlated random effects models with unbalanced panels. *Journal of Econometrics*, 211(1), 131–150.
