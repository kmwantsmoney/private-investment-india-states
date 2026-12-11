# Determinants of Private Investment Across Indian States: Data, Methodology, and Results

---

## 1. Data Description

### 1.1 Sample Coverage and Sources
We examine an annual state-year panel of $N = 19$ major Indian states over two modern windows and one historical benchmark. Post-2000 states (Jharkhand, Chhattisgarh, Uttarakhand) enter separately from 2004 onward in the modern sample; Telangana is merged back into undivided Andhra Pradesh post-2014 to preserve fixed state boundaries.

1. **Primary Outcome — Registered Factory Capital Formation ($Y^{\text{Factory}}_{i,t}$, 2005–2023, $n = 360$):** Gross Fixed Capital Formation ($\text{GFCF}$) in registered factories from the Reserve Bank of India (*Handbook of Statistics on Indian States [HSIS]*, Table 130, based on the Annual Survey of Industries), scaled by nominal $\text{GSDP}_{i,t}$ (Table 21 / HSIS):
   $$Y^{\text{Factory}}_{i,t} = 100 \times \frac{\text{Factory GFCF}_{i,t}}{\text{Nominal GSDP}_{i,t}}$$
   (Gujarat 2023–24 is unavailable in the 2024–25 RBI release, yielding $n = 360$.)
2. **Secondary Outcome — CMIE Completed Private Projects ($Y^{\text{CMIE}}_{i,t}$, 2005–2019, $n = 285$):** Aggregate value of completed private investment projects in the CMIE CapEx database scaled by nominal $\text{GSDP}_{i,t}$, providing a cross-sector robustness check beyond registered manufacturing.
3. **Historical Benchmark (1995–2023, $n = 463$, $N = 16$ undivided states):** Built by splicing historical RBI HSIS (2015–16 PDF) tables onto 2024–25 RBI Excel series across the $16$ pre-split states ($r = 1.000000$ across all six overlapping series during 2004–2014). Since state power series begin in 2004, the 29-year benchmark omits $\text{power}$ (`Core 5`).

### 1.2 Variable Definitions and Collinearity Screening (`Core 6`)
All explanatory regressors enter predetermined by one year ($t-1$):

$$\mathbf{X}_{i,t-1} = \left(\text{prod}_{i,t-1},\; \text{growth}_{i,t-1},\; \text{capex}_{i,t-1},\; \text{deficit}_{i,t-1},\; \text{credit}_{i,t-1},\; \text{power}_{i,t-1}\right)^\top$$

| Variable | Definition & Official Source | Economic Mechanism |
|---|---|---|
| $Y^{\text{Factory}}_{i,t}$ | $100 \times \text{ASI Factory GFCF}_{i,t} / \text{Nominal GSDP}_{i,t}$ (RBI T. 130) | Registered industrial capital formation (% GSDP) |
| $Y^{\text{CMIE}}_{i,t}$ | $100 \times \text{Completed Private Projects}_{i,t} / \text{Nominal GSDP}_{i,t}$ (CMIE) | Broad cross-sector private investment (% GSDP) |
| $\text{prod}_{i,t-1}$ | $\ln(\text{Factory NVA}_{i,t-1} / \text{Persons Engaged}_{i,t-1})$ (RBI T. 123, 127) | Formal industrial productivity per person |
| $\text{growth}_{i,t-1}$ | $100 \times (\text{Real GSDP}_{i,t-1} / \text{Real GSDP}_{i,t-2} - 1)$ (RBI T. 22 / HSIS) | Real state economic growth (%) |
| $\text{capex}_{i,t-1}$ | $100 \times \text{Govt. Capital Outlay}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 174) | State public capital expenditure (% GSDP) |
| $\text{deficit}_{i,t-1}$ | $100 \times \text{Gross Fiscal Deficit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 164) | State fiscal deficit (% GSDP) |
| $\text{credit}_{i,t-1}$ | $100 \times \text{Commercial Bank Credit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 156) | Regional bank credit depth (% GSDP) |
| $\text{power}_{i,t-1}$ | $\ln(\text{Electricity per Capita}_{i,t-1})$ (RBI T. 138, AP/TS weighted) | Physical electricity infrastructure |

Three variables from exploratory runs were excluded after diagnostic verification: (i) $\text{wage}_{i,t-1}$, which correlates at $r_{\text{between}} = +0.832$ with $\text{prod}$ ($\text{VIF}_{\text{between}}(\text{prod}) = 8.072$); (ii) $\text{road}_{i,t-1}$, which ends in 2019–20, has $14$ reclassification jumps $>30\%$, and correlates at $r_{\text{between}} = -0.717$ with $\text{prod}$; and (iii) $\text{size}_{i,t-1}$ ($\ln$ real GSDP), which mechanically shares nominal GSDP with the ratio dependent variable and drops to statistical null ($p_{\text{wild}} = 0.540$) when investment is measured in real rupees per capita. Under `Core 6`, $\text{VIF}_{\text{within}} \in [1.07, 1.14]$ and $\text{VIF}_{\text{between}} \in [1.40, 2.82]$.

### 1.3 Descriptive Statistics

| Variable | Obs. | Mean | Std. Dev. | Within SD | Min. | Max. |
|---|---:|---:|---:|---:|---:|---:|
| **$Y^{\text{Factory}}_{i,t}$ (% GSDP, 2005–23)** | 360 | 3.132 | 2.542 | 1.873 | $-0.713$ | 14.572 |
| **$\text{prod}_{i,t-1}$ ($\ln$ Rs/person)** | 360 | 13.282 | 0.597 | 0.423 | 10.762 | 14.764 |
| **$\text{growth}_{i,t-1}$ (%)** | 360 | 6.970 | 4.479 | 4.385 | $-12.098$ | 20.517 |
| **$\text{capex}_{i,t-1}$ (% GSDP)** | 360 | 2.426 | 1.147 | 0.703 | 0.471 | 6.462 |
| **$\text{deficit}_{i,t-1}$ (% GSDP)** | 360 | 2.795 | 1.608 | 1.407 | $-2.966$ | 12.375 |
| **$\text{credit}_{i,t-1}$ (% GSDP)** | 360 | 36.056 | 19.650 | 5.053 | 10.327 | 114.142 |
| **$\text{power}_{i,t-1}$ ($\ln$ kWh/capita)** | 360 | 6.549 | 0.725 | 0.245 | 4.357 | 7.726 |
| **$Y^{\text{CMIE}}_{i,t}$ (% GSDP, 2005–19)** | 285 | 2.480 | 2.762 | 2.322 | 0.000 | 17.534 |
| **$Y^{\text{Factory, 29-yr}}_{i,t}$ (1995–2023, 16 states)** | 463 | 3.141 | 2.606 | — | $-0.744$ | 21.022 |
| **$\text{prod}_{i,t-1}$ (1995–2023, 16 states)** | 463 | 12.835 | 0.787 | — | 11.069 | 14.764 |

*(Negative Factory GFCF values occur rarely when annual asset disposals/depreciation deductions exceed gross additions; negative fiscal deficits denote budget surpluses.)*

---

## 2. Econometric Methodology

### 2.1 Model 1: Year-to-Year Two-Way Fixed Effects (TWFE)
To isolate short-run within-state changes from permanent state heterogeneity ($\alpha_i$) and nationwide shocks ($\gamma_t$):

$$Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}$$

Double-demeaning both sides removes $\alpha_i$ and $\gamma_t$:

$$\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}$$

where $\beta_k$ identifies how annual deviations in predictor $X_k$ above a state's own baseline and national annual cycle predict next-year private investment. Because $\alpha_i$ sweeps out state means, Model 1 omits slow cross-state level variation.

### 2.2 Model 2: Averaged-Out Mundlak Between–Within Model
Traditional Random Effects requires $\operatorname{Cov}(\alpha_i, \mathbf{X}_{i,t-1}) = \mathbf{0}$, which fails across states. Following Mundlak (1978) and Bell & Jones (2015), we parameterize $\alpha_i = \sum_{k=1}^{6} \delta_k \bar{X}_{k,i} + \eta_i$ on balanced panels (`2005–2022` Factory $n = 342$; `2005–2019` CMIE $n = 285$; `1995–2022` RBI $n = 448$) via orthogonal decomposition:

$$\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1}, \qquad X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}$$

$$Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_k^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_k^{\text{between}} \bar{X}_{k,i} + u_{i,t}$$

On balanced panels (Wooldridge, 2019), $\hat{\beta}_k^{\text{within}} = \hat{\beta}_k^{\text{TWFE}}$ identically, while $\hat{\beta}_k^{\text{between}}$ equals the exact slopes from collapsing all series to $N = 19$ state averages ($\bar{Y}_i = \theta_0 + \sum_k \theta_k \bar{X}_{k,i} + \nu_i$), while enabling state-clustered wild bootstrap inference rather than small-sample ($df = 12$) OLS tests.

### 2.3 Wild Cluster Bootstrap Inference
With only $G = 19$ state clusters ($16$ in 1995–2023), asymptotic cluster-robust standard errors over-reject (Cameron, Gelbach, & Miller, 2008). We report $p_{\text{wild}}$ from $B = 9{,}999$ Rademacher cluster draws under $H_0: \beta_j = 0$, forming $Y^{*(b)}_{i,t} = \hat{f}^{(0)}_{i,t} + w_i^{(b)} \hat{r}^{(0)}_{i,t}$ with $w_i^{(b)} \in \{-1, +1\}$ per state:

$$p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\!\left(|t^{*(b)}_j| \ge |t^{\text{actual}}_j|\right)}{B + 1}$$

---

## 3. Final Results and Economic Interpretation

### 3.1 Model 1 Results (Year-to-Year TWFE)

| Variable ($t-1$) | Coef. ($\hat{\beta}_k$) | Cluster SE | Cluster $p$ | Wild $p$ | 1-SD Effect (pp) | 1-SD Effect (SD) |
|---|---:|---:|---:|---:|---:|---:|
| **Primary: RBI Factory GFCF (`2005–2023`, $n=360$, $R^2_{\text{within}}=0.104$, $R^2_{\text{total}}=0.698$)** | | | | | | |
| $\text{prod}$ | **$+1.462$** | $0.505$ | $0.010$ | **$<0.001^{***}$** | **$+0.329$** | **$+0.223$** |
| $\text{power}$ | $+2.240$ | $1.590$ | $0.176$ | $0.230$ | $+0.219$ | $+0.149$ |
| $\text{growth}$ | $+0.036$ | $0.049$ | $0.471$ | $0.520$ | $+0.112$ | $+0.076$ |
| $\text{deficit}$ | $+0.074$ | $0.065$ | $0.271$ | $0.288$ | $+0.091$ | $+0.062$ |
| $\text{capex}$ | $-0.055$ | $0.279$ | $0.846$ | $0.913$ | $-0.036$ | $-0.024$ |
| $\text{credit}$ | $-0.009$ | $0.029$ | $0.759$ | $0.765$ | $-0.031$ | $-0.021$ |
| **Secondary: CMIE Invest (`2005–2019`, $n=285$, $R^2_{\text{within}}=0.019$, $R^2_{\text{total}}=0.385$)** | | | | | | |
| $\text{prod}$ | **$+0.983$** | $0.464$ | $0.048$ | **$0.022^{*}$** | **$+0.221$** | **$+0.101$** |
| $\text{credit}$ | $+0.056$ | $0.056$ | $0.329$ | $0.362$ | $+0.161$ | $+0.074$ |
| $\text{deficit}$ | $+0.111$ | $0.120$ | $0.366$ | $0.372$ | $+0.129$ | $+0.059$ |
| $\text{capex}$ | $-0.058$ | $0.304$ | $0.851$ | $0.865$ | $-0.037$ | $-0.017$ |
| $\text{growth}$ | $-0.010$ | $0.047$ | $0.833$ | $0.854$ | $-0.031$ | $-0.014$ |
| $\text{power}$ | $-0.298$ | $2.181$ | $0.893$ | $0.901$ | $-0.028$ | $-0.013$ |
| **Historical RBI (`1995–2023`, `Core 5`, $n=463$, $R^2_{\text{within}}=0.031$, $R^2_{\text{total}}=0.613$)** | | | | | | |
| $\text{prod}$ | **$+1.470$** | $0.446$ | $0.005$ | **$0.014^{*}$** | **$+0.269$** | — |

*Robustness:* $\text{prod}$ passes $19/19$ leave-one-state-out iterations on Factory GFCF ($p_{\text{wild}} \in [0.0001, 0.0063]$), $15/19$ on CMIE, and $16/16$ on 1995–2023 ($p_{\text{wild}} \in [0.0088, 0.0345]$); holds without COVID-19 (2020, $p_{\text{wild}} = 0.0007$), under 95th-percentile winsorization ($p_{\text{wild}} = 0.0006$ Factory; $0.032$ CMIE), with tax controls ($p_{\text{wild}} = 0.0007$), at lag $t-2$ ($p_{\text{wild}} = 0.017$ Factory), and for 3-year cumulative Factory investment ($p_{\text{wild}} = 0.005$).

### 3.2 Model 2 Results (Averaged-Out Mundlak Between Terms)

| State-Average ($\bar{X}_i$) | Factory Coef ($R^2_b=0.835$) | Factory OLS $p$ | Factory Wild $p$ | CMIE Coef ($R^2_b=0.669$) | CMIE OLS $p$ | CMIE Wild $p$ |
|---|---:|---:|---:|---:|---:|---:|
| $\text{prod}_b$ | **$+2.497$** | $0.001$ | **$0.007^{**}$** | **$+1.528$** | $0.033$ | $0.112$ |
| $\text{growth}_b$ | **$+0.772$** | $0.025$ | **$0.016^{*}$** | $+0.051$ | $0.856$ | $0.847$ |
| $\text{capex}_b$ | **$-0.737$** | $0.073$ | **$0.046^{*}$** | $+0.050$ | $0.907$ | $0.902$ |
| $\text{deficit}_b$ | $-0.478$ | $0.138$ | $0.403$ | $-0.532$ | $0.102$ | $0.353$ |
| $\text{credit}_b$ | $-0.033$ | $0.035$ | $0.294$ | $-0.023$ | $0.176$ | $0.589$ |
| $\text{power}_b$ | $+0.076$ | $0.882$ | $0.902$ | $+1.034$ | $0.095$ | $0.138$ |

*(In the `1995–2022` RBI long-panel Mundlak regression [$n=448$, $N=16$], $\hat{\beta}_{\text{growth}}^{\text{between}} = +1.114$ [$p_{\text{wild}} = 0.038$] and $\hat{\beta}_{\text{prod}}^{\text{between}} = +2.585$ [$p_{\text{clustered}} = 0.006$, $p_{\text{wild}} = 0.066$].)*

### 3.3 Economic Interpretation
1. **Formal Manufacturing Productivity ($\text{prod}$) Drives Both Horizons:** A $+1$ within-state SD increase in formal factory productivity ($\approx +25\%$) predicts $+0.329$ pp of GSDP in next-year Factory GFCF and $+0.221$ pp in CMIE projects. Consistent with agglomeration externalities and local supplier ecosystems in Indian manufacturing (Ghani, Kerr, & O'Connell, 2014), productive industrial hubs trigger immediate brownfield expansion.
2. **Real Growth ($\text{growth}$) Acts via the Long-Run Accelerator:** Short-run annual growth shocks do not reliably lift next-year investment ($p_{\text{wild}} = 0.520$), whereas sustained multi-year growth strongly separates high-investment states in Model 2 ($\hat{\beta}^{\text{between}}_{\text{growth}} = +0.772, p_{\text{wild}} = 0.016$; 1995–2022 $+1.114, p_{\text{wild}} = 0.038$), matching flexible accelerator behavior (Blejer & Khan, 1984; Greene & Villanueva, 1991).
3. **Government Capital Outlays ($\text{capex}$):** Annual `capex` is neutral year-to-year ($-0.055, p_{\text{wild}} = 0.913$). The negative cross-state coefficient ($\hat{\beta}^{\text{between}}_{\text{capex}} = -0.737, p_{\text{wild}} = 0.046$) reflects compensatory public infrastructure spending in lagging states with smaller GDPs alongside mixed capital-budget composition (Bahal, Raissi, & Tulin, 2018; Blejer & Khan, 1984).
4. **Bank Credit, Deficits, and Power:** Monetary cycles are shared nationally and absorbed by Year Fixed Effects $\gamma_t$, while total power per capita mixes subsidized agricultural supply with industrial reliability.
5. **Causal Caveat:** Without randomized state assignment or external instruments, Model 1 establishes temporal precedence and predictive consistency while Model 2 captures long-run equilibrium alignment rather than strict experimental causation.
