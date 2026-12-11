"""Build full standard economics working paper with complete appendices:
  - docs/Research_Paper.tex
  - report/Research_Paper.pdf (compiled via TinyTeX pdflatex)
  - report/Research_Paper.docx (Times New Roman + booktabs + native Word OMML equations + figures)

Title: "Determinants of Private Investment across Indian States : Short-run and Long-run"

Run from project root:
    python report/make_research_paper.py
"""
from __future__ import annotations

import os
import re
import subprocess
import pandas as pd
import latex2mathml.converter as l2m
from lxml import etree
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
DATA_DIR = os.path.join(ROOT, "cmie_data")
FIG_DIR = os.path.join(ROOT, "docs", "figures")
OUT_TEX = os.path.join(ROOT, "docs", "Research_Paper.tex")
OUT_DOCX = os.path.join(ROOT, "report", "Research_Paper.docx")
XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"
MML_TRANSFORM = etree.XSLT(etree.parse(XSL_PATH))
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
BLACK = RGBColor(0x00, 0x00, 0x00)
GRAY = RGBColor(0x44, 0x44, 0x44)

# ---------------------------------------------------------------------------
# 1. Load all verified CSVs & panel datasets
# ---------------------------------------------------------------------------
rr = pd.read_csv(os.path.join(RES, "refined_results.csv"))
rm = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))
rl = pd.read_csv(os.path.join(RES, "refined_loo.csv"))
rv = pd.read_csv(os.path.join(RES, "refined_vif.csv"))
lr = pd.read_csv(os.path.join(RES, "long_1995_2023_results.csv"))
ed = pd.read_csv(os.path.join(RES, "exp_denominator_fix.csv"))
ee = pd.read_csv(os.path.join(RES, "exp_extra_vars.csv"))
el = pd.read_csv(os.path.join(RES, "exp_lags_and_capex.csv"))
ec = pd.read_csv(os.path.join(RES, "exp_clusters_and_ml.csv"))
em = pd.read_csv(os.path.join(RES, "exp_medium_long_run.csv"))

g = pd.read_csv(os.path.join(DATA_DIR, "panel_refined.csv"))
lp = pd.read_csv(os.path.join(DATA_DIR, "panel_1993_2023.csv"))

CLUSTERS = {
    "Assam": 1, "Bihar": 1, "Kerala": 1, "Punjab": 1, "Uttar Pradesh": 1, "West Bengal": 1,
    "Andhra Pradesh": 2, "Gujarat": 2, "Haryana": 2, "Karnataka": 2, "Maharashtra": 2, "Tamil Nadu": 2,
    "Chhattisgarh": 3, "Himachal Pradesh": 3, "Jharkhand": 3, "Madhya Pradesh": 3,
    "Odisha": 3, "Rajasthan": 3, "Uttarakhand": 3,
}
CORE6 = ["prod", "growth", "capex", "deficit", "credit", "power"]
CORE5 = ["prod", "growth", "capex", "deficit", "credit"]

lag1 = g[["state", "year"] + CORE6].copy()
lag1["year"] = lag1["year"] + 1
d_fac = g[["state", "year", "factory"]].merge(lag1, on=["state", "year"]).dropna()
d_fac["cluster"] = d_fac["state"].map(CLUSTERS)

d_cmie = g[g["year"] <= 2019][["state", "year", "invest"]].merge(lag1, on=["state", "year"]).dropna()
d_cmie["cluster"] = d_cmie["state"].map(CLUSTERS)

lag1_l = lp[["state", "year"] + CORE5].copy()
lag1_l["year"] = lag1_l["year"] + 1
d_long = lp[["state", "year", "factory"]].merge(lag1_l, on=["state", "year"]).dropna()

assert len(d_fac) == 360 and len(d_cmie) == 285 and len(d_long) == 463

# Exact baseline 9-variable VIFs measured on n=285 sample
ORIG_9_VIF = [
    ("prod", 1.314, 8.072),
    ("wage", 1.271, 5.976),
    ("capex", 1.211, 4.875),
    ("road", 1.110, 4.176),
    ("power", 1.091, 3.576),
    ("size", 1.206, 3.565),
    ("credit", 1.034, 3.480),
    ("growth", 1.091, 1.771),
    ("deficit", 1.158, 1.329),
]

# Factory Core 6 pooled cluster interaction results (verified via R run on d_fac n=360)
FAC_CLUSTER_INTER = {
    "prod": [(1, +1.808, 0.686, 0.0002), (2, +1.208, 0.653, 0.0400), (3, +0.136, 0.684, 0.7983)],
    "credit": [(1, +0.045, 0.042, 0.2638), (2, -0.021, 0.028, 0.5538), (3, -0.053, 0.046, 0.2165)],
    "capex": [(1, +0.085, 0.119, 0.4627), (2, +0.376, 0.482, 0.5577), (3, -0.345, 0.537, 0.6322)],
    "growth": [(1, -0.055, 0.035, 0.2444), (2, +0.008, 0.038, 0.8385), (3, +0.080, 0.055, 0.3326)],
}


def fmt_p_tex(p: float) -> str:
    if pd.isna(p):
        return "---"
    if p < 0.001:
        return r"\textbf{$<$0.001$^{***}$}"
    if p < 0.01:
        return rf"\textbf{{{p:.3f}$^{{**}}$}}"
    if p < 0.05:
        return rf"\textbf{{{p:.3f}$^{{*}}$}}"
    return f"{p:.3f}"


def fmt_p_doc(p: float) -> str:
    if pd.isna(p):
        return "—"
    if p < 0.001:
        return "[[b]]<0.001***[[/b]]"
    if p < 0.01:
        return f"[[b]]{p:.3f}**[[/b]]"
    if p < 0.05:
        return f"[[b]]{p:.3f}*[[/b]]"
    return f"{p:.3f}"


# ---------------------------------------------------------------------------
# 2. Shared Data Gatherers for Tables
# ---------------------------------------------------------------------------
def build_desc_rows():
    rows = []
    for col, lbl in [
        ("factory", r"$Y^{\text{Factory}}_{i,t}$ (\% GSDP)"),
        ("prod", r"$\text{prod}_{i,t-1}$ ($\ln$ Rs/person)"),
        ("growth", r"$\text{growth}_{i,t-1}$ (\%)"),
        ("capex", r"$\text{capex}_{i,t-1}$ (\% GSDP)"),
        ("deficit", r"$\text{deficit}_{i,t-1}$ (\% GSDP)"),
        ("credit", r"$\text{credit}_{i,t-1}$ (\% GSDP)"),
        ("power", r"$\text{power}_{i,t-1}$ ($\ln$ kWh/capita)"),
    ]:
        s = d_fac[col]
        wsd = (s - d_fac.groupby("state")[col].transform("mean")).std()
        rows.append((lbl, len(s), s.mean(), s.std(), wsd, s.median(), s.min(), s.max()))
    sc = d_cmie["invest"]
    wsdc = (sc - d_cmie.groupby("state")["invest"].transform("mean")).std()
    rows.append((r"$Y^{\text{CMIE}}_{i,t}$ (\% GSDP, 2005--19)", len(sc), sc.mean(), sc.std(), wsdc, sc.median(), sc.min(), sc.max()))
    sl_f = d_long["factory"]
    rows.append((r"$Y^{\text{Factory, 29-yr}}_{i,t}$ (1995--2023)", len(sl_f), sl_f.mean(), sl_f.std(), None, sl_f.median(), sl_f.min(), sl_f.max()))
    sl_p = d_long["prod"]
    rows.append((r"$\text{prod}_{i,t-1}$ (1995--2023)", len(sl_p), sl_p.mean(), sl_p.std(), None, sl_p.median(), sl_p.min(), sl_p.max()))
    return rows


def build_cluster_stats():
    out = {}
    for c in [1, 2, 3]:
        sub_f = d_fac[d_fac["cluster"] == c]
        sub_c = d_cmie[d_cmie["cluster"] == c]
        stats = {}
        for col in ["factory"] + CORE6:
            s = sub_f[col]
            stats[col] = (s.mean(), s.std(), s.min(), s.max())
        sc = sub_c["invest"]
        stats["invest"] = (sc.mean(), sc.std(), sc.min(), sc.max())
        out[c] = (sub_f["state"].nunique(), len(sub_f), len(sub_c), stats)
    return out


def build_state_means():
    st_f = d_fac.groupby(["cluster", "state"])[["factory"] + CORE6].mean().reset_index()
    st_c = d_cmie.groupby("state")[["invest"]].mean().reset_index()
    return st_f.merge(st_c, on="state").sort_values(["cluster", "state"])


# ---------------------------------------------------------------------------
# 3. Generate LaTeX Document (docs/Research_Paper.tex) & Compile PDF
# ---------------------------------------------------------------------------
def write_tex():
    desc = build_desc_rows()
    cl_stats = build_cluster_stats()
    st_df = build_state_means()

    f_main = rr[rr["model"] == "Factory GFCF (2005-2023, t-1): Core 6"].set_index("variable")
    c_main = rr[rr["model"] == "CMIE invest (2005-2019, t-1): Core 6"].set_index("variable")
    l_main = lr[lr["model"] == "Full 1995-2023 (t-1): Core 5"].set_index("variable")

    mf_b = rm[(rm["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (rm["part"] == "between")].set_index("variable")
    mc_b = rm[(rm["model"] == "Mundlak CMIE invest (2005-2019 balanced)") & (rm["part"] == "between")].set_index("variable")
    lm_b = lr[(lr["model"] == "Mundlak 1995-2022 balanced") & (lr["variable"].str.endswith("_b"))].set_index("variable")
    ld_t = em[em["test"] == "Factory 14-yr Long Difference (2018-22 minus 2004-08)"].set_index("variable")
    cor_f = em[em["test"] == "Cross-state pairwise corr: Factory (2005-2022)"].set_index("variable")
    cor_c = em[em["test"] == "Cross-state pairwise corr: CMIE (2005-2019)"].set_index("variable")

    # Descriptive table rows TeX
    t2_lines = []
    for idx, (lbl, n, mn, sd, wsd, md, mi, mx) in enumerate(desc):
        if idx == 0:
            t2_lines.append(r"\multicolumn{8}{l}{\textit{Panel A: Primary Core Sample (2005--2023 Factory GFCF, 19 States)}} \\")
        if idx == 7:
            t2_lines.append(r"\midrule" + "\n" + r"\multicolumn{8}{l}{\textit{Panel B: Secondary CMIE Sample (2005--2019) and 29-Year Historical RBI Sample (1995--2023)}} \\")
        w_str = f"{wsd:.3f}" if wsd is not None else "---"
        t2_lines.append(f"{lbl} & {n} & {mn:.3f} & {sd:.3f} & {w_str} & {md:.3f} & {mi:.3f} & {mx:.3f} \\\\")

    # Cluster descriptive table rows TeX
    t3_lines = []
    cl_vars = [
        ("factory", r"Factory GFCF (\% GSDP)"),
        ("invest", r"CMIE Invest (\% GSDP)"),
        ("prod", r"Factory Productivity ($\ln$)"),
        ("growth", r"Real GSDP Growth (\%)"),
        ("capex", r"Govt.\ Cap.\ Outlay (\% GSDP)"),
        ("deficit", r"Fiscal Deficit (\% GSDP)"),
        ("credit", r"Bank Credit (\% GSDP)"),
        ("power", r"Power/Capita ($\ln$ kWh)"),
    ]
    for col, lbl in cl_vars:
        cells = []
        for c in [1, 2, 3]:
            m, sd, mi, mx = cl_stats[c][3][col]
            cells.append(f"{m:.2f} ({sd:.2f}) & [{mi:.2f}, {mx:.2f}]")
        t3_lines.append(f"{lbl} & " + " & ".join(cells) + r" \\")

    # Model 1 Table 4 rows
    t4_lines = [r"\multicolumn{7}{l}{\textit{Panel A: Primary --- RBI Factory GFCF (2005--2023, $n=360$, $R^2_{\text{within}}=0.104$, $R^2_{\text{total}}=0.698$)}} \\"]
    for v in f_main.index:
        r = f_main.loc[v]
        t4_lines.append(rf"$\text{{{v}}}$ & {r['coef']:+.3f} & {r['se']:.3f} & {r['p_clustered']:.3f} & {fmt_p_tex(r['p_wild'])} & {r['effect']:+.3f} & {r['effect_sd']:+.3f} \\")
    t4_lines.append(r"\midrule" + "\n" + r"\multicolumn{7}{l}{\textit{Panel B: Secondary --- CMIE Completed Projects (2005--2019, $n=285$, $R^2_{\text{within}}=0.019$, $R^2_{\text{total}}=0.385$)}} \\")
    for v in c_main.index:
        r = c_main.loc[v]
        t4_lines.append(rf"$\text{{{v}}}$ & {r['coef']:+.3f} & {r['se']:.3f} & {r['p_clustered']:.3f} & {fmt_p_tex(r['p_wild'])} & {r['effect']:+.3f} & {r['effect_sd']:+.3f} \\")
    t4_lines.append(r"\midrule" + "\n" + r"\multicolumn{7}{l}{\textit{Panel C: Historical Check --- 29-Year RBI Factory GFCF (1995--2023, \texttt{Core 5}, $n=463$, $R^2_{\text{within}}=0.031$, $R^2_{\text{total}}=0.613$)}} \\")
    for v in l_main.index:
        r = l_main.loc[v]
        t4_lines.append(rf"$\text{{{v}}}$ & {r['coef']:+.3f} & {r['se']:.3f} & {r['p_clustered']:.3f} & {fmt_p_tex(r['p_wild'])} & {r['effect']:+.3f} & --- \\")

    # Model 2 & Long-Run Table 5 rows
    t5_lines = []
    for v in ["prod", "growth", "capex", "deficit", "credit", "power"]:
        rf, rc, rd = mf_b.loc[v], mc_b.loc[v], ld_t.loc[v]
        cf, cc = cor_f.loc[v], cor_c.loc[v]
        t5_lines.append(
            rf"$\text{{{v}}}$ & {rf['coef']:+.3f} ({fmt_p_tex(rf['p_wild'])}) & {rc['coef']:+.3f} ({fmt_p_tex(rc['p_wild'])}) & "
            rf"{rd['coef']:+.3f} ({fmt_p_tex(rd['p_wild'])}) & {cf['coef']:+.3f} ({fmt_p_tex(cf['p_wild'])}) & {cc['coef']:+.3f} ({fmt_p_tex(cc['p_wild'])}) \\"
        )
    # Extra EFSI / SOTR row for pairwise correlations
    t5_lines.append(
        rf"$\text{{EFSI}}_{{2013}}$ & --- & --- & --- & {cor_f.loc['efsi', 'coef']:+.3f} ({fmt_p_tex(cor_f.loc['efsi', 'p_wild'])}) & {cor_c.loc['efsi', 'coef']:+.3f} ({fmt_p_tex(cor_c.loc['efsi', 'p_wild'])}) \\"
    )

    # Cluster interaction Table 6 rows
    t6_lines = []
    for focal in ["prod", "credit", "capex"]:
        cm_sub = ec[ec["test"] == f"Pooled interaction: {focal} x Cluster"].set_index("variable")
        f_pts = FAC_CLUSTER_INTER[focal]
        row_c = " & ".join(
            rf"{f_pts[k][1]:+.3f} ({fmt_p_tex(f_pts[k][3])}) & {cm_sub.loc[f'g{k+1}', 'coef']:+.3f} ({fmt_p_tex(cm_sub.loc[f'g{k+1}', 'p_wild'])})"
            for k in range(3)
        )
        t6_lines.append(rf"$\text{{{focal}}}$ & {row_c} \\")

    # Robustness Table 7 rows
    rob_specs = [
        ("Factory Core 6 baseline (2005--23)", rr, "model", "Factory GFCF (2005-2023, t-1): Core 6"),
        ("Factory Balanced panel (2005--22)", rr, "model", "Factory GFCF (2005-2022 balanced, t-1): Core 6"),
        ("Factory Excluding COVID (2020 dropped)", rr, "model", "Factory GFCF (2005-2023 excl COVID 2020): Core 6"),
        ("Factory + Own Tax Revenue (SOTR)", rr, "model", "Factory GFCF (2005-2023, t-1): Core 6 + SOTR"),
        ("Factory Capped at 95th percentile", rr, "model", "Factory GFCF (2005-2023, capped 95th pct): Core 6"),
        ("Factory Deeper 2-year lag ($t-2$)", rr, "model", "Factory GFCF (2005-2023, t-2): Core 6"),
        ("Factory + Public Capital Stock (PIM)", el, "test", "Factory (2005-2023): log Public Capital Stock (Core 6)"),
        ("Factory 3-yr cumulative investment", el, "test", "Factory cumulative 3-yr invest (t..t+2) on t-1 Core 6"),
        ("Factory State FE + linear time trend", em, "test", "Factory State FE + linear trend (Core 6)"),
        ("CMIE Core 6 baseline (2005--19)", rr, "model", "CMIE invest (2005-2019, t-1): Core 6"),
        ("CMIE Capped at 95th percentile", rr, "model", "CMIE invest (2005-2019, capped 95th pct): Core 6"),
        ("CMIE 2-yr smoothed (MA2, lag $t-2$)", rr, "model", "CMIE 2-yr smoothed (t-2): Core 6"),
        ("29-yr RBI Panel (1995--2023, Core 5)", lr, "model", "Full 1995-2023 (t-1): Core 5"),
        ("29-yr Split: Early decade (1995--2004)", lr, "model", "Early decade 1995-2004 (t-1): Core 5"),
        ("29-yr Split: Modern era (2005--2023)", lr, "model", "Recent decades 2005-2023 (t-1): Core 5"),
    ]
    t7_lines = []
    for lbl, df_src, col, key in rob_specs:
        r = df_src[(df_src[col] == key) & (df_src["variable"] == "prod")].iloc[0]
        t7_lines.append(f"{lbl} & {int(r['n'])} & {r['coef']:+.3f} & {r['se']:.3f} & {r['p_clustered']:.3f} & {fmt_p_tex(r['p_wild'])} \\\\")

    # Appendix A1 VIF rows
    c6_v = rv[rv["spec"] == "Core 6 (2004-2022)"].set_index("variable")
    c7_v = rv[rv["spec"] == "Core 6 + SOTR (2004-2022)"].set_index("variable")
    ta1_lines = []
    for v, vw, vb in ORIG_9_VIF:
        c6w = f"{c6_v.loc[v, 'vif_within']:.3f}" if v in c6_v.index else "---"
        c6b = f"{c6_v.loc[v, 'vif_between']:.3f}" if v in c6_v.index else "dropped"
        c7w = f"{c7_v.loc[v, 'vif_within']:.3f}" if v in c7_v.index else "---"
        c7b = f"{c7_v.loc[v, 'vif_between']:.3f}" if v in c7_v.index else "dropped"
        ta1_lines.append(rf"$\text{{{v}}}$ & {vw:.3f} & {vb:.3f} & {c6w} & {c6b} & {c7w} & {c7b} \\")
    ta1_lines.append(rf"$\text{{sotr}}$ & --- & --- & --- & --- & {c7_v.loc['sotr', 'vif_within']:.3f} & {c7_v.loc['sotr', 'vif_between']:.3f} \\")

    # Appendix A2 Denominator fix rows
    den_map = [
        ("Baseline: / year-$t$ GSDP", "Baseline: completed / year-t GSDP", "-"),
        ("Completed / trend GSDP", "Denominator fix: completed / trend GSDP", "-"),
        ("Completed / lagged GSDP ($t-1$)", "Denominator fix: completed / lagged GSDP", "-"),
        ("Real Rs per person (level)", "Denominator fix: real Rs per person (level)", "-"),
        ("Log(1 + real Rs per person)", "Denominator fix: log(1 + real Rs per person)", "-"),
        ("Smoothed CMIE: 2-yr avg ($t-2$)", "Smoothed CMIE: 2-yr avg invest (t-2 lag)", "growth"),
        ("Smoothed CMIE: 3-yr avg ($t-3$)", "Smoothed CMIE: 3-yr avg invest (t-3 lag)", "growth"),
    ]
    ta2_lines = []
    for lbl, key, extra in den_map:
        sub = ed[ed["test"] == key].set_index("variable")
        r_sz, r_pr = sub.loc["size"], sub.loc["prod"]
        g_s = f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_tex(sub.loc['growth', 'p_wild'])})" if extra == "growth" else "---"
        sz_c = f"{r_sz['coef']:+.1f}" if abs(r_sz["coef"]) > 100 else f"{r_sz['coef']:+.2f}"
        pr_c = f"{r_pr['coef']:+.1f}" if abs(r_pr["coef"]) > 50 else f"{r_pr['coef']:+.2f}"
        ta2_lines.append(
            f"{lbl} & {int(r_sz['n'])} & {r_sz['within_r2']:.3f} & {sz_c} ({fmt_p_tex(r_sz['p_wild'])}) & {pr_c} ({fmt_p_tex(r_pr['p_wild'])}) & {g_s} \\\\"
        )

    # Appendix B LOO table (side-by-side per state!)
    floo = rl[rl["model"].str.startswith("Factory LOO without ")].copy()
    floo["st"] = floo["model"].str.replace("Factory LOO without ", "", regex=False)
    floo = floo.set_index("st")
    cloo = rl[rl["model"].str.startswith("CMIE LOO without ")].copy()
    cloo["st"] = cloo["model"].str.replace("CMIE LOO without ", "", regex=False)
    cloo = cloo.set_index("st")
    lloo = lr[lr["model"].str.startswith("LOO without ")].copy()
    lloo["st"] = lloo["model"].str.replace("LOO without ", "", regex=False)
    lloo = lloo.set_index("st")

    tb1_lines = []
    for s in sorted(CLUSTERS.keys()):
        rf, rc = floo.loc[s], cloo.loc[s]
        if s in lloo.index:
            r29 = lloo.loc[s]
            l_str = f"{r29['coef']:+.3f} & {fmt_p_tex(r29['p_wild'])}"
        else:
            l_str = "--- & ---"
        tb1_lines.append(f"{s} & {rf['coef']:+.3f} & {fmt_p_tex(rf['p_wild'])} & {rc['coef']:+.3f} & {fmt_p_tex(rc['p_wild'])} & {l_str} \\\\")

    # Appendix C1 Extra policy tests
    ext_map = [
        ("CMIE 9 + Own Tax Revenue (SOTR, 2005--19)", "CMIE 9 + SOTR (2005-2019)", "sotr"),
        ("CMIE 9 + Power T\\&D Losses (2005--17)", "CMIE 9 + T&D Losses (2005-2017)", "td_loss"),
        ("CMIE 9 + BRAP EoDB score alone (2016--18)", "CMIE 9 + BRAP score alone (2016-2018)", "brap_score"),
        ("CMIE 9 + BRAP EoDB + controls (2016--18)", "CMIE 9 + BRAP score full (2016-2018)", "brap_score"),
        ("CMIE 9 + Nat.\\ Highways (no road)", "CMIE 9 + National Highways & Rail (no road)", "nh_dens"),
        ("CMIE 9 + Railway density (no road)", "CMIE 9 + National Highways & Rail (no road)", "rail_dens"),
        ("Mundlak between + EFSI 2013", "Mundlak between + EFSI 2013 + avg BRAP", "efsi2013"),
        ("Mundlak between + Avg BRAP score", "Mundlak between + EFSI 2013 + avg BRAP", "brap_mean"),
    ]
    tc1_lines = []
    for lbl, key, foc in ext_map:
        sub = ee[ee["test"] == key].set_index("variable")
        rf = sub.loc[foc]
        if "prod" in sub.index:
            rp_str = f"{sub.loc['prod', 'coef']:+.3f} ({fmt_p_tex(sub.loc['prod', 'p_wild'])})"
        elif "prod_w" in sub.index:
            rp_str = f"{sub.loc['prod_w', 'coef']:+.3f} ({fmt_p_tex(sub.loc['prod_w', 'p_wild'])})"
        else:
            rp_str = "---"
        tc1_lines.append(f"{lbl} & {int(rf['n'])} & {rf['coef']:+.3f} & {rf['se']:.3f} & {fmt_p_tex(rf['p_wild'])} & {rp_str} \\\\")

    # Appendix C2 Multi-year lags & PIM & No Year FE
    lag_rows = []
    for k in range(1, 6):
        sub = el[el["test"] == f"CMIE 9-var lag t-{k}"].set_index("variable")
        lag_rows.append(
            f"CMIE 9-var Lag $t-{k}$ & {int(sub['n'].iloc[0])} & {sub.loc['prod', 'coef']:+.3f} ({fmt_p_tex(sub.loc['prod', 'p_wild'])}) & "
            f"{sub.loc['capex', 'coef']:+.3f} ({fmt_p_tex(sub.loc['capex', 'p_wild'])}) & "
            f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_tex(sub.loc['growth', 'p_wild'])}) & "
            f"{sub.loc['deficit', 'coef']:+.3f} ({fmt_p_tex(sub.loc['deficit', 'p_wild'])}) \\\\"
        )
    for lbl, key, capv in [
        ("CMIE + PIM Cap.\\ Stock", "CMIE: log Public Capital Stock (Core 6)", "capstock"),
        ("Factory + PIM Cap.\\ Stock", "Factory (2005-2023): log Public Capital Stock (Core 6)", "capstock"),
        ("CMIE 3-yr cum.\\ ($t..t+2$, $t-1$)", "CMIE cumulative 3-yr invest (t..t+2) on t-1 Core 6", "capex"),
        ("Factory 3-yr cum.\\ ($t..t+2$, $t-1$)", "Factory cumulative 3-yr invest (t..t+2) on t-1 Core 6", "capex"),
        ("CMIE 9-var State FE (no Year)", "CMIE 9-var State FE only (no Year FE)", "capex"),
    ]:
        sub = el[el["test"] == key].set_index("variable")
        lag_rows.append(
            f"{lbl} & {int(sub['n'].iloc[0])} & {sub.loc['prod', 'coef']:+.3f} ({fmt_p_tex(sub.loc['prod', 'p_wild'])}) & "
            f"{sub.loc[capv, 'coef']:+.3f} ({fmt_p_tex(sub.loc[capv, 'p_wild'])}) & "
            f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_tex(sub.loc['growth', 'p_wild'])}) & "
            f"{sub.loc['credit', 'coef']:+.3f} ({fmt_p_tex(sub.loc['credit', 'p_wild'])})\\textsuperscript{{a}} \\\\"
        )

    # Appendix D: ML CV + 5-yr blocks + Trend FE
    ml_sub = ec[ec["test"] == "ML 5-fold CV RMSE (within-FE CMIE)"]
    td1_lines = [r"\multicolumn{4}{l}{\textit{Panel A: 5-Fold Out-of-Sample CV RMSE on Within-FE CMIE Invest ($n=285$)}} \\"]
    for _, r in ml_sub.iterrows():
        ml_lbl = str(r["variable"]).replace("lambda=100", r"$\lambda=100$")
        td1_lines.append(f"{ml_lbl} & {int(r['n'])} & {r['coef']:.4f} & --- \\\\")
    td1_lines.append(r"\midrule" + "\n" + r"\multicolumn{4}{l}{\textit{Panel B: Medium-Run 5-Year Era Blocks \& State-FE + Linear Time Trend Models (Core 6)}} \\")
    for lbl, key in [
        ("Factory 5-yr Blocks ($t-1$ era lag, $R^2_w=0.445$)", "Factory 5-yr Blocks Lagged 1 Era (State + Era FE)"),
        ("CMIE 5-yr Blocks (3 eras, $R^2_w=0.225$)", "CMIE 5-yr Blocks (3 eras, State + Era FE)"),
        ("Factory State FE + Linear Trend ($R^2_w=0.366$)", "Factory State FE + linear trend (Core 6)"),
        ("CMIE State FE + Linear Trend ($R^2_w=0.081$)", "CMIE State FE + linear trend (Core 6)"),
    ]:
        sub = em[em["test"] == key].set_index("variable")
        sig_items = ", ".join(rf"$\text{{{v}}}$ ({sub.loc[v, 'coef']:+.3f}, {fmt_p_tex(sub.loc[v, 'p_wild'])})" for v in sub.index if sub.loc[v, "p_wild"] < 0.05)
        if not sig_items:
            sig_items = "None ($p_{\\text{wild}} < 0.05$)"
        td1_lines.append(f"{lbl} & {int(sub['n'].iloc[0])} & {sub['within_r2'].iloc[0]:.3f} & {sig_items} \\\\")

    # Appendix E: 19-state means table
    te1_lines = []
    last_cl = None
    cl_names = {
        1: "Cluster 1: Low-Factory / Higher-Deficit States",
        2: "Cluster 2: Core Industrial \\& Financial Hubs",
        3: "Cluster 3: Resource, Metal \\& Hill Manufacturing States",
    }
    for _, r in st_df.iterrows():
        cl = int(r["cluster"])
        if cl != last_cl:
            if last_cl is not None:
                te1_lines.append(r"\midrule")
            te1_lines.append(rf"\multicolumn{{9}}{{l}}{{\textit{{{cl_names[cl]}}}}} \\")
            last_cl = cl
        te1_lines.append(
            f"{r['state']} & {r['factory']:.2f} & {r['invest']:.2f} & {r['prod']:.2f} & "
            f"{r['growth']:.2f} & {r['capex']:.2f} & {r['deficit']:.2f} & {r['credit']:.1f} & {r['power']:.2f} \\\\"
        )

    tex = rf"""\documentclass[11pt,a4paper]{{article}}
\usepackage[margin=0.8in]{{geometry}}
\usepackage{{amsmath,amssymb,booktabs,array,graphicx,enumitem,longtable,hyperref}}
\usepackage[T1]{{fontenc}}
\usepackage[utf8]{{inputenc}}
\usepackage{{lmodern}}
\usepackage{{setspace}}
\setstretch{{1.12}}
\emergencystretch 1.2em
\hypersetup{{colorlinks=true,linkcolor=black,citecolor=black,urlcolor=black}}
\graphicspath{{{{docs/figures/}}{{../docs/figures/}}}}

\title{{\textbf{{Determinants of Private Investment across Indian States : Short-run and Long-run}}}}
\author{{}}
\date{{}}

\begin{{document}}
\maketitle
\vspace{{-2.2em}}

\begin{{abstract}}
\noindent We examine what drives private investment across 19 major Indian states over 2005--2023 and across a stitched 29-year benchmark for 16 undivided states (1995--2023). Comparing registered factory gross fixed capital formation (RBI/ASI) against CMIE completed private projects, we resolve severe predictor collinearity ($\text{{wage}}$, $\text{{road}}$) and ratio-denominator bias ($\text{{size}}$) in prior specifications to construct a parsimonious \texttt{{Core 6}} specification ($\text{{prod}}$, $\text{{growth}}$, $\text{{capex}}$, $\text{{deficit}}$, $\text{{credit}}$, $\text{{power}}$). Using Two-Way Fixed Effects for year-to-year changes, Mundlak Correlated Random Effects for averaged-out cross-state variation, and 9,999-draw wild cluster bootstraps, we find a clear horizon split. In the short run, only formal manufacturing productivity per person ($\text{{prod}}$) consistently precedes higher private investment next year ($+1.462$, $p_{{\text{{wild}}}} < 0.001$ Factory GFCF; $+0.983$, $p_{{\text{{wild}}}} = 0.022$ CMIE; $+1.470$, $p_{{\text{{wild}}}} = 0.014$ over 1995--2023), passing all 19 leave-one-state-out checks on Factory GFCF. Over medium and long horizons (Mundlak between-state regressions, $R^2_b = 0.835$; 14-year differences, $R^2 = 0.772$), sustained real economic growth ($\text{{growth}}$) joins productivity, while public capital outlay ($\text{{capex}}$) is flat year-to-year and negatively correlated across states due to compensatory fiscal spending in lagging states.

\medskip
\noindent \textbf{{Keywords:}} Private Investment, Indian States, Manufacturing Productivity, Crowding-In, Two-Way Fixed Effects, Mundlak Model, Wild Cluster Bootstrap. \\
\noindent \textbf{{JEL Classification:}} E22, O14, O47, H72, C23.
\end{{abstract}}

\section{{Introduction}}
Private capital formation differs sharply across Indian states. Industrialized states such as Gujarat, Maharashtra, Tamil Nadu, Karnataka, and resource-intensive industrializers such as Odisha and Chhattisgarh consistently absorb high private investment shares of Gross State Domestic Product (GSDP), while agrarian and populous states such as Bihar, Assam, and Uttar Pradesh attract substantially less. Understanding what actually drives this gap is essential for sub-national industrial policy, yet empirical state-level studies frequently mix short-run business-cycle fluctuations with slow-moving structural fundamentals, use overlapping predictors that flip coefficient signs, or rely on standard errors that over-reject with fewer than 20 states.

This paper re-examines the determinants of private investment across Indian states while distinguishing cleanly between \textbf{{short-run}} (annual within-state deviations) and \textbf{{long-run}} (multi-year averaged cross-state and long-difference) horizons. Starting from a 9-variable CMIE completed-project specification across 19 major states, we diagnose three empirical pitfalls: (i) a mechanical denominator bias whereby scaling projects by current GSDP makes economy size ($\text{{size}}$) appear negatively signed, an artifact that vanishes ($p_{{\text{{wild}}}} = 0.540$) once investment is measured in constant rupees per capita; (ii) severe between-state multicollinearity among factory wages, road density, and factory productivity ($\text{{VIF}}_{{\text{{between}}}}(\text{{prod}}) = 8.072$, inverting long-run productivity signs); and (iii) lumpiness in CMIE completion dates that obscures annual capital formation dynamics.

To address these issues, we develop a low-collinearity \texttt{{Core 6}} specification ($\text{{prod}}$, $\text{{growth}}$, $\text{{capex}}$, $\text{{deficit}}$, $\text{{credit}}$, $\text{{power}}$) evaluated primarily on official RBI/ASI registered factory gross fixed capital formation (GFCF, 2005--2023, $n = 360$) and cross-validated on CMIE project completions (2005--2019, $n = 285$) and a newly stitched 29-year RBI historical panel across 16 undivided states (1995--2023, $n = 463$). We pair Two-Way Fixed Effects (TWFE) with a Mundlak Correlated Random Effects decomposition, using 9,999-draw Rademacher wild cluster bootstraps throughout.

Our findings establish a clean separation across time horizons. Year-to-year, formal factory value added per worker-resident ($\text{{prod}}$) is the sole reliable leading indicator across datasets, state drops, outlier caps, COVID exclusion, deeper lags, and linear trends, with its post-2005 effect driving the 29-year historical estimate. Government capital outlays, bank credit, fiscal deficits, power supply, and annual growth show no reliable 1-year trigger. However, once multi-year averages or 5-to-14-year trajectories are analyzed via Mundlak between-state regressions ($R^2_b = 0.835$) and long differences ($R^2 = 0.772$), sustained GSDP growth emerges strongly alongside productivity, while cross-state public capital outlays turn negative because fiscally lagging states rely heavier on government capital budgets relative to smaller GDPs.

Section 2 reviews related literature; Section 3 details the data, \texttt{{Core 6}} construction, overall statistics, and empirical clustering of the 19 states; Section 4 presents both econometric models and bootstrap inference; Section 5 reports the main results, cluster checks, and robustness tests; Section 6 discusses mechanisms and causal caveats; Section 7 concludes. Complete collinearity audits, leave-one-out checks, lag/policy extensions, machine learning benchmarks, and state-level cluster tables appear in Appendices A--E.

\section{{Literature Review and Analytical Hypotheses}}
Cross-state differences in private investment link to four core strands of economic literature. First, spatial industrial studies in India emphasize local agglomeration and input--output externalities. Using establishment microdata, \textbf{{Ghani, Kerr, and O'Connell (2014)}} document strong manufacturing agglomeration and the ``Chinitz effect'' across Indian districts: existing formal manufacturing density, local supplier networks, and workforce capability lower entry friction and encourage new industrial investment. In state-year data, higher formal factory value added per capita ($\text{{prod}}$) summarizes this agglomeration and profitability channel, leading to immediate brownfield expansion.

Second, developing-country investment studies based on the flexible accelerator framework show that private capital adjusts gradually toward desired capacity driven by sustained aggregate demand growth rather than single-year noise (\textbf{{Blejer and Khan, 1984}}; \textbf{{Greene and Villanueva, 1991}}). These studies also highlight how macroeconomic instability and high fiscal deficits constrain private investment over longer horizons. Accordingly, we expect $\text{{growth}}$ and fiscal discipline to register primarily across multi-year and cross-state regressions rather than 1-year fixed-effects deviations.

Third, Indian macroeconomic research debates whether public capital outlays crowd in or crowd out private investment. Using CMIE CapEx data in a structural VECM framework, \textbf{{Bahal, Raissi, and Tulin (2018)}} show that public--private crowding-in operates across long-run cointegrating horizons and structural policy regimes rather than instantaneous 1-year intervals. \textbf{{Blejer and Khan (1984)}} and Indian sub-national public-finance studies (\textbf{{Chakraborty and co-authors, NIPFP}}) further highlight two complications: state capital budgets combine targeted infrastructure with non-industrial social or public-enterprise outlays, and poorer states often run higher public capex shares to compensate for absent private investment. Both mechanisms dampen short-run $\text{{capex}}$ multipliers and generate negative cross-state correlations.

Fourth, institutional governance and ease of doing business affect capital location across federal states. Extending the Fraser economic freedom methodology to Indian states, \textbf{{Debroy, Bhandari, and Aiyar (2013)}} find that states with lighter regulatory burdens and stronger property/legal institutions attract more investment. Methodologically, our estimation follows \textbf{{Mundlak (1978)}}, \textbf{{Bell and Jones (2015)}}, and \textbf{{Wooldridge (2019)}} to recover both within-state and between-state parameters without invalid random-effects orthogonality assumptions, paired with \textbf{{Cameron, Gelbach, and Miller (2008)}} and \textbf{{MacKinnon and Webb (2017)}} to correct small-cluster ($G = 19$) standard error over-rejection via the wild cluster bootstrap-$t$.

\section{{Data, Variables, and State Clusters}}

\subsection{{Sample Construction and Data Sources}}
We assemble an annual panel of $N = 19$ major Indian states: Andhra Pradesh (combined with Telangana post-2014), Assam, Bihar, Chhattisgarh, Gujarat, Haryana, Himachal Pradesh, Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Odisha, Punjab, Rajasthan, Tamil Nadu, Uttar Pradesh, Uttarakhand, and West Bengal. Three estimation samples are built:
\begin{{enumerate}}[leftmargin=1.4em]
\item \textbf{{Primary Sample --- RBI Registered Factory GFCF (2005--2023, $n = 360$):}} Gross Fixed Capital Formation in registered factories from the Reserve Bank of India (\textit{{Handbook of Statistics on Indian States [HSIS]}}, Table~130, sourced from the Annual Survey of Industries [ASI]), scaled as $Y^{{\text{{Factory}}}}_{{i,t}} = 100 \times \text{{Factory GFCF}}_{{i,t}} / \text{{Nominal GSDP}}_{{i,t}}$ (Table~21 / HSIS). Gujarat 2023--24 is unavailable in the 2024--25 RBI release, leaving $360$ complete lagged observations.
\item \textbf{{Secondary Sample --- CMIE Completed Private Projects (2005--2019, $n = 285$):}} Aggregate completed private-sector project values from the CMIE CapEx database scaled by nominal $\text{{GSDP}}_{{i,t}}$. Because ASI covers registered manufacturing only while CMIE covers infrastructure, power, and services as well, CMIE provides an independent cross-sector check outside ASI accounting.
\item \textbf{{Historical Robustness Sample (1995--2023, $n = 463$, $N = 16$):}} Spliced from RBI HSIS (2015--16 PDF) tables onto 2024--25 Excel series along pre-2000 state boundaries (re-merging Jharkhand into Bihar, Chhattisgarh into Madhya Pradesh, Uttarakhand into Uttar Pradesh, and Telangana into Andhra Pradesh). All six stitched series match identically across overlapping years 2004--2014 ($r = 1.000000$). Because consistent state power series start in 2004, this 29-year sample omits $\text{{power}}$ (\texttt{{Core 5}}).
\end{{enumerate}}

\subsection{{Variable Definitions and Collinearity Pruning (\texorpdfstring{{\texttt{{Core 6}}}}{{Core 6}})}}
All covariates enter lagged by one year ($t-1$) to prevent contemporaneous same-year feedback:
\begin{{equation}}
\mathbf{{X}}_{{i,t-1}} = \left(\text{{prod}}_{{i,t-1}},\; \text{{growth}}_{{i,t-1}},\; \text{{capex}}_{{i,t-1}},\; \text{{deficit}}_{{i,t-1}},\; \text{{credit}}_{{i,t-1}},\; \text{{power}}_{{i,t-1}}\right)^\top
\end{{equation}}
Table~\ref{{tab:vars}} lists formal definitions and sources. As documented in Appendix~A, three exploratory predictors from the original 9-variable model are excluded: (i) $\text{{wage}}$ ($\ln$ factory pay per person), which shares the workers denominator with $\text{{prod}}$ and correlates at $r_{{\text{{between}}}} = +0.832$ ($\text{{VIF}}_{{\text{{between}}}}(\text{{prod}}) = 8.072$), inverting the Mundlak cross-state slope on $\text{{prod}}$; (ii) $\text{{road}}$ ($\ln$ road density), which stops after 2019--20, contains $14$ reclassification jumps exceeding $30\%$, and correlates at $r = -0.717$ with $\text{{prod}}$; and (iii) $\text{{size}}$ ($\ln$ real GSDP), which mechanically shares nominal GSDP with $Y_{{i,t}}$ and disappears ($p_{{\text{{wild}}}} = 0.540$) when investment is scaled in real rupees per person. Under \texttt{{Core 6}}, all VIFs fall cleanly to $[1.07, 1.14]$ within states and $[1.40, 2.82]$ between states (Figure~\ref{{fig:collin}}, left panel).

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lp{{6.4cm}}p{{4.7cm}}@{{}}}}
\toprule
\textbf{{Variable}} & \textbf{{Formal Definition \& Official Source}} & \textbf{{Economic Channel}} \\
\midrule
$Y^{{\text{{Factory}}}}_{{i,t}}$ & $100 \times \text{{ASI Factory GFCF}}_{{i,t}} / \text{{Nominal GSDP}}_{{i,t}}$ (RBI T.\ 130) & Registered industrial investment (\% GSDP) \\
$Y^{{\text{{CMIE}}}}_{{i,t}}$ & $100 \times \text{{Completed Private Projects}}_{{i,t}} / \text{{GSDP}}_{{i,t}}$ (CMIE) & Cross-sector private investment (\% GSDP) \\
$\text{{prod}}_{{i,t-1}}$ & $\ln(\text{{Factory NVA}}_{{i,t-1}} / \text{{Persons Engaged}}_{{i,t-1}})$ (RBI T.\ 123, 127) & Formal productivity, profitability \& clusters \\
$\text{{growth}}_{{i,t-1}}$ & $100 \times (\text{{Real GSDP}}_{{i,t-1}} / \text{{Real GSDP}}_{{i,t-2}} - 1)$ (RBI T.\ 22) & Flexible accelerator \& demand expansion \\
$\text{{capex}}_{{i,t-1}}$ & $100 \times \text{{Govt.\ Cap.\ Outlay}}_{{i,t-1}} / \text{{GSDP}}_{{i,t-1}}$ (RBI T.\ 174) & Public capital crowding-in vs.\ compensation \\
$\text{{deficit}}_{{i,t-1}}$ & $100 \times \text{{Gross Fiscal Deficit}}_{{i,t-1}} / \text{{GSDP}}_{{i,t-1}}$ (RBI T.\ 164) & Fiscal discipline vs.\ borrowing pressure \\
$\text{{credit}}_{{i,t-1}}$ & $100 \times \text{{Bank Credit}}_{{i,t-1}} / \text{{GSDP}}_{{i,t-1}}$ (RBI T.\ 156) & Regional banking depth \& credit availability \\
$\text{{power}}_{{i,t-1}}$ & $\ln(\text{{Power Consumption/Capita}}_{{i,t-1}})$ (RBI T.\ 138, AP/TS wt.) & Electricity supply infrastructure \\
\bottomrule
\end{{tabular}}
\caption{{Variable Definitions and Sources (\texttt{{Core 6}})}}\label{{tab:vars}}
\end{{table}}

\subsection{{Overall Descriptive Statistics}}
Table~\ref{{tab:desc}} reports sample moments across all three samples. Average private investment sits near $3.13\%$ of GSDP for registered Factory GFCF and $2.48\%$ for CMIE project completions, with CMIE displaying noticeably higher within-state volatility ($SD_{{\text{{within}}}} = 2.32$ vs.\ $1.87$ percentage points) due to discrete project-completion dates. Small negative Factory GFCF observations occur rarely when annual asset disposals or depreciation adjustments exceed gross additions in small industrial states; negative fiscal deficits denote budget surpluses.

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrrrr@{{}}}}
\toprule
\textbf{{Variable}} & \textbf{{Obs.}} & \textbf{{Mean}} & \textbf{{Std.\ Dev.}} & \textbf{{Within SD}} & \textbf{{Median}} & \textbf{{Min.}} & \textbf{{Max.}} \\
\midrule
{chr(10).join(t2_lines)}
\bottomrule
\end{{tabular}}
\caption{{Descriptive Statistics of Primary, Secondary, and 29-Year Estimation Samples}}\label{{tab:desc}}
\end{{table}}

\subsection{{State Cluster Profiles and Economic Nature}}
To test whether average investment regimes or structural traits group states meaningfully without looking at investment outcomes, we apply $k$-means clustering ($k = 3$, 50 random starts) to standardized 2004--2018 covariate profiles of the 19 states. Table~\ref{{tab:clusters}} summarizes descriptive statistics by cluster, revealing three sharply distinct regional archetypes (full 19-state figures appear in Appendix~E):
\begin{{enumerate}}[leftmargin=1.4em]
\item \textbf{{Cluster 1 --- Lagging Traditional / Higher-Deficit States ($n = 6$):}} \textit{{Assam, Bihar, Kerala, Punjab, Uttar Pradesh, West Bengal.}} These states record the lowest average private investment rates ($1.40\%$ Factory GFCF; $0.84\%$ CMIE), slowest real GSDP growth ($6.14\%$), highest fiscal deficits ($3.14\%$ of GSDP), lowest electricity availability per capita ($6.06$ log kWh), and lowest formal factory productivity ($12.83$). Within this group, populous low-industry states such as Bihar ($0.49\%$ Factory) rely heavily on state capital outlays ($4.24\%$), whereas states like Kerala ($0.93\%$) and West Bengal ($1.51\%$) combine weak factory investment with persistently elevated deficits.
\item \textbf{{Cluster 2 --- Core Industrial and Financial Hubs ($n = 6$):}} \textit{{Andhra Pradesh, Gujarat, Haryana, Karnataka, Maharashtra, Tamil Nadu.}} These states serve as India's mature manufacturing and financial centers, recording high private investment ($3.67\%$ Factory; $3.00\%$ CMIE), the fastest real GSDP growth ($7.82\%$), deepest commercial bank credit ($53.68\%$ of GSDP, led by Maharashtra at $101.6\%$), highest power infrastructure ($7.09$), the lowest fiscal deficits ($2.47\%$), and the lowest public capex ratios ($1.92\%$ of GSDP) as private capital drives growth.
\item \textbf{{Cluster 3 --- Resource-Intensive and Fiscal-Incentive Catch-Up States ($n = 7$):}} \textit{{Chhattisgarh, Himachal Pradesh, Jharkhand, Madhya Pradesh, Odisha, Rajasthan, Uttarakhand.}} Paradoxically, this cluster posts the highest average investment shares ($4.16\%$ Factory; $3.44\%$ CMIE) and highest log factory value added per worker-resident ($13.67$), alongside the lowest bank credit depth ($24.61\%$) and highest public capital expenditure ($2.97\%$ of GSDP). Capital-intensive metals, power, and tax-incentivized pharmaceutical plants in smaller-population mineral/hill states (such as Odisha $6.63\%$, Uttarakhand $4.95\%$, Chhattisgarh $4.65\%$, and Jharkhand $4.63\%$) generate large factory output per resident and large capital ratios relative to moderate GSDP bases, financed primarily outside local commercial banking hubs.
\end{{enumerate}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4.8pt}}
\begin{{tabular}}{{@{{}}lcccccc@{{}}}}
\toprule
 & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 1 ($N=6, n=114$)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 2 ($N=6, n=113$)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 3 ($N=7, n=133$)}}}} \\
\cmidrule(lr){{2-3}}\cmidrule(lr){{4-5}}\cmidrule(lr){{6-7}}
\textbf{{Variable}} & \textbf{{Mean (SD)}} & \textbf{{[Min, Max]}} & \textbf{{Mean (SD)}} & \textbf{{[Min, Max]}} & \textbf{{Mean (SD)}} & \textbf{{[Min, Max]}} \\
\midrule
{chr(10).join(t3_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{Descriptive Statistics Across Blindly Identified Economic Clusters ($k$-means, $k=3$; CMIE $n = 90, 90, 105$)}}\label{{tab:clusters}}
\end{{table}}

\section{{Econometric Methodology}}
State-year panels combine temporal movements within each state and permanent structural gaps across states. Pooling all observations without decomposition confounds policy variables with unobserved geography ($\alpha_i$) and national macroeconomic cycles ($\gamma_t$). We pair two complementary estimators across identical \texttt{{Core 6}} covariates.

\subsection{{Short-Run Model: Two-Way Fixed Effects (TWFE)}}
To measure annual short-run responses within states, we estimate:
\begin{{equation}}\label{{eq:twfe}}
Y_{{i,t}} = \alpha_i + \gamma_t + \sum_{{k=1}}^{{6}} \beta_k X_{{k,i,t-1}} + \varepsilon_{{i,t}}
\end{{equation}}
where $\alpha_i$ denotes state fixed effects absorbing time-invariant endowments (coastline, mineral base, historical institutions), $\gamma_t$ denotes year fixed effects absorbing nationwide shocks (RBI monetary policy cycles, the 2008 global crisis, demonetization, GST, COVID-19), and $X_{{k,i,t-1}}$ enters lagged by one period ($t-1$). Double-demeaning via alternating projections removes $\alpha_i$ and $\gamma_t$:
\begin{{equation}}
\tilde{{Y}}_{{i,t}} = \sum_{{k=1}}^{{6}} \beta_k \tilde{{X}}_{{k,i,t-1}} + \tilde{{\varepsilon}}_{{i,t}}
\end{{equation}}
Here $\beta_k$ captures how above-trend changes in predictor $k$ inside state $i$ during year $t-1$ precede private investment in year $t$. Because $\alpha_i$ removes each state's multi-year mean, TWFE intentionally discards cross-state level variation.

\subsection{{Long-Run Model: Mundlak Correlated Random Effects (Between--Within)}}
Standard Random Effects assumes $\operatorname{{Cov}}(\alpha_i, \mathbf{{X}}_{{i,t-1}}) = \mathbf{{0}}$, which is violated when richer, coastal states simultaneously maintain higher productivity, deeper credit, and stronger growth. Following \textbf{{Mundlak (1978)}} and \textbf{{Bell and Jones (2015)}}, we parameterize $\alpha_i = \sum_{{k=1}}^{{6}} \delta_k \bar{{X}}_{{k,i}} + \eta_i$ across balanced panels (2005--2022 Factory $n=342$; 2005--2019 CMIE $n=285$; 1995--2022 RBI $n=448$) via orthogonal decomposition:
\begin{{equation}}
\bar{{X}}_{{k,i}} = \frac{{1}}{{T}} \sum_{{t=1}}^{{T}} X_{{k,i,t-1}}, \qquad X^{{\text{{within}}}}_{{k,i,t-1}} = X_{{k,i,t-1}} - \bar{{X}}_{{k,i}}
\end{{equation}}
Estimating both orthogonal components alongside year fixed effects $\gamma_t$ specifies:
\begin{{equation}}
Y_{{i,t}} = \gamma_t + \sum_{{k=1}}^{{6}} \beta_k^{{\text{{within}}}} \left(X_{{k,i,t-1}} - \bar{{X}}_{{k,i}}\right) + \sum_{{k=1}}^{{6}} \beta_k^{{\text{{between}}}} \bar{{X}}_{{k,i}} + u_{{i,t}}
\end{{equation}}
On balanced panels (\textbf{{Wooldridge, 2019}}), $\hat{{\beta}}_k^{{\text{{within}}}}$ is numerically identical to the TWFE estimate $\hat{{\beta}}_k$ in Equation~\eqref{{eq:twfe}}, while $\hat{{\beta}}_k^{{\text{{between}}}}$ matches cross-sectional OLS on the $N = 19$ state averages ($\bar{{Y}}_i = \theta_0 + \sum_k \theta_k \bar{{X}}_{{k,i}} + \nu_i$). Estimating the full panel simultaneously preserves exact cross-state slopes while allowing valid cluster-robust bootstrap inference rather than small-sample ($df = 12$) OLS tests on 19 rows. We complement Model~2 with 5-year blocks, 14-year long differences ($\bar{{Y}}_{{i,2018\text{{--}}22}} - \bar{{Y}}_{{i,2004\text{{--}}08}}$), and 19-state pairwise correlations for static indicators ($\text{{EFSI}}_{{2013}}$).

\subsection{{Finite-Cluster Inference via Restricted Wild Cluster Bootstrap-\texorpdfstring{{$t$}}{{t}}}}
With only $G = 19$ state clusters ($16$ in the 1995--2023 panel), asymptotic cluster-robust standard errors over-reject true null hypotheses (\textbf{{Cameron, Gelbach, and Miller, 2008}}). For every regression coefficient $\beta_j$, we compute $p_{{\text{{wild}}}}$ using $B = 9{{,}}999$ restricted Rademacher draws. Under $H_0: \beta_j = 0$, restricted predictions $\hat{{f}}^{{(0)}}_{{i,t}}$ and residuals $\hat{{r}}^{{(0)}}_{{i,t}}$ (from omitting variable $j$) are resampled at the state level using independent weights $w_i^{{(b)}} \in \{{-1, +1\}}$ to build $Y^{{*(b)}}_{{i,t}} = \hat{{f}}^{{(0)}}_{{i,t}} + w_i^{{(b)}} \hat{{r}}^{{(0)}}_{{i,t}}$, yielding:
\begin{{equation}}
p_{{\text{{wild}}}} = \frac{{1 + \sum_{{b=1}}^{{B}} \mathbf{{1}}\!\left(|t^{{*(b)}}_j| \ge |t^{{\text{{actual}}}}_j|\right)}}{{B + 1}}
\end{{equation}}

\begin{{figure}}[ht!]
\centering
\includegraphics[width=0.95\textwidth]{{fig1_collinearity_and_core6.png}}
\caption{{Left: Eliminating $\text{{wage}}$, $\text{{road}}$, and $\text{{size}}$ cuts between-state VIF from $8.07$ to $\le 2.82$. Right: Standardized 1-SD within-state effects in the \texttt{{Core 6}} TWFE specification.}}\label{{fig:collin}}
\end{{figure}}

\section{{Empirical Results}}

\subsection{{Short-Run Year-to-Year Estimates (Model 1)}}
Table~\ref{{tab:m1}} reports the short-run TWFE estimates across all three datasets. On the primary RBI Factory GFCF series (Panel~A, $n = 360$, $R^2_{{\text{{within}}}} = 0.104$, $R^2_{{\text{{total}}}} = 0.698$), formal factory productivity ($\text{{prod}}$) enters positively and strongly significantly ($\hat{{\beta}} = +1.462$, cluster $p = 0.010$, $p_{{\text{{wild}}}} < 0.001$). A $+1$ within-state standard deviation rise in $\text{{prod}}$ (about $+25\%$ in real per-capita formal factory value added) predicts an additional $+0.329$ percentage points of GSDP in next-year factory investment ($+0.223$ SD). All five remaining policy and macro variables ($\text{{power}}$, $\text{{growth}}$, $\text{{deficit}}$, $\text{{capex}}$, $\text{{credit}}$) remain statistically indistinguishable from zero ($p_{{\text{{wild}}}} \in [0.230, 0.913]$).

Panels B and C confirm that this pattern is not an artifact of ASI survey coverage or the post-2005 window. Across CMIE project completions (Panel~B, $n = 285$), $\text{{prod}}$ again stands out as the sole significant covariate ($\hat{{\beta}} = +0.983$, $p_{{\text{{wild}}}} = 0.022$, $+0.221$ pp effect). Across the 29-year unified RBI panel (Panel~C, $n = 463$), $\text{{prod}}$ retains nearly the same magnitude and statistical significance ($\hat{{\beta}} = +1.470$, $p_{{\text{{wild}}}} = 0.014$, $+0.269$ pp effect).

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrrr@{{}}}}
\toprule
\textbf{{Variable ($t-1$)}} & \textbf{{Coef.}} ($\hat{{\beta}}_k$) & \textbf{{Cluster SE}} & \textbf{{Cluster $p$}} & \textbf{{Wild $p$}} & \textbf{{1-SD (pp)}} & \textbf{{1-SD (SD)}} \\
\midrule
{chr(10).join(t4_lines)}
\bottomrule
\end{{tabular}}
\caption{{Model 1 Short-Run Two-Way Fixed Effects Estimates}}\label{{tab:m1}}
\end{{table}}

\subsection{{Long-Run and Multi-Year Estimates (Model 2 and Auxiliary Horizons)}}
Table~\ref{{tab:m2}} presents the averaged-out Mundlak between-state coefficients alongside 14-year long differences and 19-state pairwise correlations (also plotted in Figure~\ref{{fig:horizons}}). Averaged across the 19 states, \texttt{{Core 6}} accounts for $83.5\%$ ($R^2_b = 0.835$) of cross-state variance in Factory GFCF and $66.9\%$ ($R^2_b = 0.669$) in CMIE investment. Three findings emerge:
\begin{{enumerate}}[leftmargin=1.4em]
\item \textbf{{Sustained Productivity ($\text{{prod}}$):}} Cross-state averages show an even stronger productivity gradient in Factory GFCF ($\hat{{\beta}}_{{\text{{prod}}}}^{{\text{{between}}}} = +2.497$, $p_{{\text{{wild}}}} = 0.007$; $r = +0.724, p < 0.001$), mirrored in 14-year long differences ($\hat{{\beta}} = +3.194$, $p = 0.002$) and pairwise CMIE correlations ($r = +0.650, p = 0.003$).
\item \textbf{{Long-Run Growth Accelerator ($\text{{growth}}$):}} Although annual growth is flat in Model~1, sustained growth enters positively and significantly across Model~2 Factory state averages ($+0.772, p_{{\text{{wild}}}} = 0.016$), the 1995--2022 RBI long-panel Mundlak check ($+1.114, p_{{\text{{wild}}}} = 0.038$), 14-year Factory differences ($+0.257, p = 0.012$), 5-year CMIE blocks ($+0.307, p_{{\text{{wild}}}} = 0.037$; Appendix~D), and raw 19-state correlations ($r = +0.579, p = 0.009$ Factory; $r = +0.467, p = 0.044$ CMIE).
\item \textbf{{Compensatory Public Capex ($\text{{capex}}$) and Institutional Discipline:}} Across state averages in Factory GFCF, $\hat{{\beta}}_{{\text{{capex}}}}^{{\text{{between}}}} = -0.737$ ($p_{{\text{{wild}}}} = 0.046$), while unadjusted correlations show lower fiscal deficits aligning with higher Factory GFCF ($r = -0.469, p = 0.043$) and higher Economic Freedom ($\text{{EFSI}}_{{2013}}$) aligning with higher CMIE investment ($r = +0.478, p = 0.039$). In contrast, naive 19-row OLS marked $\text{{credit}}_b$ significant ($p = 0.035$), which fails wild cluster bootstrap protection ($p_{{\text{{wild}}}} = 0.294$).
\end{{enumerate}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4.5pt}}
\begin{{tabular}}{{@{{}}lccccc@{{}}}}
\toprule
 & \multicolumn{{2}}{{c}}{{\textbf{{Mundlak Between ($N=19$)}}}} & \textbf{{14-Yr Diff (Factory)}} & \multicolumn{{2}}{{c}}{{\textbf{{19-State Pairwise Corr.\ ($r$)}}}} \\
\cmidrule(lr){{2-3}}\cmidrule(lr){{4-4}}\cmidrule(lr){{5-6}}
\textbf{{Variable}} & \textbf{{Factory ($R^2_b=0.835$)}} & \textbf{{CMIE ($R^2_b=0.669$)}} & \textbf{{2018--22 vs.\ 04--08}} & \textbf{{Factory}} & \textbf{{CMIE}} \\
\midrule
{chr(10).join(t5_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{Model 2 Averaged-Out Between-State Estimates, 14-Year Long Differences ($R^2 = 0.772$), and Cross-State Correlations ($p_{{\text{{wild}}}}$ or OLS/Pearson $p$ in parentheses)}}\label{{tab:m2}}
\end{{table}}

\begin{{figure}}[ht!]
\centering
\includegraphics[width=0.95\textwidth]{{fig4_horizons_and_long_run.png}}
\caption{{Short-run within-state deviations (Panel~A blue) versus long-run averaged-out state differences (Panel~A green and Panel~B pairwise correlations across 19 states).}}\label{{fig:horizons}}
\end{{figure}}

\subsection{{Cluster Heterogeneity Interactions}}
Table~\ref{{tab:clint}} checks whether short-run slopes differ across the three clusters from Section~3.4 via pooled cluster interaction regressions (retaining common year fixed effects across all 19 states). In Factory GFCF, $\text{{prod}}$ significantly drives next-year investment inside \textbf{{Cluster~1}} ($+1.808, p_{{\text{{wild}}}} < 0.001$) and \textbf{{Cluster~2}} ($+1.208, p_{{\text{{wild}}}} = 0.040$), while annual swings inside metal- and mineral-dominated Cluster~3 are noisier ($+0.136, p_{{\text{{wild}}}} = 0.798$). In CMIE, $\text{{prod}}$ is positive across all groups and reaches $p < 0.05$ in Cluster~1 ($+1.136, p_{{\text{{wild}}}} = 0.039$). Importantly, neither $\text{{credit}}$ nor $\text{{capex}}$ turns significant inside \textit{{any}} cluster in either dataset ($p_{{\text{{wild}}}} \ge 0.150$).

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4.2pt}}
\begin{{tabular}}{{@{{}}lcccccc@{{}}}}
\toprule
 & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 1 (Traditional)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 2 (Industrial Hubs)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Cluster 3 (Resource/Hill)}}}} \\
\cmidrule(lr){{2-3}}\cmidrule(lr){{4-5}}\cmidrule(lr){{6-7}}
\textbf{{Focal Var.}} & \textbf{{Factory}} & \textbf{{CMIE}} & \textbf{{Factory}} & \textbf{{CMIE}} & \textbf{{Factory}} & \textbf{{CMIE}} \\
\midrule
{chr(10).join(t6_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{Pooled Cluster Interaction Estimates (Coef.\ and Wild Cluster Bootstrap $p$ in parentheses)}}\label{{tab:clint}}
\end{{table}}

\subsection{{Robustness Checks and Structural Break}}
Table~\ref{{tab:rob}} and Figure~\ref{{fig:rob}} summarize sensitivity analyses for $\text{{prod}}$ (detailed tables appear in Appendices A--D). On Factory GFCF, $\text{{prod}}$ survives all $19/19$ single-state drops ($p_{{\text{{wild}}}} \in [0.0001, 0.0063]$), COVID-19 exclusion ($p_{{\text{{wild}}}} = 0.0007$), 95th-percentile capping ($p_{{\text{{wild}}}} = 0.0006$), adding State Own Tax Revenue ($p_{{\text{{wild}}}} = 0.0007$), deeper two-year lags ($p_{{\text{{wild}}}} = 0.017$), perpetual-inventory public capital stock ($p_{{\text{{wild}}}} = 0.0006$), 3-year cumulative investment ($p_{{\text{{wild}}}} = 0.005$), and replacing year dummies with a linear time trend ($p_{{\text{{wild}}}} = 0.0009$). On CMIE, $\text{{prod}}$ holds in $15/19$ state drops, survives 95th-percentile capping ($p_{{\text{{wild}}}} = 0.032$) and 2-year MA smoothing ($p_{{\text{{wild}}}} = 0.034$). On the 29-year RBI panel, $\text{{prod}}$ passes all $16/16$ state drops ($p_{{\text{{wild}}}} \in [0.0088, 0.0345]$); splitting the historical window reveals that year-to-year factory responsiveness emerged post-2005 ($+1.589, p_{{\text{{wild}}}} = 0.029$) rather than during the 1995--2004 post-liberalization adjustment decade ($+0.132, p_{{\text{{wild}}}} = 0.865$).

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrr@{{}}}}
\toprule
\textbf{{Specification Check ($\text{{prod}}$ Coefficient)}} & \textbf{{Obs.}} & \textbf{{Coef.}} & \textbf{{Cluster SE}} & \textbf{{Cluster $p$}} & \textbf{{Wild $p$}} \\
\midrule
{chr(10).join(t7_lines)}
\bottomrule
\end{{tabular}}
\caption{{Summary of Robustness Checks Across Alternative Samples, Lags, and Outliers}}\label{{tab:rob}}
\end{{table}}

\begin{{figure}}[ht!]
\centering
\includegraphics[width=0.92\textwidth]{{fig3_robustness_forest.png}}
\caption{{Coefficient estimates and $95\%$ clustered confidence intervals for $\text{{prod}}$ across 14 core specifications and historical sub-periods.}}\label{{fig:rob}}
\end{{figure}}

\section{{Discussion and Identification Scope}}
Four substantive lessons emerge from combining our short-run, long-run, and cluster evidence:
\begin{{enumerate}}[leftmargin=1.4em]
\item \textbf{{Why Formal Manufacturing Productivity Precedes Next-Year Investment:}} In Indian states, most annual private capital formation takes the form of brownfield capacity expansion inside existing industrial ecosystems. Higher value added per worker-resident directly reflects both firm profitability and local agglomeration depth (skilled labor pools and input--output supplier linkages; \textbf{{Ghani, Kerr, and O'Connell, 2014}}). Cross-validating RBI Factory GFCF ($p_{{\text{{wild}}}} < 0.001$) against independent CMIE private project completions ($p_{{\text{{wild}}}} = 0.022$) ensures this result is not driven by shared ASI survey artifacts.
\item \textbf{{Why Government Capex Appears Neutral Short-Run and Negative Across States:}} Public capital expenditure fails at lags $t-1$ through $t-5$ and when accumulated into a perpetual-inventory public capital stock ($p_{{\text{{wild}}}} = 0.605$ Factory; $0.729$ CMIE). Meanwhile, its negative Mundlak between-state estimate ($\hat{{\beta}}^{{\text{{between}}}}_{{\text{{capex}}}} = -0.737, p_{{\text{{wild}}}} = 0.046$) reflects \textit{{compensatory fiscal spending and denominator scale}} rather than infrastructure harming private investment. As shown in Table~\ref{{tab:clusters}}, lagging Cluster~1 and catch-up Cluster~3 states deploy $2.29\text{{--}}2.97\%$ of smaller GDPs on public capital outlays, whereas Cluster~2 private hubs average only $1.92\%$ against large private economies. RBI Table~174 also aggregates core industrial infrastructure alongside social and administrative assets (\textbf{{Blejer and Khan, 1984}}; \textbf{{Bahal, Raissi, and Tulin, 2018}}).
\item \textbf{{Why Bank Credit and Macro Policies Stay Muted Year-to-Year:}} Monetary policy rates and banking liquidity cycles are set nationally by the RBI and absorbed by Year Fixed Effects $\gamma_t$. Indeed, dropping year fixed effects in Appendix~C restores commercial bank credit ($p_{{\text{{wild}}}} = 0.009$). Similarly, aggregate power consumption per capita includes unmetered agricultural usage rather than dedicated industrial reliability. Over longer 5-to-15-year comparisons, however, sustained growth ($\text{{growth}}$), fiscal restraint (lower $\text{{deficit}}$), and economic freedom ($\text{{EFSI}}_{{2013}}$) clearly distinguish high-investing states.
\item \textbf{{Identification Scope and Limitations:}} Because policies and industrial productivity are not randomly allocated via lotteries or external instrumental variables, neither Model~1 nor Model~2 proves randomized experimental causality. Model~1 establishes robust temporal precedence and conditional predictability under predetermined lags, fixed state/year controls, linear state trends, and exhaustive outlier checks, while Model~2 documents long-run structural co-evolution. Future extensions exploiting exogenous staggered policy shocks (such as industrial corridor rollouts or state grid privatization timing) could sharpen causal identification.
\end{{enumerate}}

\section{{Conclusion}}
Separating short-run annual adjustments from long-run state fundamentals resolves longstanding contradictions in sub-national Indian investment studies. After purging collinear predictors and GSDP denominator bias, our clean \texttt{{Core 6}} model shows that formal manufacturing productivity ($\text{{prod}}$) is the sole variable that reliably precedes higher private investment year-to-year across both official ASI factories (2005--2023) and CMIE project completions (2005--2019), as well as over 29 years of historical RBI data (1995--2023, concentrated post-2005). Over longer multi-year horizons, sustained economic growth joins factory productivity as a central driver ($R^2_b = 0.835$; 14-year difference $R^2 = 0.772$), while state public capital outlays compensate for missing private clusters rather than triggering rapid annual crowding-in. Policy strategies focused purely on short-term budget outlays or checklists are therefore unlikely to ignite immediate private investment unless paired with reforms that raise manufacturing productivity and sustain long-run state growth.

\section*{{References}}
\begin{{description}}[leftmargin=1.5em,style=sameline,itemsep=2pt,parsep=0pt]
\item Bahal, G., Raissi, M., \& Tulin, V.\ (2018). Crowding-out or crowding-in? Public and private investment in India. \textit{{World Development}}, 109, 323--333.
\item Bell, A., \& Jones, K.\ (2015). Explaining fixed effects: Random effects modeling of time-series cross-sectional and panel data. \textit{{Political Science Research and Methods}}, 3(1), 133--153.
\item Blejer, M.\ I., \& Khan, M.\ S.\ (1984). Government policy and private investment in developing countries. \textit{{IMF Staff Papers}}, 31(2), 379--403.
\item Cameron, A.\ C., Gelbach, J.\ B., \& Miller, D.\ L.\ (2008). Bootstrap-based improvements for inference with clustered errors. \textit{{The Review of Economics and Statistics}}, 90(3), 414--427.
\item Debroy, B., Bhandari, L., \& Aiyar, S.\ S.\ A.\ (2013). \textit{{Economic Freedom of the States of India 2013}}. New Delhi: Academic Foundation.
\item Ghani, E., Kerr, W.\ R., \& O'Connell, S.\ D.\ (2014). Spatial determinants of entrepreneurship in India. \textit{{Regional Studies}}, 48(6), 1071--1089.
\item Greene, J., \& Villanueva, D.\ (1991). Private investment in developing countries: An empirical analysis. \textit{{IMF Staff Papers}}, 38(1), 33--58.
\item MacKinnon, J.\ G., \& Webb, M.\ D.\ (2017). Wild bootstrap inference for wildly different cluster sizes. \textit{{Journal of Applied Econometrics}}, 32(2), 233--254.
\item Mundlak, Y.\ (1978). On the pooling of time series and cross section data. \textit{{Econometrica}}, 46(1), 69--85.
\item Wooldridge, J.\ M.\ (2019). Correlated random effects models with unbalanced panels. \textit{{Journal of Econometrics}}, 211(1), 131--150.
\end{{description}}

\clearpage
\appendix
\section{{Collinearity Audit and Ratio-Denominator Tests}}

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrrr@{{}}}}
\toprule
 & \multicolumn{{2}}{{c}}{{\textbf{{Original 9-Var (2004--18)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Core 6 (2004--22)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{Core 6 + SOTR (2004--22)}}}} \\
\cmidrule(lr){{2-3}}\cmidrule(lr){{4-5}}\cmidrule(lr){{6-7}}
\textbf{{Variable}} & \textbf{{Within VIF}} & \textbf{{Between VIF}} & \textbf{{Within VIF}} & \textbf{{Between VIF}} & \textbf{{Within VIF}} & \textbf{{Between VIF}} \\
\midrule
{chr(10).join(ta1_lines)}
\bottomrule
\end{{tabular}}
\caption{{Variance Inflation Factors ($\text{{VIF}}_j = 1/(1 - R_j^2)$): Baseline 9-Var vs.\ Clean \texttt{{Core 6}}}}
\end{{table}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}lrrrrr@{{}}}}
\toprule
\textbf{{Outcome Scaling (CMIE 9-Var)}} & \textbf{{Obs.}} & \textbf{{$R^2_w$}} & \textbf{{$\text{{size}}$ ($p_{{\text{{w}}}}$)}} & \textbf{{$\text{{prod}}$ ($p_{{\text{{w}}}}$)}} & \textbf{{$\text{{growth}}$ ($p_{{\text{{w}}}}$)}} \\
\midrule
{chr(10).join(ta2_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{Proof of Ratio-Denominator Trap and CMIE Moving-Average Smoothing ($R^2_w$: within-$R^2$; $p_{{\text{{w}}}}$: wild cluster bootstrap $p$; \texttt{{exp\_denominator\_fix.csv}})}}
\end{{table}}

\clearpage
\section{{Leave-One-State-Out Estimates}}

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrrr@{{}}}}
\toprule
 & \multicolumn{{2}}{{c}}{{\textbf{{Factory (2005--23)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{CMIE Core 6 (2005--19)}}}} & \multicolumn{{2}}{{c}}{{\textbf{{29-Yr RBI (1995--23)}}}} \\
\cmidrule(lr){{2-3}}\cmidrule(lr){{4-5}}\cmidrule(lr){{6-7}}
\textbf{{Excluded State}} & \textbf{{Coef.}} & \textbf{{Wild $p$}} & \textbf{{Coef.}} & \textbf{{Wild $p$}} & \textbf{{Coef.}} & \textbf{{Wild $p$}} \\
\midrule
{chr(10).join(tb1_lines)}
\bottomrule
\end{{tabular}}
\caption{{Leave-One-State-Out Sensitivity of $\text{{prod}}$ Across All Estimation Samples ($19/19$ Factory, $15/19$ CMIE, $16/16$ Historical Pass $p < 0.05$; plotted in Figure~\ref{{fig:loo}})}}
\end{{table}}

\begin{{figure}}[ht!]
\centering
\includegraphics[width=0.95\textwidth]{{fig2_leave_one_out.png}}
\caption{{Wild bootstrap $p$-values for $\text{{prod}}$ upon dropping each state sequentially.}}\label{{fig:loo}}
\end{{figure}}

\clearpage
\section{{Extra Policy Controls, Deep Lags, and Public Capital Stock}}

\begin{{table}}[ht!]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrrl@{{}}}}
\toprule
\textbf{{Extra Policy Specification (CMIE 9-Var Base)}} & \textbf{{Obs.}} & \textbf{{Focal Coef.}} & \textbf{{SE}} & \textbf{{Wild $p$}} & \textbf{{$\text{{prod}}$ Coef ($p_{{\text{{wild}}}}$)}} \\
\midrule
{chr(10).join(tc1_lines)}
\bottomrule
\end{{tabular}}
\caption{{Auxiliary Policy Variables: SOTR, T\&D Power Losses, BRAP EoDB, National Highways/Rail, and EFSI 2013 (\texttt{{exp\_extra\_vars.csv}})}}
\end{{table}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}lrrrrr@{{}}}}
\toprule
\textbf{{Lag / Stock / FE Experiment}} & \textbf{{Obs.}} & \textbf{{$\text{{prod}}$ ($p_{{\text{{w}}}}$)}} & \textbf{{$\text{{capex}}/\text{{stock}}$}} & \textbf{{$\text{{growth}}$}} & \textbf{{$\text{{deficit}}$ / $\text{{credit}}^{{\text{{a}}}}$}} \\
\midrule
{chr(10).join(lag_rows)}
\bottomrule
\end{{tabular}}}}
\caption{{Multi-Year Lags ($t-1$ to $t-5$), Perpetual-Inventory Capital Stock (5\% dep.), Cumulative 3-Yr Investment, and State-FE-Only Regression (\texttt{{exp\_lags\_and\_capex.csv}}). \textit{{Note:}} $p_{{\text{{w}}}}$ is the wild cluster bootstrap $p$-value; superscript $^{{\text{{a}}}}$ marks rows reporting $\text{{credit}}$ instead of $\text{{deficit}}$.}}
\end{{table}}

\clearpage
\section{{Machine Learning Benchmarks and Medium-Horizon Models}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4.5pt}}
\begin{{tabular}}{{@{{}}lrrp{{5.8cm}}@{{}}}}
\toprule
\textbf{{Model / Horizon Specification}} & \textbf{{Obs.}} & \textbf{{RMSE / $R^2_w$}} & \textbf{{Key Empirical Outcome / Significant Terms ($p_{{\text{{w}}}} < 0.05$)}} \\
\midrule
{chr(10).join(td1_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{Out-of-Sample 5-Fold Cross-Validation RMSE and Medium/Trend Specifications (\texttt{{exp\_clusters\_and\_ml.csv}}, \texttt{{exp\_medium\_long\_run.csv}})}}
\end{{table}}

\section{{State-Level Cluster Assignments and 2005--2023 Averages}}

\begin{{table}}[ht!]
\centering
\scriptsize
{{\setlength{{\tabcolsep}}{{4.5pt}}
\begin{{tabular}}{{@{{}}lrrrrrrrr@{{}}}}
\toprule
\textbf{{State}} & \textbf{{Factory}} & \textbf{{CMIE}} & \textbf{{prod}} & \textbf{{growth}} & \textbf{{capex}} & \textbf{{deficit}} & \textbf{{credit}} & \textbf{{power}} \\
\midrule
{chr(10).join(te1_lines)}
\bottomrule
\end{{tabular}}}}
\caption{{19 Major States Grouped by Blind $k$-Means ($k=3$) Clusters (Means across 2005--2023 Factory Sample $n=360$ and 2005--2019 CMIE Sample $n=285$)}}
\end{{table}}

\end{{document}}
"""
    with open(OUT_TEX, "w", encoding="utf-8") as f:
        f.write(tex)
    print(f"Wrote {OUT_TEX}")


# ---------------------------------------------------------------------------
# 4. Build Minimal Word Document (report/Research_Paper.docx) with Native OMML
# ---------------------------------------------------------------------------
def tex_to_omml(tex_expr: str):
    mml = l2m.convert(tex_expr)
    return MML_TRANSFORM(etree.fromstring(mml.encode("utf-8"))).getroot()


def add_rich(p, text: str, size: float = 10.5, bold: bool = False, italic: bool = False):
    cur_b, cur_i = bold, italic
    for tok in re.split(r"(\$[^$]+\$|\[\[/?[bi]\]\])", text):
        if not tok:
            continue
        if tok == "[[b]]":
            cur_b = True
        elif tok == "[[/b]]":
            cur_b = bold
        elif tok == "[[i]]":
            cur_i = True
        elif tok == "[[/i]]":
            cur_i = italic
        elif tok.startswith("$") and tok.endswith("$") and len(tok) >= 2:
            p._p.append(tex_to_omml(tok[1:-1]))
        else:
            clean = tok.replace(r"\%", "%").replace("--", "–")
            r = p.add_run(clean)
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.font.bold = cur_b
            r.font.italic = cur_i
            r.font.color.rgb = BLACK


def set_margins(cell, top=35, bottom=35, left=55, right=55):
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    cell._tc.get_or_add_tcPr().append(tcMar)


def add_booktabs(tbl):
    tbl._tbl.tblPr.append(parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:insideH w:val="none"/><w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    '''))


def set_rule(row, sz: str = "4"):
    for cell in row.cells:
        cell._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/></w:tcBorders>'
        ))


def w_h1(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    add_rich(p, title, size=12.5, bold=True)


def w_h2(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    add_rich(p, title, size=11.0, bold=True)


def w_p(doc: Document, text: str, prefix: str | None = None, space_after: float = 5.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if prefix:
        add_rich(p, prefix, size=10.5, bold=True)
    add_rich(p, text, size=10.5)


def w_num(doc: Document, prefix: str, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.2)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.14
    add_rich(p, prefix, size=10.5, bold=True)
    add_rich(p, text, size=10.5)


def w_eq(doc: Document, tex_expr: str, num: str):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    c0.width, c1.width = Inches(6.0), Inches(0.6)
    set_margins(c0, 35, 35, 30, 30)
    set_margins(c1, 35, 35, 10, 30)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    om = etree.Element(f"{{{M_NS}}}oMathPara")
    om.append(tex_to_omml(tex_expr))
    p0._p.append(om)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_rich(p1, f"({num})", size=10.0)


def w_fig(doc: Document, filename: str, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(FIG_DIR, filename), width=Inches(6.3))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(6)
    add_rich(pc, caption, size=9.0, italic=True)


def w_tbl(doc: Document, caption: str, headers: list[str], rows: list[list[str]], widths: list[float], right_from: int = 1, rule_rows: set[int] | None = None, font_pt: float = 8.4):
    pc = doc.add_paragraph()
    pc.paragraph_format.space_before = Pt(6)
    pc.paragraph_format.space_after = Pt(2)
    pc.paragraph_format.keep_with_next = True
    add_rich(pc, caption, size=9.2, bold=True)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_booktabs(tbl)
    for j, h in enumerate(headers):
        c = tbl.cell(0, j)
        set_margins(c, 35, 35, 45, 45)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= right_from else WD_ALIGN_PARAGRAPH.LEFT
        add_rich(p, h, size=font_pt + 0.3, bold=True)
    set_rule(tbl.rows[0], "4")

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        for j, val in enumerate(rdata):
            c = row.cells[j]
            set_margins(c, 28, 28, 45, 45)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= right_from else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(p, val, size=font_pt)
        if rule_rows and i in rule_rows:
            set_rule(row, "4")

    for row in tbl.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Inches(w)
    for i, rdata in enumerate(rows):
        if len(rdata) > 1 and all(v == "" for v in rdata[1:]):
            row = tbl.rows[i + 1]
            c = row.cells[0].merge(row.cells[-1])
            for p_el in list(c._tc.xpath("w:p"))[1:]:
                c._tc.remove(p_el)
            c.width = Inches(sum(widths))
            if rule_rows and i in rule_rows:
                set_rule(row, "4")
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def write_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)

    ft = sec.footer.paragraphs[0]
    ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ft._p.append(parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w")))

    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.space_after = Pt(8)
    add_rich(pt, "Determinants of Private Investment across Indian States : Short-run and Long-run", size=14.5, bold=True)

    # Abstract
    pa = doc.add_paragraph()
    pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pa.paragraph_format.space_after = Pt(3)
    add_rich(pa, "Abstract", size=10.5, bold=True)
    w_p(
        doc,
        r"We examine what drives private investment across 19 major Indian states over 2005–2023 and across a stitched 29-year benchmark "
        r"for 16 undivided states (1995–2023). Comparing registered factory gross fixed capital formation (RBI/ASI) against CMIE completed "
        r"private projects, we resolve predictor collinearity ($\text{wage}$, $\text{road}$) and ratio-denominator bias ($\text{size}$) in prior "
        r"models to build a parsimonious Core 6 specification ($\text{prod}$, $\text{growth}$, $\text{capex}$, $\text{deficit}$, $\text{credit}$, $\text{power}$). "
        r"Using Two-Way Fixed Effects for year-to-year changes, Mundlak Correlated Random Effects for averaged-out cross-state variation, and "
        r"9,999-draw wild cluster bootstraps, we find a clear horizon split. In the short run, only formal manufacturing productivity per person "
        r"($\text{prod}$) consistently precedes higher private investment next year ($+1.462$, $p_{\text{wild}} < 0.001$ Factory GFCF; $+0.983$, $p_{\text{wild}} = 0.022$ CMIE; "
        r"$+1.470$, $p_{\text{wild}} = 0.014$ over 1995–2023), surviving all 19 leave-one-state-out checks on Factory GFCF. Over medium and long horizons "
        r"(Mundlak between-state regressions, $R^2_b = 0.835$; 14-year differences, $R^2 = 0.772$), sustained economic growth ($\text{growth}$) joins productivity, "
        r"while public capital outlay ($\text{capex}$) is flat year-to-year and negatively correlated across states due to compensatory spending in lagging states.",
        space_after=4.0,
    )
    w_p(doc, r"Private Investment, Indian States, Manufacturing Productivity, Crowding-In, Two-Way Fixed Effects, Mundlak Model, Wild Cluster Bootstrap.", prefix="Keywords: ", space_after=2.0)
    w_p(doc, "E22, O14, O47, H72, C23.", prefix="JEL Classification: ", space_after=8.0)

    # Section 1 Introduction
    w_h1(doc, "1. Introduction")
    w_p(
        doc,
        "Private capital formation differs sharply across Indian states. Industrialized states such as Gujarat, Maharashtra, Tamil Nadu, Karnataka, "
        "and resource-intensive industrializers such as Odisha and Chhattisgarh consistently absorb high private investment shares of Gross State Domestic Product (GSDP), "
        "while agrarian and populous states such as Bihar, Assam, and Uttar Pradesh attract substantially less. Understanding what actually drives this gap is essential "
        "for sub-national industrial policy, yet empirical state-level studies frequently mix short-run business-cycle fluctuations with slow-moving structural fundamentals, "
        "use overlapping predictors that flip coefficient signs, or rely on standard errors that over-reject with fewer than 20 states.",
    )
    w_p(
        doc,
        r"This paper re-examines the determinants of private investment across Indian states while distinguishing cleanly between [[b]]short-run[[/b]] "
        r"(annual within-state deviations) and [[b]]long-run[[/b]] (multi-year averaged cross-state and long-difference) horizons. Starting from a 9-variable CMIE "
        r"completed-project specification across 19 major states, we diagnose three empirical pitfalls: (i) a mechanical denominator bias whereby scaling projects "
        r"by current GSDP makes economy size ($\text{size}$) appear negatively signed, an artifact that vanishes ($p_{\text{wild}} = 0.540$) once investment is measured in "
        r"constant rupees per capita; (ii) severe between-state multicollinearity among factory wages, road density, and factory productivity "
        r"($\text{VIF}_{\text{between}}(\text{prod}) = 8.072$, inverting long-run productivity signs); and (iii) lumpiness in CMIE completion dates that obscures annual "
        r"capital formation dynamics.",
    )
    w_p(
        doc,
        r"To address these issues, we develop a low-collinearity Core 6 specification ($\text{prod}$, $\text{growth}$, $\text{capex}$, $\text{deficit}$, $\text{credit}$, $\text{power}$) "
        r"evaluated primarily on official RBI/ASI registered factory gross fixed capital formation (GFCF, 2005–2023, $n = 360$) and cross-validated on CMIE project completions "
        r"(2005–2019, $n = 285$) and a newly stitched 29-year RBI historical panel across 16 undivided states (1995–2023, $n = 463$). We pair Two-Way Fixed Effects (TWFE) with "
        r"a Mundlak Correlated Random Effects decomposition, using 9,999-draw Rademacher wild cluster bootstraps throughout.",
    )
    w_p(
        doc,
        r"Our findings establish a clean separation across time horizons. Year-to-year, formal factory value added per worker-resident ($\text{prod}$) is the sole reliable "
        r"leading indicator across datasets, state drops, outlier caps, COVID exclusion, deeper lags, and linear trends, with its post-2005 effect driving the 29-year historical "
        r"estimate. Government capital outlays, bank credit, fiscal deficits, power supply, and annual growth show no reliable 1-year trigger. However, once multi-year averages "
        r"or 5-to-14-year trajectories are analyzed via Mundlak between-state regressions ($R^2_b = 0.835$) and long differences ($R^2 = 0.772$), sustained GSDP growth emerges "
        r"strongly alongside productivity, while cross-state public capital outlays turn negative because fiscally lagging states rely heavier on government capital budgets relative "
        r"to smaller GDPs. Section 2 reviews related literature; Section 3 details data, Core 6 pruning, descriptive statistics, and state clusters; Section 4 presents both "
        r"econometric models; Section 5 reports empirical results, cluster checks, and robustness tests; Section 6 discusses mechanisms; Section 7 concludes, followed by References and Appendices A–E.",
    )

    # Section 2 Literature
    w_h1(doc, "2. Literature Review and Analytical Hypotheses")
    w_p(
        doc,
        r"Cross-state differences in private investment link to four core strands of economic literature. First, spatial industrial studies in India emphasize local "
        r"agglomeration and input–output externalities. Using establishment microdata, [[b]]Ghani, Kerr, and O'Connell (2014)[[/b]] document strong manufacturing agglomeration "
        r"and the \"Chinitz effect\" across Indian districts: existing formal manufacturing density, local supplier networks, and workforce capability lower entry friction and "
        r"encourage new industrial investment. In state-year data, higher formal factory value added per capita ($\text{prod}$) summarizes this agglomeration and profitability "
        r"channel, leading to immediate brownfield expansion.",
    )
    w_p(
        doc,
        r"Second, developing-country investment studies based on the flexible accelerator framework show that private capital adjusts gradually toward desired capacity "
        r"driven by sustained aggregate demand growth rather than single-year noise ([[b]]Blejer and Khan, 1984[[/b]]; [[b]]Greene and Villanueva, 1991[[/b]]). These studies also highlight how "
        r"macroeconomic instability and high fiscal deficits constrain private investment over longer horizons. Accordingly, we expect $\text{growth}$ and fiscal discipline "
        r"to register primarily across multi-year and cross-state regressions rather than 1-year fixed-effects deviations.",
    )
    w_p(
        doc,
        r"Third, Indian macroeconomic research debates whether public capital outlays crowd in or crowd out private investment. Using CMIE CapEx data in a structural VECM "
        r"framework, [[b]]Bahal, Raissi, and Tulin (2018)[[/b]] show that public–private crowding-in operates across long-run cointegrating horizons and structural policy regimes rather than "
        r"instantaneous 1-year intervals. [[b]]Blejer and Khan (1984)[[/b]] and Indian sub-national public-finance studies ([[b]]Chakraborty and co-authors, NIPFP[[/b]]) further highlight two "
        r"complications: state capital budgets combine targeted infrastructure with non-industrial social or public-enterprise outlays, and poorer states often run higher public capex "
        r"shares to compensate for absent private investment. Both mechanisms dampen short-run $\text{capex}$ multipliers and generate negative cross-state correlations.",
    )
    w_p(
        doc,
        r"Fourth, institutional governance and ease of doing business affect capital location across federal states. Extending the Fraser economic freedom methodology to Indian states, "
        r"[[b]]Debroy, Bhandari, and Aiyar (2013)[[/b]] find that states with lighter regulatory burdens and stronger property/legal institutions attract more investment. Methodologically, "
        r"our estimation follows [[b]]Mundlak (1978)[[/b]], [[b]]Bell and Jones (2015)[[/b]], and [[b]]Wooldridge (2019)[[/b]] to recover both within-state and between-state parameters without invalid "
        r"random-effects orthogonality assumptions, paired with [[b]]Cameron, Gelbach, and Miller (2008)[[/b]] and [[b]]MacKinnon and Webb (2017)[[/b]] to correct small-cluster ($G = 19$) standard "
        r"error over-rejection via the wild cluster bootstrap-$t$.",
    )

    # Section 3 Data & Clusters
    w_h1(doc, "3. Data, Variables, and State Clusters")
    w_h2(doc, "3.1 Sample Construction and Data Sources")
    w_p(
        doc,
        r"We assemble an annual panel of $N = 19$ major Indian states: Andhra Pradesh (combined with Telangana post-2014), Assam, Bihar, Chhattisgarh, Gujarat, Haryana, Himachal Pradesh, "
        r"Jharkhand, Karnataka, Kerala, Madhya Pradesh, Maharashtra, Odisha, Punjab, Rajasthan, Tamil Nadu, Uttar Pradesh, Uttarakhand, and West Bengal. Three estimation samples are built:",
    )
    w_num(
        doc,
        "1. Primary Sample — RBI Registered Factory GFCF (2005–2023, n = 360): ",
        r"Gross Fixed Capital Formation in registered factories from the Reserve Bank of India ([[i]]Handbook of Statistics on Indian States [HSIS][[/i]], Table 130, sourced from the Annual Survey "
        r"of Industries [ASI]), scaled as $Y^{\text{Factory}}_{i,t} = 100 \times \text{Factory GFCF}_{i,t} / \text{Nominal GSDP}_{i,t}$ (Table 21 / HSIS). Gujarat 2023–24 is unavailable in the 2024–25 RBI release, leaving 360 complete lagged observations.",
    )
    w_num(
        doc,
        "2. Secondary Sample — CMIE Completed Private Projects (2005–2019, n = 285): ",
        r"Aggregate completed private-sector project values from the CMIE CapEx database scaled by nominal $\text{GSDP}_{i,t}$. Because ASI covers registered manufacturing only while CMIE covers "
        r"infrastructure, power, and services as well, CMIE provides an independent cross-sector check outside ASI accounting.",
    )
    w_num(
        doc,
        "3. Historical Robustness Sample (1995–2023, n = 463, N = 16): ",
        r"Spliced from RBI HSIS (2015–16 PDF) tables onto 2024–25 Excel series along pre-2000 state boundaries (re-merging Jharkhand into Bihar, Chhattisgarh into Madhya Pradesh, Uttarakhand into Uttar Pradesh, "
        r"and Telangana into Andhra Pradesh). All six stitched series match identically across overlapping years 2004–2014 ($r = 1.000000$). Because consistent state power series start in 2004, this 29-year sample omits $\text{power}$ (Core 5).",
    )
    w_h2(doc, "3.2 Variable Definitions and Collinearity Pruning (Core 6)")
    w_p(doc, r"All covariates enter lagged by one year ($t-1$) to prevent contemporaneous same-year feedback:")
    w_eq(doc, r"\mathbf{X}_{i,t-1} = \left(\text{prod}_{i,t-1},\; \text{growth}_{i,t-1},\; \text{capex}_{i,t-1},\; \text{deficit}_{i,t-1},\; \text{credit}_{i,t-1},\; \text{power}_{i,t-1}\right)^\top", "1")
    w_p(
        doc,
        r"Table 1 lists formal definitions and sources. As documented in Appendix A, three exploratory predictors from the original 9-variable model are excluded: (i) $\text{wage}$ "
        r"($\ln$ factory pay per person), which shares the workers denominator with $\text{prod}$ and correlates at $r_{\text{between}} = +0.832$ ($\text{VIF}_{\text{between}}(\text{prod}) = 8.072$), inverting the Mundlak cross-state slope on $\text{prod}$; "
        r"(ii) $\text{road}$ ($\ln$ road density), which stops after 2019–20, contains 14 reclassification jumps exceeding 30%, and correlates at $r = -0.717$ with $\text{prod}$; and "
        r"(iii) $\text{size}$ ($\ln$ real GSDP), which mechanically shares nominal GSDP with $Y_{i,t}$ and disappears ($p_{\text{wild}} = 0.540$) when investment is scaled in real rupees per person. Under Core 6, all VIFs fall cleanly to $[1.07, 1.14]$ within states and $[1.40, 2.82]$ between states (Figure 1, left panel).",
    )
    t1_rows = [
        [r"$Y^{\text{Factory}}_{i,t}$", r"$100 \times \text{ASI Factory GFCF}_{i,t} / \text{Nominal GSDP}_{i,t}$ (RBI T. 130)", "Registered industrial investment (% GSDP)"],
        [r"$Y^{\text{CMIE}}_{i,t}$", r"$100 \times \text{Completed Private Projects}_{i,t} / \text{GSDP}_{i,t}$ (CMIE)", "Cross-sector private investment (% GSDP)"],
        [r"$\text{prod}_{i,t-1}$", r"$\ln(\text{Factory NVA}_{i,t-1} / \text{Persons Engaged}_{i,t-1})$ (RBI T. 123, 127)", "Formal productivity, profitability & clusters"],
        [r"$\text{growth}_{i,t-1}$", r"$100 \times (\text{Real GSDP}_{i,t-1} / \text{Real GSDP}_{i,t-2} - 1)$ (RBI T. 22)", "Flexible accelerator & demand expansion"],
        [r"$\text{capex}_{i,t-1}$", r"$100 \times \text{Govt. Cap. Outlay}_{i,t-1} / \text{GSDP}_{i,t-1}$ (RBI T. 174)", "Public capital crowding-in vs. compensation"],
        [r"$\text{deficit}_{i,t-1}$", r"$100 \times \text{Gross Fiscal Deficit}_{i,t-1} / \text{GSDP}_{i,t-1}$ (RBI T. 164)", "Fiscal discipline vs. borrowing pressure"],
        [r"$\text{credit}_{i,t-1}$", r"$100 \times \text{Bank Credit}_{i,t-1} / \text{GSDP}_{i,t-1}$ (RBI T. 156)", "Regional banking depth & credit supply"],
        [r"$\text{power}_{i,t-1}$", r"$\ln(\text{Power Consumption/Capita}_{i,t-1})$ (RBI T. 138, AP/TS wt.)", "Electricity supply infrastructure"],
    ]
    w_tbl(doc, "Table 1: Variable Definitions and Sources (Core 6)", ["Variable", "Formal Definition & Official Source", "Economic Channel"], t1_rows, [1.05, 3.25, 2.3], right_from=99)

    w_h2(doc, "3.3 Overall Descriptive Statistics")
    w_p(
        doc,
        r"Table 2 reports sample moments across all three samples. Average private investment sits near 3.13% of GSDP for registered Factory GFCF and 2.48% for CMIE project completions, "
        r"with CMIE displaying noticeably higher within-state volatility ($SD_{\text{within}} = 2.32$ vs. $1.87$ percentage points) due to discrete project-completion dates. Small negative Factory GFCF "
        r"observations occur rarely when annual asset disposals or depreciation adjustments exceed gross additions in small industrial states; negative fiscal deficits denote budget surpluses.",
    )
    desc = build_desc_rows()
    t2_rows = []
    for idx, (lbl, n, mn, sd, wsd, md, mi, mx) in enumerate(desc):
        if idx == 0:
            t2_rows.append([r"[[i]]Panel A: Primary Core Sample (2005–23 Factory GFCF, 19 States)[[/i]]", "", "", "", "", "", "", ""])
        if idx == 7:
            t2_rows.append([r"[[i]]Panel B: Companion CMIE & 29-Year Historical RBI Samples[[/i]]", "", "", "", "", "", "", ""])
        t2_rows.append([lbl, f"{n}", f"{mn:.3f}", f"{sd:.3f}", f"{wsd:.3f}" if wsd is not None else "—", f"{md:.3f}", f"{mi:.3f}", f"{mx:.3f}"])
    w_tbl(
        doc,
        "Table 2: Descriptive Statistics of Primary, Secondary, and 29-Year Estimation Samples",
        ["Variable", "Obs.", "Mean", "SD", "Within SD", "Median", "Min.", "Max."],
        t2_rows,
        [2.2, 0.45, 0.65, 0.62, 0.68, 0.65, 0.65, 0.65],
        right_from=1,
        rule_rows={7},
        font_pt=8.0,
    )

    w_h2(doc, "3.4 State Cluster Profiles and Economic Nature")
    w_p(
        doc,
        r"To test whether average investment regimes or structural traits group states meaningfully without looking at investment outcomes, we apply $k$-means clustering ($k = 3$, 50 random starts) to standardized 2004–2018 covariate profiles of the 19 states. Table 3 summarizes descriptive statistics by cluster, revealing three sharply distinct regional archetypes (full 19-state figures appear in Appendix E):",
    )
    w_num(
        doc,
        "1. Cluster 1 — Lagging Traditional / Higher-Deficit States (n = 6): ",
        "[[i]]Assam, Bihar, Kerala, Punjab, Uttar Pradesh, West Bengal.[[/i]] These states record the lowest average private investment rates (1.40% Factory GFCF; 0.84% CMIE), slowest real GSDP growth (6.14%), highest fiscal deficits (3.14% of GSDP), lowest electricity availability per capita (6.06 log kWh), and lowest formal factory productivity (12.83). Within this group, populous low-industry states such as Bihar (0.49% Factory) rely heavily on state capital outlays (4.24%), whereas states like Kerala (0.93%) and West Bengal (1.51%) combine weak factory investment with persistently elevated deficits.",
    )
    w_num(
        doc,
        "2. Cluster 2 — Core Industrial and Financial Hubs (n = 6): ",
        "[[i]]Andhra Pradesh, Gujarat, Haryana, Karnataka, Maharashtra, Tamil Nadu.[[/i]] These states serve as India's mature manufacturing and financial centers, recording high private investment (3.67% Factory; 3.00% CMIE), the fastest real GSDP growth (7.82%), deepest commercial bank credit (53.68% of GSDP, led by Maharashtra at 101.6%), highest power infrastructure (7.09), the lowest fiscal deficits (2.47%), and the lowest public capex ratios (1.92% of GSDP) as private capital drives growth.",
    )
    w_num(
        doc,
        "3. Cluster 3 — Resource-Intensive and Fiscal-Incentive Catch-Up States (n = 7): ",
        "[[i]]Chhattisgarh, Himachal Pradesh, Jharkhand, Madhya Pradesh, Odisha, Rajasthan, Uttarakhand.[[/i]] Paradoxically, this cluster posts the highest average investment shares (4.16% Factory; 3.44% CMIE) and highest log factory value added per worker-resident (13.67), alongside the lowest bank credit depth (24.61%) and highest public capital expenditure (2.97% of GSDP). Capital-intensive metals, power, and tax-incentivized pharmaceutical plants in smaller-population mineral/hill states (such as Odisha 6.63%, Uttarakhand 4.95%, Chhattisgarh 4.65%, and Jharkhand 4.63%) generate large factory output per resident and large capital ratios relative to moderate GSDP bases, financed primarily outside local commercial banking hubs.",
    )
    cl_stats = build_cluster_stats()
    t3_rows = []
    for col, lbl in [
        ("factory", "Factory GFCF (% GSDP)"), ("invest", "CMIE Invest (% GSDP)"), ("prod", r"Factory Productivity ($\ln$)"),
        ("growth", "Real GSDP Growth (%)"), ("capex", "Govt. Cap. Outlay (% GSDP)"), ("deficit", "Fiscal Deficit (% GSDP)"),
        ("credit", "Bank Credit (% GSDP)"), ("power", r"Power/Capita ($\ln$ kWh)"),
    ]:
        row = [lbl]
        for c in [1, 2, 3]:
            m, sd, mi, mx = cl_stats[c][3][col]
            row.extend([f"{m:.2f} ({sd:.2f})", f"[{mi:.2f}, {mx:.2f}]"])
        t3_rows.append(row)
    w_tbl(
        doc,
        "Table 3: Descriptive Statistics Across Blindly Identified Economic Clusters (k-means, k=3; CMIE n = 90, 90, 105)",
        ["Variable", "Cl. 1 Mean (SD)", "Cl. 1 Range", "Cl. 2 Mean (SD)", "Cl. 2 Range", "Cl. 3 Mean (SD)", "Cl. 3 Range"],
        t3_rows,
        [1.55, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85],
        right_from=1,
        font_pt=7.8,
    )

    # Section 4 Methodology
    w_h1(doc, "4. Econometric Methodology")
    w_p(
        doc,
        r"State-year panels combine temporal movements within each state and permanent structural gaps across states. Pooling all observations without decomposition confounds policy variables with unobserved geography ($\alpha_i$) and national macroeconomic cycles ($\gamma_t$). We pair two complementary estimators across identical Core 6 covariates.",
    )
    w_h2(doc, "4.1 Short-Run Model: Two-Way Fixed Effects (TWFE)")
    w_p(doc, "To measure annual short-run responses within states, we estimate:")
    w_eq(doc, r"Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}", "2")
    w_p(
        doc,
        r"where $\alpha_i$ denotes state fixed effects absorbing time-invariant endowments (coastline, mineral base, historical institutions), $\gamma_t$ denotes year fixed effects absorbing nationwide shocks (RBI monetary policy cycles, the 2008 global crisis, demonetization, GST, COVID-19), and $X_{k,i,t-1}$ enters lagged by one period ($t-1$). Double-demeaning via alternating projections removes $\alpha_i$ and $\gamma_t$:",
    )
    w_eq(doc, r"\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}", "3")
    w_p(doc, r"Here $\beta_k$ captures how above-trend changes in predictor $k$ inside state $i$ during year $t-1$ precede private investment in year $t$. Because $\alpha_i$ removes each state's multi-year mean, TWFE intentionally discards cross-state level variation.")

    w_h2(doc, "4.2 Long-Run Model: Mundlak Correlated Random Effects (Between–Within)")
    w_p(
        doc,
        r"Standard Random Effects assumes $\operatorname{Cov}(\alpha_i, \mathbf{X}_{i,t-1}) = \mathbf{0}$, which is violated when richer, coastal states simultaneously maintain higher productivity, deeper credit, and stronger growth. Following [[b]]Mundlak (1978)[[/b]] and [[b]]Bell and Jones (2015)[[/b]], we parameterize $\alpha_i = \sum_{k=1}^{6} \delta_k \bar{X}_{k,i} + \eta_i$ across balanced panels (2005–22 Factory $n=342$; 2005–19 CMIE $n=285$; 1995–22 RBI $n=448$) via orthogonal decomposition:",
    )
    w_eq(doc, r"\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1}, \qquad X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}", "4")
    w_p(doc, r"Estimating both orthogonal components alongside year fixed effects $\gamma_t$ specifies:")
    w_eq(doc, r"Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_k^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_k^{\text{between}} \bar{X}_{k,i} + u_{i,t}", "5")
    w_p(
        doc,
        r"On balanced panels ([[b]]Wooldridge, 2019[[/b]]), $\hat{\beta}_k^{\text{within}}$ is numerically identical to the TWFE estimate $\hat{\beta}_k$ in Equation (2), while "
        r"$\hat{\beta}_k^{\text{between}}$ matches cross-sectional OLS on the $N = 19$ state averages ($\bar{Y}_i = \theta_0 + \sum_k \theta_k \bar{X}_{k,i} + \nu_i$). "
        r"Estimating the full panel simultaneously preserves exact cross-state slopes while allowing valid cluster-robust bootstrap inference rather than small-sample ($df = 12$) OLS tests on 19 rows. We complement Model 2 with 5-year blocks, 14-year long differences ($\bar{Y}_{i,2018\text{--}22} - \bar{Y}_{i,2004\text{--}08}$), and 19-state pairwise correlations for static indicators ($\text{EFSI}_{2013}$).",
    )

    w_h2(doc, "4.3 Finite-Cluster Inference via Restricted Wild Cluster Bootstrap-t")
    w_p(
        doc,
        r"With only $G = 19$ state clusters (16 in the 1995–2023 panel), asymptotic cluster-robust standard errors over-reject true null hypotheses ([[b]]Cameron, Gelbach, and Miller, 2008[[/b]]). For every regression coefficient $\beta_j$, we compute $p_{\text{wild}}$ using $B = 9{,}999$ restricted Rademacher draws. Under $H_0: \beta_j = 0$, restricted predictions $\hat{f}^{(0)}_{i,t}$ and residuals $\hat{r}^{(0)}_{i,t}$ (from omitting variable $j$) are resampled at the state level using independent weights $w_i^{(b)} \in \{-1, +1\}$ to build $Y^{*(b)}_{i,t} = \hat{f}^{(0)}_{i,t} + w_i^{(b)} \hat{r}^{(0)}_{i,t}$, yielding:",
    )
    w_eq(doc, r"p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\!\left(|t^{*(b)}_j| \ge |t^{\text{actual}}_j|\right)}{B + 1}", "6")
    w_fig(doc, "fig1_collinearity_and_core6.png", "Figure 1: Left: Eliminating wage, road, and size cuts between-state VIF from 8.07 to <= 2.82. Right: Standardized 1-SD within-state effects in the Core 6 TWFE specification.")

    # Section 5 Results
    w_h1(doc, "5. Empirical Results")
    w_h2(doc, "5.1 Short-Run Year-to-Year Estimates (Model 1)")
    w_p(
        doc,
        r"Table 4 reports the short-run TWFE estimates across all three datasets. On the primary RBI Factory GFCF series (Panel A, $n = 360$, $R^2_{\text{within}} = 0.104$, $R^2_{\text{total}} = 0.698$), formal factory productivity ($\text{prod}$) enters positively and strongly significantly ($\hat{\beta} = +1.462$, cluster $p = 0.010$, $p_{\text{wild}} < 0.001$). A $+1$ within-state standard deviation rise in $\text{prod}$ (about +25% in real per-capita formal factory value added) predicts an additional $+0.329$ percentage points of GSDP in next-year factory investment ($+0.223$ SD). All five remaining policy and macro variables ($\text{power}$, $\text{growth}$, $\text{deficit}$, $\text{capex}$, $\text{credit}$) remain statistically indistinguishable from zero ($p_{\text{wild}} \in [0.230, 0.913]$).",
    )
    w_p(
        doc,
        r"Panels B and C confirm that this pattern is not an artifact of ASI survey coverage or the post-2005 window. Across CMIE project completions (Panel B, $n = 285$), $\text{prod}$ again stands out as the sole significant covariate ($\hat{\beta} = +0.983$, $p_{\text{wild}} = 0.022$, $+0.221$ pp effect). Across the 29-year unified RBI panel (Panel C, $n = 463$), $\text{prod}$ retains nearly the same magnitude and statistical significance ($\hat{\beta} = +1.470$, $p_{\text{wild}} = 0.014$, $+0.269$ pp effect).",
    )
    f_main = rr[rr["model"] == "Factory GFCF (2005-2023, t-1): Core 6"].set_index("variable")
    c_main = rr[rr["model"] == "CMIE invest (2005-2019, t-1): Core 6"].set_index("variable")
    l_main = lr[lr["model"] == "Full 1995-2023 (t-1): Core 5"].set_index("variable")
    t4_rows = [[r"[[i]]Panel A: Primary Factory GFCF (2005–23, $n=360$, $R^2_{\text{within}}=0.104$, $R^2_{\text{total}}=0.698$)[[/i]]", "", "", "", "", "", ""]]
    for v in f_main.index:
        r = f_main.loc[v]
        t4_rows.append([rf"$\text{{{v}}}$", f"{r['coef']:+.3f}", f"{r['se']:.3f}", f"{r['p_clustered']:.3f}", fmt_p_doc(r["p_wild"]), f"{r['effect']:+.3f}", f"{r['effect_sd']:+.3f}"])
    t4_rows.append([r"[[i]]Panel B: Secondary CMIE Projects (2005–19, $n=285$, $R^2_{\text{within}}=0.019$, $R^2_{\text{total}}=0.385$)[[/i]]", "", "", "", "", "", ""])
    for v in c_main.index:
        r = c_main.loc[v]
        t4_rows.append([rf"$\text{{{v}}}$", f"{r['coef']:+.3f}", f"{r['se']:.3f}", f"{r['p_clustered']:.3f}", fmt_p_doc(r["p_wild"]), f"{r['effect']:+.3f}", f"{r['effect_sd']:+.3f}"])
    t4_rows.append([r"[[i]]Panel C: Historical RBI Factory GFCF (1995–2023, Core 5, $n=463$, $R^2_{\text{within}}=0.031$, $R^2_{\text{total}}=0.613$)[[/i]]", "", "", "", "", "", ""])
    for v in l_main.index:
        r = l_main.loc[v]
        t4_rows.append([rf"$\text{{{v}}}$", f"{r['coef']:+.3f}", f"{r['se']:.3f}", f"{r['p_clustered']:.3f}", fmt_p_doc(r["p_wild"]), f"{r['effect']:+.3f}", "—"])
    w_tbl(doc, "Table 4: Model 1 Short-Run Two-Way Fixed Effects Estimates", ["Variable ($t-1$)", "Coef.", "SE", "Clus. $p$", "Wild $p$", "1-SD (pp)", "1-SD (SD)"], t4_rows, [2.35, 0.7, 0.7, 0.7, 0.75, 0.7, 0.7], right_from=1, rule_rows={7, 14}, font_pt=8.2)

    w_h2(doc, "5.2 Long-Run and Multi-Year Estimates (Model 2 and Auxiliary Horizons)")
    w_p(
        doc,
        r"Table 5 presents the averaged-out Mundlak between-state coefficients alongside 14-year long differences and 19-state pairwise correlations (also plotted in Figure 2). Averaged across the 19 states, Core 6 accounts for 83.5% ($R^2_b = 0.835$) of cross-state variance in Factory GFCF and 66.9% ($R^2_b = 0.669$) in CMIE investment. Three findings emerge:",
    )
    w_num(
        doc,
        r"1. Sustained Productivity ($\text{prod}$): ",
        r"Cross-state averages show an even stronger productivity gradient in Factory GFCF ($\hat{\beta}_{\text{prod}}^{\text{between}} = +2.497$, $p_{\text{wild}} = 0.007$; $r = +0.724, p < 0.001$), mirrored in 14-year long differences ($\hat{\beta} = +3.194$, $p = 0.002$) and pairwise CMIE correlations ($r = +0.650, p = 0.003$).",
    )
    w_num(
        doc,
        r"2. Long-Run Growth Accelerator ($\text{growth}$): ",
        r"Although annual growth is flat in Model 1, sustained growth enters positively and significantly across Model 2 Factory state averages ($+0.772, p_{\text{wild}} = 0.016$), the 1995–2022 RBI long-panel Mundlak check ($+1.114, p_{\text{wild}} = 0.038$), 14-year Factory differences ($+0.257, p = 0.012$), 5-year CMIE blocks ($+0.307, p_{\text{wild}} = 0.037$; Appendix D), and raw 19-state correlations ($r = +0.579, p = 0.009$ Factory; $r = +0.467, p = 0.044$ CMIE).",
    )
    w_num(
        doc,
        r"3. Compensatory Public Capex ($\text{capex}$) and Institutional Discipline: ",
        r"Across state averages in Factory GFCF, $\hat{\beta}_{\text{capex}}^{\text{between}} = -0.737$ ($p_{\text{wild}} = 0.046$), while unadjusted correlations show lower fiscal deficits aligning with higher Factory GFCF ($r = -0.469, p = 0.043$) and higher Economic Freedom ($\text{EFSI}_{2013}$) aligning with higher CMIE investment ($r = +0.478, p = 0.039$). In contrast, naive 19-row OLS marked $\text{credit}_b$ significant ($p = 0.035$), which fails wild cluster bootstrap protection ($p_{\text{wild}} = 0.294$).",
    )
    mf_b = rm[(rm["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (rm["part"] == "between")].set_index("variable")
    mc_b = rm[(rm["model"] == "Mundlak CMIE invest (2005-2019 balanced)") & (rm["part"] == "between")].set_index("variable")
    ld_t = em[em["test"] == "Factory 14-yr Long Difference (2018-22 minus 2004-08)"].set_index("variable")
    cor_f = em[em["test"] == "Cross-state pairwise corr: Factory (2005-2022)"].set_index("variable")
    cor_c = em[em["test"] == "Cross-state pairwise corr: CMIE (2005-2019)"].set_index("variable")
    t5_rows = []
    for v in ["prod", "growth", "capex", "deficit", "credit", "power"]:
        rf, rc, rd, cf, cc = mf_b.loc[v], mc_b.loc[v], ld_t.loc[v], cor_f.loc[v], cor_c.loc[v]
        t5_rows.append([rf"$\text{{{v}}}$", f"{rf['coef']:+.3f} ({fmt_p_doc(rf['p_wild'])})", f"{rc['coef']:+.3f} ({fmt_p_doc(rc['p_wild'])})", f"{rd['coef']:+.3f} ({fmt_p_doc(rd['p_wild'])})", f"{cf['coef']:+.3f} ({fmt_p_doc(cf['p_wild'])})", f"{cc['coef']:+.3f} ({fmt_p_doc(cc['p_wild'])})"])
    t5_rows.append([r"$\text{EFSI}_{2013}$", "—", "—", "—", f"{cor_f.loc['efsi', 'coef']:+.3f} ({fmt_p_doc(cor_f.loc['efsi', 'p_wild'])})", f"{cor_c.loc['efsi', 'coef']:+.3f} ({fmt_p_doc(cor_c.loc['efsi', 'p_wild'])})"])
    w_tbl(doc, "Table 5: Model 2 Between-State (Factory R2_b=0.835, CMIE R2_b=0.669), 14-Year Difference (R2=0.772), and 19-State Correlations", ["Variable", "Factory Betw.", "CMIE Betw.", "14-Yr Diff", "Factory Corr", "CMIE Corr"], t5_rows, [0.9, 1.15, 1.15, 1.15, 1.15, 1.15], right_from=1, font_pt=8.0)
    w_fig(doc, "fig4_horizons_and_long_run.png", "Figure 2: Short-run within-state effects (left, blue) vs. long-run averaged state differences (green & right panel).")

    w_h2(doc, "5.3 Cluster Heterogeneity Interactions")
    w_p(
        doc,
        r"Table 6 checks whether short-run slopes differ across the three clusters from Section 3.4 via pooled cluster interaction regressions (retaining common year fixed effects across all 19 states). In Factory GFCF, $\text{prod}$ significantly drives next-year investment inside [[b]]Cluster 1[[/b]] ($+1.808, p_{\text{wild}} < 0.001$) and [[b]]Cluster 2[[/b]] ($+1.208, p_{\text{wild}} = 0.040$), while annual swings inside metal- and mineral-dominated Cluster 3 are noisier ($+0.136, p_{\text{wild}} = 0.798$). In CMIE, $\text{prod}$ is positive across all groups and reaches $p < 0.05$ in Cluster 1 ($+1.136, p_{\text{wild}} = 0.039$). Importantly, neither $\text{credit}$ nor $\text{capex}$ turns significant inside [[i]]any[[/i]] cluster in either dataset ($p_{\text{wild}} \ge 0.150$).",
    )
    t6_rows = []
    for focal in ["prod", "credit", "capex"]:
        cm_sub = ec[ec["test"] == f"Pooled interaction: {focal} x Cluster"].set_index("variable")
        fp = FAC_CLUSTER_INTER[focal]
        row = [rf"$\text{{{focal}}}$"]
        for k in range(3):
            row.append(f"{fp[k][1]:+.3f} ({fmt_p_doc(fp[k][3])})")
            row.append(f"{cm_sub.loc[f'g{k+1}', 'coef']:+.3f} ({fmt_p_doc(cm_sub.loc[f'g{k+1}', 'p_wild'])})")
        t6_rows.append(row)
    w_tbl(doc, "Table 6: Pooled Cluster Interaction Estimates Across Clusters 1, 2, and 3 (Coef. and Wild p in parentheses)", ["Focal Var.", "Cl.1 Factory", "Cl.1 CMIE", "Cl.2 Factory", "Cl.2 CMIE", "Cl.3 Factory", "Cl.3 CMIE"], t6_rows, [0.85, 0.95, 0.95, 0.95, 0.95, 0.95, 0.95], right_from=1, font_pt=7.8)

    w_h2(doc, "5.4 Robustness Checks and Structural Break")
    w_p(
        doc,
        r"Table 7 and Figure 3 summarize sensitivity analyses for $\text{prod}$ (detailed tables appear in Appendices A–D). On Factory GFCF, $\text{prod}$ survives all 19/19 single-state drops ($p_{\text{wild}} \in [0.0001, 0.0063]$), COVID-19 exclusion ($p_{\text{wild}} = 0.0007$), 95th-percentile capping ($p_{\text{wild}} = 0.0006$), adding State Own Tax Revenue ($p_{\text{wild}} = 0.0007$), deeper two-year lags ($p_{\text{wild}} = 0.017$), perpetual-inventory public capital stock ($p_{\text{wild}} = 0.0006$), 3-year cumulative investment ($p_{\text{wild}} = 0.005$), and replacing year dummies with a linear time trend ($p_{\text{wild}} = 0.0009$). On CMIE, $\text{prod}$ holds in 15/19 state drops, survives 95th-percentile capping ($p_{\text{wild}} = 0.032$) and 2-year MA smoothing ($p_{\text{wild}} = 0.034$). On the 29-year RBI panel, $\text{prod}$ passes all 16/16 state drops ($p_{\text{wild}} \in [0.0088, 0.0345]$); splitting the historical window reveals that year-to-year factory responsiveness emerged post-2005 ($+1.589, p_{\text{wild}} = 0.029$) rather than during the 1995–2004 post-liberalization adjustment decade ($+0.132, p_{\text{wild}} = 0.865$).",
    )
    t7_specs = [
        ("Factory Core 6 baseline (2005–23)", rr, "model", "Factory GFCF (2005-2023, t-1): Core 6"),
        ("Factory Balanced panel (2005–22)", rr, "model", "Factory GFCF (2005-2022 balanced, t-1): Core 6"),
        ("Factory Excluding COVID (2020 dropped)", rr, "model", "Factory GFCF (2005-2023 excl COVID 2020): Core 6"),
        ("Factory + Own Tax Revenue (SOTR)", rr, "model", "Factory GFCF (2005-2023, t-1): Core 6 + SOTR"),
        ("Factory Capped at 95th percentile", rr, "model", "Factory GFCF (2005-2023, capped 95th pct): Core 6"),
        ("Factory Deeper 2-year lag ($t-2$)", rr, "model", "Factory GFCF (2005-2023, t-2): Core 6"),
        ("Factory + Public Capital Stock (PIM)", el, "test", "Factory (2005-2023): log Public Capital Stock (Core 6)"),
        ("Factory 3-yr cumulative investment", el, "test", "Factory cumulative 3-yr invest (t..t+2) on t-1 Core 6"),
        ("Factory State FE + linear time trend", em, "test", "Factory State FE + linear trend (Core 6)"),
        ("CMIE Core 6 baseline (2005–19)", rr, "model", "CMIE invest (2005-2019, t-1): Core 6"),
        ("CMIE Capped at 95th percentile", rr, "model", "CMIE invest (2005-2019, capped 95th pct): Core 6"),
        ("CMIE 2-yr smoothed (MA2, lag $t-2$)", rr, "model", "CMIE 2-yr smoothed (t-2): Core 6"),
        ("29-yr RBI Panel (1995–2023, Core 5)", lr, "model", "Full 1995-2023 (t-1): Core 5"),
        ("29-yr Split: Early decade (1995–2004)", lr, "model", "Early decade 1995-2004 (t-1): Core 5"),
        ("29-yr Split: Modern era (2005–2023)", lr, "model", "Recent decades 2005-2023 (t-1): Core 5"),
    ]
    t7_doc_rows = []
    for lbl, df_src, col, key in t7_specs:
        r = df_src[(df_src[col] == key) & (df_src["variable"] == "prod")].iloc[0]
        t7_doc_rows.append([lbl, str(int(r["n"])), f"{r['coef']:+.3f}", f"{r['se']:.3f}", f"{r['p_clustered']:.3f}", fmt_p_doc(r["p_wild"])])
    w_tbl(doc, "Table 7: Summary of Robustness Checks Across Alternative Samples, Lags, and Outliers (prod Coefficient)", ["Specification Check", "Obs.", "Coef.", "Clus. SE", "Clus. p", "Wild p"], t7_doc_rows, [2.6, 0.55, 0.85, 0.85, 0.85, 0.9], right_from=1, font_pt=8.0)
    w_fig(doc, "fig3_robustness_forest.png", "Figure 3: Coefficient estimates and 95% clustered confidence intervals for prod across 14 core specifications and historical sub-periods.")

    # Section 6 & 7
    w_h1(doc, "6. Discussion and Identification Scope")
    w_p(doc, "Four substantive lessons emerge from combining our short-run, long-run, and cluster evidence:")
    w_num(
        doc,
        "1. Why Formal Manufacturing Productivity Precedes Next-Year Investment: ",
        r"In Indian states, most annual private capital formation takes the form of brownfield capacity expansion inside existing industrial ecosystems. Higher value added per worker-resident directly reflects both firm profitability and local agglomeration depth (skilled labor pools and input–output supplier linkages; [[b]]Ghani, Kerr, and O'Connell, 2014[[/b]]). Cross-validating RBI Factory GFCF ($p_{\text{wild}} < 0.001$) against independent CMIE private project completions ($p_{\text{wild}} = 0.022$) ensures this result is not driven by shared ASI survey artifacts.",
    )
    w_num(
        doc,
        "2. Why Government Capex Appears Neutral Short-Run and Negative Across States: ",
        r"Public capital expenditure fails at lags $t-1$ through $t-5$ and when accumulated into a perpetual-inventory public capital stock ($p_{\text{wild}} = 0.605$ Factory; 0.729 CMIE). Meanwhile, its negative Mundlak between-state estimate ($\hat{\beta}^{\text{between}}_{\text{capex}} = -0.737, p_{\text{wild}} = 0.046$) reflects [[i]]compensatory fiscal spending and denominator scale[[/i]] rather than infrastructure harming private investment. As shown in Table 3, lagging Cluster 1 and catch-up Cluster 3 states deploy 2.29–2.97% of smaller GDPs on public capital outlays, whereas Cluster 2 private hubs average only 1.92% against large private economies. RBI Table 174 also aggregates core industrial infrastructure alongside social and administrative assets ([[b]]Blejer and Khan, 1984[[/b]]; [[b]]Bahal, Raissi, and Tulin, 2018[[/b]]).",
    )
    w_num(
        doc,
        "3. Why Bank Credit and Macro Policies Stay Muted Year-to-Year: ",
        r"Monetary policy rates and banking liquidity cycles are set nationally by the RBI and absorbed by Year Fixed Effects $\gamma_t$. Indeed, dropping year fixed effects in Appendix C restores commercial bank credit ($p_{\text{wild}} = 0.009$). Similarly, aggregate power consumption per capita includes unmetered agricultural usage rather than dedicated industrial reliability. Over longer 5-to-15-year comparisons, however, sustained growth ($\text{growth}$), fiscal restraint (lower $\text{deficit}$), and economic freedom ($\text{EFSI}_{2013}$) clearly distinguish high-investing states.",
    )
    w_num(
        doc,
        "4. Identification Scope and Limitations: ",
        r"Because policies and industrial productivity are not randomly allocated via lotteries or external instrumental variables, neither Model 1 nor Model 2 proves randomized experimental causality. Model 1 establishes robust temporal precedence and conditional predictability under predetermined lags, fixed state/year controls, linear state trends, and exhaustive outlier checks, while Model 2 documents long-run structural co-evolution. Future extensions exploiting exogenous staggered policy shocks (such as industrial corridor rollouts or state grid privatization timing) could sharpen causal identification.",
    )

    w_h1(doc, "7. Conclusion")
    w_p(
        doc,
        r"Separating short-run annual adjustments from long-run state fundamentals resolves longstanding contradictions in sub-national Indian investment studies. After purging collinear predictors and GSDP denominator bias, our clean Core 6 model shows that formal manufacturing productivity ($\text{prod}$) is the sole variable that reliably precedes higher private investment year-to-year across both official ASI factories (2005–2023) and CMIE project completions (2005–2019), as well as over 29 years of historical RBI data (1995–2023, concentrated post-2005). Over longer multi-year horizons, sustained economic growth joins factory productivity as a central driver ($R^2_b = 0.835$; 14-year difference $R^2 = 0.772$), while state public capital outlays compensate for missing private clusters rather than triggering rapid annual crowding-in. Policy strategies focused purely on short-term budget outlays or checklists are therefore unlikely to ignite immediate private investment unless paired with reforms that raise manufacturing productivity and sustain long-run state growth.",
    )

    # References
    w_h1(doc, "References")
    refs = [
        "Bahal, G., Raissi, M., & Tulin, V. (2018). Crowding-out or crowding-in? Public and private investment in India. [[i]]World Development[[/i]], 109, 323–333.",
        "Bell, A., & Jones, K. (2015). Explaining fixed effects: Random effects modeling of time-series cross-sectional and panel data. [[i]]Political Science Research and Methods[[/i]], 3(1), 133–153.",
        "Blejer, M. I., & Khan, M. S. (1984). Government policy and private investment in developing countries. [[i]]IMF Staff Papers[[/i]], 31(2), 379–403.",
        "Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. [[i]]The Review of Economics and Statistics[[/i]], 90(3), 414–427.",
        "Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013). [[i]]Economic Freedom of the States of India 2013[[/i]]. New Delhi: Academic Foundation.",
        "Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014). Spatial determinants of entrepreneurship in India. [[i]]Regional Studies[[/i]], 48(6), 1071–1089.",
        "Greene, J., & Villanueva, D. (1991). Private investment in developing countries: An empirical analysis. [[i]]IMF Staff Papers[[/i]], 38(1), 33–58.",
        "MacKinnon, J. G., & Webb, M. D. (2017). Wild bootstrap inference for wildly different cluster sizes. [[i]]Journal of Applied Econometrics[[/i]], 32(2), 233–254.",
        "Mundlak, Y. (1978). On the pooling of time series and cross section data. [[i]]Econometrica[[/i]], 46(1), 69–85.",
        "Wooldridge, J. M. (2019). Correlated random effects models with unbalanced panels. [[i]]Journal of Econometrics[[/i]], 211(1), 131–150.",
    ]
    for ref in refs:
        pr = doc.add_paragraph()
        pr.paragraph_format.left_indent = Inches(0.3)
        pr.paragraph_format.first_line_indent = Inches(-0.3)
        pr.paragraph_format.space_after = Pt(2.5)
        pr.paragraph_format.line_spacing = 1.12
        add_rich(pr, ref, size=9.8)

    # Appendices A-E in Word
    doc.add_page_break()
    w_h1(doc, "Appendix A: Collinearity Audit and Ratio-Denominator Tests")
    c6_v = rv[rv["spec"] == "Core 6 (2004-2022)"].set_index("variable")
    c7_v = rv[rv["spec"] == "Core 6 + SOTR (2004-2022)"].set_index("variable")
    ta1_rows = []
    for v, vw, vb in ORIG_9_VIF:
        ta1_rows.append([
            rf"$\text{{{v}}}$", f"{vw:.3f}", f"{vb:.3f}",
            f"{c6_v.loc[v, 'vif_within']:.3f}" if v in c6_v.index else "—",
            f"{c6_v.loc[v, 'vif_between']:.3f}" if v in c6_v.index else "dropped",
            f"{c7_v.loc[v, 'vif_within']:.3f}" if v in c7_v.index else "—",
            f"{c7_v.loc[v, 'vif_between']:.3f}" if v in c7_v.index else "dropped",
        ])
    ta1_rows.append([r"$\text{sotr}$", "—", "—", "—", "—", f"{c7_v.loc['sotr', 'vif_within']:.3f}", f"{c7_v.loc['sotr', 'vif_between']:.3f}"])
    w_tbl(doc, "Table A1: Variance Inflation Factors (Original 9-Var vs. Core 6 vs. Core 6 + SOTR)", ["Variable", "9V Within", "9V Betw.", "C6 Within", "C6 Betw.", "+SOTR W", "+SOTR B"], ta1_rows, [1.0, 0.9, 0.9, 0.95, 0.95, 0.95, 0.95], right_from=1, font_pt=8.0)

    den_keys = [
        ("Baseline: completed / year-t GSDP", "Baseline: completed / year-t GSDP"),
        ("Completed / trend GSDP", "Denominator fix: completed / trend GSDP"),
        ("Completed / lagged GSDP (t-1)", "Denominator fix: completed / lagged GSDP"),
        ("Real Rs per person (level)", "Denominator fix: real Rs per person (level)"),
        ("Log(1 + real Rs per person)", "Denominator fix: log(1 + real Rs per person)"),
        ("Smoothed CMIE: 2-yr avg (t-2)", "Smoothed CMIE: 2-yr avg invest (t-2 lag)"),
        ("Smoothed CMIE: 3-yr avg (t-3)", "Smoothed CMIE: 3-yr avg invest (t-3 lag)"),
    ]
    ta2_rows = []
    for lbl, key in den_keys:
        sub = ed[ed["test"] == key].set_index("variable")
        rsz, rpr = sub.loc["size"], sub.loc["prod"]
        sz_s = f"{rsz['coef']:+.1f}" if abs(rsz["coef"]) > 100 else f"{rsz['coef']:+.2f}"
        pr_s = f"{rpr['coef']:+.1f}" if abs(rpr["coef"]) > 50 else f"{rpr['coef']:+.2f}"
        gr_s = f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_doc(sub.loc['growth', 'p_wild'])})" if key.startswith("Smoothed") else "—"
        ta2_rows.append([lbl, str(int(rsz["n"])), f"{rsz['within_r2']:.3f}", f"{sz_s} ({fmt_p_doc(rsz['p_wild'])})", f"{pr_s} ({fmt_p_doc(rpr['p_wild'])})", gr_s])
    w_tbl(doc, "Table A2: Denominator-Trap Proof and CMIE Smoothing", ["Outcome Scaling", "Obs.", "Within R2", "size Coef (Wild p)", "prod Coef (Wild p)", "growth (Wild p)"], ta2_rows, [1.9, 0.45, 0.7, 1.25, 1.25, 1.05], right_from=1, font_pt=7.8)

    doc.add_page_break()
    w_h1(doc, "Appendix B: Leave-One-State-Out Estimates")
    floo = rl[rl["model"].str.startswith("Factory LOO without ")].copy(); floo["st"] = floo["model"].str.replace("Factory LOO without ", "", regex=False); floo = floo.set_index("st")
    cloo = rl[rl["model"].str.startswith("CMIE LOO without ")].copy(); cloo["st"] = cloo["model"].str.replace("CMIE LOO without ", "", regex=False); cloo = cloo.set_index("st")
    lloo = lr[lr["model"].str.startswith("LOO without ")].copy(); lloo["st"] = lloo["model"].str.replace("LOO without ", "", regex=False); lloo = lloo.set_index("st")
    tb1_rows = []
    for s in sorted(CLUSTERS.keys()):
        rf, rc = floo.loc[s], cloo.loc[s]
        ls = [f"{lloo.loc[s, 'coef']:+.3f}", fmt_p_doc(lloo.loc[s, 'p_wild'])] if s in lloo.index else ["—", "—"]
        tb1_rows.append([s, f"{rf['coef']:+.3f}", fmt_p_doc(rf["p_wild"]), f"{rc['coef']:+.3f}", fmt_p_doc(rc["p_wild"]), ls[0], ls[1]])
    w_tbl(doc, "Table B1: Complete Leave-One-State-Out Results for prod (19/19 Factory, 15/19 CMIE, 16/16 Historical Pass p < 0.05)", ["Excluded State", "Fac. Coef", "Fac. Wild p", "CMIE Coef", "CMIE Wild p", "29-yr Coef", "29-yr Wild p"], tb1_rows, [1.5, 0.85, 0.85, 0.85, 0.85, 0.85, 0.85], right_from=1, font_pt=8.0)
    w_fig(doc, "fig2_leave_one_out.png", "Figure 4: Wild bootstrap p-values for prod upon dropping each state sequentially.")

    doc.add_page_break()
    w_h1(doc, "Appendix C: Extra Policy Controls, Deep Lags, and Public Capital Stock")

    ext_keys = [
        ("CMIE 9 + SOTR (2005-19)", "CMIE 9 + SOTR (2005-2019)", "sotr"),
        ("CMIE 9 + T&D Losses (2005-17)", "CMIE 9 + T&D Losses (2005-2017)", "td_loss"),
        ("CMIE 9 + BRAP alone (2016-18)", "CMIE 9 + BRAP score alone (2016-2018)", "brap_score"),
        ("CMIE 9 + BRAP full (2016-18)", "CMIE 9 + BRAP score full (2016-2018)", "brap_score"),
        ("CMIE 9 + Nat. Highways (no road)", "CMIE 9 + National Highways & Rail (no road)", "nh_dens"),
        ("CMIE 9 + Railway density (no road)", "CMIE 9 + National Highways & Rail (no road)", "rail_dens"),
        ("Mundlak between + EFSI 2013", "Mundlak between + EFSI 2013 + avg BRAP", "efsi2013"),
        ("Mundlak between + Avg BRAP", "Mundlak between + EFSI 2013 + avg BRAP", "brap_mean"),
    ]
    tc1_rows = []
    for lbl, key, foc in ext_keys:
        sub = ee[ee["test"] == key].set_index("variable")
        rf = sub.loc[foc]
        ps = f"{sub.loc['prod', 'coef']:+.3f} ({fmt_p_doc(sub.loc['prod', 'p_wild'])})" if "prod" in sub.index else (f"{sub.loc['prod_w', 'coef']:+.3f} ({fmt_p_doc(sub.loc['prod_w', 'p_wild'])})" if "prod_w" in sub.index else "—")
        tc1_rows.append([lbl, str(int(rf["n"])), f"{rf['coef']:+.3f}", f"{rf['se']:.3f}", fmt_p_doc(rf["p_wild"]), ps])
    w_tbl(doc, "Table C1: Auxiliary Policy Controls (SOTR, T&D Losses, BRAP, Highways/Rail, EFSI 2013)", ["Specification", "Obs.", "Focal Coef", "SE", "Wild p", "prod Coef (Wild p)"], tc1_rows, [2.1, 0.45, 0.8, 0.7, 0.85, 1.7], right_from=1, font_pt=7.8)

    tc2_rows = []
    for k in range(1, 6):
        sub = el[el["test"] == f"CMIE 9-var lag t-{k}"].set_index("variable")
        tc2_rows.append([f"CMIE 9-var Lag t-{k}", str(int(sub["n"].iloc[0])), f"{sub.loc['prod', 'coef']:+.3f} ({fmt_p_doc(sub.loc['prod', 'p_wild'])})", f"{sub.loc['capex', 'coef']:+.3f} ({fmt_p_doc(sub.loc['capex', 'p_wild'])})", f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_doc(sub.loc['growth', 'p_wild'])})", f"{sub.loc['deficit', 'coef']:+.3f} ({fmt_p_doc(sub.loc['deficit', 'p_wild'])})"])
    for lbl, key, capv in [
        ("CMIE + PIM Cap. Stock", "CMIE: log Public Capital Stock (Core 6)", "capstock"),
        ("Factory + PIM Cap. Stock", "Factory (2005-2023): log Public Capital Stock (Core 6)", "capstock"),
        ("CMIE 3-yr cum. invest", "CMIE cumulative 3-yr invest (t..t+2) on t-1 Core 6", "capex"),
        ("Factory 3-yr cum. invest", "Factory cumulative 3-yr invest (t..t+2) on t-1 Core 6", "capex"),
        ("CMIE State FE (no Year FE)", "CMIE 9-var State FE only (no Year FE)", "capex"),
    ]:
        sub = el[el["test"] == key].set_index("variable")
        tc2_rows.append([lbl, str(int(sub["n"].iloc[0])), f"{sub.loc['prod', 'coef']:+.3f} ({fmt_p_doc(sub.loc['prod', 'p_wild'])})", f"{sub.loc[capv, 'coef']:+.3f} ({fmt_p_doc(sub.loc[capv, 'p_wild'])})", f"{sub.loc['growth', 'coef']:+.3f} ({fmt_p_doc(sub.loc['growth', 'p_wild'])})", f"{sub.loc['credit', 'coef']:+.3f} ({fmt_p_doc(sub.loc['credit', 'p_wild'])}) [cr]"])
    w_tbl(doc, "Table C2: Multi-Year Lags (t-1 to t-5), PIM Capital Stock (5% dep.), Cumulative 3-Yr & No Year FE ([cr] denotes credit)", ["Experiment", "Obs.", "prod (Wild p)", "capex/stock", "growth", "deficit / [credit]"], tc2_rows, [1.55, 0.45, 1.15, 1.15, 1.15, 1.15], right_from=1, font_pt=7.7)

    doc.add_page_break()
    w_h1(doc, "Appendix D: Machine Learning Benchmarks and Medium-Horizon Models")
    ml_sub = ec[ec["test"] == "ML 5-fold CV RMSE (within-FE CMIE)"]
    td1_rows = [[r"[[i]]Panel A: 5-Fold Out-of-Sample CV RMSE on Within-FE CMIE Invest ($n=285$)[[/i]]", "", "", ""]]
    for _, r in ml_sub.iterrows():
        td1_rows.append([str(r["variable"]).replace("lambda=100", r"$\lambda=100$"), str(int(r["n"])), f"{r['coef']:.4f}", "—"])
    td1_rows.append([r"[[i]]Panel B: Medium-Run 5-Year Era Blocks & State-FE + Linear Time Trend Models (Core 6)[[/i]]", "", "", ""])
    for lbl, key in [
        ("Factory 5-yr Blocks (t-1 era)", "Factory 5-yr Blocks Lagged 1 Era (State + Era FE)"),
        ("CMIE 5-yr Blocks (3 eras)", "CMIE 5-yr Blocks (3 eras, State + Era FE)"),
        ("Factory State FE + Linear Trend", "Factory State FE + linear trend (Core 6)"),
        ("CMIE State FE + Linear Trend", "CMIE State FE + linear trend (Core 6)"),
    ]:
        sub = em[em["test"] == key].set_index("variable")
        sigs = ", ".join(rf"$\text{{{v}}}$ ({sub.loc[v, 'coef']:+.3f}, {fmt_p_doc(sub.loc[v, 'p_wild'])})" for v in sub.index if sub.loc[v, "p_wild"] < 0.05) or "None < 0.05"
        td1_rows.append([lbl, str(int(sub["n"].iloc[0])), f"R2w={sub['within_r2'].iloc[0]:.3f}", sigs])
    w_tbl(doc, "Table D1: Machine Learning 5-Fold CV Benchmarks and Medium-Horizon Specifications", ["Model / Benchmark", "Obs.", "RMSE / R2w", "Key Result / Significant Terms"], td1_rows, [1.85, 0.5, 0.95, 3.3], right_from=1, rule_rows={5}, font_pt=7.8)

    w_h1(doc, "Appendix E: State-Level Cluster Assignments and 2005–2023 Averages")
    st_df = build_state_means()
    cl_doc_names = {
        1: "[[i]]Cluster 1: Low-Factory / Higher-Deficit States[[/i]]",
        2: "[[i]]Cluster 2: Core Industrial & Financial Hubs[[/i]]",
        3: "[[i]]Cluster 3: Resource, Metal & Hill Manufacturing States[[/i]]",
    }
    te1_rows = []
    last_cl, cl_rules = None, set()
    for _, r in st_df.iterrows():
        cl = int(r["cluster"])
        if cl != last_cl:
            if last_cl is not None:
                cl_rules.add(len(te1_rows) - 1)
            te1_rows.append([cl_doc_names[cl], "", "", "", "", "", "", "", "", ""])
            last_cl = cl
        te1_rows.append([r["state"], str(cl), f"{r['factory']:.2f}", f"{r['invest']:.2f}", f"{r['prod']:.2f}", f"{r['growth']:.2f}", f"{r['capex']:.2f}", f"{r['deficit']:.2f}", f"{r['credit']:.1f}", f"{r['power']:.2f}"])
    w_tbl(doc, "Table E1: State-Level Means (2005–2023 Factory n=360 & 2005–2019 CMIE n=285) and Cluster Assignments", ["State", "Cl.", "Factory", "CMIE", "prod", "growth", "capex", "deficit", "credit", "power"], te1_rows, [1.45, 0.4, 0.6, 0.55, 0.55, 0.6, 0.55, 0.6, 0.65, 0.55], right_from=1, rule_rows=cl_rules, font_pt=8.0)

    doc.save(OUT_DOCX)
    print(f"Wrote {OUT_DOCX}")


if __name__ == "__main__":
    write_tex()
    write_docx()
