# Research Methodology & Supporting Literature
**From-Scratch Econometric Formulation of the Year-to-Year (TWFE) and Averaged-Out (Mundlak Between–Within) Models, Wild Cluster Bootstrap Inference, and Academic Foundations**

---

## 1. Study Design, Data Scope & Variable Selection (`Core 6`)

### 1.1 Empirical Setting and Outcome Measures
Let $i \in \{1, \dots, N\}$ index major Indian states ($N = 19$ in the modern sample: Andhra Pradesh [combined with Telangana post-2014], Assam, Bihar, Chhattisgarh, Gujarat, Haryana, Himachal Pradesh, Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Odisha, Punjab, Rajasthan, Tamil Nadu, Uttar Pradesh, Uttarakhand, and West Bengal) and let $t$ index fiscal years. Three complementary panel datasets are constructed:

1. **Primary Dependent Variable — Registered Factory Capital Formation ($Y^{\text{Factory}}_{i,t}$, 2005–2023, $n = 360$):**  
   Gross Fixed Capital Formation ($\text{GFCF}$) in registered factories from the Reserve Bank of India (*Handbook of Statistics on Indian States*, Table 130 / Annual Survey of Industries), scaled by nominal Gross State Domestic Product ($\text{GSDP}_{i,t}$):
   $$Y^{\text{Factory}}_{i,t} = 100 \times \frac{\text{Factory GFCF}_{i,t}}{\text{Nominal GSDP}_{i,t}}$$
   This series avoids single-year lumpy project-completion distortions, spans continuously through 2023–24, and substantially improves signal-to-noise ($R^2_{\text{within}} = 0.104$, $R^2_{\text{total}} = 0.698$).
2. **Secondary Validation Outcome — CMIE Completed Private Projects ($Y^{\text{CMIE}}_{i,t}$, 2005–2019, $n = 285$):**  
   Value of private investment projects reported as completed in the Centre for Monitoring Indian Economy (CMIE) CapEx database expressed as a percentage of nominal $\text{GSDP}_{i,t}$, providing a broad cross-sector robustness check.
3. **29-Year Historical Benchmark (1995–2023, $n = 463$, $N = 16$ states):**  
   Unified series across $16$ undivided major states (excluding Chhattisgarh, Jharkhand, and Uttarakhand created in 2000), stitched from RBI historical PDFs (*HSIS 2015–16*) and *2024–25* Excel handbooks. Every overlapping series during 2004–2014 achieves exact agreement ($r = 1.000000$).

### 1.2 Clean Explanatory Vector ($\mathbf{X}_{i,t-1}$, `Core 6`) & Multicollinearity Screening
All explanatory variables enter predetermined by one period ($t-1$) to prevent contemporaneous same-year feedback:

$$\mathbf{X}_{i,t-1} = \left(\text{prod}_{i,t-1},\; \text{growth}_{i,t-1},\; \text{capex}_{i,t-1},\; \text{deficit}_{i,t-1},\; \text{credit}_{i,t-1},\; \text{power}_{i,t-1}\right)^\top$$

| Variable | Formal Definition & RBI Source | Economic Mechanism |
|---|---|---|
| $\text{prod}_{i,t-1}$ | $\ln\!\left(\dfrac{\text{Factory NVA}_{i,t-1}}{\text{Persons Engaged}_{i,t-1}}\right)$ (Tables 123 & 127) | Formal industrial labor productivity, profitability, and manufacturing agglomeration |
| $\text{growth}_{i,t-1}$ | $100 \times \left(\dfrac{\text{Real GSDP}_{i,t-1}}{\text{Real GSDP}_{i,t-2}} - 1\right)$ (Table 22 / HSIS) | Flexible accelerator and regional demand expansion |
| $\text{capex}_{i,t-1}$ | $100 \times \dfrac{\text{Govt. Capital Outlay}_{i,t-1}}{\text{Nominal GSDP}_{i,t-1}}$ (Table 174) | Public capital crowding-in vs. compensatory fiscal spending |
| $\text{deficit}_{i,t-1}$ | $100 \times \dfrac{\text{Gross Fiscal Deficit}_{i,t-1}}{\text{Nominal GSDP}_{i,t-1}}$ (Table 164) | State fiscal discipline vs. debt/borrowing crowding-out |
| $\text{credit}_{i,t-1}$ | $100 \times \dfrac{\text{Bank Credit}_{i,t-1}}{\text{Nominal GSDP}_{i,t-1}}$ (Table 156) | Regional banking depth and credit supply |
| $\text{power}_{i,t-1}$ | $\ln\!\left(\text{Power Supply per Capita}_{i,t-1}\right)$ (Table 138, AP/TS weighted) | Core electricity infrastructure availability |

#### Why Three Baseline Variables Were Excluded (`Core 6` Refinement)
Multicollinearity was diagnosed separately on within-state demeaned data ($\tilde{X}_{k,i,t}$) and cross-state means ($\bar{X}_{k,i}$) via Variance Inflation Factors:

$$\text{VIF}_j = \frac{1}{1 - R_j^2}$$

where $R_j^2$ is the coefficient of determination from regressing covariate $j$ on all remaining covariates.
- **Exclusion of $\text{wage}_{i,t-1}$ ($\ln$ factory pay per person):** Shares the employment denominator with $\text{prod}_{i,t-1}$ and exhibits $r = +0.832$ between-state correlation with $\text{prod}$, inflating $\text{VIF}_{\text{between}}(\text{prod})$ to $8.072$ ($\text{VIF}_{\text{between}}(\text{wage}) = 5.976$) and inverting Mundlak's between-state $\text{prod}$ coefficient to $-0.367$.
- **Exclusion of $\text{road}_{i,t-1}$ ($\ln$ road density):** Series terminates in 2019–20, exhibits $14$ single-year administrative reclassifications exceeding $30\%$, and correlates strongly negatively with $\text{prod}$ ($r = -0.717$) and $\text{wage}$ ($r = -0.622$).
- **Exclusion of $\text{size}_{i,t-1}$ ($\ln$ real GSDP):** Shares $\text{GSDP}_{i,t}$ in the left-hand denominator $Y_{i,t} = \text{Investment}_{i,t} / \text{GSDP}_{i,t}$. Expressing investment in constant rupees per capita drives the coefficient on $\text{size}$ from $-7.80$ ($p_{\text{clustered}} = 0.010$) to statistical null ($p_{\text{wild}} = 0.540$), proving it was pure ratio-denominator arithmetic ($r = +0.725$ with $\text{credit}$).
- **Resulting Collinearity Profile:** Under `Core 6`, within-state VIFs satisfy $\text{VIF}_{\text{within}} \in [1.07, 1.14]$ and between-state VIFs satisfy $\text{VIF}_{\text{between}} \in [1.40, 2.82]$ (all well below the standard threshold $\text{VIF} < 5$).

---

## 2. Econometric Framework: Both Final Models From Scratch

Panel observations $(i, t)$ combine **within-state temporal variation** (annual deviations around a state's baseline) with **between-state cross-sectional variation** (persistent multi-decade level gaps across states). Pooled OLS forces a single slope over both dimensions and confounds state policy levers with time-invariant geography ($\alpha_i$) and nationwide business cycles ($\gamma_t$). We cleanly separate short-run dynamics and long-run cross-state determinants using two complementary specifications.

---

### 2.1 Model 1 (Year-to-Year Dynamics): Two-Way Fixed Effects (TWFE) with Lagged Predictors

#### Intuition
Model 1 conducts a strict within-state comparison: *"After subtracting each state's permanent baseline and removing every nationwide shock shared across India in year $t$, does an above-trend increase in predictor $X_k$ during year $t-1$ predict higher private investment in year $t$?"*

#### Specification
$$Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}$$

- **$\alpha_i$ (State Fixed Effects):** Absorbs all unobserved **time-invariant state heterogeneity** (coastal access, mineral endowments, legacy industrial corridors, baseline development).
- **$\gamma_t$ (Year Fixed Effects):** Absorbs all unobserved **common national shocks** in year $t$ (RBI policy-rate cycles, the 2008 global financial crisis, demonetization, GST transition, COVID-19).
- **$X_{k,i,t-1}$ (Lagged `Core 6` Covariates):** Lagged by $1$ year ($t-1$) to mitigate contemporaneous simultaneity within year $t$.
- **$\beta_k$ (Within-State Parameter):** Measures how much $Y_{i,t}$ changes when $X_{k,i,t-1}$ moves above both state $i$'s historical mean and India's year-$(t-1)$ average.

#### Estimation Mechanics (Double-Demeaning / Within Transformation)
Fixed-effects estimation removes $\alpha_i$ and $\gamma_t$ via alternating projections (double demeaning, implemented in `fixest::feols`), yielding transformed variables $\tilde{Y}_{i,t}$ and $\tilde{X}_{k,i,t-1}$:

$$\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}$$

Because $\alpha_i$ eliminates all cross-state mean levels $\bar{X}_{k,i}$, Model 1 identifies purely high-frequency year-to-year movements and intentionally leaves slow cross-state differences unestimated.

---

### 2.2 Model 2 (Averaged-Out Multi-Year Profile): Mundlak Correlated Random Effects (Between–Within)

#### Intuition
To recover why certain states persistently average $3\text{–}4\%$ private investment over 15–18 years while others average $\sim 1\%$, we cannot simply drop $\alpha_i$ into a standard Random Effects (RE) model, because RE imposes the implausible orthogonality condition $\operatorname{Cov}(\alpha_i, \mathbf{X}_{i,t-1}) = \mathbf{0}$. **Mundlak (1978)** and **Bell & Jones (2015)** solve this by modeling unobserved state heterogeneity as a linear function of state covariate means, $\alpha_i = \sum_{k=1}^{6} \delta_k \bar{X}_{k,i} + \eta_i$, and decomposing every regressor into orthogonal within and between parts.

#### Orthogonal Decomposition (On Balanced Panels)
For each predictor $k \in \{1,\dots,6\}$ over balanced windows (`2005–2022` Factory, $n = 342$; `2005–2019` CMIE, $n = 285$; `1995–2022` RBI, $n = 448$):

$$\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1} \qquad\text{and}\qquad X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}$$

#### Mundlak Between–Within Specification
$$Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_{k}^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_{k}^{\text{between}} \bar{X}_{k,i} + u_{i,t}$$

#### Exact Algebraic Equivalence Properties
1. **Within Equivalence ($\hat{\beta}_k^{\text{within}} = \hat{\beta}_k^{\text{TWFE}}$):** Because $(X_{k,i,t-1} - \bar{X}_{k,i}) \perp \bar{X}_{k,i}$ on balanced panels (**Wooldridge, 2019; Bell & Jones, 2015**), estimating Model 2 reproduces Model 1's within-state TWFE slopes identically ($\hat{\beta}_{\text{prod}}^{\text{within}} = +1.4398$ on Balanced Factory `2005–22`, verified programmatically to $10^{-6}$).
2. **Between Equivalence ($\hat{\beta}_k^{\text{between}} = \hat{\beta}_k^{\text{19-State OLS}}$):** Simultaneously, $\hat{\beta}_k^{\text{between}}$ equals the exact slopes obtained by averaging all variables per state into $N = 19$ observations and running cross-sectional OLS, $\bar{Y}_i = \theta_0 + \sum_{k=1}^{6} \theta_k \bar{X}_{k,i} + \nu_i$ (e.g., Factory $\hat{\beta}_{\text{prod}}^{\text{between}} = +2.4969$, $\hat{\beta}_{\text{growth}}^{\text{between}} = +0.7722$, $\hat{\beta}_{\text{capex}}^{\text{between}} = -0.7373$, $R^2 = 0.8345$).
3. **Why Mundlak Over Standalone 19-Row OLS:** Keeping all $N \times T$ observations inside one Mundlak regression preserves those exact cross-state slopes while enabling **state-clustered and 9,999-draw Wild Cluster Bootstrap inference** on $\beta^{\text{between}}$, preventing false positives driven by small-sample normal approximations ($df = 12$) on $N = 19$ rows (e.g., $\text{credit}$ yields naive 19-row OLS $p = 0.035$ vs. Mundlak $p_{\text{wild}} = 0.294$).
4. **Auxiliary Long-Run Checks:** For static indicators that exhaust degrees of freedom in an $N=19$ multiple regression (such as $\text{EFSI}_{2013}$), we complement Model 2 with 19-state pairwise Pearson correlations ($r$), **5-year era blocks**, and **14-year long differences** ($\Delta Y_i = \bar{Y}_{i,2018\text{–}22} - \bar{Y}_{i,2004\text{–}08}$, $R^2 = 0.772$).

---

### 2.3 Inference Protocol: State Clustering & Wild Cluster Bootstrap-$t$ ($B = 9{,}999$)

Errors $\varepsilon_{i,t}$ are serially correlated within states over time, requiring state-clustered variance estimation. However, asymptotic cluster-robust standard errors rely on $G \to \infty$; with only $G = 19$ clusters ($16$ in `1995–2023`), asymptotic $t$-tests severely over-reject true null hypotheses (**Cameron, Gelbach, & Miller, 2008**). Every specification therefore computes **$p_{\text{wild}}$** via the **restricted Wild Cluster Bootstrap-$t$** with Rademacher weights ($B = 9{,}999$ replications):

1. **Null-Restricted Fit:** To test $H_0: \beta_j = 0$, estimate the demeaned regression excluding covariate $j$ to obtain restricted fitted values $\hat{f}^{(0)}_{i,t}$ and restricted residuals $\hat{r}^{(0)}_{i,t}$.
2. **Cluster-Level Sign Resampling:** For each bootstrap draw $b \in \{1,\dots,9999\}$ and each state cluster $i \in \{1,\dots,G\}$, draw an independent Rademacher scalar $w_i^{(b)} \in \{-1, +1\}$ with $\Pr(w_i^{(b)} = 1) = 0.5$ and form synthetic outcomes preserving within-state dependence:
   $$Y^{*(b)}_{i,t} = \hat{f}^{(0)}_{i,t} + w_i^{(b)} \hat{r}^{(0)}_{i,t}$$
3. **Bootstrap Test Statistics:** Re-estimate the unrestricted model on $Y^{*(b)}_{i,t}$ and record the cluster-robust test statistic $t^{*(b)}_j$.
4. **Bootstrap *p*-Value:**
   $$p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\!\left(|t^{*(b)}_j| \ge |t^{\text{actual}}_j|\right)}{B + 1}$$
   Results are deemed statistically significant only when $p_{\text{wild}} < 0.05$.

---

### 2.4 Side-by-Side Comparison & Identification Scope

| Feature | **Model 1: Year-to-Year (TWFE)** | **Model 2: Averaged Out (Mundlak CRE)** |
|---|---|---|
| **Fixed Effects Structure** | State FE ($\alpha_i$) + Year FE ($\gamma_t$) | Year FE ($\gamma_t$) + State Means ($\bar{X}_{k,i}$) |
| **Variation Identified** | High-frequency annual within-state deviations ($\tilde{X}_{k,i,t-1}$) | *Both* annual deviations ($X^{\text{within}}_{k,i,t-1}$) and $15\text{–}18$ yr cross-state averages ($\bar{X}_{k,i}$) |
| **Core Empirical Result** | Only $\text{prod}$ passes consistently: $+1.462$ ($p_{\text{wild}} < 0.001$ Factory), $+0.983$ ($p_{\text{wild}} = 0.022$ CMIE) | Factory ($R^2 = 0.835$): $\text{prod}_b = +2.497$ ($p_{\text{wild}} = 0.007$), $\text{growth}_b = +0.772$ ($p_{\text{wild}} = 0.016$), $\text{capex}_b = -0.737$ ($p_{\text{wild}} = 0.046$) |
| **Identification Scope** | **Strong temporal precedence & predictive stability** (not experimental RCT causality) | **Long-run equilibrium co-evolution** across $N = 19$ states |

> **Methodological Caveat on Causation:** Because state policies and productivity realizations are observational rather than assigned via randomized lotteries or external instrumental variables, **neither model claims strict experimental causality**. Model 1 establishes **robust temporal precedence** ($\text{prod}_{i,t-1}$ and $\text{prod}_{i,t-2}$ consistently precede private investment after controlling for permanent state heterogeneity, national shocks, linear trends, COVID-19, and all $19/19$ single-state drops), while Model 2 documents persistent multi-year structural relationships.

---

## 3. Supporting Economic Literature

### 3.1 Econometric & Statistical Foundations
- **Mundlak, Y. (1978).** *"On the Pooling of Time Series and Cross Section Data."* *Econometrica*, 46(1), 69–85.  
  Formulates unobserved unit effects as linear projections on group covariate averages ($\alpha_i = \bar{\mathbf{x}}_i'\boldsymbol{\delta} + \eta_i$), providing the exact foundation for Model 2.
- **Bell, A., & Jones, K. (2015).** *"Explaining Fixed Effects: Random Effects Modeling of Time-Series Cross-Sectional and Panel Data."* *Political Science Research and Methods*, 3(1), 133–153.  
  Critiques standalone FE for discarding cross-sectional differences and formalizes the Within–Between (Mundlak) estimator used to recover both short- and long-run effects jointly.
- **Wooldridge, J. M. (2019).** *"Correlated Random Effects Models with Unbalanced Panels."* *Journal of Econometrics*, 211(1), 131–150.  
  Establishes exact conditions for within–between algebraic equivalence across balanced vs. unbalanced panels, motivating our balanced estimation windows in Model 2.
- **Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008).** *"Bootstrap-Based Improvements for Inference with Clustered Errors."* *The Review of Economics and Statistics*, 90(3), 414–427; and **MacKinnon, J. G., & Webb, M. D. (2017).** *"Wild Bootstrap Inference for Wildly Different Cluster Sizes."* *Journal of Applied Econometrics*, 32(2), 233–254.  
  Demonstrate finite-cluster over-rejection when $G < 30$ and validate Rademacher wild cluster bootstrap-$t$ inference across states of heterogeneous size.

### 3.2 Substantive Literature Supporting Our Variables & Findings
- **Formal Factory Productivity ($\text{prod}$) — Agglomeration & Supplier Externalities:**  
  **Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014).** *"Spatial Determinants of Entrepreneurship in India."* *Regional Studies*, 48(6), 1071–1089.  
  Shows using Indian establishment microdata that pre-existing formal manufacturing density, local input–output supplier linkages (the "Chinitz effect"), workforce capability, and infrastructure strongly predict subsequent manufacturing expansion — supporting our consistent short- and long-run $\text{prod}$ finding.
- **Sustained Economic Growth ($\text{growth}$) — Flexible Accelerator Principle:**  
  **Blejer, M. I., & Khan, M. S. (1984).** *"Government Policy and Private Investment in Developing Countries."* *IMF Staff Papers*, 31(2), 379–403; and **Greene, J., & Villanueva, D. (1991).** *"Private Investment in Developing Countries: An Empirical Analysis."* *IMF Staff Papers*, 38(1), 33–58.  
  Demonstrate in developing economies that private capital formation adjusts toward desired capacity via sustained real GDP growth (supporting our significant 5-year CMIE blocks, 14-year Factory differences, and Mundlak $\text{growth}_b$), while fiscal imbalances constrain private investment (aligning with our negative cross-state fiscal deficit correlation $r = -0.469, p = 0.043$).
- **Public Capital Outlays ($\text{capex}$) — Crowding-In Delays & Compensatory Spending:**  
  **Bahal, G., Raissi, M., & Tulin, V. (2018).** *"Crowding-out or crowding-in? Public and private investment in India."* *World Development*, 109, 323–333 (originally IMF WP/15/264).  
  Using CMIE CapEx data in an SVECM framework, establishes that Indian public-private capital interactions evolve across long-run cointegrating horizons and structural policy regimes rather than instantaneous 1-year jumps. Alongside **Blejer & Khan (1984)** and **Chakraborty / NIPFP** studies on Indian state capital budget composition and fiscal capacity gaps, this explains both the absence of short-run `capex` effects and negative cross-state $\text{capex}_b$ ($-0.737, p_{\text{wild}} = 0.046$) as capital-scarce states spend higher public shares compensatorily.
- **Economic Freedom ($\text{EFSI}_{2013}$) — Sub-National Governance Quality:**  
  **Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013).** *Economic Freedom of the States of India 2013*. New Delhi: Academic Foundation.  
  Links lighter regulatory friction, stronger rule of law, and market openness across Indian states to higher growth and capital attraction (consistent with our 19-state correlation $r = +0.478, p = 0.039$ on CMIE investment).
