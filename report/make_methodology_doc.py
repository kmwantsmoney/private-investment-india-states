"""Build report/Methodology.docx from verified project parameters and results/*.csv.

Covers both final econometric models (Year-to-Year TWFE and Averaged-Out Mundlak
Between-Within) from first principles, wild cluster bootstrap inference, Core 6
variable selection/collinearity checks, identification caveats, and supporting literature.

Run from the project root:
    python report/make_methodology_doc.py
"""
from __future__ import annotations

import os
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT_DOCX = os.path.join(ROOT, "report", "Methodology.docx")

# Verify numerical claims against generated CSVs
ref_vif = pd.read_csv(os.path.join(RES, "refined_vif.csv"))
ref_res = pd.read_csv(os.path.join(RES, "refined_results.csv"))
ref_mun = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))
long_res = pd.read_csv(os.path.join(RES, "long_1995_2023_results.csv"))
exp_med = pd.read_csv(os.path.join(RES, "exp_medium_long_run.csv"))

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
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(13.5)
    r.font.bold = True
    r.font.color.rgb = NAVY
    p._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="{BORDER_HEX}"/></w:pBdr>'
    ))


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11.3)
    r.font.bold = True
    r.font.color.rgb = NAVY


def add_p(doc: Document, text: str, bold_prefix: str | None = None, space_after: float = 5.0):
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


def add_eq(doc: Document, eq_text: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.cell(0, 0)
    set_cell_bg(c, ALT_BG)
    set_cell_margins(c, top=80, bottom=80, left=140, right=140)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(eq_text)
    r.font.name = "Cambria Math"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = NAVY
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def add_bullet(doc: Document, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.13
    rp = p.add_run(bold_prefix)
    rp.font.name = "Calibri"
    rp.font.size = Pt(10.2)
    rp.font.bold = True
    rp.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK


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
    rt = p.add_run(title + "\n")
    rt.font.name = "Calibri"
    rt.font.size = Pt(10.6)
    rt.font.bold = True
    rt.font.color.rgb = NAVY
    rb = p.add_run(body)
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.1)
    rb.font.color.rgb = DARK
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float]):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_borders(tbl)
    for j, htxt in enumerate(headers):
        c = tbl.cell(0, j)
        set_cell_bg(c, HEADER_BG)
        set_cell_margins(c, top=75, bottom=75, left=85, right=85)
        r = c.paragraphs[0].add_run(htxt)
        r.font.name = "Calibri"
        r.font.size = Pt(9.2)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, rdata in enumerate(rows):
        for j, val in enumerate(rdata):
            c = tbl.cell(i + 1, j)
            if i % 2 == 1:
                set_cell_bg(c, ALT_BG)
            set_cell_margins(c, top=60, bottom=60, left=85, right=85)
            r = c.paragraphs[0].add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.0)
            r.font.color.rgb = DARK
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
    rt = pt.add_run("Research Methodology & Supporting Literature")
    rt.font.name = "Calibri"
    rt.font.size = Pt(19.5)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    ps = doc.add_paragraph()
    ps.paragraph_format.space_after = Pt(8)
    rs = ps.add_run(
        "From-Scratch Guide to Year-to-Year Two-Way Fixed Effects (TWFE), Averaged-Out Mundlak Between-Within Models, "
        "Wild Cluster Bootstrap Inference, and Academic Foundations"
    )
    rs.font.name = "Calibri"
    rs.font.size = Pt(11.0)
    rs.font.color.rgb = MUTED

    # Section 1
    add_h1(doc, "1. Data Architecture, Sample Scope & Core 6 Variable Design")
    add_p(
        doc,
        "We analyze an annual panel of 19 major Indian states covering 2005-2023 (primary outcome) and 2005-2019 (secondary validation), "
        "plus a historical 16-state undivided benchmark spanning 1995-2023 (n = 463; excluding Chhattisgarh, Jharkhand, and Uttarakhand "
        "created in 2000). Across all 2004-2014 overlap years between RBI's older HSIS (2015-16) and 2024-25 statistical tables, stitched "
        "series match at Pearson r = 1.000000.",
    )
    add_bullet(
        doc,
        "Primary Dependent Variable — RBI Factory Capital Formation (factory, 2005-2023, n = 360): ",
        "Gross Fixed Capital Formation (GFCF) in registered factories (RBI Table 130 / Annual Survey of Industries) as a percentage of nominal GSDP. "
        "Avoids lumpy single-year completion distortions and lifts within-state R2 to 0.104 (total R2 = 0.698).",
    )
    add_bullet(
        doc,
        "Secondary Dependent Variable — CMIE Completed Private Projects (invest, 2005-2019, n = 285): ",
        "Aggregate value of private sector projects completed per state-year (% of GSDP), serving as a cross-sector check.",
    )

    var_rows = [
        ["prod", "log(Factory NVA / Persons Engaged) — RBI Tables 123 & 127", "Formal industrial productivity, profitability & agglomeration"],
        ["growth", "Real GSDP annual growth rate (%) — RBI Table 22 / HSIS", "Flexible accelerator / regional demand expansion"],
        ["capex", "State govt. capital outlay (% of GSDP) — RBI Table 174", "Public infrastructure crowding-in vs. fiscal substitution"],
        ["deficit", "State gross fiscal deficit (% of GSDP) — RBI Table 164", "Fiscal discipline vs. crowding-out borrowing pressure"],
        ["credit", "Commercial bank credit (% of GSDP) — RBI Table 156", "Regional financial depth & credit supply"],
        ["power", "log(Electricity per person) — RBI Table 138 (AP/TS weighted)", "Physical energy infrastructure availability"],
    ]
    add_table(doc, ["Core 6 Predictor (t-1)", "Exact Construction & RBI Source", "Economic Channel"], var_rows, [1.2, 2.75, 2.75])

    add_h2(doc, "1.1 Multicollinearity & Denominator Audit (Why Three Baseline Variables Were Removed)")
    add_p(
        doc,
        "We screened Variance Inflation Factors (VIF_j = 1 / (1 - R_j^2)) both within states (over time) and between states (cross-state means):",
    )
    add_bullet(doc, "Removed wage (log factory pay/person): ", "Correlates at r = +0.832 with prod across states, inflating prod's between-state VIF to 8.072 (wage VIF = 5.976) and flipping Mundlak's between-state prod slope negative (-0.367).")
    add_bullet(doc, "Removed road (log state road density): ", "Discontinues after 2019-20, has 14 single-year reclassification spikes >30%, and correlates negatively with prod (r = -0.717) and wage (r = -0.622).")
    add_bullet(doc, "Removed size (log real GSDP): ", "Shares the GSDP denominator with Investment / GSDP. Measuring CMIE in real Rs per person eliminated size completely (p_wild = 0.540 vs. -7.80 baseline), proving the effect was mechanical ratio math.")
    add_p(doc, "After pruning to Core 6, within-state VIFs fall to 1.07-1.14 and between-state VIFs fall to 1.40-2.82.")

    # Section 2
    add_h1(doc, "2. Econometric Framework: Both Final Models From Scratch")
    add_p(
        doc,
        "Panel data with N = 19 states over T = 15-18 years contains two distinct sources of information: (i) year-to-year swings within "
        "each state over time, and (ii) long-run average differences across states. Running a naive pooled OLS mixes permanent state geography "
        "(coastlines, legacy industrial belts) and national macro shocks (2008 crisis, RBI rate hikes, COVID-19) with state policies. "
        "We therefore deploy two complementary models.",
    )

    add_h2(doc, "2.1 Model 1 (Year-to-Year Dynamics): Two-Way Fixed Effects (TWFE) with 1-Year Lags")
    add_p(
        doc,
        "Plain intuition: Model 1 conducts a strict 'state vs. itself' experiment. It strips out permanent traits of every state and "
        "nationwide shocks hitting all states together, then asks whether a state beating its own trend in predictor X this year (t-1) "
        "receives higher private investment next year (t).",
    )
    add_eq(doc, "Y_{i,t}  =  alpha_i  +  gamma_t  +  Sum_{k=1..6} beta_k * X_{k,i,t-1}  +  eps_{i,t}")
    add_bullet(doc, "State Fixed Effects (alpha_i): ", "One dummy intercept per state; removes every time-invariant state characteristic (geography, ports, baseline industrialization).")
    add_bullet(doc, "Year Fixed Effects (gamma_t): ", "One dummy intercept per year; removes every national macro shock shared across India in year t (RBI interest rate cycles, global recessions, GST, COVID-19).")
    add_bullet(doc, "Lagged Predetermined Predictors (X_{k,i,t-1}): ", "Measured at t-1 to rule out contemporaneous reverse feedback within the same fiscal year.")
    add_bullet(doc, "Estimation Mechanics (Double Demeaning): ", "fixest::feols removes alpha_i and gamma_t via alternating projections (subtracting state means and year means), estimating beta_k purely on within-state annual surprises. Consequently, Model 1 intentionally discards slow cross-state level differences.")

    add_h2(doc, "2.2 Model 2 (Averaged-Out Multi-Year Profile): Mundlak Correlated Random Effects (Between-Within)")
    add_p(
        doc,
        "Why Model 2 is needed: Because Model 1 subtracts state averages alpha_i, it throws away all long-run differences across states "
        "(e.g., why Gujarat averages ~3-4% investment while Bihar averages ~1%). Dropping alpha_i for standard Random Effects fails because "
        "standard RE assumes state averages are uncorrelated with omitted state geography. Mundlak (1978) and Bell & Jones (2015) bridge "
        "this divide by decomposing every predictor into its multi-year state mean and its annual deviation.",
    )
    add_p(doc, "For each predictor k in a balanced panel (2005-2022 Factory, n=342; 2005-2019 CMIE, n=285; 1995-2022 RBI, n=448), define:")
    add_eq(doc, "Between (state mean):  Xbar_{k,i} = (1/T) * Sum_t X_{k,i,t-1}     |     Within (annual jump):  X^w_{k,i,t-1} = X_{k,i,t-1} - Xbar_{k,i}")
    add_p(doc, "Entering both orthogonal components alongside Year Fixed Effects (gamma_t) yields the Mundlak specification:")
    add_eq(doc, "Y_{i,t}  =  gamma_t  +  Sum_k beta_k^{within} * (X_{k,i,t-1} - Xbar_{k,i})  +  Sum_k beta_k^{between} * Xbar_{k,i}  +  u_{i,t}")

    add_bullet(doc, "Algebraic Equivalence 1 (Within == TWFE): ", "On balanced panels (Wooldridge, 2019), beta^{within} matches Model 1's TWFE coefficients identically (verified automatically in code/06_refined_model.R via stopifnot).",)
    add_bullet(doc, "Algebraic Equivalence 2 (Between == 19-State OLS): ", "Simultaneously, beta^{between} equals the exact multiple OLS slopes obtained by collapsing all data to 19 state averages (lm(mean_Y ~ mean_Core6)): Factory prod_b = +2.497, growth_b = +0.772, capex_b = -0.737 (R2 = 0.835).",)
    add_bullet(doc, "Why Estimate via Mundlak Instead of Standalone 19-Row OLS: ", "Estimating on all N*T rows keeps exact between slopes while enabling state-clustered + 9,999-draw Wild Cluster Bootstrap testing — avoiding fragile normal df = 12 p-values on 19 rows (catching credit, which looks significant in naive OLS at 0.035 but fails wild bootstrap at 0.294). Companion 19-state correlations check non-core indicators like EFSI 2013.",)

    add_h2(doc, "2.3 Inference Protocol: State Clustering & 9,999-Draw Wild Cluster Bootstrap")
    add_p(
        doc,
        "State-year errors are correlated within states across time, requiring clustering by state. However, with only G = 19 states (16 in the "
        "1995-2023 panel), asymptotic cluster-robust standard errors over-reject true nulls (Cameron, Gelbach, & Miller, 2008). Every result "
        "therefore uses the restricted Wild Cluster Bootstrap-t (B = 9,999 Rademacher draws):",
    )
    add_bullet(doc, "Step 1 (Impose Null): ", "To test variable j (H0: beta_j = 0), estimate the demeaned regression omitting variable j to extract null fits f0 and null residuals r0.")
    add_bullet(doc, "Step 2 (Cluster Sign Flips): ", "Draw one weight w_i in {-1, +1} per state i (keeping all years within a state tied together) and form Y* = f0 + w_i * r0.")
    add_bullet(doc, "Step 3 (Empirical Tail Share): ", "Re-estimate the unrestricted model 9,999 times and compute p_wild = (1 + count(|t*_b| >= |t_actual|)) / 10000. Only p_wild < 0.05 passes.")

    comp_rows = [
        ["Fixed Effects", "State FE + Year FE", "Year FE + 6 State Averages (Mundlak _b)"],
        ["Variation Identified", "Annual within-state deviations from trend", "Both annual within (_w) and 15-18 yr cross-state levels (_b)"],
        ["Core Headline Findings", f"Only prod passes: +{f_prod['coef']:.3f} (p_wild<0.001 Factory), +{c_prod['coef']:.3f} (p=0.022 CMIE)", f"Factory (R2=0.835): prod_b=+{mb_prod['coef']:.3f} (p=0.007), growth_b=+{mb_grw['coef']:.3f} (p=0.016), capex_b={mb_cap['coef']:.3f} (p=0.046)"],
        ["Identification Scope", "Strong temporal precedence & predictive stability (not RCT causality)", "Long-run equilibrium co-evolution across 19 states"],
    ]
    add_table(doc, ["Feature", "Model 1: Year-to-Year (TWFE)", "Model 2: Averaged Out (Mundlak CRE)"], comp_rows, [1.45, 2.55, 2.7])

    add_callout(
        doc,
        "Important Methodological Caveat on Causality",
        "Because Indian states do not receive policies or productivity shocks through randomized trials or external instruments, neither model "
        "claims strict textbook experimental causality. Model 1 demonstrates robust temporal precedence and conditional predictability — "
        "formal factory productivity (prod) reliably precedes higher private investment after removing fixed state traits, national business "
        "cycles, time trends, COVID-19, and all 19 single-state leave-one-out drops — while Model 2 maps equilibrium traits shared by high-investing states.",
    )

    # Section 3: Literature
    add_h1(doc, "3. Supporting Academic Literature")

    add_h2(doc, "3.1 Methodological Literature")
    add_bullet(doc, "Mundlak, Y. (1978), Econometrica 46(1): ", "Introduces the Correlated Random Effects formulation modeling unobserved unit heterogeneity as a linear function of covariate means, enabling unbiased estimation of between-state relationships.")
    add_bullet(doc, "Bell, A., & Jones, K. (2015), Political Science Research and Methods 3(1): ", "Shows why standard FE alone discards valuable cross-sectional variation and establishes the Within-Between (REWB / Mundlak) specification as recovering identical within parameters plus long-run between effects.")
    add_bullet(doc, "Wooldridge, J. M. (2019), Journal of Econometrics 211(1): ", "Formalizes Mundlak algebraic equivalence under balanced vs. unbalanced panels — directly supporting our balanced subpanel restriction in Model 2.")
    add_bullet(doc, "Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008), Review of Economics and Statistics 90(3); MacKinnon, J. G., & Webb, M. D. (2017), Journal of Applied Econometrics 32(2): ", "Demonstrate severe asymptotic over-rejection when cluster count G is small (e.g., G = 19 states) and establish the Rademacher wild cluster bootstrap-t used throughout this study.")

    add_h2(doc, "3.2 Empirical & Theoretical Literature Supporting Significant Variables")
    add_bullet(
        doc,
        "Factory Productivity (prod) — Agglomeration & Input-Output Linkages (Ghani, Kerr, & O'Connell, 2014, Regional Studies 48(6)): ",
        "Demonstrates that incumbent formal manufacturing ecosystems, local supplier linkages ('Chinitz effect'), workforce capability, and "
        "physical infrastructure strongly predict new manufacturing entry and capital expansion across Indian districts — explaining why rising "
        "formal factory NVA per capita precedes immediate brownfield/cluster investment.",
    )
    add_bullet(
        doc,
        "Sustained Economic Growth (growth) — Flexible Accelerator Model (Blejer & Khan, 1984, IMF Staff Papers 31(2); Greene & Villanueva, 1991, IMF Staff Papers 38(1)): ",
        "In developing countries, desired capital adjusts gradually toward expanding aggregate demand (real output growth) over multi-year horizons — "
        "explaining why annual growth is noisy in 1-year FE yet emerges powerfully across 5-year CMIE blocks (p = 0.037), 14-year state trajectories "
        "(p = 0.012), and 19-state Mundlak averages (p = 0.016; 1995-2022 p = 0.038).",
    )
    add_bullet(
        doc,
        "Government Capex & Fiscal Deficits — Crowding-In vs. Compensatory Spending (Bahal, Raissi, & Tulin, 2018, World Development; Blejer & Khan, 1984; Chakraborty / NIPFP): ",
        "Bahal et al. (2018) use CMIE CapEx data to show that Indian public-private capital relationships operate over long-run structural horizons "
        "and reform regimes rather than instantaneous 1-year shocks. Blejer & Khan (1984) and sub-national NIPFP research emphasize capital outlay "
        "composition (mixed non-infrastructure/social outlays vs. targeted industrial infrastructure) and compensatory budget spending in capital-scarce "
        "states — explaining why short-run capex is flat while cross-state capex_b is negative (-0.737, p = 0.046), and why lower deficits align with higher Factory GFCF (r = -0.469, p = 0.043).",
    )
    add_bullet(
        doc,
        "Economic Freedom (EFSI 2013) — Institutional Governance Across Indian States (Debroy, Bhandari, & Aiyar, 2013): ",
        "Documents that states with lighter regulatory burdens, stronger rule of law, and market-friendly rules achieve stronger private capital "
        "attraction across states (consistent with our 19-state correlation EFSI r = +0.478, p = 0.039 CMIE).",
    )

    add_h1(doc, "4. References")
    refs = [
        "Bahal, G., Raissi, M., & Tulin, V. (2018). Crowding-out or crowding-in? Public and private investment in India. World Development, 109, 323-333.",
        "Bell, A., & Jones, K. (2015). Explaining fixed effects: Random effects modeling of time-series cross-sectional and panel data. Political Science Research and Methods, 3(1), 133-153.",
        "Blejer, M. I., & Khan, M. S. (1984). Government policy and private investment in developing countries. IMF Staff Papers, 31(2), 379-403.",
        "Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. Review of Economics and Statistics, 90(3), 414-427.",
        "Debroy, B., Bhandari, L., & Aiyar, S. S. A. (2013). Economic Freedom of the States of India 2013. New Delhi: Academic Foundation.",
        "Ghani, E., Kerr, W. R., & O'Connell, S. D. (2014). Spatial determinants of entrepreneurship in India. Regional Studies, 48(6), 1071-1089.",
        "Greene, J., & Villanueva, D. (1991). Private investment in developing countries: An empirical analysis. IMF Staff Papers, 38(1), 33-58.",
        "MacKinnon, J. G., & Webb, M. D. (2017). Wild bootstrap inference for wildly different cluster sizes. Journal of Applied Econometrics, 32(2), 233-254.",
        "Mundlak, Y. (1978). On the pooling of time series and cross section data. Econometrica, 46(1), 69-85.",
        "Wooldridge, J. M. (2019). Correlated random effects models with unbalanced panels. Journal of Econometrics, 211(1), 131-150.",
    ]
    for rtxt in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(3.5)
        r = p.add_run(rtxt)
        r.font.name = "Calibri"
        r.font.size = Pt(9.8)
        r.font.color.rgb = DARK

    doc.save(OUT_DOCX)
    print(f"Saved methodology Word report to {OUT_DOCX}")


if __name__ == "__main__":
    build()
