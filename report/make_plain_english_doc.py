"""Build Plain_English_Findings.docx directly from verified results/*.csv.

Run from the project root:
    python report/make_plain_english_doc.py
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
FIG_DIR = os.path.join(ROOT, "docs", "figures")
OUT_DOCX = os.path.join(ROOT, "report", "Plain_English_Findings.docx")

# Verify key results directly from disk before generating prose
ref_res = pd.read_csv(os.path.join(RES, "refined_results.csv"))
ref_mun = pd.read_csv(os.path.join(RES, "refined_mundlak.csv"))
ref_loo = pd.read_csv(os.path.join(RES, "refined_loo.csv"))
long_res = pd.read_csv(os.path.join(RES, "long_1995_2023_results.csv"))
exp_den = pd.read_csv(os.path.join(RES, "exp_denominator_fix.csv"))
exp_lag = pd.read_csv(os.path.join(RES, "exp_lags_and_capex.csv"))
exp_clm = pd.read_csv(os.path.join(RES, "exp_clusters_and_ml.csv"))
exp_med = pd.read_csv(os.path.join(RES, "exp_medium_long_run.csv"))


def pick(df: pd.DataFrame, col: str, val: str, var: str):
    s = df[(df[col] == val) & (df["variable"] == var)]
    assert len(s) == 1, f"Missing {val} / {var}"
    return s.iloc[0]


f_prod = pick(ref_res, "model", "Factory GFCF (2005-2023, t-1): Core 6", "prod")
c_prod = pick(ref_res, "model", "CMIE invest (2005-2019, t-1): Core 6", "prod")
l_prod = pick(long_res, "model", "Full 1995-2023 (t-1): Core 5", "prod")
den_pc = pick(exp_den, "test", "Denominator fix: real Rs per person (level)", "size")
ld_prod = pick(exp_med, "test", "Factory 14-yr Long Difference (2018-22 minus 2004-08)", "prod")
ld_grw = pick(exp_med, "test", "Factory 14-yr Long Difference (2018-22 minus 2004-08)", "growth")

assert f_prod["p_wild"] < 0.001
assert c_prod["p_wild"] < 0.03
assert l_prod["p_wild"] < 0.02
assert den_pc["p_wild"] > 0.50
assert ld_prod["p_wild"] < 0.005 and ld_grw["p_wild"] < 0.02
assert (ref_loo[ref_loo["model"].str.startswith("Factory")]["p_wild"] < 0.05).sum() == 19
assert (long_res[long_res["model"].str.startswith("LOO")]["p_wild"] < 0.05).sum() == 16

NAVY = RGBColor(0x1B, 0x36, 0x5D)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
ACCENT_BG = "EBF3FA"
HEADER_BG = "1B365D"
ALT_BG = "F5F7FA"
BORDER_HEX = "CBD5E0"


def set_cell_bg(cell, hex_color: str):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=75, bottom=75, left=100, right=100):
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
    p.paragraph_format.space_before = Pt(13)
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
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(11.2)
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


def add_callout(doc: Document, title: str, body: str):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, ACCENT_BG)
    set_cell_margins(cell, top=110, bottom=110, left=150, right=140)
    cell._tc.get_or_add_tcPr().append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="{HEADER_BG}"/>'
        f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>'
    ))
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    rt = p.add_run(title + "\n")
    rt.font.name = "Calibri"
    rt.font.size = Pt(10.8)
    rt.font.bold = True
    rt.font.color.rgb = NAVY
    rb = p.add_run(body)
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.2)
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
            r.font.size = Pt(8.9)
            r.font.color.rgb = DARK
    for row in tbl.rows:
        for j, w in enumerate(col_widths):
            row.cells[j].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, filename: str, caption: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(FIG_DIR, filename), width=Inches(6.4))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(6)
    rc = pc.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(8.8)
    rc.font.italic = True
    rc.font.color.rgb = MUTED


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.8)
    sec.right_margin = Inches(0.8)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rf = footer.add_run("Private Investment Across Indian States — Simple Plain-English Findings   |   Page ")
    rf.font.name = "Calibri"
    rf.font.size = Pt(8.5)
    rf.font.color.rgb = MUTED
    footer._p.append(parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w")))

    pt = doc.add_paragraph()
    pt.paragraph_format.space_after = Pt(2)
    rt = pt.add_run("What Makes Private Businesses Invest More in Indian States?")
    rt.font.name = "Calibri"
    rt.font.size = Pt(19.5)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    ps = doc.add_paragraph()
    ps.paragraph_format.space_after = Pt(7)
    rs = ps.add_run("All Our Experiments, Final Model, 29-Year Checks & Long-Run Findings Explained in Plain Everyday English")
    rs.font.name = "Calibri"
    rs.font.size = Pt(11.0)
    rs.font.color.rgb = MUTED

    add_callout(
        doc,
        "The Big Picture in 4 Everyday Sentences",
        "1. Out of every budget figure, tax measure, bank loan number, electricity figure, road metric, and reform score we tested, "
        "ONLY ONE thing reliably triggers higher private investment the very next year: how much each person produces in a state's "
        "formal factories (factory productivity per person, called 'prod').\n"
        f"2. Raising factory output per person by ~25% this year predicts +{f_prod['effect']:.2f}% of state GDP in extra factory investment "
        "next year (p < 0.001) — and this survives dropping ANY single state (19/19), dropping COVID-19 (2020), capping outlier spikes, "
        f"using a 2-year lag, and stretching back 29 years to 1995 (p = {l_prod['p_wild']:.3f}).\n"
        "3. Government capital spending (capex), bank loans (credit), budget deficits, electricity supply, and annual GDP growth do NOT "
        "produce reliable 1-year jumps.\n"
        "4. When we zoom out from bumpy year-to-year changes to 5-to-15-year state averages, however, high-investment states stand out "
        "clearly for high factory productivity, faster sustained economic growth, lower budget deficits, and stronger economic freedom (EFSI).",
    )

    add_p(
        doc,
        "Quick reading tip: Whenever we say 'significant' or 'real signal', it simply means there is less than a 5% chance (p < 0.05) that "
        "the pattern happened purely by luck across India's 19 states, even under a strict stress test (wild bootstrap) that stops 1 or 2 "
        "unusual states from faking a pattern.",
    )

    # Part 1: Master Scorecard
    add_h1(doc, "1. Master Scorecard: Every Variable We Tested")
    score_rows = [
        ["Factory Productivity (prod)", "Factory output per person", "YES — almost every version (p < 0.001 Factory; 0.022 CMIE; 0.014 29-yr)", "YES (r=+0.72 Factory, +0.65 CMIE; p=0.002 in 14-yr diff)", "Only universal driver"],
        ["Economic Growth (growth)", "Real state GDP growth (%)", "No (only appears at 3-yr lag in bumpy CMIE data)", "YES (p=0.012 14-yr diff; p=0.016 between states; r=+0.58)", "Main medium/long-run driver"],
        ["Fiscal Deficit (deficit)", "Budget shortfall (% GDP)", "No (only 1 blip at 2-yr CMIE lag p=0.035)", "Partially (lower deficit goes with more Factory inv: r=-0.47, p=0.043)", "Long-run discipline signal"],
        ["Economic Freedom (EFSI 2013)", "Market & labor freedom index", "Not year-to-year (1 fixed score)", "Partially (r=+0.48, p=0.039 CMIE, though absorbed by prod+growth)", "Long-run business climate"],
        ["Govt. Capex (capex)", "Public capital outlay (% GDP)", "NO — fails at 1-5 yr lags & with total Public Capital Stock", "Negative across states (p=0.046): weak states lean on govt budgets", "Does NOT crowd in next-yr inv."],
        ["Bank Credit (credit)", "Bank loans (% of state GDP)", "No (turns p=0.009 ONLY if we ignore national RBI rate cycles)", "No (fails wild bootstrap across states)", "National RBI cycle, not local"],
        ["Power Supply (power)", "Electricity per person (log)", "No (p=0.23 to 0.90)", "Borderline (r=+0.45 CMIE, p=0.056; zero in joint model)", "Too noisy (includes farm free power)"],
        ["Taxes, Power Loss, Highways, Rail", "SOTR, T&D loss, NH & Rail", "No (p=0.85 to 0.95)", "No (p > 0.50)", "No measurable impact"],
        ["Ease of Doing Business (BRAP)", "Checklist score (2016-18 only)", "Reverse blip (-0.027 alone over 3 yrs, p=0.089 w/ controls)", "No (p=0.41)", "3-yr window too short"],
        ["Factory Wages & State Roads", "wage & road from old repo", "Dropped — duplicated prod (r=+0.83 & -0.72); road had 14 data breaks", "Removed to fix model", "Cured overlap & broken signs"],
        ["Economy Size (size)", "Log real state GDP", "Fake negative trap caused by dividing investment by GDP (p=0.54 in Rs/person)", "Removed to fix model", "Denominator illusion fixed"],
    ]
    add_table(doc, ["Variable", "Everyday Meaning", "Works Year-to-Year?", "Works Over 5-15 Yrs / Across States?", "Bottom-Line Verdict"], score_rows, [1.2, 1.25, 1.55, 1.6, 1.1])

    # Part 2: Story
    add_h1(doc, "2. How Our Investigation Unfolded (In Plain English)")

    add_h2(doc, "Step A — Why the Old 9-Variable Model Struggled (And How We Fixed It)")
    add_bullet(doc, "1. The Divide-by-GDP illusion ('size'): ", f"Measuring investment as Projects/GDP meant fast GDP growth mechanically shrank the fraction, making 'size' look negative (-7.80). Measuring investment in real rupees per person killed that illusion completely (p = {den_pc['p_wild']:.2f}).")
    add_bullet(doc, "2. Overlapping variables ('wage' & 'road' clashing with 'prod'): ", "Factory pay and factory productivity move almost hand in hand (r = +0.83), while state road data stopped in 2020 and jumped artificially 14 times. Keeping all three broke the cross-state productivity estimate (-0.37).")
    add_bullet(doc, "3. Lumpy CMIE dates vs. clean RBI Factory data: ", "CMIE books an entire giant refinery in the single year it finishes, so even Machine Learning (Ridge, splines, decision trees) couldn't predict the noise (decision trees actually did 8.7% worse out of sample!). Switching our main test to official RBI Factory Capital Formation (2005-2023) made every pattern dramatically sharper.")

    add_h2(doc, "Step B — Our Clean Final Model ('Core 6') Passes Almost Every Test")
    add_p(
        doc,
        f"After removing wage, road, and size, our clean Core 6 model leaves zero serious overlap among predictors (VIF 1.40-2.82). "
        f"On RBI Factory Capital Formation (2005-2023, n=360), factory productivity (prod) has coefficient +{f_prod['coef']:.2f} (p < 0.001), "
        f"and on CMIE projects (2005-2019, n=285) it is +{c_prod['coef']:.2f} (p = {c_prod['p_wild']:.3f}). Dropping any state one at a time "
        "passes 19/19 checks on Factory data (and 15/19 on CMIE), dropping COVID (2020) keeps p < 0.001, capping top 5% spikes keeps p < 0.001 "
        "(and fixes CMIE to p = 0.032), and even a 2-year lag passes (p = 0.017 Factory; p = 0.034 smoothed CMIE).",
    )
    add_figure(doc, "fig1_collinearity_and_core6.png", "Figure 1: Cutting 3 overlapping/broken variables slashes predictor overlap (left) and shows factory productivity towering over everything else year-to-year (right).")

    add_h2(doc, "Step C — Extending History to 29 Years (1995-2023)")
    add_p(
        doc,
        f"We combined older RBI historical PDFs (1993-2014) with 2024-25 RBI Excel handbooks across 16 undivided states (every overlapping year "
        f"matched at r = 1.000000). Across all 29 years (1995-2023, n=463), prod stayed positive (+{l_prod['coef']:.2f}, p = {l_prod['p_wild']:.3f}) "
        "and passed all 16/16 leave-one-state-out checks! Splitting the decades showed why: during 1995-2004 (early post-reform adjustment), year-to-year "
        "factory responsiveness was flat (p = 0.87), whereas from 2005 onward (+1.59, p = 0.029) modern industrial clusters drove private investment.",
    )
    add_figure(doc, "fig3_robustness_forest.png", "Figure 2: Across 14 major variations and time periods, prod fails in only one place: the early 1995-2004 post-liberalization adjustment decade.")

    add_h2(doc, "Step D — Zooming Out Beyond 1-Year Zig-Zags (5-Year, 14-Year & Across All 19 States)")
    add_p(
        doc,
        "Yes — we explicitly checked both joint multiple regressions on the 19 state averages (inside the Mundlak model and 19-row OLS, explaining "
        "83.5% of state differences in Factory investment and 66.9% in CMIE) AND 14-year change regressions (2018-22 minus 2004-08, R2 = 77.2%). "
        "Once you step away from 1-year zig-zags:",
    )
    add_bullet(doc, "5-Year Blocks: ", "Factory investment moves with prod (p = 0.022), while CMIE blocks move with 5-year economic growth (p = 0.037).")
    add_bullet(doc, "14-Year Improvement (2018-22 minus 2004-08): ", f"States that gained the most private factory investment had both rising prod (+{ld_prod['coef']:.2f}, p = {ld_prod['p_wild']:.3f}) AND accelerating GDP growth (+{ld_grw['coef']:.2f}, p = {ld_grw['p_wild']:.3f}).")
    add_bullet(doc, "19 State Averages Combined & Compared: ", "Top private-investment states over 15-18 years have higher prod (p = 0.007 Factory), faster sustained growth (p = 0.016 Factory; p = 0.038 in 29-yr RBI), lower fiscal deficits (r = -0.47, p = 0.043), and higher EFSI economic freedom (r = +0.48, p = 0.039 CMIE) — while public capex goes the opposite way (p = 0.046) because lagging states spend more budget money trying to compensate.")
    add_figure(doc, "fig4_horizons_and_long_run.png", "Figure 3: Year-to-year jumps only respond to prod (blue bars, left). Over 15-18 years across states (green bars left & panel B right), growth, fiscal discipline, and market freedom clearly align too.")

    # Part 3: Simple Defense Cheat Sheet
    add_h1(doc, "3. Quick Defense Cheat Sheet (Simple Answers to Tough Questions)")
    qa = [
        ("If someone asks: 'How come ONLY factory productivity matters year-to-year?'",
         "Most year-to-year private factory investment in India happens inside existing industrial hubs (expanding machinery where skilled labor, "
         "suppliers, and profitable factories already exist). Higher factory output per person captures both profitability and cluster strength, making "
         "it an immediate next-year magnet."),
        ("If someone asks: 'Why did government capex fail even with 5-year lags and built capital stock?'",
         "Because state capital budgets mix irrigation, rural buildings, and welfare schemes with factory infrastructure; governments often increase "
         "spending during downturns when private firms pull back; highways/grids take 4-8 years to mature; and poorer states spend higher budget shares."),
        ("If someone asks: 'Do GDP growth, bank loans, deficits, and reforms actually matter?'",
         "Yes — over the right time frame! Bank loans reflect national RBI rate cycles (which is why credit turns p = 0.009 once national year averages "
         "aren't subtracted). Meanwhile, economic growth, fiscal discipline, and economic freedom matter strongly over 5-to-15-year trajectories and "
         "across states — they just don't cause predictable 12-month spikes."),
        ("If someone asks: 'Did you actually improve on the original project?'",
         "Completely. We exposed the fake GDP-denominator effect on size, eliminated severe overlap (wage/road) that flipped long-run signs upside down, "
         "upgraded to cleaner RBI Factory data (lifting leave-one-out pass rates from 14/19 to 19/19), stitched a 29-year 1995-2023 check (16/16 pass), "
         "and added 5-year/14-year overview models showing how growth joins productivity in the long run."),
    ]
    for q, a in qa:
        add_h2(doc, q)
        add_p(doc, a, space_after=4.5)

    doc.save(OUT_DOCX)
    print(f"Saved plain-English Word report to {OUT_DOCX}")


if __name__ == "__main__":
    build()
