"""Cross-check data/2023/*.csv against the text layer of the user's typeset NEC 2023 PDF.
Usage: python3 tools/ocr_crosscheck.py <pdftotext -layout output.txt> [--write]
Row status written to the xcheck column:
  ocr_exact   row tokens found contiguous (or at fixed column offsets) in the OCR text
  ocr_gapped  row tokens found in order but interrupted (two-column bleed) - weaker evidence
  no_ocr      row not found in OCR text - value rests on first-pass entry only
  math_ok     suffix: value also satisfies a geometric identity (area = pi/4 d^2 etc.)
  definition  value is definitional (kcmil = 1000 cmil)
None of these is PE verification. That lives in data/2023/manifest.json."""
import csv, math, os, re, sys
D = os.path.join(os.path.dirname(__file__), "..", "data", "2023")
txt = open(sys.argv[1], encoding="utf-8", errors="replace").read().split("\f")
def toks(pages):
    s = " ".join(txt[p-1] for p in pages)
    return [t.strip("*,;").replace("—", "") for t in s.split() if t.strip("*,;—_|")]
def find(T, exp, gap=0):
    """contiguous if gap=0 else in-order with <=gap tokens between consecutive"""
    n = len(exp)
    for i, t in enumerate(T):
        if t != exp[0]: continue
        j, ok = i, True
        for e in exp[1:]:
            w = T[j+1:j+2+gap]
            if e in w: j = j + 1 + w.index(e)
            else: ok = False; break
        if ok: return True
    return False
def chk(T, exp, gap=40):
    exp = [str(e) for e in exp if str(e) != ""]
    return "ocr_exact" if find(T, exp) else ("ocr_gapped" if find(T, exp, gap) else "no_ocr")
def load(n):
    with open(os.path.join(D, n)) as f: return list(csv.DictReader(f))
def save(n, rows):
    with open(os.path.join(D, n), "w", newline="") as f:
        c = csv.DictWriter(f, fieldnames=list(rows[0].keys())); c.writeheader(); c.writerows(rows)
R = {}
def run(name, pages, rowfn):
    T = toks(pages); rows = load(name)
    for r in rows: r["xcheck"] = rowfn(T, r)
    R[name] = rows
vals = lambda r, ks: [r[k] for k in ks]
run("t310_16.csv", [217, 218], lambda T, r: chk(T, [r["size"]] + vals(r, ["cu60","cu75","cu90","al60","al75","al90"])))
run("t310_15_b1_1.csv", [216], lambda T, r: chk(T, ([] if r["amb_lo_c"].startswith("-") else [f'{r["amb_lo_c"]}-{r["amb_hi_c"]}']) + vals(r, ["f60","f75","f90"])))
run("t310_15_c1.csv", [217], lambda T, r: chk(T, ["41","and","above","35"] if r["ccc_lo"] == "41" else [f'{r["ccc_lo"]}-{r["ccc_hi"]}', r["pct"]]))
def f240(T, r, _all=[]):
    if not _all: _all.extend(x["amps"] for x in load("t240_6_a.csv"))
    i = _all.index(r["amps"]); win = _all[max(0, i-1):i+2]
    return chk(T, win, gap=30)
run("t240_6_a.csv", [138], f240)
run("t250_122.csv", [184], lambda T, r: chk(T, vals(r, ["ocpd","cu","al"])))
G = {"2":["2","or","smaller","1/0","or","smaller"],"1/0":["1/0","2/0","or","3/0"],"3/0":["2/0","or","3/0","4/0","or","250"],
     "350":["Over","3/0","Over","250","%A","%B","through","350","through","500"],"600":["Over","350","Over","500","%A","%B","through","600","through","900"],
     "1100":["Over","600","Over","900","%A","%B","through","1100","through","1750"],"over":["Over","1100","Over","1750"]}
def fgec(a, b):
    def f(T, r):
        e = G[r["cu_upto"]]
        if r[a].endswith("pct"): return chk(T, e + ["See","Notes"])
        e = [r[a] if x == "%A" else r[b] if x == "%B" else x for x in e]
        if "%A" not in G[r["cu_upto"]]: e = e + [r[a], r[b]]
        return chk(T, e)
    return f
run("t250_66.csv", [171, 172], fgec("gec_cu", "gec_al"))
run("t250_102_c1.csv", [176], fgec("cu", "al"))
run("ch9_t1.csv", [923], lambda T, r: chk(T, {"1":["1","53"],"2":["2","31"],"over2":["Over","2","40"]}[r["n_conductors"]]))
def f4(T, r):
    a40, d, a100 = (f'{float(r[k]):.3f}' for k in ("area40_in2","id_in","area100_in2"))
    st = "no_ocr"
    for i, t in enumerate(T):
        if t == a40 and i + 10 < len(T) and T[i+8] == d and T[i+10] == a100: st = "ocr_exact"; break
    if st == "no_ocr" and find(T, [a40, d, a100], 60): st = "ocr_gapped"
    m = abs(math.pi/4*float(d)**2 - float(a100)) <= 0.0025 and abs(0.4*float(a100) - float(a40)) <= 0.0011
    return st + ("+math_ok" if m else "+MATH_FAIL")
run("ch9_t4.csv", [923, 924, 925], f4)
def f5(T, r):
    a = f'{float(r["area_in2"]):.4f}'; st = "no_ocr"
    for i, t in enumerate(T):
        if t == a:
            st = "ocr_gapped" if st == "no_ocr" else st
            if i >= 2 and T[i-2] == r["size"]:
                st = "ocr_exact"
                try:
                    if abs(math.pi/4*float(T[i+2])**2 - float(a)) <= 0.0006: st += "+math_ok"
                except (ValueError, IndexError): pass
                break
    return st
run("ch9_t5.csv", [925, 926, 927], f5)
def f8(T, r):
    if "/" not in r["size"] and int(r["size"]) >= 250: return "definition"
    return chk(T, [r["size"], r["cmil"]], gap=2)
run("ch9_t8.csv", [927, 928], f8)
K9 = ["x_pvc_al","x_steel","r_cu_pvc","r_cu_al","r_cu_steel","r_al_pvc","r_al_al","r_al_steel"]
run("ch9_t9.csv", [928, 929], lambda T, r: chk(T, vals(r, K9), gap=3))
for n, rows in R.items():
    c = {}
    for r in rows: c[r["xcheck"]] = c.get(r["xcheck"], 0) + 1
    print(f"{n:22s} {c}")
    for r in rows:
        pass
    bad = [next(iter(r.values())) + ("/" + list(r.values())[1] if n in ("ch9_t4.csv", "ch9_t5.csv") else "") for r in rows if r["xcheck"].startswith("no_ocr") or "FAIL" in r["xcheck"]]
    if bad: print("      not corroborated:", ", ".join(bad))
    if "--write" in sys.argv: save(n, rows)
