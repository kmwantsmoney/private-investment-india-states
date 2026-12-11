"""Build minimal black-and-white academic Word doc: report/Data_Methodology_Results.docx.

Contains solely:
  1. Data Description (Sources & Exact Descriptive Statistics)
  2. Econometric Methodology (Model 1 TWFE, Model 2 Mundlak Between-Within, Wild Bootstrap)
  3. Final Results & Economic Interpretation

Uses native Word OMML equations converted from LaTeX via latex2mathml + MML2OMML.XSL.
"""
from __future__ import annotations

import os
import re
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
OUT_DOCX = os.path.join(ROOT, "report", "Data_Methodology_Results.docx")
XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"
MML_TRANSFORM = etree.XSLT(etree.parse(XSL_PATH))
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
BLACK = RGBColor(0x00, 0x00, 0x00)
GRAY = RGBColor(0x44, 0x44, 0x44)

# Load & verify results CSVs
rr = pd.read_csv(os.path.join(RES, "refined_results.csv"))
rm = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))
lr = pd.read_csv(os.path.join(RES, "long_1995_2023_results.csv"))
rv = pd.read_csv(os.path.join(RES, "refined_vif.csv"))

assert rv[rv["spec"] == "Core 6 (2004-2022)"]["vif_between"].max() < 3.0
f_tab = rr[rr["model"] == "Factory GFCF (2005-2023, t-1): Core 6"].set_index("variable")
c_tab = rr[rr["model"] == "CMIE invest (2005-2019, t-1): Core 6"].set_index("variable")
l_prod = lr[(lr["model"] == "Full 1995-2023 (t-1): Core 5") & (lr["variable"] == "prod")].iloc[0]
mf_b = rm[(rm["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (rm["part"] == "between")].set_index("variable")
mc_b = rm[(rm["model"] == "Mundlak CMIE invest (2005-2019 balanced)") & (rm["part"] == "between")].set_index("variable")

# Descriptive stats verified directly from panel files if present locally
g = pd.read_csv(os.path.join(DATA_DIR, "panel_refined.csv"))
lp = pd.read_csv(os.path.join(DATA_DIR, "panel_1993_2023.csv"))
core6 = ["prod", "growth", "capex", "deficit", "credit", "power"]
lag1 = g[["state", "year"] + core6].copy()
lag1["year"] = lag1["year"] + 1
d_fac = g[["state", "year", "factory"]].merge(lag1, on=["state", "year"]).dropna()
d_cmie = g[g["year"] <= 2019][["state", "year", "invest"]].merge(lag1, on=["state", "year"]).dropna()
core5 = ["prod", "growth", "capex", "deficit", "credit"]
lag1_l = lp[["state", "year"] + core5].copy()
lag1_l["year"] = lag1_l["year"] + 1
d_long = lp[["state", "year", "factory"]].merge(lag1_l, on=["state", "year"]).dropna()
assert len(d_fac) == 360 and len(d_cmie) == 285 and len(d_long) == 463


def tex_to_omml(tex: str):
    mml = l2m.convert(tex)
    return MML_TRANSFORM(etree.fromstring(mml.encode("utf-8"))).getroot()


def add_rich(p, text: str, size: float = 10.5, bold: bool = False, italic: bool = False, color: RGBColor = BLACK):
    for part in re.split(r"(\$[^$]+\$)", text):
        if not part:
            continue
        if part.startswith("$") and part.endswith("$") and len(part) >= 2:
            p._p.append(tex_to_omml(part[1:-1]))
        else:
            r = p.add_run(part)
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color


def add_booktabs(table):
    table._tbl.tblPr.append(parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>
            <w:insideH w:val="none"/><w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    '''))


def set_bottom_rule(row, sz: str = "4"):
    for cell in row.cells:
        cell._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="000000"/></w:tcBorders>'
        ))


def set_margins(cell, top=45, bottom=45, left=70, right=70):
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    cell._tc.get_or_add_tcPr().append(tcMar)


def add_h1(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    add_rich(p, title, size=13, bold=True)


def add_h2(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    add_rich(p, title, size=11, bold=True)


def add_p(doc: Document, text: str, prefix: str | None = None, space_after: float = 5.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if prefix:
        add_rich(p, prefix, size=10.5, bold=True)
    add_rich(p, text, size=10.5)


def add_num(doc: Document, prefix: str, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.2)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.14
    add_rich(p, prefix, size=10.5, bold=True)
    add_rich(p, text, size=10.5)


def add_eq(doc: Document, tex: str, num: str):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    c0.width, c1.width = Inches(6.0), Inches(0.6)
    set_margins(c0, top=40, bottom=40, left=40, right=40)
    set_margins(c1, top=40, bottom=40, left=10, right=40)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    om = etree.Element(f"{{{M_NS}}}oMathPara")
    om.append(tex_to_omml(tex))
    p0._p.append(om)
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_rich(p1, f"({num})", size=10.0)


def add_tbl(doc: Document, caption: str, headers: list[str], rows: list[list[str]], widths: list[float], right_from: int = 1, rule_after_rows: set[int] | None = None):
    pc = doc.add_paragraph()
    pc.paragraph_format.space_before = Pt(6)
    pc.paragraph_format.space_after = Pt(2)
    pc.paragraph_format.keep_with_next = True
    add_rich(pc, caption, size=9.5, bold=True)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_booktabs(tbl)
    for j, h in enumerate(headers):
        c = tbl.cell(0, j)
        set_margins(c, top=45, bottom=45, left=60, right=60)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= right_from else WD_ALIGN_PARAGRAPH.LEFT
        add_rich(p, h, size=9.0, bold=True)
    set_bottom_rule(tbl.rows[0], "4")

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        for j, val in enumerate(rdata):
            c = row.cells[j]
            set_margins(c, top=35, bottom=35, left=60, right=60)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j >= right_from else WD_ALIGN_PARAGRAPH.LEFT
            add_rich(p, val, size=8.8)
        if rule_after_rows and i in rule_after_rows:
            set_bottom_rule(row, "4")

    for row in tbl.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def fmt_p(p: float) -> str:
    if p < 0.001:
        return "<0.001***"
    s = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
    return f"{p:.3f}{s}"


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.9)
    sec.right_margin = Inches(0.9)

    ft = sec.footer.paragraphs[0]
    ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ft._p.append(parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w")))

    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.space_after = Pt(8)
    add_rich(pt, "Determinants of Private Investment Across Indian States:\nData, Econometric Methodology, and Empirical Results", size=14, bold=True)

    # 1. Data
    add_h1(doc, "1. Data Description")
    add_h2(doc, "1.1 Sample Coverage and Sources")
    add_p(
        doc,
        r"We examine an annual state-year panel of $N = 19$ major Indian states over two modern windows and one extended historical "
        r"benchmark. Post-2000 states (Jharkhand, Chhattisgarh, Uttarakhand) enter separately from 2004 onward; Telangana is merged "
        r"back into undivided Andhra Pradesh post-2014 to preserve fixed boundaries.",
    )
    add_num(
        doc,
        r"1. Primary Outcome — Registered Factory Capital Formation ($Y^{\text{Factory}}_{i,t}$, 2005–2023, $n = 360$): ",
        r"Gross Fixed Capital Formation ($\text{GFCF}$) in registered factories from RBI HSIS Table 130 (Annual Survey of Industries), "
        r"scaled by nominal $\text{GSDP}_{i,t}$ (Table 21 / HSIS). Gujarat 2023–24 is unavailable in the 2024–25 release ($n = 360$).",
    )
    add_eq(doc, r"Y^{\text{Factory}}_{i,t} = 100 \times \frac{\text{Factory GFCF}_{i,t}}{\text{Nominal GSDP}_{i,t}}", "1")
    add_num(
        doc,
        r"2. Secondary Outcome — CMIE Completed Private Projects ($Y^{\text{CMIE}}_{i,t}$, 2005–2019, $n = 285$): ",
        r"Aggregate value of completed private investment projects in the CMIE CapEx database scaled by nominal $\text{GSDP}_{i,t}$, "
        r"providing a cross-sector check beyond registered manufacturing.",
    )
    add_num(
        doc,
        r"3. Historical Benchmark (1995–2023, $n = 463$, $N = 16$ states): ",
        r"Spliced from historical RBI HSIS (2015–16 PDF) tables onto 2024–25 RBI Excel series across $16$ pre-split state boundaries "
        r"($r = 1.000000$ overlap across all six stitched series during 2004–2014). Omits $\text{power}$ (starts 2004).",
    )

    add_h2(doc, "1.2 Variable Definitions and Collinearity Screening (Core 6)")
    add_p(doc, r"All explanatory covariates enter predetermined by one year ($t-1$):")
    add_eq(doc, r"\mathbf{X}_{i,t-1} = \left(\text{prod}_{i,t-1},\; \text{growth}_{i,t-1},\; \text{capex}_{i,t-1},\; \text{deficit}_{i,t-1},\; \text{credit}_{i,t-1},\; \text{power}_{i,t-1}\right)^\top", "2")

    t1_rows = [
        [r"$Y^{\text{Factory}}_{i,t}$", r"$100 \times \text{ASI Factory GFCF}_{i,t} / \text{Nominal GSDP}_{i,t}$ (RBI T. 130)", "Registered industrial capital formation (% GSDP)"],
        [r"$Y^{\text{CMIE}}_{i,t}$", r"$100 \times \text{Completed Private Projects}_{i,t} / \text{Nominal GSDP}_{i,t}$ (CMIE)", "Broad cross-sector private investment (% GSDP)"],
        [r"$\text{prod}_{i,t-1}$", r"$\ln(\text{Factory NVA}_{i,t-1} / \text{Persons Engaged}_{i,t-1})$ (RBI T. 123, 127)", "Formal industrial productivity per person"],
        [r"$\text{growth}_{i,t-1}$", r"$100 \times (\text{Real GSDP}_{i,t-1} / \text{Real GSDP}_{i,t-2} - 1)$ (RBI T. 22)", "Real state economic growth (%)"],
        [r"$\text{capex}_{i,t-1}$", r"$100 \times \text{Govt. Capital Outlay}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 174)", "State public capital expenditure (% GSDP)"],
        [r"$\text{deficit}_{i,t-1}$", r"$100 \times \text{Gross Fiscal Deficit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 164)", "State fiscal deficit (% GSDP)"],
        [r"$\text{credit}_{i,t-1}$", r"$100 \times \text{Bank Credit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1}$ (RBI T. 156)", "Regional bank credit depth (% GSDP)"],
        [r"$\text{power}_{i,t-1}$", r"$\ln(\text{Electricity per Capita}_{i,t-1})$ (RBI T. 138, AP/TS weighted)", "Physical electricity infrastructure"],
    ]
    add_tbl(doc, "Table 1: Variable Definitions and Official Sources", ["Variable", "Definition & Source", "Economic Channel"], t1_rows, [1.1, 3.2, 2.3], right_from=99)

    add_p(
        doc,
        r"Three exploratory predictors were removed after collinearity and measurement checks: (i) $\text{wage}_{i,t-1}$ "
        r"($r_{\text{between}} = +0.832$ with $\text{prod}$, pushing $\text{VIF}_{\text{between}}(\text{prod}) = 8.072$); "
        r"(ii) $\text{road}_{i,t-1}$ (ends in 2019–20 with $14$ reclassification jumps $>30\%$, $r_{\text{between}} = -0.717$ with $\text{prod}$); "
        r"and (iii) $\text{size}_{i,t-1}$ ($\ln$ real GSDP, shares nominal GSDP with the outcome ratio and drops to $p_{\text{wild}} = 0.540$ "
        r"in constant rupees per capita). Under Core 6, $\text{VIF}_{\text{within}} \in [1.07, 1.14]$ and $\text{VIF}_{\text{between}} \in [1.40, 2.82]$.",
    )

    add_h2(doc, "1.3 Descriptive Statistics")
    desc_rows = []
    for col, lbl in [
        ("factory", r"$Y^{\text{Factory}}_{i,t}$ (\% GSDP, 2005–23)"),
        ("prod", r"$\text{prod}_{i,t-1}$ ($\ln$ Rs/person)"),
        ("growth", r"$\text{growth}_{i,t-1}$ (\%)"),
        ("capex", r"$\text{capex}_{i,t-1}$ (\% GSDP)"),
        ("deficit", r"$\text{deficit}_{i,t-1}$ (\% GSDP)"),
        ("credit", r"$\text{credit}_{i,t-1}$ (\% GSDP)"),
        ("power", r"$\text{power}_{i,t-1}$ ($\ln$ kWh/capita)"),
    ]:
        s = d_fac[col]
        wsd = (s - d_fac.groupby("state")[col].transform("mean")).std()
        desc_rows.append([lbl, f"{len(s)}", f"{s.mean():.3f}", f"{s.std():.3f}", f"{wsd:.3f}", f"{s.min():.3f}", f"{s.max():.3f}"])
    sc = d_cmie["invest"]
    desc_rows.append([r"$Y^{\text{CMIE}}_{i,t}$ (\% GSDP, 2005–19)", f"{len(sc)}", f"{sc.mean():.3f}", f"{sc.std():.3f}", f"{(sc - d_cmie.groupby('state')['invest'].transform('mean')).std():.3f}", f"{sc.min():.3f}", f"{sc.max():.3f}"])
    for col, lbl in [("factory", r"$Y^{\text{Factory, 29-yr}}_{i,t}$ (1995–2023)"), ("prod", r"$\text{prod}_{i,t-1}$ (1995–2023)")]:
        sl = d_long[col]
        desc_rows.append([lbl, f"{len(sl)}", f"{sl.mean():.3f}", f"{sl.std():.3f}", "—", f"{sl.min():.3f}", f"{sl.max():.3f}"])
    add_tbl(
        doc,
        "Table 2: Descriptive Statistics (Negative Factory GFCF reflects asset disposals exceeding gross additions; negative deficits denote surpluses.)",
        ["Variable", "Obs.", "Mean", "Std. Dev.", "Within SD", "Min.", "Max."],
        desc_rows,
        [2.4, 0.55, 0.7, 0.75, 0.75, 0.7, 0.75],
        right_from=1,
        rule_after_rows={6},
    )

    # 2. Methodology
    add_h1(doc, "2. Econometric Methodology")
    add_h2(doc, "2.1 Model 1: Year-to-Year Two-Way Fixed Effects (TWFE)")
    add_p(doc, r"Model 1 isolates short-run within-state dynamics by controlling for state fixed effects $\alpha_i$ and common annual shocks $\gamma_t$:")
    add_eq(doc, r"Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}", "3")
    add_p(doc, r"Double-demeaning eliminates $\alpha_i$ and $\gamma_t$, estimating $\beta_k$ strictly from annual within-state deviations above state and national trends:")
    add_eq(doc, r"\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}", "4")

    add_h2(doc, "2.2 Model 2: Averaged-Out Mundlak Between–Within Model")
    add_p(
        doc,
        r"Standard Random Effects assumes $\operatorname{Cov}(\alpha_i, \mathbf{X}_{i,t-1}) = \mathbf{0}$, which fails across states. "
        r"Following Mundlak (1978) and Bell & Jones (2015), we parameterize $\alpha_i = \sum_{k=1}^{6} \delta_k \bar{X}_{k,i} + \eta_i$ across "
        r"balanced panels (2005–2022 Factory, $n=342$; 2005–2019 CMIE, $n=285$; 1995–2022 RBI, $n=448$) via orthogonal within–between decomposition:",
    )
    add_eq(doc, r"\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1}, \qquad X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}", "5")
    add_eq(doc, r"Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_k^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_k^{\text{between}} \bar{X}_{k,i} + u_{i,t}", "6")
    add_p(
        doc,
        r"On balanced panels (Wooldridge, 2019), $\hat{\beta}_k^{\text{within}} = \hat{\beta}_k^{\text{TWFE}}$ identically, while "
        r"$\hat{\beta}_k^{\text{between}}$ equals cross-sectional OLS slopes across the $N = 19$ state means while preserving cluster-robust bootstrap inference.",
    )

    add_h2(doc, "2.3 Wild Cluster Bootstrap Inference")
    add_p(
        doc,
        r"With few state clusters ($G = 19$ or $16$, Cameron, Gelbach, & Miller, 2008), asymptotic cluster errors over-reject. "
        r"We compute $p_{\text{wild}}$ using the restricted Wild Cluster Bootstrap-$t$ ($B = 9{,}999$ Rademacher draws $w_i^{(b)} \in \{-1, +1\}$ per state):",
    )
    add_eq(doc, r"p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\!\left(|t^{*(b)}_j| \ge |t^{\text{actual}}_j|\right)}{B + 1}", "7")

    # 3. Results
    add_h1(doc, "3. Final Results and Economic Interpretation")
    t3_rows = []
    for lbl, sub in [
        ("Factory GFCF (2005–23, $n=360$, $R^2_{\\text{within}}=0.104$)", f_tab),
        ("CMIE Invest (2005–19, $n=285$, $R^2_{\\text{within}}=0.019$)", c_tab),
    ]:
        t3_rows.append([lbl, "", "", "", "", ""])
        for v in sub.index:
            r = sub.loc[v]
            t3_rows.append([rf"$\text{{{v}}}$", f"{r['coef']:+.3f}", f"{r['se']:.3f}", f"{r['p_clustered']:.3f}", fmt_p(r["p_wild"]), f"{r['effect']:+.3f}"])
    t3_rows.append(["Historical 29-yr RBI (1995–23, $n=463$, $R^2_{\\text{within}}=0.031$)", "", "", "", "", ""])
    t3_rows.append([r"$\text{prod}$", f"{l_prod['coef']:+.3f}", f"{l_prod['se']:.3f}", f"{l_prod['p_clustered']:.3f}", fmt_p(l_prod["p_wild"]), f"{l_prod['effect']:+.3f}"])
    add_tbl(
        doc,
        "Table 3: Model 1 (Year-to-Year Two-Way Fixed Effects) Estimates",
        ["Variable ($t-1$)", "Coef.", "Cluster SE", "Cluster $p$", "Wild $p$", "1-SD Effect (pp)"],
        t3_rows,
        [2.6, 0.75, 0.8, 0.8, 0.85, 0.8],
        right_from=1,
        rule_after_rows={6, 13},
    )

    add_p(
        doc,
        r"Robustness: $\text{prod}$ remains significant in $19/19$ leave-one-state-out runs on Factory GFCF ($p_{\text{wild}} \in [0.0001, 0.0063]$), "
        r"$15/19$ on CMIE, and $16/16$ on 1995–2023 ($p_{\text{wild}} \in [0.0088, 0.0345]$); holds without COVID-19 (2020, $p_{\text{wild}} = 0.0007$), "
        r"under 95th-percentile winsorization ($p_{\text{wild}} = 0.0006$ Factory; $0.032$ CMIE), at lag $t-2$ ($p_{\text{wild}} = 0.017$ Factory), "
        r"and for 3-year cumulative investment ($p_{\text{wild}} = 0.005$).",
    )

    t4_rows = []
    for v in ["prod", "growth", "capex", "deficit", "credit", "power"]:
        rf, rc = mf_b.loc[v], mc_b.loc[v]
        t4_rows.append([rf"$\text{{{v}}}_b$", f"{rf['coef']:+.3f}", f"{rf['p_clustered']:.3f}", fmt_p(rf["p_wild"]), f"{rc['coef']:+.3f}", f"{rc['p_clustered']:.3f}", fmt_p(rc["p_wild"])])
    add_tbl(
        doc,
        r"Table 4: Model 2 (Averaged-Out Mundlak Between Estimates; $R^2_b=0.835$ Factory, $0.669$ CMIE)",
        ["State Mean", "Factory Coef", "OLS $p$", "Wild $p$", "CMIE Coef", "OLS $p$", "Wild $p$"],
        t4_rows,
        [1.1, 0.9, 0.85, 0.9, 0.9, 0.85, 0.9],
        right_from=1,
    )

    add_h2(doc, "3.1 Economic Interpretation")
    add_num(
        doc,
        r"1. Formal Factory Productivity ($\text{prod}$): ",
        r"A $+1$ within-state SD increase ($\approx +25\%$ higher factory value added per capita) precedes $+0.329$ pp of GSDP in next-year "
        r"Factory GFCF ($p_{\text{wild}} < 0.001$) and $+0.221$ pp in CMIE ($p_{\text{wild}} = 0.022$). Consistent with agglomeration externalities "
        r"and the Chinitz effect in India (Ghani, Kerr, & O'Connell, 2014), productive formal clusters pull in brownfield capacity expansion. "
        r"Splitting 1995–2023 shows this effect is concentrated post-2005 ($+1.589, p_{\text{wild}} = 0.029$) rather than 1995–2004 ($p_{\text{wild}} = 0.865$).",
    )
    add_num(
        doc,
        r"2. Real Economic Growth ($\text{growth}$): ",
        r"Annual growth jumps are insignificant year-to-year ($p_{\text{wild}} = 0.520$), but sustained multi-year growth strongly distinguishes "
        r"high-investment states across Model 2 ($\hat{\beta}^{\text{between}}_{\text{growth}} = +0.772, p_{\text{wild}} = 0.016$; 1995–2022 $+1.114, p_{\text{wild}} = 0.038$), "
        r"consistent with flexible accelerator models in developing economies (Blejer & Khan, 1984; Greene & Villanueva, 1991).",
    )
    add_num(
        doc,
        r"3. Public Capital Outlays ($\text{capex}$): ",
        r"Short-run $\text{capex}$ is neutral year-to-year ($-0.055, p_{\text{wild}} = 0.913$). The negative cross-state coefficient "
        r"($\hat{\beta}^{\text{between}}_{\text{capex}} = -0.737, p_{\text{wild}} = 0.046$) reflects compensatory public infrastructure spending in "
        r"lagging states with smaller GDPs alongside mixed capital-budget composition (Bahal, Raissi, & Tulin, 2018; Blejer & Khan, 1984).",
    )
    add_num(
        doc,
        r"4. Bank Credit, Deficits, and Power: ",
        r"Monetary and credit cycles are national and absorbed by Year Fixed Effects $\gamma_t$, while total power per capita combines subsidized "
        r"agricultural power with industrial supply.",
    )
    add_num(
        doc,
        r"5. Identification Scope: ",
        r"Without randomized assignment or external instruments, Model 1 establishes temporal precedence and predictive stability while Model 2 documents long-run equilibrium alignment rather than strict experimental causation.",
    )

    doc.save(OUT_DOCX)
    print(f"Saved minimal report doc to {OUT_DOCX}")


if __name__ == "__main__":
    build()
