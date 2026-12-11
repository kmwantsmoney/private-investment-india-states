# What Drives Private Investment Across Indian States?

Empirical panel econometric study of private investment across **19 major Indian states (2005–2023)** and a unified **16-state historical extension (1995–2023)**, building upon the baseline specification in `Aarjav243/private-investment-india-states`.

## Key Findings at a Glance
- **Clean Recommended Model (`Core 6`):** Removing severe collinearity (`wage`, `road`) and GSDP denominator bias (`size`) drops between-state VIFs from `8.07` to `1.40–2.82`. Using official **RBI Factory Capital Formation (`Table 130`, `2005–2023`, `n = 360`)** as the primary outcome and **CMIE Completed Projects (`2005–2019`, `n = 285`)** as the companion check, **formal manufacturing productivity (`prod`, log factory value added per capita)** is the sole consistent short-run driver (`coef = +1.462`, `wild p < 0.001` Factory; `coef = +0.983`, `wild p = 0.022` CMIE).
- **Robustness Across Time and Space:** `prod` passes **`19/19`** leave-one-state-out checks on Factory GFCF, **`15/19`** on CMIE Core 6, COVID-19 (`2020`) exclusion, 95th-percentile outlier capping, `t-2` lags, and a stitched **29-year unified RBI dataset (`1995–2023`, `16/16` LOO, `wild p = 0.014`)**.
- **Short Run vs. Long Run Determinants Overview:** While government `capex`, bank `credit`, fiscal `deficit`, `power`, and annual `growth` do not drive 1-year fluctuations reliably, **5-year blocks**, **14-year long differences (`2018–22` vs `2004–08`)**, and **clean Mundlak cross-state averages** show that states with persistently higher private investment combine **higher factory productivity (`prod`)**, **faster sustained growth (`growth`)**, **lower fiscal deficits**, and **stronger market freedom (`EFSI 2013`)**.

---

## Documentation & Reports
- **Full Research Paper (`Determinants of Private Investment across Indian States : Short-run and Long-run` + Appendices A–E):** [Compiled `.pdf`](report/Research_Paper.pdf) | [Word OMML `.docx`](report/Research_Paper.docx) | [LaTeX `.tex`](docs/Research_Paper.tex)
- **Minimal Report Section (Data Description + Stats, Methodology & Final Results in LaTeX):** [LaTeX `.tex`](docs/Data_Methodology_Results.tex) | [Compiled `.pdf`](report/Data_Methodology_Results.pdf) | [Word OMML `.docx`](report/Data_Methodology_Results.docx) | [Markdown](docs/Data_Methodology_Results.md)
- **Simple Everyday Plain-English Summary (Start Here!):** [docs/Plain_English_Findings.md](docs/Plain_English_Findings.md) | [Word `.docx`](report/Plain_English_Findings.docx)
- **Research Methodology & Supporting Literature (LaTeX Notation):** [docs/Methodology.md](docs/Methodology.md) | [Word w/ Native Equations `.docx`](report/Methodology_LaTeX.docx) | [LaTeX Source `.tex`](docs/Methodology.tex) | [Typeset `.pdf`](report/Methodology.pdf)
- **Complete Technical Log, All Tables & Q&A Guide (Markdown):** [docs/Experimentation_and_Findings.md](docs/Experimentation_and_Findings.md)
- **Formatted Technical Report (`.docx`):** [report/Experimentation_and_Findings.docx](report/Experimentation_and_Findings.docx) (rebuilt directly from `results/*.csv` via `report/make_experiment_doc.py`)
- **Original Baseline Report (`.docx`):** [report/Private_Investment_Report.docx](report/Private_Investment_Report.docx)

---

## Repository Layout
```text
├── code/
│   ├── 01_cmie.R ... 05_mundlak.R, check_panel.R, demo.R   # Original 9-var CMIE pipeline
│   ├── 06_refined_model.R                                  # Core 6 model, VIF audit, Factory & CMIE LOO
│   ├── 07_robustness_and_extensions.R                      # Denominator tests, extra controls, lags/PIM, ML CV, 5-yr/14-yr overview
│   ├── 08_long_panel_1995_2023.py                          # Stitches HSIS 2015-16 PDF + 2024-25 RBI Excel (1993-2023)
│   └── 09_long_panel_models.R                              # 29-yr Core 5 TWFE, era splits, Mundlak, 16-state LOO
├── data/
│   ├── rbi/                                                # Official RBI Excel handbooks & HSIS 2015-16 PDF
│   └── extra/                                              # Clean public state series (SOTR, T&D losses, BRAP EoDB, EFSI 2013, NH/Rail)
├── docs/
│   ├── Plain_English_Findings.md                           # Non-technical everyday summary of all findings
│   ├── Research_Paper.tex                                  # Full standard economics paper + Appendices A-E
│   ├── Data_Methodology_Results.tex / .md                  # Minimal report section (data, methodology, results)
│   ├── Methodology.md                                      # From-scratch LaTeX-notated TWFE, Mundlak & literature
│   ├── Methodology.tex                                     # Standalone LaTeX source (compiles to Methodology.pdf)
│   ├── Experimentation_and_Findings.md                     # Complete experimentation log, VIF/robustness tables & Q&A
│   └── figures/                                            # Publication figures generated from results/*.csv
├── report/
│   ├── make_report.py                                      # Builds original baseline report
│   ├── make_experiment_doc.py                              # Generates docs/figures/* & Experimentation_and_Findings.docx
│   ├── make_plain_english_doc.py                           # Generates Plain_English_Findings.docx
│   ├── make_methodology_doc.py                             # Generates Methodology_LaTeX.docx (native Word OMML equations)
│   ├── make_report_section_doc.py                          # Generates minimal Data_Methodology_Results.docx
│   ├── make_research_paper.py                              # Generates full Research_Paper.tex & Research_Paper.docx
│   ├── Research_Paper.pdf                                  # Compiled standard economics paper PDF
│   ├── Data_Methodology_Results.pdf                        # Compiled minimal report section PDF
│   └── Methodology.pdf                                     # Compiled 4-page LaTeX PDF
└── results/                                                # All regression, VIF, LOO, ML, and long-horizon output CSVs
```

---

## Reproducing the Full Pipeline

> **Data note:** Raw CMIE project-level CapEx files are licensed proprietary data and are excluded via `.gitignore`. All **public RBI/EoDB datasets (`data/`)**, **analysis scripts (`code/`)**, **complete result CSVs (`results/`)**, and **report/figure builders (`report/`)** are included. To regenerate charts and `.docx` reports without CMIE raw files, run step 9 directly; to re-run R scripts from scratch (`01`–`07`), place `capex_private_completed_2004_2020.csv` under `~/cmie_data/`.

```powershell
# 1. Baseline 9-variable CMIE pipeline (requires ~/cmie_data/capex_private_completed_2004_2020.csv)
Rscript code/01_cmie.R
Rscript code/02_panel.R
Rscript code/check_panel.R
Rscript code/03_models.R
Rscript code/04_checks.R
Rscript code/05_mundlak.R

# 2. Refined Core 6 model + RBI Factory GFCF extension + comprehensive robustness & long-horizon suite
Rscript code/06_refined_model.R
Rscript code/07_robustness_and_extensions.R

# 3. Unified 29-year 16-state RBI panel (1995-2023, uses only public files under data/rbi/)
python code/08_long_panel_1995_2023.py
Rscript code/09_long_panel_models.R

# 4. Rebuild charts (docs/figures/) and Word report (report/Experimentation_and_Findings.docx) from results/*.csv
python report/make_experiment_doc.py
```
