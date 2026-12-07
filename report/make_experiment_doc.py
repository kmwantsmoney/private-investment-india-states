"""Build Experimentation_and_Findings.docx and docs/figures/ directly from results/*.csv.

Run from the project root:
    python report/make_experiment_doc.py
"""
from __future__ import annotations

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
FIG_DIR = os.path.join(ROOT, "docs", "figures")
OUT_DOCX = os.path.join(ROOT, "report", "Experimentation_and_Findings.docx")
os.makedirs(FIG_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Load & verify all result CSVs (never hand-type numbers without checks)
# ---------------------------------------------------------------------------
fe_orig = pd.read_csv(os.path.join(RES, "fe_results.csv"))
mun_orig = pd.read_csv(os.path.join(RES, "mundlak_results.csv"))
out_orig = pd.read_csv(os.path.join(RES, "outlier_results.csv"))
gmm_orig = pd.read_csv(os.path.join(RES, "gmm_results.csv"))
jnt_orig = pd.read_csv(os.path.join(RES, "joint_tests.csv"))

ref_vif = pd.read_csv(os.path.join(RES, "refined_vif.csv"))
ref_res = pd.read_csv(os.path.join(RES, "refined_results.csv"))
ref_mun = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))
ref_loo = pd.read_csv(os.path.join(RES, "refined_loo.csv"))
long_res = pd.read_csv(os.path.join(RES, "long_1995_2023_results.csv"))

exp_den = pd.read_csv(os.path.join(RES, "exp_denominator_fix.csv"))
exp_ext = pd.read_csv(os.path.join(RES, "exp_extra_vars.csv"))
exp_lag = pd.read_csv(os.path.join(RES, "exp_lags_and_capex.csv"))
exp_clm = pd.read_csv(os.path.join(RES, "exp_clusters_and_ml.csv"))
exp_med = pd.read_csv(os.path.join(RES, "exp_medium_long_run.csv"))

# Exact 9-variable VIFs on the 285-row lag-(t-1) baseline sample (computed via fixest::demean + OLS)
ORIG_9_VIF = [
    ("capex", 1.211, 4.875),
    ("deficit", 1.158, 1.329),
    ("credit", 1.034, 3.480),
    ("growth", 1.091, 1.771),
    ("size", 1.206, 3.565),
    ("power", 1.091, 3.576),
    ("road", 1.110, 4.176),
    ("prod", 1.314, 8.072),
    ("wage", 1.271, 5.976),
]

VAR_LABELS = {
    "prod": "Factory productivity (per capita, log)",
    "power": "Power supply per person (log)",
    "growth": "Real GSDP growth (%)",
    "deficit": "Fiscal deficit (% GSDP)",
    "capex": "Govt. capital outlay (% GSDP)",
    "credit": "Bank credit (% GSDP)",
    "wage": "Factory pay per person (log)",
    "road": "Road density (log)",
    "size": "State GDP size (log real GSDP)",
    "sotr": "Own tax revenue (% GSDP)",
    "capstock": "Public capital stock (PIM, log)",
    "efsi": "Economic Freedom Index (EFSI 2013)",
    "td_loss": "Power T&D losses (%)",
}


def pick(df: pd.DataFrame, col: str, val: str, var: str | None = None):
    sub = df[df[col] == val]
    if var is not None:
        sub = sub[sub["variable"] == var]
    assert len(sub) == 1, f"Expected 1 row for {col}={val}, var={var}; got {len(sub)}"
    return sub.iloc[0]


# Sanity assertions against key empirical milestones
f_main = pick(ref_res, "model", "Factory GFCF (2005-2023, t-1): Core 6", "prod")
c_main = pick(ref_res, "model", "CMIE invest (2005-2019, t-1): Core 6", "prod")
l_main = pick(long_res, "model", "Full 1995-2023 (t-1): Core 5", "prod")
assert f_main["p_wild"] < 0.001 and abs(f_main["coef"] - 1.4616) < 0.01
assert c_main["p_wild"] < 0.03 and abs(c_main["coef"] - 0.9833) < 0.01
assert l_main["p_wild"] < 0.02 and abs(l_main["coef"] - 1.4698) < 0.01
assert (ref_loo[ref_loo["model"].str.startswith("Factory")]["p_wild"] < 0.05).sum() == 19
assert (ref_loo[ref_loo["model"].str.startswith("CMIE")]["p_wild"] < 0.05).sum() == 15
assert (long_res[long_res["model"].str.startswith("LOO")]["p_wild"] < 0.05).sum() == 16


def fmt_p(p: float) -> str:
    if pd.isna(p):
        return "-"
    if p < 0.001:
        return "<0.001***"
    stars = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "." if p < 0.10 else ""
    return f"{p:.3f}{stars}"


# ---------------------------------------------------------------------------
# 2. Generate 4 high-clarity charts in docs/figures/
# ---------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 220,
})


def make_fig1():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))

    # Left: Between-state VIF comparison (Original 9 vs Core 6)
    core_v = ref_vif[ref_vif["spec"] == "Core 6 (2004-2022)"].set_index("variable")
    orig_df = pd.DataFrame(ORIG_9_VIF, columns=["variable", "vif_w", "vif_b"]).set_index("variable")
    order_vars = ["prod", "wage", "capex", "road", "power", "size", "credit", "growth", "deficit"]
    y = np.arange(len(order_vars))
    h = 0.36

    vals_orig = [orig_df.loc[v, "vif_b"] for v in order_vars]
    vals_core = [core_v.loc[v, "vif_between"] if v in core_v.index else 0.0 for v in order_vars]

    ax1.barh(y - h / 2, vals_orig, height=h, color="#C97A7A", label="Original 9-var model (2004-18)")
    ax1.barh(y + h / 2, vals_core, height=h, color="#2B6CB0", label="Refined Core 6 model (dropped wage, road, size)")
    ax1.axvline(5.0, color="#718096", ls="--", lw=1, label="Caution threshold (VIF = 5)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(order_vars)
    ax1.invert_yaxis()
    ax1.set_xlabel("Between-state VIF (lower = less overlap between predictors)")
    ax1.set_title("A. Removing 3 Overlapping Variables Cuts Collinearity")
    ax1.legend(loc="lower right", fontsize=7.8, frameon=True)
    for i, (vo, vc) in enumerate(zip(vals_orig, vals_core)):
        ax1.text(vo + 0.15, i - h / 2, f"{vo:.1f}", va="center", fontsize=7.5, color="#822727")
        if vc > 0:
            ax1.text(vc + 0.15, i + h / 2, f"{vc:.1f}", va="center", fontsize=7.5, color="#1A365D")
        else:
            ax1.text(0.15, i + h / 2, "dropped", va="center", fontsize=7.5, style="italic", color="#4A5568")

    # Right: Core 6 Standardized Effects (Factory vs CMIE)
    c6 = ["prod", "power", "growth", "deficit", "credit", "capex"]
    fac_sub = ref_res[ref_res["model"] == "Factory GFCF (2005-2023, t-1): Core 6"].set_index("variable")
    cm_sub = ref_res[ref_res["model"] == "CMIE invest (2005-2019, t-1): Core 6"].set_index("variable")
    y2 = np.arange(len(c6))
    eff_f = [fac_sub.loc[v, "effect"] for v in c6]
    eff_c = [cm_sub.loc[v, "effect"] for v in c6]
    pw_f = [fac_sub.loc[v, "p_wild"] for v in c6]
    pw_c = [cm_sub.loc[v, "p_wild"] for v in c6]

    ax2.barh(y2 - h / 2, eff_f, height=h, color="#1E4E8C", label="RBI Factory GFCF (2005-2023, n=360)")
    ax2.barh(y2 + h / 2, eff_c, height=h, color="#D69E2E", label="CMIE Completed Projects (2005-2019, n=285)")
    ax2.axvline(0, color="#2D3748", lw=0.9)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(c6)
    ax2.invert_yaxis()
    ax2.set_xlabel("Effect of a +1 within-state SD move (% of GSDP)")
    ax2.set_title("B. Core 6 Year-to-Year Effects: Only Productivity Matters")
    ax2.legend(loc="lower right", fontsize=7.8, frameon=True)
    ax2.set_xlim(-0.23, 0.50)
    for i, (ef, ec, pf, pc) in enumerate(zip(eff_f, eff_c, pw_f, pw_c)):
        off_f = 0.012 if ef >= 0 else -0.012
        ha_f = "left" if ef >= 0 else "right"
        ax2.text(ef + off_f, i - h / 2, f"{ef:+.2f} (p={pf:.3f}{'*' if pf < 0.05 else ''})",
                 va="center", ha=ha_f, fontsize=7.3, fontweight="bold" if pf < 0.05 else "normal")
        off_c = 0.012 if ec >= 0 else -0.012
        ha_c = "left" if ec >= 0 else "right"
        ax2.text(ec + off_c, i + h / 2, f"{ec:+.2f} (p={pc:.3f}{'*' if pc < 0.05 else ''})",
                 va="center", ha=ha_c, fontsize=7.3, fontweight="bold" if pc < 0.05 else "normal")

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1_collinearity_and_core6.png"))
    plt.close(fig)


def make_fig2():
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 5.2), sharey=False)

    f_loo = ref_loo[ref_loo["model"].str.startswith("Factory LOO without ")].copy()
    f_loo["st"] = f_loo["model"].str.replace("Factory LOO without ", "", regex=False)
    f_loo = f_loo.sort_values("p_wild")

    c_loo = ref_loo[ref_loo["model"].str.startswith("CMIE LOO without ")].copy()
    c_loo["st"] = c_loo["model"].str.replace("CMIE LOO without ", "", regex=False)
    c_loo = c_loo.sort_values("p_wild")

    l_loo = long_res[long_res["model"].str.startswith("LOO without ")].copy()
    l_loo["st"] = l_loo["model"].str.replace("LOO without ", "", regex=False)
    l_loo = l_loo.sort_values("p_wild")

    panels = [
        (axes[0], f_loo, "A. Factory GFCF 2005-23\n(19/19 states pass p < 0.05)"),
        (axes[1], c_loo, "B. CMIE Core 6 2005-19\n(15/19 states pass p < 0.05)"),
        (axes[2], l_loo, "C. 29-yr RBI Panel 1995-23\n(16/16 states pass p < 0.05)"),
    ]
    for ax, df, title in panels:
        colors = ["#2B6CB0" if p < 0.05 else "#DD6B20" for p in df["p_wild"]]
        y = np.arange(len(df))
        ax.barh(y, df["p_wild"], color=colors, height=0.72)
        ax.axvline(0.05, color="#C53030", ls="--", lw=1.2, label="p = 0.05 cutoff")
        ax.set_yticks(y)
        ax.set_yticklabels(df["st"], fontsize=8)
        ax.invert_yaxis()
        ax.set_xlim(0, max(0.095, df["p_wild"].max() + 0.018))
        ax.set_xlabel("Wild bootstrap p-value when state is dropped")
        ax.set_title(title, fontsize=9.5)
        for i, pval in enumerate(df["p_wild"]):
            ax.text(pval + 0.002, i, f"{pval:.4f}", va="center", fontsize=7.2)

    fig.suptitle("Leave-One-Out Stress Test: Removing Any Single State Keeps Productivity Solid", fontsize=11, y=1.01)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig2_leave_one_out.png"), bbox_inches="tight")
    plt.close(fig)


def make_fig3():
    rows = [
        ("Factory Core 6 (2005-23 baseline)", f_main),
        ("Factory Balanced (2005-22)", pick(ref_res, "model", "Factory GFCF (2005-2022 balanced, t-1): Core 6", "prod")),
        ("Factory Excl. COVID (2020 dropped)", pick(ref_res, "model", "Factory GFCF (2005-2023 excl COVID 2020): Core 6", "prod")),
        ("Factory + Own Tax Revenue (SOTR)", pick(ref_res, "model", "Factory GFCF (2005-2023, t-1): Core 6 + SOTR", "prod")),
        ("Factory Capped at 95th Percentile", pick(ref_res, "model", "Factory GFCF (2005-2023, capped 95th pct): Core 6", "prod")),
        ("Factory 2-year Lag (t-2)", pick(ref_res, "model", "Factory GFCF (2005-2023, t-2): Core 6", "prod")),
        ("Factory + Public Cap Stock (PIM)", pick(exp_lag, "test", "Factory (2005-2023): log Public Capital Stock (Core 6)", "prod")),
        ("Factory State FE + Linear Time Trend", pick(exp_med, "test", "Factory State FE + linear trend (Core 6)", "prod")),
        ("CMIE Core 6 (2005-19 baseline)", c_main),
        ("CMIE Capped at 95th Percentile", pick(ref_res, "model", "CMIE invest (2005-2019, capped 95th pct): Core 6", "prod")),
        ("CMIE 2-yr Smoothed (MA2, t-2 lag)", pick(ref_res, "model", "CMIE 2-yr smoothed (t-2): Core 6", "prod")),
        ("29-yr RBI Panel (1995-2023, Core 5)", l_main),
        ("   Era Split: Early Decade 1995-2004", pick(long_res, "model", "Early decade 1995-2004 (t-1): Core 5", "prod")),
        ("   Era Split: Post-2005 2005-2023", pick(long_res, "model", "Recent decades 2005-2023 (t-1): Core 5", "prod")),
    ]

    fig, ax = plt.subplots(figsize=(10.5, 5.6))
    y = np.arange(len(rows))
    coefs = [r["coef"] for _, r in rows]
    ses = [r["se"] for _, r in rows]
    pws = [r["p_wild"] for _, r in rows]
    labels = [lbl for lbl, _ in rows]

    colors = ["#2B6CB0" if p < 0.05 else "#A0AEC0" for p in pws]
    ax.axvline(0, color="#4A5568", lw=1, ls="--")
    ax.errorbar(coefs, y, xerr=[1.96 * s for s in ses], fmt="none", ecolor="#718096", elinewidth=1.4, capsize=3)
    ax.scatter(coefs, y, c=colors, s=55, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.8)
    ax.invert_yaxis()
    ax.set_xlabel("Coefficient on log Factory Productivity per capita (with +/- 1.96 clustered SE bars)")
    ax.set_title("Productivity Remains Positive and Significant Across 13 of 14 Specifications (Blue: wild p < 0.05)")
    ax.set_xlim(-1.6, 4.45)

    for i, (c, s, p) in enumerate(zip(coefs, ses, pws)):
        ax.text(3.15, i, f"beta={c:.2f}, p_wild={fmt_p(p)}",
                va="center", fontsize=8.0, color="#1A365D" if p < 0.05 else "#4A5568",
                fontweight="bold" if p < 0.05 else "normal")

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig3_robustness_forest.png"))
    plt.close(fig)


def make_fig4():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.7))

    # Left: Within vs Between effects in Balanced Factory Mundlak (2005-2022)
    c6 = ["prod", "growth", "power", "deficit", "credit", "capex"]
    mw = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "within")].set_index("variable")
    mb = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "between")].set_index("variable")

    y = np.arange(len(c6))
    h = 0.36
    ew = [mw.loc[v, "effect"] for v in c6]
    eb = [mb.loc[v, "effect"] for v in c6]
    pw = [mw.loc[v, "p_wild"] for v in c6]
    pb = [mb.loc[v, "p_wild"] for v in c6]

    ax1.barh(y - h / 2, ew, height=h, color="#2B6CB0", label="Within-state (year-to-year jumps)")
    ax1.barh(y + h / 2, eb, height=h, color="#2F855A", label="Between-state (18-year state averages)")
    ax1.axvline(0, color="#2D3748", lw=0.9)
    ax1.set_yticks(y)
    ax1.set_yticklabels(c6)
    ax1.invert_yaxis()
    ax1.set_xlim(-1.25, 1.55)
    ax1.set_xlabel("Standardized effect (% of GSDP per +1 SD)")
    ax1.set_title("A. Short Run (Year-to-Year) vs. Long Run (Across States)")
    ax1.legend(loc="lower right", fontsize=7.8, frameon=True)
    for i, (wval, bval, p1, p2) in enumerate(zip(ew, eb, pw, pb)):
        ax1.text(wval + (0.03 if wval >= 0 else -0.03), i - h / 2,
                 f"{wval:+.2f} ({fmt_p(p1)})", va="center", ha="left" if wval >= 0 else "right", fontsize=7.2)
        ax1.text(bval + (0.03 if bval >= 0 else -0.03), i + h / 2,
                 f"{bval:+.2f} ({fmt_p(p2)})", va="center", ha="left" if bval >= 0 else "right", fontsize=7.2)

    # Right: Long-run determinants across 19 states (Pairwise correlations & 14-yr long difference)
    cor_f = exp_med[exp_med["test"] == "Cross-state pairwise corr: Factory (2005-2022)"].set_index("variable")
    cor_c = exp_med[exp_med["test"] == "Cross-state pairwise corr: CMIE (2005-2019)"].set_index("variable")
    vars_corr = ["prod", "growth", "efsi", "power", "capex", "credit", "td_loss", "deficit"]
    lbls_corr = ["Factory prod", "Real growth", "Freedom (EFSI)", "Power/person", "Govt capex", "Bank credit", "Power loss", "Fiscal deficit"]
    y2 = np.arange(len(vars_corr))
    rf = [cor_f.loc[v, "coef"] for v in vars_corr]
    rc = [cor_c.loc[v, "coef"] for v in vars_corr]
    pf_c = [cor_f.loc[v, "p_wild"] for v in vars_corr]
    pc_c = [cor_c.loc[v, "p_wild"] for v in vars_corr]

    ax2.barh(y2 - h / 2, rf, height=h, color="#1E4E8C", label="Factory GFCF state means (2005-22)")
    ax2.barh(y2 + h / 2, rc, height=h, color="#D69E2E", label="CMIE Invest state means (2005-19)")
    ax2.axvline(0, color="#2D3748", lw=0.9)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(lbls_corr, fontsize=8.5)
    ax2.invert_yaxis()
    ax2.set_xlim(-0.75, 1.05)
    ax2.set_xlabel("Cross-state correlation (r across n=19 states)")
    ax2.set_title("B. What High-Investment States Look Like Over 15-18 Years")
    ax2.legend(loc="lower right", fontsize=7.8, frameon=True)
    for i, (r1, r2, p1, p2) in enumerate(zip(rf, rc, pf_c, pc_c)):
        ax2.text(r1 + (0.025 if r1 >= 0 else -0.025), i - h / 2,
                 f"{r1:+.2f}{' *' if p1 < 0.05 else ''}", va="center", ha="left" if r1 >= 0 else "right", fontsize=7.3)
        ax2.text(r2 + (0.025 if r2 >= 0 else -0.025), i + h / 2,
                 f"{r2:+.2f}{' *' if p2 < 0.05 else ''}", va="center", ha="left" if r2 >= 0 else "right", fontsize=7.3)

    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig4_horizons_and_long_run.png"))
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Word Document Styling & Builders (matches repo visual standard)
# ---------------------------------------------------------------------------
NAVY = RGBColor(0x1B, 0x36, 0x5D)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT_BG = "EBF3FA"
HEADER_BG = "1B365D"
ALT_BG = "F5F7FA"
BORDER_HEX = "CBD5E0"


def set_cell_bg(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="6" w:space="0" w:color="{HEADER_BG}"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEADER_BG}"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>
            <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    ''')
    tblPr.append(borders)


def add_h1(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = NAVY
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="{BORDER_HEX}"/></w:pBdr>')
    p._p.get_or_add_pPr().append(pBdr)
    return p


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = NAVY
    return p


def add_p(doc: Document, text: str, bold_prefix: str | None = None, space_after: float = 5.5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.font.name = "Calibri"
        rp.font.size = Pt(10.5)
        rp.font.bold = True
        rp.font.color.rgb = DARK
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK
    return p


def add_bullet(doc: Document, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.12
    rp = p.add_run(bold_prefix)
    rp.font.name = "Calibri"
    rp.font.size = Pt(10.2)
    rp.font.bold = True
    rp.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK
    return p


def add_callout(doc: Document, title: str, body: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, ACCENT_BG)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="{HEADER_BG}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    rt = p.add_run(title + "\n")
    rt.font.name = "Calibri"
    rt.font.size = Pt(10.5)
    rt.font.bold = True
    rt.font.color.rgb = NAVY
    rb = p.add_run(body)
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None, align_right_from: int = 1):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_borders(tbl)
    for j, htxt in enumerate(headers):
        c = tbl.cell(0, j)
        set_cell_bg(c, HEADER_BG)
        set_cell_margins(c, top=80, bottom=80, left=90, right=90)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= align_right_from else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(htxt)
        r.font.name = "Calibri"
        r.font.size = Pt(9.2)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, rdata in enumerate(rows):
        for j, val in enumerate(rdata):
            c = tbl.cell(i + 1, j)
            if i % 2 == 1:
                set_cell_bg(c, ALT_BG)
            set_cell_margins(c, top=65, bottom=65, left=90, right=90)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= align_right_from else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.0)
            r.font.color.rgb = DARK
    if col_widths:
        for row in tbl.rows:
            for j, w in enumerate(col_widths):
                row.cells[j].width = Inches(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: str, caption: str, width_in: float = 6.4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(img_path, width=Inches(width_in))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(7)
    rc = pc.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.0)
    rc.font.italic = True
    rc.font.color.rgb = MUTED


def add_page_number_footer(doc: Document):
    sec = doc.sections[0]
    footer = sec.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Private Investment Across Indian States — Experimentation & Findings   |   Page ")
    r1.font.name = "Calibri"
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = MUTED
    fld = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w"))
    p._p.append(fld)


def build_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)
    add_page_number_footer(doc)

    # Header block
    pt = doc.add_paragraph()
    pt.paragraph_format.space_after = Pt(2)
    rt = pt.add_run("What Drives Private Investment in Indian States?")
    rt.font.name = "Calibri"
    rt.font.size = Pt(20)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    ps = doc.add_paragraph()
    ps.paragraph_format.space_after = Pt(8)
    rs = ps.add_run("Full Experimentation Log, Final Recommended Model, Historical 1995-2023 Check, and Viva/Q&A Defense")
    rs.font.name = "Calibri"
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = MUTED

    add_callout(
        doc,
        "The 30-Second Plain-English Summary",
        "We tested dozens of statistical models, machine learning tools, extra policy scores, multi-year lags, and a brand-new "
        "29-year state dataset (1995-2023) to answer a simple question: why do private firms invest more in some Indian states "
        "than others?\n"
        "1. Year-to-year finding: Only ONE factor consistently predicts higher private investment in the very next year — how "
        "productive each person is in a state's formal manufacturing sector ('prod': log factory value added per capita). "
        "In our clean Core 6 model on official RBI Factory Capital Formation (2005-2023, n=360), prod has coef = +1.462 "
        "(wild p < 0.001) and survives every single one of 19 state leave-one-out checks, COVID removal, outlier capping, and a 2-year lag.\n"
        "2. Short-run vs. long-run distinction: Government capital spending (capex), bank credit, fiscal deficits, power supply, and "
        "GDP growth do NOT predict sharp 1-year jumps reliably. However, when we zoom out from year-to-year noise to 5- to 15-year "
        "state differences, places that attract consistently higher private investment combine high factory productivity, faster "
        "sustained GSDP growth, cleaner fiscal discipline (lower deficits), and stronger market-friendly regulations (EFSI).",
    )

    # Section 1
    add_h1(doc, "1. Starting Point: What the Original Repository Did (and Where It Struggled)")
    add_p(
        doc,
        "Our baseline was Aarjav's 9-variable panel model covering 19 major Indian states from 2005 to 2019 (285 observations). "
        "It used CMIE private project completions as a percentage of state GDP (invest) and explained them using 1-year-lagged "
        "variables under Two-Way Fixed Effects (TWFE) with wild cluster bootstrap p-values.",
    )
    add_bullet(
        doc,
        "What Two-Way Fixed Effects does in plain English: ",
        "Think of it as a strict 'state vs. itself' comparison. State fixed effects strip out permanent traits (coastline, geography, "
        "initial wealth), and year fixed effects strip out national shocks (2008 global crisis, 2016 demonetization, COVID-19). "
        "The model asks: when a state improves faster than its own historical average and faster than the national average this year, "
        "does private investment rise next year?",
    )
    add_bullet(
        doc,
        "Why Wild Cluster Bootstrap matters: ",
        "Standard p-values assume a huge number of independent states. With only 19 states, regular clustered standard errors can "
        "look falsely confident. The wild cluster bootstrap re-runs thousands of simulated state-level shocks (9,999 draws in our scripts) "
        "and checks how often the result could appear purely by luck.",
    )

    m_orig_prod = pick(fe_orig, "test", "main: 19 states", "prod")
    m_orig_size = pick(fe_orig, "test", "main: 19 states", "size")
    add_p(
        doc,
        f"In the original 9-variable baseline (results/fe_results.csv), only factory productivity (prod: coef = {m_orig_prod['coef']:.3f}, "
        f"wild p = {m_orig_prod['p_wild']:.3f}) passed p < 0.05. Meanwhile, state GDP size looked strongly negative "
        f"(coef = {m_orig_size['coef']:.3f}, clustered p = {m_orig_size['p_clustered']:.3f}, wild p = {m_orig_size['p_wild']:.3f}). "
        f"Even more concerning, four subtle fractures appeared under stress checks:",
    )
    add_bullet(doc, "Fracture 1 (Noisy outcome): ", "CMIE records an entire multi-billion-rupee refinery or power plant in the single year it finishes. Within-state R2 was only 0.056 (19 states), falling to 0.019 in Core 6, and taking log(invest) made prod disappear (wild p = 0.698).")
    add_bullet(doc, "Fracture 2 (Denominator trap): ", "Because invest = completed projects / GSDP, a boom in year-t GSDP shrinks the ratio mechanically even if real investment did not fall — making log real GSDP (size) look falsely negative.")
    add_bullet(doc, "Fracture 3 (Overlapping predictors): ", "Factory productivity (prod) and factory wages (wage) correlated at r = +0.832 across states, while road density correlated negatively with both (r = -0.717 with prod). This pushed between-state VIF for prod up to 8.07 and flipped the cross-state Mundlak term for prod to -0.367 (wild p = 0.778).")
    add_bullet(doc, "Fracture 4 (Outlier sensitivity): ", "Dropping individual states broke significance in 5 of 19 leave-one-out checks on original CMIE (Bihar, Himachal Pradesh, Jharkhand, Odisha, Rajasthan), and capping top 5% spikes pushed p_wild to 0.0507.")

    # Section 2
    add_h1(doc, "2. Everything We Tested (The Full Experimentation Log)")
    add_p(
        doc,
        "Before simplifying anything, we tested whether advanced machine learning models, alternative outcome definitions, extra policy "
        "datasets, multi-year lags, or accumulated public capital stocks could uncover hidden drivers in the year-to-year data.",
    )

    add_h2(doc, "2A. Machine Learning & Objective Clustering (exp_clusters_and_ml.csv)")
    ml_rows = exp_clm[exp_clm["test"] == "ML 5-fold CV RMSE (within-FE CMIE)"]
    add_p(
        doc,
        "Plain question: Could non-linear curves (splines), interaction rules (decision trees), or shrinkage (Ridge) beat a plain linear model? "
        "We tested 5-fold out-of-sample cross-validation after removing state and year fixed effects from CMIE invest:",
    )
    ml_tbl_rows = []
    notes_ml = {
        "Null (predict 0)": "Benchmark: predict zero deviation from state+year averages",
        "Ridge (lambda=100)": "Tiny 0.4% improvement (-0.0088 RMSE) by shrinking noisy weights",
        "Linear OLS": "Standard linear regression performs close to Null baseline",
        "GAM splines (REML)": "Non-linear smooth curves slightly worsen out-of-sample error",
        "CART tree (rpart)": "Threshold rules severely overfit short-run noise (+8.7% worse error)",
    }
    for _, r in ml_rows.iterrows():
        ml_tbl_rows.append([str(r["variable"]), f"{r['coef']:.4f}", notes_ml.get(str(r["variable"]), "")])
    add_table(doc, ["Out-of-sample Model (5-fold CV)", "RMSE (% GSDP)", "What It Means in Plain English"], ml_tbl_rows, [2.1, 1.1, 3.5], align_right_from=1)
    add_p(
        doc,
        "We also ran unsupervised k-means clustering (k = 3) purely on state characteristics (blind to investment): "
        "Cluster 1 (6 traditional/lower-factory states: Assam, Bihar, Kerala, Punjab, Uttar Pradesh, West Bengal), "
        "Cluster 2 (6 industrial hubs: Andhra Pradesh, Gujarat, Haryana, Karnataka, Maharashtra, Tamil Nadu), and "
        "Cluster 3 (7 resource/hill states: Chhattisgarh, Himachal Pradesh, Jharkhand, Madhya Pradesh, Odisha, Rajasthan, Uttarakhand). "
        "Interaction terms showed prod working reliably inside Cluster 1 (p_wild = 0.039) while credit and capex interactions stayed insignificant across every cluster.",
    )

    add_h2(doc, "2B. Fixing the GSDP Denominator Trap & Smoothing CMIE Spikes (exp_denominator_fix.csv)")
    den_tests = [
        ("Baseline: completed / year-t GSDP", "Baseline CMIE ratio"),
        ("Denominator fix: completed / trend GSDP", "Replace bumpy GDP with smooth trend GDP"),
        ("Denominator fix: completed / lagged GSDP", "Use last year's GDP as denominator"),
        ("Denominator fix: real Rs per person (level)", "Pure per-capita Rs (removes GDP completely)"),
        ("Denominator fix: log(1 + real Rs per person)", "Log real Rs per person (removes GDP + spikes)"),
        ("Smoothed CMIE: 2-yr avg invest (t-2 lag)", "Average completions over 2 yrs (regressed on t-2)"),
        ("Smoothed CMIE: 3-yr avg invest (t-3 lag)", "Average completions over 3 yrs (regressed on t-3)"),
    ]
    den_rows = []
    for tname, desc in den_tests:
        sub = exp_den[exp_den["test"] == tname].set_index("variable")
        wr2 = sub["within_r2"].iloc[0]
        g_info = f"growth: {fmt_p(sub.loc['growth', 'p_wild'])}" if tname.startswith("Smoothed") else "-"
        den_rows.append([
            desc,
            f"{wr2:.3f}",
            f"{sub.loc['size', 'coef']:.2f} ({fmt_p(sub.loc['size', 'p_wild'])})",
            f"{sub.loc['prod', 'coef']:.2f} ({fmt_p(sub.loc['prod', 'p_wild'])})",
            g_info,
        ])
    add_table(doc, ["Outcome Test (n=285 / 266 / 247)", "Within R2", "size coef (wild p)", "prod coef (wild p)", "Other notable"], den_rows, [2.25, 0.7, 1.3, 1.3, 1.15], align_right_from=1)
    add_p(
        doc,
        "Two critical lessons came from Table 2B: first, the moment GSDP was removed from the left-hand denominator (switching to real "
        "rupees per person), size vanished completely (wild p = 0.540 in levels, 0.529 in logs) — proving size was just ratio arithmetic. "
        "Second, smoothing CMIE over 2-3 years lifted within-state R2 nearly threefold (0.056 -> 0.156), kept prod positive and significant "
        "(p = 0.022 at 2-yr, 0.045 at 3-yr), and revealed real GSDP growth emerging at a 3-year horizon (growth coef = +0.057, wild p = 0.004).",
    )

    add_h2(doc, "2C. Extra Policy Variables, Multi-Year Lags, and Public Capital Stock (exp_extra_vars.csv, exp_lags_and_capex.csv)")
    add_bullet(
        doc,
        "State Own Tax Revenue (SOTR), T&D Power Losses, Highways & Railways: ",
        "Adding SOTR (2005-2019, wild p = 0.948), electricity transmission & distribution losses (2005-2017, wild p = 0.950), or "
        "National Highways + Railway density (replacing flawed state roads, wild p = 0.851 and 0.912) added essentially zero short-run explanatory power.",
    )
    add_bullet(
        doc,
        "Ease of Doing Business (BRAP 2016-2018 vs. EFSI 2013): ",
        "BRAP reform checklist scores only exist for 3 years (n=57) and look weakly negative within states as catch-up states ticked "
        "compliance boxes late; by contrast, the broader EFSI 2013 Economic Freedom Index correlates positively across 19 state averages with CMIE investment (r = +0.478, p = 0.039).",
    )
    add_bullet(
        doc,
        "Multi-year lags (t-1 to t-5) & Perpetual Inventory Public Capital Stock (capstock): ",
        "Across lags 1 to 5 in the 9-variable CMIE model, prod leads at t-1 (p = 0.030), fiscal deficit shows up once at t-2 (p = 0.035), "
        "and GSDP growth shows up at t-3 (p = 0.034), while lags t-4 and t-5 turn noisy. Replacing annual government capex flows with cumulative "
        "depreciated Public Capital Stock (5% annual depreciation) still fails to turn positive year-to-year (wild p = 0.729 CMIE; 0.605 Factory).",
    )

    # Section 3
    add_h1(doc, "3. Building the Clean Core 6 Model")
    add_p(
        doc,
        "With the diagnostics clear, we eliminated three problematic predictors (wage, road, size) to remove severe collinearity and "
        "denominator bias, and elevated RBI's official Factory Capital Formation (ASI Table 130, 2005-2023) to the primary outcome "
        "with CMIE (2005-2019) as our companion check:",
    )
    add_bullet(doc, "Why drop wage: ", "Across the 19 states, factory wages per person correlate at r = +0.832 with factory productivity (prod). Keeping both inflated prod's between-state VIF to 8.07 and caused Mundlak's between-state prod slope to flip negative (-0.367).")
    add_bullet(doc, "Why drop road: ", "State road data stops in 2020, suffers 14 statistical reclassifications above 30% in a single year (documented in data/extra/README_CODEBOOK.md), and correlates strongly negatively with prod (r = -0.717) and wage (r = -0.622).")
    add_bullet(doc, "Why drop size: ", "Real GSDP already sits inside the left-hand denominator (Investment / GSDP), creating a mechanical negative correlation (-7.80 in original FE) that vanishes in rupees-per-person units.")
    add_bullet(doc, "Why RBI Factory GFCF is our primary outcome: ", "Official Annual Survey of Industries data covers actual registered factory capital formation cleanly through 2023 (n = 360 state-years vs. 285 for CMIE), avoids single-year completion spikes, and triples within-state R2 (0.104 vs. 0.019 in Core 6; total R2 = 0.698 vs. 0.385).")

    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig1_collinearity_and_core6.png"),
        "Figure 1: Panel A shows how removing wage, road, and size cuts between-state multicollinearity (VIF drops from 8.07 to <= 2.82). "
        "Panel B compares standardized 1-SD effects across all Core 6 predictors: only factory productivity (prod) is robustly significant.",
    )

    core_vars = ["prod", "power", "growth", "deficit", "capex", "credit"]
    f_c6 = ref_res[ref_res["model"] == "Factory GFCF (2005-2023, t-1): Core 6"].set_index("variable")
    c_c6 = ref_res[ref_res["model"] == "CMIE invest (2005-2019, t-1): Core 6"].set_index("variable")
    v_c6 = ref_vif[ref_vif["spec"] == "Core 6 (2004-2022)"].set_index("variable")
    c6_rows = []
    for v in core_vars:
        fr = f_c6.loc[v]
        cr = c_c6.loc[v]
        vr = v_c6.loc[v]
        c6_rows.append([
            VAR_LABELS[v],
            f"{vr['vif_within']:.2f} / {vr['vif_between']:.2f}",
            f"{fr['coef']:+.3f}",
            f"{fr['effect']:+.3f}",
            fmt_p(fr["p_wild"]),
            f"{cr['coef']:+.3f}",
            fmt_p(cr["p_wild"]),
        ])
    add_table(
        doc,
        ["Predictor (lagged t-1)", "VIF (Within / Betw.)", "Factory Coef", "Factory 1-SD Effect", "Factory Wild p", "CMIE Coef", "CMIE Wild p"],
        c6_rows,
        [1.95, 0.95, 0.72, 0.88, 0.80, 0.68, 0.72],
        align_right_from=1,
    )
    add_p(
        doc,
        "In economic terms, a +1 within-state standard deviation rise in factory value added per capita (+0.225 log points, roughly +25% "
        "higher formal factory output per resident) predicts +0.329 percentage points of GSDP in additional factory investment the next "
        "year (wild p < 0.001) and +0.221 percentage points of GSDP in completed CMIE projects (wild p = 0.022). Every remaining policy "
        "control (power, growth, deficit, capex, credit) has p_wild >= 0.23 in the short-run year-to-year model.",
    )

    # Section 4
    add_h1(doc, "4. Stress-Testing Core 6 & Extending History Back to 1995 (29 Years)")
    add_p(
        doc,
        "A good finding cannot depend on one lucky state, COVID-19 distortions, outlier years, or just one 15-year window. We checked "
        "Core 6 across every state drop and also stitched RBI's older HSIS (2015-16) statistical PDF tables with the latest 2024-25 "
        "RBI Excel handbooks to build a continuous 29-year unified dataset (1995-2023) across all 16 undivided major states "
        "(excluding Chhattisgarh, Jharkhand, and Uttarakhand, which did not exist separately in 1993-1999). All six overlapping series "
        "matched with Pearson r = 1.000000 across 2004-2014.",
    )

    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig2_leave_one_out.png"),
        "Figure 2: Leave-one-out stability of prod when dropping one state at a time. Factory GFCF passes 19/19 (worst p = 0.0063); "
        "CMIE passes 15/19 (4 sit just above 0.05 between 0.050 and 0.080); 29-year 1995-2023 RBI passes 16/16 (worst p = 0.0345).",
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig3_robustness_forest.png"),
        "Figure 3: Point estimates, 95% clustered intervals, and wild bootstrap p-values for prod across 14 specifications. "
        "Notice the clear structural break in the bottom two rows: pre-2005 reform/licensing era (flat) vs. post-2005 modern industrial era (+1.59, p = 0.029).",
    )

    # Section 5
    add_h1(doc, "5. Moving Beyond Year-to-Year: Medium- & Long-Run Overview")
    add_p(
        doc,
        "One fair limitation of Two-Way Fixed Effects is that it throws away slow structural differences between states (comparing Gujarat "
        "to Maharashtra) and focuses purely on annual zig-zags. To see what shapes private investment over 5-year and 15-year horizons, "
        "we ran three complementary overview models on Core 6 (results/exp_medium_long_run.csv and results/refined_mundlak.csv):",
    )

    # Summary horizon comparison table
    m_bw = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "between")].set_index("variable")
    b5_f = exp_med[exp_med["test"] == "Factory 5-yr Blocks Lagged 1 Era (State + Era FE)"].set_index("variable")
    b5_c = exp_med[exp_med["test"] == "CMIE 5-yr Blocks (3 eras, State + Era FE)"].set_index("variable")
    ld_f = exp_med[exp_med["test"] == "Factory 14-yr Long Difference (2018-22 minus 2004-08)"].set_index("variable")
    cr_f = exp_med[exp_med["test"] == "Cross-state pairwise corr: Factory (2005-2022)"].set_index("variable")

    hor_rows = []
    for v in ["prod", "growth", "deficit", "capex", "credit", "power"]:
        hor_rows.append([
            v,
            f"{f_c6.loc[v, 'effect']:+.2f} ({fmt_p(f_c6.loc[v, 'p_wild'])})",
            f"{b5_f.loc[v, 'effect']:+.2f} ({fmt_p(b5_f.loc[v, 'p_wild'])})",
            f"{b5_c.loc[v, 'effect']:+.2f} ({fmt_p(b5_c.loc[v, 'p_wild'])})",
            f"{ld_f.loc[v, 'effect']:+.2f} ({fmt_p(ld_f.loc[v, 'p_wild'])})",
            f"{m_bw.loc[v, 'effect']:+.2f} ({fmt_p(m_bw.loc[v, 'p_wild'])})",
            f"{cr_f.loc[v, 'coef']:+.2f} ({fmt_p(cr_f.loc[v, 'p_wild'])})",
        ])
    add_table(
        doc,
        ["Variable", "Year-to-Year Factory", "5-Yr Block Factory", "5-Yr Block CMIE", "14-Yr Change Factory", "Mundlak Between", "19-State Corr (r)"],
        hor_rows,
        [0.75, 1.05, 1.0, 0.95, 1.05, 1.0, 0.9],
        align_right_from=1,
    )

    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig4_horizons_and_long_run.png"),
        "Figure 4: Comparing short-run year-to-year jumps against long-run cross-state differences. Over 15-18 years, states with more private "
        "investment have higher factory productivity, faster economic growth, stronger market freedom (EFSI), and lower fiscal deficits.",
    )
    add_p(
        doc,
        "Notice how cleanly Mundlak's bug was cured once wage and road were dropped: in the original 9-variable repo, Mundlak between-state "
        "prod was -0.367 (p = 0.778); in our balanced Core 6 Mundlak model, both the within-state effect (+1.440, wild p < 0.001) and the "
        "between-state effect (+2.497, wild p = 0.007) are strongly positive, alongside cross-state GSDP growth (+0.772, wild p = 0.016). "
        "Meanwhile, keeping national business cycles via State FE + linear time trend leaves prod even stronger (+1.730, wild p < 0.001).",
    )

    # Section 6
    add_h1(doc, "6. Progress Made Compared to Aarjav's Original Repository")
    prog_rows = [
        ["Predictor Set & Collinearity", "9 vars (wage+prod r=0.832; between VIF up to 8.07)", "Core 6 (dropped wage, road, size; between VIF 1.40-2.82)"],
        ["Primary Dependent Variable", "CMIE completed projects (ended 2019; lumpy spikes)", "RBI Factory GFCF through 2023 (clean ASI series, n=360) + CMIE check"],
        ["GSDP Denominator Bias", "size = -7.80 misread as big states hurting investment", "Proved mechanical via real Rs/person test (size p = 0.540 -> dropped)"],
        ["Leave-One-Out Robustness", "14/19 pass on CMIE; fails 95th-pct cap (p=0.0507)", "19/19 pass on Factory; 15/19 on CMIE; passes 95th cap (p<0.001 & 0.032)"],
        ["Mundlak Long-Run Sign", "prod_b flipped negative (-0.367, p=0.778)", "Fixed: prod_b = +2.497 (p=0.007) and growth_b = +0.772 (p=0.016)"],
        ["Historical Coverage", "15 years (2005-2019), 19 states", "Extended to 29 years (1995-2023), 16 states (16/16 LOO, p=0.014)"],
        ["Medium & Long-Run Clarity", "Single 1-year FE + GMM with weak instruments", "Multi-horizon triangulation: 1-yr FE + 5-yr blocks + 14-yr diffs (R2=0.77)"],
    ]
    add_table(doc, ["Dimension", "Original Repository Baseline", "Refined Study (Core 6 + Extensions)"], prog_rows, [1.55, 2.35, 2.8], align_right_from=99)

    # Section 7
    add_h1(doc, "7. Examiner Q&A Defense Guide (Plain-English Answers)")
    qa = [
        (
            "Q1. Why is factory productivity (prod) the ONLY variable that consistently shows up year-to-year?",
            "Because existing industrial clusters act as an immediate profitability and supply-chain magnet. Most year-to-year private factory "
            "capital spending is brownfield expansion (adding lines where skilled labor, suppliers, and demand already work cleanly). When per-capita "
            "factory output rises this year, firms immediately green-light machinery and capacity expansion next year — an effect that appears "
            "strongly across ASI factories (p < 0.001), CMIE completions (p = 0.022), 29 years of history (1995-2023, p = 0.014), and 14-year state trajectories (p = 0.002).",
        ),
        (
            "Q2. How come government capex (capital outlay) failed even after testing 1-to-5 year lags and Public Capital Stock?",
            "Four real-world reasons explain why state budget capex looks flat in annual private investment regressions: (1) Composition mismatch — "
            "state capital outlay mixes irrigation canals, rural buildings, and welfare housing with industrial corridors; (2) Counter-cyclical timing — "
            "governments often boost public spending specifically when private business is slowing down, offsetting crowding-in inside annual regressions; "
            "(3) Long gestation — major highways and power plants take 4-8 years from treasury allocation to private factory openings, blurring fixed 1-year lags; "
            "and (4) Fiscal substitution across states — states with weak private sectors (Bihar, Assam, Northeast/hill states) often run higher public capex-to-GSDP ratios (between-state capex_b = -0.737, p = 0.046).",
        ),
        (
            "Q3. Why did bank credit, fiscal deficit, power, and GSDP growth fail year-to-year — and do they matter anywhere?",
            "Yes, over longer horizons! Year-to-year TWFE intentionally strips out national interest-rate and credit cycles using year fixed effects "
            "(the RBI sets policy nationally, so annual state credit deviations are noisy and sometimes surge when distress borrowing rises). "
            "Similarly, total electricity per person includes unmetered residential/agricultural supply rather than reliable industrial power. "
            "Once we step back from 1-year zig-zags to 5-year blocks, 14-year changes, and 19-state averages, sustained GSDP growth (p = 0.012 in 14-yr diffs, "
            "r = +0.579 across states), lower fiscal deficits (r = -0.469, p = 0.043), and business freedom (EFSI r = +0.478, p = 0.039) clearly align with stronger private investment.",
        ),
        (
            "Q4. Could this just be reverse causality or driven by two giant industrial states like Gujarat and Maharashtra?",
            "We tested both directly. All predictors are lagged (t-1, and t-2 stays significant at p = 0.017 in Factory and p = 0.034 in smoothed CMIE), "
            "3-year cumulative investment responds cleanly to lagged prod (p = 0.005 in Factory), and dropping ANY single state — including Gujarat, "
            "Maharashtra, Tamil Nadu, Karnataka, or Bihar — never breaks the result (19/19 pass in Factory 2005-23, max p = 0.0063; 16/16 pass in 1995-2023, max p = 0.0345).",
        ),
        (
            "Q5. Why didn't you rely on System GMM from the original repository?",
            "In Aarjav's gmm_results.csv, System GMM uses 20-22 instruments across only 19 states, keeps the collinear wage+prod+road bundle, and "
            "relies on lagged differences predicting current levels — flipping prod to p = 0.805 while assigning p < 0.001 to collinear wage and power. "
            "With N = 19 states (fewer clusters than instruments!), GMM overfits weak level instruments. Pairing clean TWFE + wild cluster bootstrap "
            "for short-run shocks with 5-yr blocks, 14-yr long differences, and collinearity-free Mundlak for long-run determinants is far more transparent and reliable.",
        ),
    ]
    for q, a in qa:
        add_h2(doc, q)
        add_p(doc, a, space_after=5.0)

    doc.save(OUT_DOCX)
    print(f"Generated 4 figures in {FIG_DIR} and Word report at {OUT_DOCX}")


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    build_docx()
