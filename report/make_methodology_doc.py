"""Build report/Methodology.docx with native Word OMML equations converted from LaTeX.

Converts inline ($...$) and display ($$...$$) LaTeX expressions cleanly into native
Microsoft Word Office Math (m:oMath / m:oMathPara) via latex2mathml + MML2OMML.XSL.

Run from the project root:
    python report/make_methodology_doc.py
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
OUT_DOCX = os.path.join(ROOT, "report", "Methodology_LaTeX.docx")
XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"

assert os.path.exists(XSL_PATH), f"Missing Microsoft Office XSLT stylesheet: {XSL_PATH}"
MML_TRANSFORM = etree.XSLT(etree.parse(XSL_PATH))

# Verify numerical claims against generated CSVs
ref_vif = pd.read_csv(os.path.join(RES, "refined_vif.csv"))
ref_res = pd.read_csv(os.path.join(RES, "refined_results.csv"))
ref_mun = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))

c6_vif = ref_vif[ref_vif["spec"] == "Core 6 (2004-2022)"]
assert c6_vif["vif_within"].max() < 1.2 and c6_vif["vif_between"].max() < 3.0

f_prod = ref_res[(ref_res["model"] == "Factory GFCF (2005-2023, t-1): Core 6") & (ref_res["variable"] == "prod")].iloc[0]
c_prod = ref_res[(ref_res["model"] == "CMIE invest (2005-2019, t-1): Core 6") & (ref_res["variable"] == "prod")].iloc[0]
mb_prod = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "between") & (ref_mun["variable"] == "prod")].iloc[0]
mb_grw = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "between") & (ref_mun["variable"] == "growth")].iloc[0]
mb_cap = ref_mun[(ref_mun["model"] == "Mundlak Factory GFCF (2005-2022 balanced)") & (ref_mun["part"] == "between") & (ref_mun["variable"] == "capex")].iloc[0]
assert f_prod["p_wild"] < 0.001 and c_prod["p_wild"] < 0.03
assert mb_prod["p_wild"] < 0.01 and mb_grw["p_wild"] < 0.02 and mb_cap["p_wild"] < 0.05

NAVY = RGBColor(0x1B, 0x36, 0x5D)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT_BG = "EBF3FA"
HEADER_BG = "1B365D"
ALT_BG = "F5F7FA"
BORDER_HEX = "CBD5E0"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def tex_to_omml(tex: str):
    """Convert LaTeX math string to native Word m:oMath XML element."""
    mml = l2m.convert(tex)
    omml = MML_TRANSFORM(etree.fromstring(mml.encode("utf-8"))).getroot()
    return omml


def append_rich_text(p, text: str, font_size: float = 10.5, bold: bool = False, italic: bool = False, color: RGBColor = DARK):
    """Parse inline $...$ LaTeX tokens into native Word m:oMath elements mixed with text runs."""
    parts = re.split(r"(\$[^$]+\$)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("$") and part.endswith("$") and len(part) >= 2:
            omml = tex_to_omml(part[1:-1])
            p._p.append(omml)
        else:
            r = p.add_run(part)
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color


def set_cell_bg(cell, hex_color: str):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=75, bottom=75, left=105, right=105):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_borders(table):
    table._tbl.tblPr.append(parse_xml(f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="6" w:space="0" w:color="{HEADER_BG}"/>
            <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEADER_BG}"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>
            <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>
        </w:tblBorders>
    '''))


def add_h1(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    append_rich_text(p, text, font_size=13.5, bold=True, color=NAVY)
    p._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="{BORDER_HEX}"/></w:pBdr>'
    ))


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    append_rich_text(p, text, font_size=11.3, bold=True, color=NAVY)


def add_p(doc: Document, text: str, bold_prefix: str | None = None, space_after: float = 5.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        append_rich_text(p, bold_prefix, font_size=10.5, bold=True, color=DARK)
    append_rich_text(p, text, font_size=10.5, color=DARK)


def add_display_eq(doc: Document, tex: str, eq_num: str | None = None):
    """Insert a centered native Word OMML display equation inside a lightly shaded box."""
    tbl = doc.add_table(rows=1, cols=2 if eq_num else 1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0 = tbl.cell(0, 0)
    set_cell_bg(c0, ALT_BG)
    set_cell_margins(c0, top=90, bottom=90, left=120, right=60 if eq_num else 120)
    p = c0.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    omath_para = etree.Element(f"{{{M_NS}}}oMathPara")
    omath_para.append(tex_to_omml(tex))
    p._p.append(omath_para)

    if eq_num:
        c0.width = Inches(5.9)
        c1 = tbl.cell(0, 1)
        c1.width = Inches(0.8)
        set_cell_bg(c1, ALT_BG)
        set_cell_margins(c1, top=90, bottom=90, left=20, right=100)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        append_rich_text(p1, f"({eq_num})", font_size=10.0, color=MUTED)
    else:
        c0.width = Inches(6.7)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def add_bullet(doc: Document, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.13
    append_rich_text(p, bold_prefix, font_size=10.2, bold=True, color=NAVY)
    append_rich_text(p, text, font_size=10.2, color=DARK)


def add_callout(doc: Document, title: str, body: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, ACCENT_BG)
    set_cell_margins(cell, top=105, bottom=105, left=150, right=140)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="{HEADER_BG}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    append_rich_text(p, title + "\n", font_size=10.6, bold=True, color=NAVY)
    append_rich_text(p, body, font_size=10.1, color=DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float]):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_borders(tbl)
    for j, htxt in enumerate(headers):
        c = tbl.cell(0, j)
        set_cell_bg(c, HEADER_BG)
        set_cell_margins(c, top=75, bottom=75, left=85, right=85)
        append_rich_text(c.paragraphs[0], htxt, font_size=9.2, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
    for i, rdata in enumerate(rows):
        for j, val in enumerate(rdata):
            c = tbl.cell(i + 1, j)
            if i % 2 == 1:
                set_cell_bg(c, ALT_BG)
            set_cell_margins(c, top=60, bottom=60, left=85, right=85)
            append_rich_text(c.paragraphs[0], val, font_size=9.0, color=DARK)
    for row in tbl.rows:
        for j, w in enumerate(col_widths):
            row.cells[j].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.8)
    sec.bottom_margin = Inches(0.8)
    sec.left_margin = Inches(0.85)
    sec.right_margin = Inches(0.85)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rf = footer.add_run("Private Investment Across Indian States — Research Methodology & Literature   |   Page ")
    rf.font.name = "Calibri"
    rf.font.size = Pt(8.5)
    rf.font.color.rgb = MUTED
    footer._p.append(parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w")))

    pt = doc.add_paragraph()
    pt.paragraph_format.space_after = Pt(2)
    append_rich_text(pt, "Research Methodology & Supporting Literature", font_size=19.5, bold=True, color=NAVY)

    ps = doc.add_paragraph()
    ps.paragraph_format.space_after = Pt(8)
    append_rich_text(
        ps,
        "From-Scratch Econometric Formulation of Year-to-Year (TWFE) and Averaged-Out (Mundlak Between–Within) Models, "
        "Wild Cluster Bootstrap Inference, and Academic Foundations",
        font_size=11.0,
        color=MUTED,
    )

    # Section 1
    add_h1(doc, "1. Data Architecture, Sample Scope & Core 6 Variable Design")
    add_p(
        doc,
        r"Let $i \in \{1, \dots, N\}$ index major Indian states ($N = 19$ in 2005–2023; combined Andhra Pradesh + Telangana post-2014) "
        r"and let $t$ index fiscal years. We also construct a historical 16-state undivided benchmark ($N = 16$, 1995–2023, $n = 463$; "
        r"excluding Chhattisgarh, Jharkhand, and Uttarakhand created in 2000) stitched from RBI HSIS (2015–16) PDFs and 2024–25 Excel "
        r"handbooks, verifying $r = 1.000000$ across all six overlapping series in 2004–2014.",
    )
    add_bullet(
        doc,
        r"Primary Dependent Variable — Factory Capital Formation ($Y^{\text{Factory}}_{i,t}$, 2005–2023, $n = 360$): ",
        r"Official Gross Fixed Capital Formation ($\text{GFCF}$) in registered factories (RBI Table 130 / Annual Survey of Industries) "
        r"as a percentage of nominal $\text{GSDP}_{i,t}$. Avoids lumpy completion spikes and improves within-state fit "
        r"($R^2_{\text{within}} = 0.104$, $R^2_{\text{total}} = 0.698$).",
    )
    add_display_eq(doc, r"Y^{\text{Factory}}_{i,t} = 100 \times \frac{\text{Factory GFCF}_{i,t}}{\text{Nominal GSDP}_{i,t}}", "1")
    add_bullet(
        doc,
        r"Secondary Dependent Variable — CMIE Completed Projects ($Y^{\text{CMIE}}_{i,t}$, 2005–2019, $n = 285$): ",
        r"Aggregate value of completed private investment projects (% of nominal $\text{GSDP}_{i,t}$) in the CMIE CapEx database, "
        r"used as a broad cross-sector robustness check.",
    )

    add_p(doc, r"All Core 6 regressors enter predetermined by one period ($t-1$) to limit same-year simultaneity:")
    add_display_eq(doc, r"\mathbf{X}_{i,t-1} = \left(\text{prod}_{i,t-1},\; \text{growth}_{i,t-1},\; \text{capex}_{i,t-1},\; \text{deficit}_{i,t-1},\; \text{credit}_{i,t-1},\; \text{power}_{i,t-1}\right)^\top", "2")

    var_rows = [
        [r"$\text{prod}_{i,t-1}$", r"$\ln(\text{Factory NVA}_{i,t-1} / \text{Persons Engaged}_{i,t-1})$ (Tables 123, 127)", "Formal industrial productivity, profitability & agglomeration"],
        [r"$\text{growth}_{i,t-1}$", r"$100 \times (\text{Real GSDP}_{i,t-1}/\text{Real GSDP}_{i,t-2} - 1)$ (Table 22)", "Flexible accelerator & regional demand expansion"],
        [r"$\text{capex}_{i,t-1}$", r"$100 \times (\text{Govt. Capital Outlay}_{i,t-1} / \text{Nominal GSDP}_{i,t-1})$ (Table 174)", "Public capital crowding-in vs. compensatory spending"],
        [r"$\text{deficit}_{i,t-1}$", r"$100 \times (\text{Gross Fiscal Deficit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1})$ (Table 164)", "Fiscal discipline vs. borrowing pressure"],
        [r"$\text{credit}_{i,t-1}$", r"$100 \times (\text{Bank Credit}_{i,t-1} / \text{Nominal GSDP}_{i,t-1})$ (Table 156)", "Regional banking depth & credit supply"],
        [r"$\text{power}_{i,t-1}$", r"$\ln(\text{Power per Capita}_{i,t-1})$ (Table 138, AP/TS weighted)", "Electricity infrastructure availability"],
    ]
    add_table(doc, ["Core 6 Predictor ($t-1$)", "Formal Construction & RBI Source", "Economic Channel"], var_rows, [1.2, 2.85, 2.65])

    add_h2(doc, "1.1 Multicollinearity & Denominator Audit")
    add_p(doc, r"Collinearity was screened separately on within-state deviations ($\tilde{X}_{k,i,t}$) and cross-state averages ($\bar{X}_{k,i}$) via Variance Inflation Factors:")
    add_display_eq(doc, r"\text{VIF}_j = \frac{1}{1 - R_j^2}", "3")
    add_bullet(doc, r"Excluded $\text{wage}_{i,t-1}$ ($\ln$ factory pay/person): ", r"Shares employment denominator with $\text{prod}$ and correlates at $r = +0.832$ between states ($\text{VIF}_{\text{between}}(\text{prod}) = 8.072$), inverting Mundlak's between-state $\text{prod}$ slope to $-0.367$.")
    add_bullet(doc, r"Excluded $\text{road}_{i,t-1}$: ", r"Stops after 2019–20, has $14$ single-year reclassifications $>30\%$, and correlates negatively with $\text{prod}$ ($r = -0.717$) and $\text{wage}$ ($r = -0.622$).")
    add_bullet(doc, r"Excluded $\text{size}_{i,t-1}$ ($\ln$ real GSDP): ", r"Shares $\text{GSDP}_{i,t}$ with the left-hand denominator $\text{Investment}/\text{GSDP}$. Scaling CMIE in constant rupees per person eliminates $\text{size}$ ($p_{\text{wild}} = 0.540$ vs. $-7.80$ baseline), proving ratio-denominator bias ($r = +0.725$ with $\text{credit}$).")
    add_p(doc, r"Under Core 6, $\text{VIF}_{\text{within}} \in [1.07, 1.14]$ and $\text{VIF}_{\text{between}} \in [1.40, 2.82]$ (all well below $5.0$).")

    # Section 2
    add_h1(doc, "2. Econometric Strategy: Both Final Models From Scratch")
    add_p(
        doc,
        r"Panel observations $(i, t)$ combine within-state temporal fluctuations with between-state cross-sectional levels. "
        r"Pooled OLS mixes time-invariant geography ($\alpha_i$) and nationwide shocks ($\gamma_t$) with state policy effects. "
        r"We separate both dimensions cleanly across two specifications.",
    )

    add_h2(doc, "2.1 Model 1 (Year-to-Year Dynamics): Two-Way Fixed Effects (TWFE)")
    add_p(
        doc,
        r"Model 1 performs a strict within-state comparison, removing permanent state traits $\alpha_i$ and common annual shocks $\gamma_t$ "
        r"to test whether an above-trend change in $X_{k,i,t-1}$ precedes higher private investment $Y_{i,t}$ in year $t$:",
    )
    add_display_eq(doc, r"Y_{i,t} = \alpha_i + \gamma_t + \sum_{k=1}^{6} \beta_k X_{k,i,t-1} + \varepsilon_{i,t}", "4")
    add_bullet(doc, r"State Fixed Effects ($\alpha_i$): ", "Absorbs all unobserved time-invariant state heterogeneity (coastline, mineral endowments, industrial legacy, baseline wealth).")
    add_bullet(doc, r"Year Fixed Effects ($\gamma_t$): ", r"Absorbs all nationwide shocks in year $t$ (RBI rate cycles, 2008 financial crisis, demonetization, GST, COVID-19).")
    add_bullet(doc, r"Double Demeaning (Within Transformation): ", r"Removing $\alpha_i$ and $\gamma_t$ via alternating projections yields the demeaned regression $\tilde{Y}_{i,t} = \sum_{k=1}^{6} \beta_k \tilde{X}_{k,i,t-1} + \tilde{\varepsilon}_{i,t}$. Because $\alpha_i$ wipes out $\bar{X}_{k,i}$, Model 1 identifies only annual deviations.")

    add_h2(doc, "2.2 Model 2 (Averaged-Out Multi-Year Profile): Mundlak Correlated Random Effects")
    add_p(
        doc,
        r"Traditional Random Effects assumes $\operatorname{Cov}(\alpha_i, \mathbf{X}_{i,t-1}) = \mathbf{0}$, which fails across heterogeneous Indian states. "
        r"Following Mundlak (1978) and Bell & Jones (2015), we model $\alpha_i = \sum_{k=1}^{6} \delta_k \bar{X}_{k,i} + \eta_i$ and split every covariate "
        r"over balanced panels (2005–2022 Factory $n=342$; 2005–2019 CMIE $n=285$; 1995–2022 RBI $n=448$) into two orthogonal parts:",
    )
    add_display_eq(doc, r"\bar{X}_{k,i} = \frac{1}{T} \sum_{t=1}^{T} X_{k,i,t-1}, \qquad X^{\text{within}}_{k,i,t-1} = X_{k,i,t-1} - \bar{X}_{k,i}", "5")
    add_p(doc, r"Substituting both components alongside Year Fixed Effects $\gamma_t$ yields the Within–Between model:")
    add_display_eq(doc, r"Y_{i,t} = \gamma_t + \sum_{k=1}^{6} \beta_{k}^{\text{within}} \left(X_{k,i,t-1} - \bar{X}_{k,i}\right) + \sum_{k=1}^{6} \beta_{k}^{\text{between}} \bar{X}_{k,i} + u_{i,t}", "6")

    add_bullet(doc, r"Equivalence 1 ($\hat{\beta}_k^{\text{within}} = \hat{\beta}_k^{\text{TWFE}}$): ", r"Since $(X_{k,i,t-1} - \bar{X}_{k,i}) \perp \bar{X}_{k,i}$ on balanced panels (Wooldridge, 2019), within slopes equal Model 1 TWFE identically ($\hat{\beta}_{\text{prod}}^{\text{within}} = +1.4398$ on Balanced Factory 2005–22).")
    add_bullet(doc, r"Equivalence 2 ($\hat{\beta}_k^{\text{between}} = \hat{\beta}_k^{\text{19-State OLS}}$): ", r"Between slopes match collapsing all variables to $N = 19$ state means and estimating $\bar{Y}_i = \theta_0 + \sum_{k=1}^{6} \theta_k \bar{X}_{k,i} + \nu_i$ (Factory $R^2 = 0.8345$, $\hat{\beta}_{\text{prod}}^{\text{between}} = +2.4969$, $\hat{\beta}_{\text{growth}}^{\text{between}} = +0.7722$, $\hat{\beta}_{\text{capex}}^{\text{between}} = -0.7373$).")
    add_bullet(doc, r"Inference Advantage Over Standalone 19-Row OLS: ", r"Estimating via Mundlak on all $N \times T$ rows enables state-clustered and Wild Cluster Bootstrap tests on $\beta^{\text{between}}$ instead of naive normal $df = 12$ OLS tests (catching $\text{credit}$: naive OLS $p = 0.035$ vs. Mundlak $p_{\text{wild}} = 0.294$).")

    add_h2(doc, r"2.3 Inference Protocol: Wild Cluster Bootstrap-$t$ ($B = 9{,}999$)")
    add_p(
        doc,
        r"With only $G = 19$ states ($16$ in 1995–2023), asymptotic cluster-robust standard errors over-reject true nulls (Cameron, Gelbach, & Miller, 2008). "
        r"We compute $p_{\text{wild}}$ via the restricted Wild Cluster Bootstrap-$t$ ($B = 9{,}999$ Rademacher draws):",
    )
    add_bullet(doc, r"1. Restricted Fit under $H_0: \beta_j = 0$: ", r"Omit covariate $j$ to obtain null predictions $\hat{f}^{(0)}_{i,t}$ and residuals $\hat{r}^{(0)}_{i,t}$.")
    add_bullet(doc, r"2. Cluster Sign Flips: ", r"Draw $w_i^{(b)} \in \{-1, +1\}$ independently per state $i$ (preserving within-state serial dependence) to generate $Y^{*(b)}_{i,t} = \hat{f}^{(0)}_{i,t} + w_i^{(b)} \hat{r}^{(0)}_{i,t}$.")
    add_bullet(doc, r"3. Empirical Tail Share: ", r"Re-estimate the unrestricted model $B = 9{,}999$ times and evaluate the bootstrap $p$-value (requiring $p_{\text{wild}} < 0.05$):")
    add_display_eq(doc, r"p_{\text{wild}} = \frac{1 + \sum_{b=1}^{B} \mathbf{1}\left(|t^{*(b)}_j| \ge |t^{\text{actual}}_j|\right)}{B + 1}", "7")

    comp_rows = [
        ["Fixed Effects", r"State FE ($\alpha_i$) + Year FE ($\gamma_t$)", r"Year FE ($\gamma_t$) + State Means ($\bar{X}_{k,i}$)"],
        ["Variation Used", r"Annual within-state surprises ($\tilde{X}_{k,i,t-1}$)", r"Both annual within ($X^{\text{within}}_{k,i,t-1}$) & $15\text{–}18$ yr averages ($\bar{X}_{k,i}$)"],
        ["Main Estimates", rf"Only $\text{{prod}}$: $+{f_prod['coef']:.3f}$ ($p_{{\text{{wild}}}} < 0.001$ Factory); $+{c_prod['coef']:.3f}$ ($p = 0.022$ CMIE)", rf"Factory ($R^2 = 0.835$): $\text{{prod}}_b = +{mb_prod['coef']:.3f}$ ($p = 0.007$), $\text{{growth}}_b = +{mb_grw['coef']:.3f}$ ($p = 0.016$), $\text{{capex}}_b = {mb_cap['coef']:.3f}$ ($p = 0.046$)"],
        ["Identification", "Temporal precedence & predictive stability (not RCT causality)", "Long-run equilibrium co-evolution across 19 states"],
    ]
    add_table(doc, ["Dimension", "Model 1: Year-to-Year (TWFE)", "Model 2: Averaged Out (Mundlak CRE)"], comp_rows, [1.35, 2.6, 2.75])

    add_callout(
        doc,
        "Methodological Caveat on Causality",
        r"Because states do not receive policies or productivity shocks through randomized trials or external instruments, neither model claims strict "
        r"experimental causality. Model 1 demonstrates strong temporal precedence ($\text{prod}_{i,t-1}$ and $\text{prod}_{i,t-2}$ consistently precede private "
        r"investment after stripping out fixed state traits, national shocks, linear trends, COVID-19, and $19/19$ state drops), while Model 2 maps equilibrium traits across states.",
    )

    # Section 3: Literature
    add_h1(doc, "3. Supporting Academic Literature")

    add_h2(doc, "3.1 Econometric Foundations")
    add_bullet(doc, "Mundlak, Y. (1978), Econometrica 46(1), 69–85: ", r"Models unobserved unit effects as $\alpha_i = \bar{\mathbf{x}}_i'\boldsymbol{\delta} + \eta_i$, enabling unbiased estimation of between-state averages alongside within slopes.")
    add_bullet(doc, "Bell, A., & Jones, K. (2015), Political Science Research and Methods 3(1), 133–153: ", "Critiques standalone FE for discarding cross-sectional variation and establishes the Within–Between (Mundlak) approach.")
    add_bullet(doc, "Wooldridge, J. M. (2019), Journal of Econometrics 211(1), 131–150: ", "Formalizes algebraic equivalence of Mundlak CRE across balanced and unbalanced panels.")
    add_bullet(doc, "Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008), Review of Economics and Statistics 90(3); MacKinnon, J. G., & Webb, M. D. (2017), Journal of Applied Econometrics 32(2): ", r"Prove asymptotic clustered standard errors over-reject when $G < 30$ and validate Rademacher wild cluster bootstrap-$t$ inference.")

    add_h2(doc, "3.2 Substantive Literature Supporting Significant Variables")
    add_bullet(
        doc,
        r"Factory Productivity ($\text{prod}$) — Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014), Regional Studies 48(6): ",
        "Uses Indian establishment data to document agglomeration economies and the 'Chinitz effect': local incumbent formal supplier networks, "
        "workforce capability, and infrastructure strongly predict subsequent manufacturing entry and expansion.",
    )
    add_bullet(
        doc,
        r"Economic Growth ($\text{growth}$) — Blejer, M. I., & Khan, M. S. (1984), IMF Staff Papers 31(2); Greene, J., & Villanueva, D. (1991), IMF Staff Papers 38(1): ",
        r"Flexible accelerator studies in developing economies showing sustained real growth drives multi-year capital accumulation while fiscal deficits dampen investment "
        r"(aligning with our 5-yr CMIE, 14-yr Factory diff $p = 0.012$, Mundlak $\text{growth}_b$ $p = 0.016$, and cross-state $\text{deficit}$ $r = -0.469, p = 0.043$).",
    )
    add_bullet(
        doc,
        r"Public Capex ($\text{capex}$) — Bahal, G., Raissi, M., & Tulin, V. (2018), World Development 109; Blejer & Khan (1984); Chakraborty (NIPFP): ",
        r"Bahal et al. (2018) use CMIE CapEx data to show public–private capital dynamics operate via long-run structural equilibria rather than 1-year jumps; "
        r"Blejer & Khan (1984) and NIPFP state-finance work explain how mixed capital-outlay composition and compensatory public spending in lagging states generate "
        r"negative cross-state $\text{capex}_b = -0.737$ ($p_{\text{wild}} = 0.046$).",
    )
    add_bullet(
        doc,
        r"Economic Freedom ($\text{EFSI}_{2013}$) — Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013), Academic Foundation: ",
        r"Links stronger rule of law and lighter state regulation to higher capital attraction (consistent with 19-state correlation $r = +0.478, p = 0.039$ on CMIE).",
    )

    add_h1(doc, "4. References")
    refs = [
        "Bahal, G., Raissi, M., & Tulin, V. (2018). Crowding-out or crowding-in? Public and private investment in India. World Development, 109, 323–333.",
        "Bell, A., & Jones, K. (2015). Explaining fixed effects: Random effects modeling of time-series cross-sectional and panel data. Political Science Research and Methods, 3(1), 133–153.",
        "Blejer, M. I., & Khan, M. S. (1984). Government policy and private investment in developing countries. IMF Staff Papers, 31(2), 379–403.",
        "Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. Review of Economics and Statistics, 90(3), 414–427.",
        "Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013). Economic Freedom of the States of India 2013. New Delhi: Academic Foundation.",
        "Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014). Spatial determinants of entrepreneurship in India. Regional Studies, 48(6), 1071–1089.",
        "Greene, J., & Villanueva, D. (1991). Private investment in developing countries: An empirical analysis. IMF Staff Papers, 38(1), 33–58.",
        "MacKinnon, J. G., & Webb, M. D. (2017). Wild bootstrap inference for wildly different cluster sizes. Journal of Applied Econometrics, 32(2), 233–254.",
        "Mundlak, Y. (1978). On the pooling of time series and cross section data. Econometrica, 46(1), 69–85.",
        "Wooldridge, J. M. (2019). Correlated random effects models with unbalanced panels. Journal of Econometrics, 211(1), 131–150.",
    ]
    for rtxt in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(3.5)
        append_rich_text(p, rtxt, font_size=9.8, color=DARK)

    doc.save(OUT_DOCX)
    print(f"Saved native-OMML Word report to {OUT_DOCX}")


if __name__ == "__main__":
    build()
