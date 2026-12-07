# Builds the 31-year unified 16-state RBI panel (1993-94 to 2023-24)
# by stitching RBI Handbook 2015-16 PDF (1993-2004) onto RBI 2024-25 Excel tables (2004-2023).
# Merges Jharkhand->Bihar, Chhattisgarh->Madhya Pradesh, Uttarakhand->Uttar Pradesh, Telangana->Andhra Pradesh.
# Run from project folder: python code/08_long_panel_1995_2023.py
import os, re, subprocess
import openpyxl
import pandas as pd
import numpy as np

RBI_DIR = os.path.join("data", "rbi")
PDF_PATH = os.path.join(RBI_DIR, "HSISF4380E256D3C14C70BE6C18392252F721.pdf")
PDFTOTEXT = "pdftotext" if os.system("where pdftotext >nul 2>&1") == 0 else r"C:\Program Files\Git\mingw64\bin\pdftotext.exe"
DATA_DIR = os.path.join(os.environ.get("USERPROFILE", os.environ.get("HOME", "")), "cmie_data")
os.makedirs(DATA_DIR, exist_ok=True)
OUT_CSV = os.path.join(DATA_DIR, "panel_1993_2023.csv")

MAIN16 = [
    "Andhra Pradesh", "Assam", "Bihar", "Gujarat", "Haryana",
    "Himachal Pradesh", "Karnataka", "Kerala", "Madhya Pradesh",
    "Maharashtra", "Odisha", "Punjab", "Rajasthan", "Tamil Nadu",
    "Uttar Pradesh", "West Bengal",
]
SPLITS = {
    "Andhra Pradesh": ["Andhra Pradesh", "Telangana"],
    "Bihar": ["Bihar", "Jharkhand"],
    "Madhya Pradesh": ["Madhya Pradesh", "Chhattisgarh"],
    "Uttar Pradesh": ["Uttar Pradesh", "Uttarakhand"],
}
ALL_SUB = sorted(set(MAIN16) | {c for v in SPLITS.values() for c in v})

def clean_name(s):
    s = s.replace("&", "and")
    s = re.sub(r"[^A-Za-z ]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^NCT (of )?", "", s)
    if s == "Chattisgarh": s = "Chhattisgarh"
    if s == "Orissa": s = "Odisha"
    if s == "Uttaranchal": s = "Uttarakhand"
    return s

def to_num(s):
    s = str(s).strip().replace(",", "").replace("*", "")
    if s in ("", "-", ".", "..", "NA", "N.A."):
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan

def is_yr(s):
    return bool(re.match(r"^(19|20)\d{2}(\.0)?(-\d{2})?(\s*\(.*\))?$", str(s).strip()))

def get_yr(s):
    return int(str(s).strip()[:4])

def read_rbi_xlsx(num_tbl):
    files = [f for f in os.listdir(RBI_DIR) if re.match(rf"^{num_tbl}T_.*\.XLSX$", f) and "(1)" not in f]
    assert len(files) == 1, files
    wb = openpyxl.load_workbook(os.path.join(RBI_DIR, files[0]), data_only=True)
    rows = []
    for s in wb.sheetnames:
        ws = wb[s]
        head, across = None, None
        for r in ws.iter_rows(values_only=True):
            vals = [str(c).strip() for c in r if c is not None and str(c).strip() != ""]
            if len(vals) < 2:
                continue
            yr_flags = [is_yr(v) for v in vals]
            if sum(yr_flags) >= 4 and all(yr_flags[len(vals) - sum(yr_flags):]):
                head = [get_yr(v) for v in vals if is_yr(v)]
                across = "year"
            elif sum(clean_name(v) in ALL_SUB for v in vals) >= 3:
                head = [clean_name(v) for v in vals[1:]]
                across = "state"
            elif head is not None and len(vals) - 1 == len(head):
                rest = vals[1:]
                if across == "year" and clean_name(vals[0]) in ALL_SUB:
                    st = clean_name(vals[0])
                    for y, v in zip(head, rest):
                        rows.append((st, y, to_num(v)))
                elif across == "state" and is_yr(vals[0]):
                    y = get_yr(vals[0])
                    for st, v in zip(head, rest):
                        if st in ALL_SUB:
                            rows.append((st, y, to_num(v)))
    df = pd.DataFrame(rows, columns=["state", "year", "v"])
    assert not df.duplicated(["state", "year"]).any(), f"dup in xlsx {num_tbl}"
    return df

def pdf_page(pg, mode="-raw"):
    out = subprocess.check_output([PDFTOTEXT, mode, "-f", str(pg), "-l", str(pg), PDF_PATH, "-"],
                                  text=True, encoding="utf-8", errors="replace")
    return out.splitlines()

def read_pdf_rowwise(pages, must_contain=None):
    rows = []
    for pg in pages:
        lines = pdf_page(pg, "-raw")
        if must_contain:
            assert must_contain in "\n".join(lines), f"missing {must_contain} on pg {pg}"
        years_hdr = None
        for idx, line in enumerate(lines):
            toks = re.sub(r"\((RE|BE|P|Q|A)\)", "", line).strip().split()
            yr_toks = [get_yr(t) for t in toks if re.match(r"^(19|20)\d{2}(-\d{2})?$", t)]
            if len(yr_toks) >= 4:
                for nxt in lines[idx + 1:idx + 4]:
                    nt = nxt.strip()
                    if nt in ("(RE)", "(BE)", "(P)", "(Q)", "(A)"):
                        continue
                    if re.match(r"^(19|20)\d{2}(-\d{2})?$", nt):
                        yr_toks.append(get_yr(nt))
                    else:
                        break
                years_hdr = yr_toks
                break
        assert years_hdr is not None, f"no year header on pg {pg}"
        for line in lines:
            w = line.strip().split()
            if len(w) <= len(years_hdr):
                continue
            k = len(w) - len(years_hdr)
            st = clean_name(" ".join(w[:k]))
            if st in ALL_SUB:
                for y, val in zip(years_hdr, w[k:]):
                    rows.append((st, y, to_num(val)))
    return pd.DataFrame(rows, columns=["state", "year", "v"]).drop_duplicates(["state", "year"])

def read_pdf_colwise(pages, expected_states_per_page):
    rows = []
    for pg, st_list in zip(pages, expected_states_per_page):
        out = pdf_page(pg, "-table")
        col_starts, col_ends = [[] for _ in st_list], [[] for _ in st_list]
        for line in out:
            m = re.match(r"^\s*((?:19|20)\d{2}-\d{2})\s+", line)
            if not m:
                continue
            matches = list(re.finditer(r"[-+]?\d[\d.,]*|\.|-(?!\d)", line[m.end():]))
            if len(matches) == len(st_list):
                for i, mt in enumerate(matches):
                    col_starts[i].append(m.end() + mt.start())
                    col_ends[i].append(m.end() + mt.end())
        assert all(col_starts), f"Could not calibrate columns on page {pg}"
        mins, maxs = [min(s) for s in col_starts], [max(e) for e in col_ends]
        bounds = [(0 if i == 0 else (maxs[i - 1] + mins[i]) / 2.0,
                   9999 if i == len(st_list) - 1 else (maxs[i] + mins[i + 1]) / 2.0)
                  for i in range(len(st_list))]
        for line in out:
            m = re.match(r"^\s*((?:19|20)\d{2}-\d{2})\b", line)
            if not m:
                continue
            y = int(m.group(1)[:4])
            toks = list(re.finditer(r"[-+]?\d[\d.,]*|\.|-", line[m.end():]))
            row_vals = {st: np.nan for st in st_list}
            for mt in toks:
                mid = m.end() + (mt.start() + mt.end()) / 2.0
                idx = next((i for i, (l, r) in enumerate(bounds) if l <= mid < r), None)
                if idx is None:
                    idx = min(range(len(bounds)), key=lambda i: min(abs(mid - bounds[i][0]), abs(mid - bounds[i][1])))
                st = st_list[idx]
                if st in ALL_SUB:
                    row_vals[st] = to_num(mt.group(0))
            for st in st_list:
                if st in ALL_SUB:
                    rows.append((st, y, row_vals[st]))
    df = pd.DataFrame(rows, columns=["state", "year", "v"])
    assert not df.duplicated(["state", "year"]).any(), "dup in colwise"
    return df

ST_COLS = [
    ["Andaman & Nicobar Islands", "Andhra Pradesh", "Assam", "Bihar", "Chandigarh", "Chhattisgarh", "Dadra & Nagar Haveli", "Delhi"],
    ["Daman & Diu", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka"],
    ["Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Nagaland", "Odisha", "Puducherry", "Punjab"],
    ["Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Total"],
]

cur_93, cur_99, cur_04 = read_pdf_rowwise([48], "1993-94"), read_pdf_rowwise([49], "1999-00"), read_pdf_rowwise([50, 51], "2004-05")
con_93, con_99, con_04 = read_pdf_rowwise([53], "1993-94"), read_pdf_rowwise([54], "1999-00"), read_pdf_rowwise([55, 56], "2004-05")
cur_11, con_11 = read_rbi_xlsx(21), read_rbi_xlsx(22)

emp_pdf, nva_pdf, gfcf_pdf = read_pdf_colwise([315, 316, 317, 318], ST_COLS), read_pdf_colwise([331, 332, 333, 334], ST_COLS), read_pdf_colwise([343, 344, 345, 346], ST_COLS)
emp_xl, nva_xl, gfcf_xl = read_rbi_xlsx(123), read_rbi_xlsx(127), read_rbi_xlsx(130)

cred_pdf, def_pdf, cap_pdf = read_pdf_rowwise([389, 390, 391], "CREDIT BY SCHEDULED"), read_pdf_rowwise([415, 416, 417], "GROSS FISCAL DEFICIT"), read_pdf_rowwise([439, 440, 441], "CAPITAL OUTLAY")
cred_xl, def_xl, cap_xl = read_rbi_xlsx(156), read_rbi_xlsx(164), read_rbi_xlsx(174)

def verify_overlap(name, d_pdf, d_xl, mult, min_y, max_y):
    m = d_pdf.merge(d_xl, on=["state", "year"], suffixes=("_pdf", "_xl"))
    m = m[(m["year"] >= min_y) & (m["year"] <= max_y) & m["state"].isin(MAIN16)].dropna()
    r = (m["v_pdf"] * mult).corr(m["v_xl"])
    assert r > 0.999, f"Overlap check failed for {name}: r={r}"
    print(f"Verified overlap {name:10s}: r={r:.6f} (n={len(m)})")

verify_overlap("PersonsEng", emp_pdf, emp_xl, 1.0, 2004, 2012)
verify_overlap("NVA", nva_pdf, nva_xl, 10.0, 2004, 2012)
verify_overlap("GFCF", gfcf_pdf, gfcf_xl, 10.0, 2004, 2012)
verify_overlap("Credit", cred_pdf, cred_xl, 100.0, 2004, 2014)
verify_overlap("Deficit", def_pdf, def_xl, 100.0, 2004, 2013)
verify_overlap("Capex", cap_pdf, cap_xl, 100.0, 2004, 2013)

def agg16(df):
    piv = df.pivot(index="year", columns="state", values="v")
    out = []
    for st in MAIN16:
        parts = [c for c in SPLITS.get(st, [st]) if c in piv.columns]
        s = piv[parts[0]].copy()
        for c in parts[1:]:
            both_na = s.isna() & piv[c].isna()
            s = s.fillna(0.0) + piv[c].fillna(0.0)
            s[both_na] = np.nan
        for y, val in s.items():
            out.append((st, y, val))
    return pd.DataFrame(out, columns=["state", "year", "v"]).set_index(["state", "year"])["v"]

def splice_gsdp(d93, d99, d04, d11):
    s93, s99, s04, s11 = agg16(d93), agg16(d99), agg16(d04), agg16(d11)
    k04_11 = s11.xs(2011, level="year") / s04.xs(2011, level="year")
    k99_11 = (s04.xs(2004, level="year") * k04_11) / s99.xs(2004, level="year")
    k93_11 = (s99.xs(1999, level="year") * k99_11) / s93.xs(1999, level="year")
    res = {}
    for st in MAIN16:
        for y in range(1993, 2024):
            if y >= 2011: val = s11.get((st, y), np.nan)
            elif y >= 2004: val = s04.get((st, y), np.nan) * k04_11[st]
            elif y >= 1999: val = s99.get((st, y), np.nan) * k99_11[st]
            else: val = s93.get((st, y), np.nan) * k93_11[st]
            res[(st, y)] = val
    return pd.Series(res)

gsdp_cur, gsdp_real = splice_gsdp(cur_93, cur_99, cur_04, cur_11), splice_gsdp(con_93, con_99, con_04, con_11)

def combine_series(d_pdf, d_xl, pdf_mult, xl_start=2004):
    sp, sx = agg16(d_pdf) * pdf_mult, agg16(d_xl)
    return pd.Series({(st, y): (sx.get((st, y), np.nan) if y >= xl_start else sp.get((st, y), np.nan))
                      for st in MAIN16 for y in range(1993, 2025)})

emp, nva, gfcf = combine_series(emp_pdf, emp_xl, 1.0), combine_series(nva_pdf, nva_xl, 10.0), combine_series(gfcf_pdf, gfcf_xl, 10.0)
cred, defc, capx = combine_series(cred_pdf, cred_xl, 100.0), combine_series(def_pdf, def_xl, 100.0), combine_series(cap_pdf, cap_xl, 100.0)

rows = []
for st in MAIN16:
    for y in range(1993, 2024):
        g_cur, g_rl, g_prev = gsdp_cur.get((st, y), np.nan), gsdp_real.get((st, y), np.nan), gsdp_real.get((st, y - 1), np.nan)
        c_cr, d_cr, b_cr = capx.get((st, y), np.nan), defc.get((st, y), np.nan), cred.get((st, y + 1), np.nan)
        e_u, n_lk, f_lk = emp.get((st, y), np.nan), nva.get((st, y), np.nan), gfcf.get((st, y), np.nan)
        rows.append({
            "state": st, "year": y, "gsdp": g_cur, "real_gsdp": g_rl,
            "growth": 100.0 * (g_rl / g_prev - 1.0) if (pd.notna(g_rl) and pd.notna(g_prev)) else np.nan,
            "capex": 100.0 * c_cr * 100.0 / g_cur if pd.notna(c_cr) and pd.notna(g_cur) else np.nan,
            "deficit": 100.0 * d_cr * 100.0 / g_cur if pd.notna(d_cr) and pd.notna(g_cur) else np.nan,
            "credit": 100.0 * b_cr * 100.0 / g_cur if pd.notna(b_cr) and pd.notna(g_cur) else np.nan,
            "prod": np.log(n_lk * 1e5 / e_u) if pd.notna(n_lk) and pd.notna(e_u) and n_lk > 0 and e_u > 0 else np.nan,
            "factory": 100.0 * f_lk / g_cur if pd.notna(f_lk) and pd.notna(g_cur) else np.nan,
        })

pd.DataFrame(rows).to_csv(OUT_CSV, index=False)
print("Saved", OUT_CSV)
