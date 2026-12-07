# India Empirical Dataset (2004–2022): State Taxation, Infrastructure & Ease of Doing Business

**Output Directory:** `c:/Users/HP/Desktop/Antigravity/uni_course/india_data_2004_2022/`  
**Temporal Scope:** **2004–2022** (`year = 2004..2022`, aligned to Indian Fiscal Year `2004-05` through `2022-23`).

---

## 1. Deliverables Summary

| File | Granularity | Rows × Cols Scope | Primary Purpose |
| :--- | :--- | :--- | :--- |
| `india_macro_2004_2022.csv` | All-India Annual | 19 yrs (`2004-05`..`2022-23`) | Macro SOTR vs GDP/Centre/General Govt tax, macro infra (ES + WDI), WB Doing Business, Fraser EFW, WGI |
| `india_state_panel_2004_2022.csv` | State/UT × Year | 36 States/UTs × 19 yrs (`684` rows) | State SOTR, raw & spliced GSDP, `SOTR/GSDP (%)`, `SOTR/India GDP (%)`, Capital Outlay, 7 infra series, T&D losses, BRAP EoDB |
| `india_doing_business_detailed_2004_2020.csv` | Economy × Year | India, Delhi, Mumbai × 17 yrs (`51` rows) | World Bank Historical Doing Business (`DB04–DB20`) all 10 topic scores |
| `india_state_eodb_brap_efsi.csv` | State/UT Cross-Section | 36 States/UTs | DPIIT BRAP (`2015–2022`), Cato/Indicus EFSI (`2013` + verified `2005–2011` benchmarks), WB *Doing Business in India 2009* 17-city ranks |

---

## 2. Primary Data Sources

1. **Taxation & Macroeconomic Accounts**
   - **States' Own Tax Revenue (SOTR):** Reserve Bank of India (*State Finances: A Study of Budgets* / *Handbook of Statistics on Indian States*), sourced via `indiagraphs.com` (`2004-05`–`2022-23` Actuals) and verified against RBI `HSIS 2018-19` Table 134 and `indiabudget.gov.in` **Economic Survey 2025-26** Statistical Appendix Table 2.6, **Economic Survey 2019-20** Table 2.9, and **Economic Survey 2014-15** Table 2.12.
   - **State GSDP (Current Prices):** RBI *Handbook of Statistics on Indian States* vintages (`2004-05` base & `2011-12` base) compiled by ITIHAS (`github.com/itihas-data/itihas`).
   - **India Nominal GDP (`2011-12` Series):** CSO/NSO **Economic Survey 2025-26** Statistical Appendix Table 1.6 (`2004-05` to `2022-23`).
   - **Central & General Government Tax Revenue:** Economic Survey (`2009-10` Table 2.18, `2014-15` Tables 2.9 & 2.12, `2019-20` Tables 2.5, 2.9 & 2.10, `2025-26` Tables 2.3, 2.6 & 2.7), Union Budget (`indiabudget.gov.in` for `2004-05`–`2006-07` Centre Gross Tax), and World Bank WDI (`GC.TAX.TOTL.GD.ZS`).
2. **Infrastructure**
   - **State-level:** Central Electricity Authority (*Per Capita Power Availability* & *Installed Generating Capacity*), Ministry of Road Transport & Highways (*National Highways*, *State Highways*, *Total Roads* via RBI `HSIS` / `360analytika`), Ministry of Railways (*Railway Route km*), Department of Telecommunications (*Telephones per 100*), RBI *State Finances* (*Capital Outlay*), and RBI `HSIS 2018-19` Table 116 (*Electricity Transmission & Distribution Losses*, `2004-05`–`2016-17`).
   - **National:** Economic Survey Statistical Appendices (Tables 1.25A, 1.25B, 1.26, 1.28) + World Bank **WDI** (`api.worldbank.org/v2`).
3. **Ease of Doing Business (EoDB) & Institutional Proxies**
   - **National:** World Bank *Doing Business* Historical Archive (`Historical-Data--DB04-DB20-.xlsx`, `DB04–DB20`) and published global ranks (`DB06–DB20`).
   - **Continuous `2004–2022` Proxies:** Fraser Institute *Economic Freedom of the World* (`fi_index`, `fi_reg`, `fi_sog`, `fi_legprop` via University of Gothenburg QoG Jan 2025) & World Bank *Worldwide Governance Indicators* (`RQ`, `GE`, `RL`, `CC` via WB API `source=3`).
   - **Subnational / State-level:** DPIIT **BRAP** (`2015–2017` via RBI `HSIS 2018-19` Table 115; `2019` ranks via RBI/DPIIT Sept 2020; `2020` cohorts via PIB June 30, 2022; `2022` recognition tiers via PIB Sept 2024), Cato/Indicus *Economic Freedom of the States of India 2013* (Bibek Debroy & Laveesh Bhandari), and World Bank/IFC *Doing Business in India 2009* (17-city benchmark).

---

## 3. Critical Methodological Notes & Known Data Breaks

1. **GSDP Base-Year Splicing (`2004-05` vs `2011-12` Series):**  
   RBI/MOSPI GSDP transitions from `2004-05` base (`2004-05`..`2010-11`) to `2011-12` base (`2011-12`..`2022-23`), creating an artificial ~8–13% level jump in `2011-12` if concatenated raw. `india_state_panel_2004_2022.csv` reports **both**:
   - `sotr_pct_gsdp_raw`: Raw `SOTR / GSDP` using each period's own base (`04-base` through `2010-11`, `11-base` from `2011-12`).
   - `sotr_pct_gsdp_spliced`: Consistent `2011-12` series using back-spliced GSDP (`GSDP_04(t) × [GSDP_11(2011-12) / GSDP_04(2011-12)]` per state). Recommended for panel regressions.
2. **Andhra Pradesh / Telangana Bifurcation (June 2014):**  
   While MOSPI/ITIHAS GSDP provides back-casted bifurcated GSDP series for AP and Telangana before 2014, RBI SOTR (`Table 134`), Capital Outlay, Power, National Highways, and T&D Losses report **undivided Andhra Pradesh** through `2013-14` and separate states from `2014-15`. This pipeline **sums** `AP + Telangana` GSDP for `2004-05` through `2013-14` (and computes the undivided `2011-12` splice ratio) so `SOTR/GSDP` has no artificial spike in `2013-14`. Note that MoRTH `Total Roads` & `State Highways` and `Railway Route` separate Telangana starting col `2014` (`2013-14`).
3. **Economic Survey Macro SOTR Scope Shift (`2017-18`):**  
   Before `ES 2025-26` (i.e., in `ES 2014-15` and `ES 2019-20`), "State Governments' Own Tax Revenue" **excluded** Union Territories with Legislatures (NCT Delhi & Puducherry). From `2017-18` onward (`ES 2025-26` Table 2.6), Economic Survey includes NCT Delhi & Puducherry (`All States & UTs with Legislature`), matching RBI `Table 134`. `india_macro_2004_2022.csv` supplies **both** `states_sotr_all_uts_pct_gdp` and `states_sotr_excl_uts_pct_gdp` over the full `2004-05`–`2022-23` period so there is zero break.
4. **Jammu & Kashmir / Ladakh, Puducherry & DNH/Daman-Diu Notes:**  
   Puducherry enters RBI *State Finances* SOTR & Capital Outlay in `2005-06` (`2004-05` is blank in RBI sources). J&K became two UTs in Oct 2019 (`Ladakh` has no legislature); MOSPI ITIHAS first separates Ladakh GSDP (`₹6,564.69 cr`) in `2022-23`. Daman & Diu and Dadra & Nagar Haveli merged in Jan 2020; pre-merger rows are preserved consistently across time, with BRAP 2020/2022 combined tags noted.
5. **World Bank Doing Business Discontinuation (`2021–2022`) & Subnational EoDB Shifts:**  
   - **World Bank Doing Business** was formally **discontinued in September 2021**; the final edition is `DB2020` (`year=2020`), leaving `2021` and `2022` blank for DB rank/score (successor *B-READY* began in 2024). Use continuous `efw_fraser_*` and `wgi_*` indicators for uninterrupted `2004–2022` analysis.
   - **World Bank WDI `GC.TAX.TOTL.GD.ZS`** omits `2019–2021` and prints an anomalous GFS partial-reporting drop to `6.93%` in `2022`; prefer the official **Economic Survey** fiscal series (`centre_net_tax_pct_gdp` and `general_govt_tax_pct_gdp_11series`).
   - **DPIIT BRAP** started only in **2015**, switched from `% scores + numerical ranks` (`2015–2017`) to `ranks only` (`2019`), then `4 performance cohorts` (`2020`, released June 2022), and `Top Performer / Reform Recognition tiers` (`2022`, released Sept 2024). Pre-2015 subnational business climate relies on Cato/Indicus **EFSI** (`2005–2013`), **DB India 2009** (17 cities), and **Electricity T&D Losses** (Economic Survey 2016-17 Ch. 13 governance proxy).
6. **Infrastructure Cutoff & Alignment Notes:**  
   - RBI/MoRTH/Railways/DoT "as on 31 March of year $t+1$" snapshots (`2005`..`2023`) are aligned to fiscal years `2004-05`..`2022-23` (`year=2004..2022`). Note `national_highways_km` `2021-22` (`2022*`) and `2022-23` (`2023**`) are as on Dec 31, 2021/2022, and **`2019-20` (`2020`) NH is missing** in MoRTH's RBI release.
   - MoRTH state-wise **Total Roads** & **State Highways** end at `2018-19` (`col=2019`, *Basic Road Statistics 2018-19*), matching the RBI/360 table cutoff (`ES 2025-26` national Total Roads extends to `2021-22` = `6,592.8` thousand km).
   - DoT state **Teledensity** reflects telecom circles (see `telecom_circle_note`: AP includes Telangana; Mumbai & Kolkata reported separately; CG/JH/UK/NE-II merged into parent circles from `2010-11` onward).

---

## 4. Column Dictionaries

### A. `india_macro_2004_2022.csv`
- `year`, `fiscal_year`: Calendar start year (`2004..2022`) and Indian FY (`2004-05..2022-23`).
- `gdp_current_inr_cr`: Nominal GDP at current market prices (`2011-12` series, ₹ Crore, ES 2025-26 Table 1.6).
- `states_sotr_all_uts_inr_cr`, `states_sotr_all_uts_pct_gdp`: Sum of all 31 States & UTs with Legislatures SOTR (₹ Crore & `% of GDP`).
- `states_sotr_excl_uts_inr_cr`, `states_sotr_excl_uts_pct_gdp`: Sum of 29 States excl. NCT Delhi & Puducherry (`% of 2011-12 GDP`).
- `es_published_sotr_pct_gdp`: Contempoaneous `% of GDP` printed in Economic Survey (note scope shifts at `2017-18` and GDP base shifts at `2010-11`).
- `centre_net_tax_inr_cr`, `centre_net_tax_pct_gdp`: Central Govt Tax Revenue net of States' share (₹ Crore & `% of 2011-12 GDP`).
- `general_govt_tax_inr_cr`, `general_govt_tax_pct_gdp_11series`: Combined Centre + States Tax Receipts (ES series `2007-08..2022-23`; Union Budget Gross Centre Tax + States excl-UT SOTR `2004-05..2006-07`).
- `wdi_central_tax_pct_gdp`: WDI `GC.TAX.TOTL.GD.ZS`.
- `states_capital_outlay_inr_cr`: All States & UTs Capital Outlay (₹ Crore; `2022-23` is Revised Estimate).
- `power_avail_per_capita_kwh`, `power_td_losses_pct_rbi`, `power_installed_cap_utilities_gw`, `power_installed_cap_total_gw`, `power_generation_utilities_bkwh`, `power_generation_total_bkwh`: CEA / RBI Table 116 (`2004-05`–`2016-17` T&D losses) / ES Tables 1.25A–B.
- `rail_route_km`, `rail_electrified_000km`, `roads_total_km_rbi_morth`, `roads_total_000km_es`, `national_highways_km`, `state_highways_km`, `teledensity_per_100_dot`: Physical transport & telecom network series.
- `wdi_*`: World Bank WDI macro infrastructure (`gfcf`, `elec_access`, `elec_use`, `air_passengers`, `container_port_teu`, `internet_users`, `mobile`, `broadband`, `lpi_infra`, `lpi_overall`).
- `wb_db_*`, `efw_fraser_*`, `wgi_*`: World Bank Doing Business rank/score, Fraser EFW (`0–10` higher = freer), WGI estimates (`-2.5` to `+2.5`).

### B. `india_state_panel_2004_2022.csv`
- `state`, `is_legislative_sotr_entity`: Canonical State/UT name and indicator (`1` = 31 tax-collecting States/UTs with Legislatures).
- `sotr_inr_cr`, `gsdp_curr_raw_inr_cr`, `gsdp_raw_base_year`, `gsdp_curr_spliced_11_inr_cr`: SOTR and GSDP in `₹ Crore`.
- `sotr_pct_gsdp_raw`, `sotr_pct_gsdp_spliced`: `SOTR / GSDP (%)` (raw base-switching vs `2011-12`-spliced).
- `sotr_pct_india_gdp`: Individual State SOTR as `%` of India Nominal GDP (`gdp_current_inr_cr`).
- `sotr_share_of_all_states_pct`: State's `%` share of national aggregate SOTR.
- `capital_outlay_inr_cr`, `capital_outlay_pct_gsdp_spliced`: Capital outlay (₹ Crore; `2022-23` is RE) and `% of spliced GSDP`.
- `power_avail_per_capita_kwh`, `power_installed_cap_mw`, `national_highways_km`, `state_highways_km`, `total_roads_km`, `railway_route_km`, `teledensity_per_100`, `electricity_td_losses_pct`: State physical infrastructure & power T&D losses (`%`).
- `brap_eodb_score`, `brap_eodb_rank`, `brap_eodb_tier`: State EoDB observations aligned to BRAP years (`2015, 2016, 2017, 2019, 2020, 2022`).
- `telecom_circle_note`, `boundary_note`: Explicit flags for circle aggregations and state reorganizations.
