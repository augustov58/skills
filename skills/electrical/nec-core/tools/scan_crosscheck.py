"""Diff data/2023/*.csv against a blind transcription of the source-scan pages.
Usage: python3 tools/scan_crosscheck.py <dir with blind CSVs> [--write]

The blind CSVs (verification/scan_blind_2023/) were transcribed from the page images by
readers that had no access to data/2023. A row that matches gets `+scan_ok` appended to its
xcheck flag; a mismatch gets `+SCAN_DIFF`. Redundant printed columns give independent checks:
  Table 4  id_mm/25.4 = id_in
  Table 5  pi/4 * diam^2 = area
  Table 8  mm2 * 1973.525 = cmil
  Table 9  ohm/km * 0.3048 = ohm/kft, and printed effective Z = 0.85 R + sin(acos 0.85) X
None of this is PE verification. That lives in data/2023/manifest.json."""
import csv, math, os, re, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "2023")
B = sys.argv[1]; WRITE = "--write" in sys.argv
def load(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def save(n, rows):
    with open(os.path.join(D, n), "w", newline="", encoding="utf-8") as f:
        c = csv.DictWriter(f, fieldnames=list(rows[0].keys())); c.writeheader(); c.writerows(rows)
def num(a, b):
    """same number? empty == empty. '?' anywhere is never equal."""
    a, b = str(a).strip(), str(b).strip()
    if "?" in a or "?" in b: return False
    if a == "" or b == "": return a == b
    try: return abs(float(a.replace(",", "")) - float(b.replace(",", ""))) < 1e-9
    except ValueError: return a == b
def digits(s): return re.findall(r"\d+/\d+|\d+(?:\.\d+)?", str(s).replace("½", ".5"))
problems, ident, summary = [], [], {}
def run(name, blind, key, cmp):
    """key(row)->hashable for both sides; cmp(data_row, blind_row)->list of mismatch strings"""
    rows, bl = load(os.path.join(D, name)), load(os.path.join(B, blind))
    bl = [r for r in bl if any(v.strip() for k, v in r.items() if k not in ("type", "family", "trade_size", "size"))]   # rows printed as all dashes
    bk = {key(r, True): r for r in bl}; n_ok = 0
    for r in rows:
        k = key(r, False); b = bk.pop(k, None)
        bad = [f"no row in blind transcription for {k}"] if b is None else cmp(r, b)
        base = re.sub(r"\+(scan_ok|SCAN_DIFF)$", "", r["xcheck"])
        r["xcheck"] = base + ("+SCAN_DIFF" if bad else "+scan_ok"); n_ok += not bad
        for m in bad: problems.append(f"{name} {k}: {m}")
    for k in bk: problems.append(f"{name}: scan has a row the data lacks: {k} -> {bk[k]}")
    summary[name] = (n_ok, len(rows), len(bk))
    if WRITE: save(name, rows)
def cols(pairs):
    return lambda r, b: [f"{dc}: data {r[dc]!r} vs scan {b[bc]!r}" for dc, bc in pairs if not num(r[dc], b[bc])]
same = lambda *names: cols([(n, n) for n in names])
sz = lambda r, _: r["size"].strip()

run("t310_16.csv", "a_310_16.csv", sz, same("cu60", "cu75", "cu90", "al60", "al75", "al90"))
run("t240_6_a.csv", "a_240_6_a.csv", lambda r, _: r["amps"].strip(), lambda r, b: [])
run("t250_122.csv", "a_250_122.csv", lambda r, _: r["ocpd"].strip(), same("cu", "al"))
def amb(r, blind):
    if blind:
        d = digits(r["ambient_c"]); return ("-999", d[0]) if len(d) == 1 else (d[0], d[1])
    return (r["amb_lo_c"], r["amb_hi_c"])
run("t310_15_b1_1.csv", "a_310_15_b1_1.csv", amb, same("f60", "f75", "f90"))
def ccc(r, blind):
    if blind:
        d = digits(r["ccc"]); return (d[0], "9999") if len(d) == 1 else (d[0], d[1])
    return (r["ccc_lo"], r["ccc_hi"])
run("t310_15_c1.csv", "a_310_15_c1.csv", ccc, same("pct"))
run("ch9_t1.csv", "a_ch9_t1.csv", lambda r, blind: ("over2" if "over" in r["n_conductors"].lower() else r["n_conductors"].strip()), same("pct"))
def brk(r, blind):
    """bracket key = (largest Cu size, largest Al size); open-ended last row = ('over','over')"""
    if not blind: return (r["cu_upto"], r["al_upto"])
    out = []
    for c in ("cu_range", "al_range"):
        t = r[c].lower(); d = digits(t)
        out.append("over" if t.startswith("over") and "through" not in t else d[-1])
    return tuple(out)
def brkcmp(a, b_):
    def f(r, b):
        bad = []
        for dc, bc in ((a, a), (b_, b_)):
            if r[dc].endswith("pct"):
                if "note" not in b[bc].lower() and "12" not in b[bc]: bad.append(f"{dc}: data {r[dc]!r} vs scan {b[bc]!r}")
            elif not num(r[dc], b[bc]): bad.append(f"{dc}: data {r[dc]!r} vs scan {b[bc]!r}")
        return bad
    return f
run("t250_66.csv", "a_250_66.csv", brk, brkcmp("gec_cu", "gec_al"))
run("t250_102_c1.csv", "a_250_102_c1.csv", brk, lambda r, b: brkcmp("cu", "al")(r, {"cu": b["cu"], "al": b["al"] or b["cu"]}))
t4key = lambda r, _: (r["type"].strip(), r["trade_size"].strip().replace(" ", "-"))
run("ch9_t4.csv", "b_ch9_t4.csv", t4key, same("id_in", "area100_in2", "area40_in2"))
run("ch9_t5.csv", "c_ch9_t5.csv", lambda r, _: (r["family"].strip(), r["size"].strip()), same("area_in2"))
run("ch9_t8.csv", "b_ch9_t8.csv", sz, lambda r, b: [] if b["cmil"].strip() == "" and "/" not in r["size"] and int(r["size"]) >= 250 else same("cmil")(r, b))
K9 = ["x_pvc_al", "x_steel", "r_cu_pvc", "r_cu_al", "r_cu_steel", "r_al_pvc", "r_al_al", "r_al_steel"]
def t9(r, b):
    """a cell the reader marked `?` is settled by the printed ohm/km line: km x 0.3048 must round to the data value"""
    bad = []
    for k in K9:
        if num(r[k], b[k]): continue
        km = b["km_" + k].strip()
        if b[k].strip().endswith("?") and "?" not in km and km and abs(float(km) * 0.3048 - float(r[k])) <= 0.0005 + 1e-9: continue
        bad.append(f"{k}: data {r[k]!r} vs scan {b[k]!r}")
    return bad
run("ch9_t9.csv", "c_ch9_t9.csv", sz, t9)

# ---- Article 430 motor tables: no first pass; data must equal BOTH independent blind readers ----
MOTOR = [("t430_52_c1.csv", "m_430_52_c1.csv", "motor_type"), ("t430_247.csv", "m_430_247.csv", "hp"), ("t430_248.csv", "m_430_248.csv", "hp"),
         ("t430_249.csv", "m_430_249.csv", "hp"), ("t430_250.csv", "m_430_250.csv", "hp")]
for name, blind, k in MOTOR:
    r1, r2 = load(os.path.join(B, "motor_1", blind)), load(os.path.join(B, "motor_2", blind))
    if r1 != r2: problems.append(f"{name}: the two blind readers disagree ({sum(a != b for a, b in zip(r1, r2)) + abs(len(r1) - len(r2))} rows)")
    run(name, os.path.join("motor_1", blind), lambda r, _, k=k: r[k].strip(),
        lambda r, b: [f"{c}: data {r[c]!r} vs scan {b[c]!r}" for c in b if c != k and r[c].strip() != b[c].strip()])
# printed voltage columns are related by fixed ratios below 250 hp: 115 = 2 x 230, 200 = 1.15 x 230, 208 = 1.10 x 230, 460 = 230 / 2
def ulp(v): return 0.5 * 10 ** -(len(v.split(".")[1]) if "." in v else 0)
ok = tot = 0; off = []
for blind in ("m_430_248.csv", "m_430_249.csv", "m_430_250.csv"):
    for r in load(os.path.join(B, "motor_1", blind)):
        for col, f in (("v115", 2.0), ("v200", 1.15), ("v208", 1.10), ("v460", 0.5)):
            if not r.get(col) or not r.get("v230"): continue
            tot += 1; good = abs(float(r["v230"]) * f - float(r[col])) <= ulp(r[col]) + ulp(r["v230"]) * f + 1e-9; ok += good
            if not good: off.append(f"{blind[2:-4].replace('_', '.')} {r['hp']} hp {col}={r[col]}, {f} x v230 ({r['v230']}) = {float(r['v230'])*f:.2f}")
# the ratio is how the code table was built, not a rule, so an outlier is a cell to look at on the page, not an error
ident.append(f"Tables 430.248-250  115/200/208/460 V columns = fixed ratio x 230 V column: {ok}/{tot}" + ("; look at: " + "; ".join(off) if off else ""))

# ---- identities on the blind transcription itself (independent of data/) ------------------
def fl(v):
    try: return float(str(v).replace(",", ""))
    except ValueError: return None
def idc(label, ok, total): ident.append(f"{label}: {ok}/{total}")
rows = load(os.path.join(B, "b_ch9_t4.csv")); ok = tot = 0
for r in rows:
    mm, i, a100, a40 = fl(r["id_mm"]), fl(r["id_in"]), fl(r["area100_in2"]), fl(r["area40_in2"])
    if None in (mm, i, a100, a40): continue
    tot += 1; good = abs(mm / 25.4 - i) <= 0.006 and abs(math.pi / 4 * i * i - a100) <= 0.0025 and abs(0.4 * a100 - a40) <= 0.0011
    ok += good
    if not good: problems.append(f"identity Table 4 {r['type']} {r['trade_size']}: id_mm={mm} id_in={i} a100={a100} a40={a40}")
idc("Table 4  mm/25.4=in, pi/4 d^2=area, 0.4 area=40% col", ok, tot)
rows = load(os.path.join(B, "c_ch9_t5.csv")); ok = tot = 0
for r in rows:
    d, a = fl(r["diam_in"]), fl(r["area_in2"])
    if None in (d, a): continue
    tot += 1; good = abs(math.pi / 4 * d * d - a) <= max(0.0006, 0.002 * a); ok += good
    if not good: problems.append(f"identity Table 5 {r['family']} {r['size']}: diam={d} area={a} (pi/4 d^2={math.pi/4*d*d:.4f})")
idc("Table 5  pi/4 diam^2 = area", ok, tot)
rows = load(os.path.join(B, "b_ch9_t8.csv")); ok = tot = 0
for r in rows:
    mm2, cm = fl(r["area_mm2"]), fl(r["cmil"])
    if cm is None: cm = int(r["size"]) * 1000 if "/" not in r["size"] and int(r["size"]) >= 250 else None
    if None in (mm2, cm): continue
    tot += 1; good = abs(mm2 * 1973.525 - cm) <= 0.006 * cm; ok += good
    if not good: problems.append(f"identity Table 8 {r['size']}: mm2={mm2} cmil={cm} (mm2*1973.5={mm2*1973.525:.0f})")
idc("Table 8  mm2 x 1973.5 = cmil", ok, tot)
rows = load(os.path.join(B, "c_ch9_t9.csv")); ok = tot = zok = ztot = 0; s = math.sin(math.acos(0.85))
def half_ulp(v):  # half a unit in the last printed place
    v = str(v); return 0.5 * 10 ** -(len(v.split(".")[1]) if "." in v else 0)
for r in rows:
    for k in K9:
        kft, km = fl(r[k]), fl(r["km_" + k])
        if kft is None or km is None: continue
        tot += 1; good = abs(km * 0.3048 - kft) <= half_ulp(r[k]) + half_ulp(r["km_" + k]) * 0.3048 + 1e-9; ok += good
        if not good: problems.append(f"identity Table 9 {r['size']} {k}: {km} ohm/km x 0.3048 = {km*0.3048:.4f}, printed {r[k]}")
    for m in ("cu", "al"):
        for c in ("pvc", "al", "steel"):
            R, X, Z = fl(r[f"r_{m}_{c}"]), fl(r["x_steel" if c == "steel" else "x_pvc_al"]), fl(r[f"z_{m}_{c}"])
            if None in (R, X, Z): continue
            ztot += 1; calc = 0.85 * R + s * X
            good = abs(calc - Z) <= half_ulp(r[f"z_{m}_{c}"]) + 0.85 * half_ulp(r[f"r_{m}_{c}"]) + s * 0.0005 + 1e-9; zok += good
            if not good: problems.append(f"identity Table 9 {r['size']} Z {m}/{c}: 0.85R+0.527X = {calc:.4f}, printed {Z}")
idc("Table 9  ohm/km x 0.3048 = ohm/kft", ok, tot); idc("Table 9  printed effective Z = 0.85R + 0.527X", zok, ztot)

# ---- tables added after the baseline: no OCR first pass. Two independent blind readers must agree, and each data row must
# ---- carry the reading's values. "cells" = same layout, compared cell by cell; "tokens" = data was restructured, so the ordered
# ---- numbers of the row are compared (derived data columns left out).
def raw(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.reader(f))[1:]
def cell(s): return re.sub(r"[\s*()_]", "", re.sub(r"\^[a-z]\b", "", str(s)).replace("\u2013", "-").replace("\u2014", "-")).lower()   # ^b = printed footnote mark
def toks(cells): return [t if "/" in t else float(t) for c in cells if str(c).strip() != "-999" for t in digits(c)]
def ft_in(c):
    m = re.search(r"\((\d+) ft(?: (\d+) in\.?)?\)", c); return str(int(m.group(1)) * 12 + int(m.group(2) or 0)) if m else c   # "1.0 m (3 ft 6 in.)" -> 42
AMP = lambda f: ("data_ampacity_r1/" + f, "data_ampacity_r2/" + f)
NEW = [  # data file, (reader 1, reader 2), mode, derived data columns, reading columns dropped, reading-cell transform
    ("t450_3_a.csv", ("xfmr_r1/x_450_3_a.csv", "xfmr_r2/x_450_3_a.csv"), "tokens", ("z_over_pct", "z_max_pct"), (), None),
    ("t450_3_b.csv", ("xfmr_r1/x_450_3_b.csv", "xfmr_r2/x_450_3_b.csv"), "tokens", (), (), None),
    ("t430_32_a1.csv", ("motor_r1/r1_430_32_a1.csv", "motor_r2/r2_430_32_a1.csv"), "tokens", (), (), None),
    ("t430_32_c.csv", ("motor_r1/r1_430_32_c.csv", "motor_r2/r2_430_32_c.csv"), "tokens", (), (), None),
    ("t110_26_a1.csv", AMP("r_110_26_a1.csv"), "tokens", (), (), ft_in),
    ("t310_15_b1_2.csv", AMP("r_310_15_b1_2.csv"), "tokens", (), (), None),
    ("t310_17.csv", AMP("r_310_17.csv"), "cells", (), (7,), None),          # column 7 repeats the size on the right edge
    ("t430_72_b2.csv", AMP("r_430_72_b2.csv"), "cells", (), (), None),
    ("t430_251_a.csv", AMP("r_430_251_a.csv"), "cells", (), (), None),
    ("t430_251_b.csv", AMP("r_430_251_b.csv"), "cells", (), (), None),
    ("t315_60_d4.csv", ("ductbank_r1/t315_60_d4.csv", "ductbank_r2/t315_60_d4.csv"), "cells", (), (), None),
    ("tB_2_7.csv", ("ductbank_r1/tB_2_7.csv", "ductbank_r2/tB_2_7.csv"), "cells", (), (), None),
    ("tB_2_7_ambient.csv", ("ductbank_r1/tB_2_7_correction_factors.csv", "ductbank_r2/tB_2_7_ambient.csv"), "cells", (), (), None),
    ("t392_22_a1.csv", ("tray_r1/t392_22_a1.csv", "tray_r2/t392_22_a1.csv"), "tokens", ("col2_mm2_const", "col2_mm2_sd", "col2_in2_const", "col2_in2_sd", "col4_mm2_const", "col4_mm2_sd", "col4_in2_const", "col4_in2_sd"), (), None),
    ("t392_22_b1.csv", ("tray_r1/t392_22_b1.csv", "tray_r2/t392_22_b1.csv"), "tokens", ("col2_mm2_const", "col2_mm2_sd", "col2_in2_const", "col2_in2_sd"), (), None),
]
single, settled = [], []
for name, readers, mode, derived, dropc, tf in NEW:
    if not os.path.exists(os.path.join(D, name)): continue
    rd = [raw(os.path.join(B, r)) for r in readers if os.path.exists(os.path.join(B, r))]
    rows = load(os.path.join(D, name)); bad_rows = set()
    if not rd: problems.append(f"{name}: no blind reading found"); continue
    read = [list(r) for r in rd[0]]
    if len(rd) == 2:
        if len(rd[0]) != len(rd[1]): problems.append(f"{name}: readers have {len(rd[0])} and {len(rd[1])} rows")
        for i, (x, y) in enumerate(zip(rd[0], rd[1])):
            for j in range(max(len(x), len(y))):
                a, b_ = (x[j] if j < len(x) else ""), (y[j] if j < len(y) else "")
                if cell(a) == cell(b_): continue
                if ("?" in a) != ("?" in b_):
                    read[i][j] = b_ if "?" in a else a; settled.append(f"{name} row {i + 1} col {j + 1}: {a!r} / {b_!r}, the legible reading is used")
                else: problems.append(f"{name} row {i + 1} col {j + 1}: readers disagree, {a!r} vs {b_!r}"); bad_rows.add(i)
    else: single.append(name)
    if len(rows) != len(read): problems.append(f"{name}: data has {len(rows)} rows, reading has {len(read)}")
    for i, (r, b) in enumerate(zip(rows, read)):
        b = [c for j, c in enumerate(b) if j not in dropc]
        if tf: b = b[:1] + [tf(c) for c in b[1:]]
        b[0] = re.sub(r"\^\d+", "", b[0])                             # a note mark on the row label is not a value
        dv = [v for k, v in r.items() if k != "xcheck" and k not in derived]
        if mode == "cells": ok = len(dv) == len(b) and all(cell(x) == cell(y) or num(x, y) for x, y in zip(dv, b))
        else: ok = toks(dv) == toks(b)
        if not ok: problems.append(f"{name} row {i + 1}: data {dv} vs reading {b}"); bad_rows.add(i)
        if len(rd) == 2:
            r["xcheck"] = re.sub(r"\+(r2_ok|R2_DIFF)$", "", r["xcheck"]) + ("+R2_DIFF" if i in bad_rows else "+r2_ok")
    summary[name] = (len(rows) - len(bad_rows), len(rows), 0)
    if WRITE and len(rd) == 2: save(name, rows)

# ---- ductbank Tables 315.60(C)(11)/(C)(12): reader 1 splits the row label into circuits + detail, reader 2 writes one section label
# ---- (one_circuit_detail1 ...); the data is reader 1's cells. Values are compared cell by cell.
SEC = {"one": "one_circuit_detail1", "three": "three_circuits_detail2", "six": "six_circuits_detail3"}
for name in ("t315_60_c11.csv", "t315_60_c12.csv"):
    if not os.path.exists(os.path.join(D, name)): continue
    rows = load(os.path.join(D, name)); r1, r2 = raw(os.path.join(B, "ductbank_r1", name)), raw(os.path.join(B, "ductbank_r2", name)); bad_rows = set()
    if not len(rows) == len(r1) == len(r2): problems.append(f"{name}: data {len(rows)}, reader 1 {len(r1)}, reader 2 {len(r2)} rows")
    for i, (r, a, b) in enumerate(zip(rows, r1, r2)):
        dv = [v for k, v in r.items() if k != "xcheck"]
        if dv != a: problems.append(f"{name} row {i + 1}: data {dv} vs reader 1 {a}"); bad_rows.add(i)
        if [SEC.get(a[0], a[0])] + a[2:] != b or b[0][-1:] != a[1]: problems.append(f"{name} row {i + 1}: readers disagree, {a} vs {b}"); bad_rows.add(i)
        r["xcheck"] = re.sub(r"\+(r2_ok|R2_DIFF)$", "", r["xcheck"]) + ("+R2_DIFF" if i in bad_rows else "+r2_ok")
    summary[name] = (len(rows) - len(bad_rows), len(rows), 0)
    if WRITE: save(name, rows)

# ---- Chapter 9 tables added from the scan (data_raceway): the data was built from reader 1; reader 2 wrote the data's own columns,
# ---- so the data is compared with reader 2 column by column (type-cell text compared without spaces).
for name in ("ch9_t4b.csv", "ch9_t5b.csv", "ch9_t5a.csv", "ch9_t8b.csv"):
    p2 = os.path.join(B, "data_raceway_r2", name)
    if not os.path.exists(os.path.join(D, name)): continue
    rows = load(os.path.join(D, name))
    if not os.path.exists(p2): single.append(name); continue
    r2 = load(p2); bad_rows = set()
    if len(rows) != len(r2): problems.append(f"{name}: data has {len(rows)} rows, reader 2 has {len(r2)}")
    for i, (r, b) in enumerate(zip(rows, r2)):
        for k in r:
            if k in ("xcheck", "family") or k not in b: continue
            if not (cell(r[k]) == cell(b[k]) or num(r[k], b[k])): problems.append(f"{name} row {i + 1} {k}: data {r[k]!r} vs reader 2 {b[k]!r}"); bad_rows.add(i)
        r["xcheck"] = re.sub(r"\+(r2_ok|R2_DIFF)$", "", r["xcheck"]) + ("+R2_DIFF" if i in bad_rows else "+r2_ok")
    summary[name] = (len(rows) - len(bad_rows), len(rows), 0)
    if WRITE: save(name, rows)

for n, (ok, tot, extra) in summary.items(): print(f"{n:20s} {ok}/{tot} rows match the scan transcription" + (f"   ({extra} extra scan rows)" if extra else ""))
print("identities on the scan transcription:"); [print("  " + i) for i in ident]
if settled: print("cells one reader marked ? and the other read:"); [print("  " + x) for x in settled]
if single: print("ONE READER ONLY (second reading still owed): " + ", ".join(single))
print(f"problems: {len(problems)}"); [print("  " + p) for p in problems]
