"""392.22 cable tray fill and 392.80(A) ampacity in cable tray, cables rated 2000 V or less (NEC 2023).
Every section, percentage and threshold below is from the 2023 text of 392.10, 392.22 and 392.80; the transcript line for
each is in references/tray.md. Fill areas come from Tables 392.22(A)(1) and 392.22(B)(1) (Columns 2 and 4 are the printed
formulas, constant - k x Sd, stored as two numbers); conductor areas from Chapter 9 Table 5; ampacities from Tables 310.16
and 310.17. What the text sends elsewhere (channel tray, over 2000 V, 310.14(B), Table 310.20) is refused with the section."""
import math
from .data import Tables, SIZES, FAMILY, norm_size
from .engine import _chk

TRAYS = ("ladder", "ventilated-trough", "wire-mesh", "solid-bottom", "ventilated-channel", "solid-channel")
ARRANGE = ("fill", "spaced", "triangular-or-square")
MAX_V = 2000                                   # 392.22(A), 392.22(B), 392.80(A): cables rated 2000 V or less
COVER_FT = 6                                   # 392.80(A)(1)(b), (A)(2)(a), (b): continuously covered for more than 1.8 m (6 ft) with solid unventilated covers
SOLID_A3A = 0.90                               # 392.22(A)(3)(a): 90 percent of the tray width
SINGLE_PCT = {"a": (75, 70), "b": (65, 60)}    # 392.80(A)(2)(a) 600 kcmil and larger, (b) 1/0 AWG through 500 kcmil: (uncovered, covered) percent of Table 310.17
MULTI_COVERED = 95                             # 392.80(A)(1)(b): percent of Table 310.16, covered
ix = SIZES.index
PROV = "One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL]."

def _scope(tray, volts, mode):
    if tray not in TRAYS: raise ValueError(f"tray must be one of {', '.join(TRAYS)}")
    if volts > MAX_V:
        raise ValueError(f"cables rated {volts:g} V: over 2000 V, " + ("the number of Type MV and MC cables in tray is 392.22(C)" if mode != "ampacity" else
                         "ampacity in tray is 392.80(B) (Tables 315.60(C)(1) to (C)(10))") + ". Not covered by this command, which applies " +
                         ("392.22(A) and (B)" if mode != "ampacity" else "392.80(A)") + " to cables rated 2000 V or less.")
    if tray.endswith("channel"):
        v = tray == "ventilated-channel"
        why = {"fill-multi": "multiconductor fill is " + ("392.22(A)(5) (Table 392.22(A)(5))" if v else "392.22(A)(6) (Table 392.22(A)(6))") + ", a table not in the data",
               "fill-single": "single-conductor fill is 392.22(B)(2) (sum of diameters not over the inside width of a 2, 3, 4 or 6 in. channel)" if v else
                              "392.22(B) gives no fill rule for single conductors in solid channel tray (392.22(B)(2) covers ventilated channel)",
               "ampacity": "channel tray fill is 392.22(A)(5), (A)(6) and (B)(2)"}[mode]
        raise ValueError(f"{tray} cable tray: {why}. Channel cable tray is not covered by this command.")

def _rows(t, table, width_in):
    rows = t.rows(table)
    if width_in is None: return rows
    hit = [r for r in rows if abs(float(r["width_in"]) - width_in) < 1e-9]
    if not hit: raise ValueError(f"a tray {width_in:g} in. wide is not a row of Table {table} (inside widths, in.: {', '.join(r['width_in'] for r in rows)}). Give a width the table lists.")
    return hit

def _pick(t, table, width_in, ev):
    """ev(row) -> list of checks. The row checked, or the first (narrowest) row whose checks all pass."""
    rows = _rows(t, table, width_in); last = None
    for r in rows:
        last = (r, ev(r))
        if width_in is not None or all(c["pass"] for c in last[1]): break
    r, checks = last; t.prov(table, r)
    ok = all(c["pass"] for c in checks)
    return (float(r["width_in"]) if ok or width_in is not None else None), ok, checks

def _out(inputs, result, checks, assumptions, t, warnings=()):
    prov = t.provenance_summary(); warnings = list(warnings)
    if any(v["status"] != "verified" for v in prov.values()): warnings.append(PROV)
    return {"inputs": inputs, "result": result, "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def fill_multi(*, cables, tray="ladder", width_in=None, cable_rating_v=600, edition=2023):
    """Multiconductor cables, 392.22(A)(1) (ladder, ventilated trough, wire mesh) or 392.22(A)(3) (solid bottom).
    cables: [(count, size of the largest conductor in the cable, cable outside diameter in.)]. width_in: check it, or None for the narrowest that complies."""
    t = Tables(edition); tray = tray.lower(); _scope(tray, cable_rating_v, "fill-multi")
    if not cables: raise ValueError("give at least one cable: (count, size, diameter in.)")
    cl = []
    for n, size, d in cables:
        size, n, d = norm_size(size), int(n), float(d)
        if n < 1 or d <= 0: raise ValueError("cable count must be 1 or more and diameter more than 0")
        cl.append({"count": n, "size": size, "diameter_in": d, "area_in2": round(math.pi / 4 * d * d, 6), "group": "4/0 AWG or larger" if ix(size) >= ix("4/0") else "smaller than 4/0 AWG"})
    big = [c for c in cl if c["group"] == "4/0 AWG or larger"]; small = [c for c in cl if c["group"] != "4/0 AWG or larger"]
    solid = tray == "solid-bottom"; part = "(A)(3)" if solid else "(A)(1)"; letter = "a" if not small else "b" if not big else "c"
    sec = f"392.22{part}({letter})"; tab = "392.22(A)(1)"
    sum_d = sum(c["count"] * c["diameter_in"] for c in big); area = sum(c["count"] * math.pi / 4 * c["diameter_in"] ** 2 for c in small)
    col = {"b": "col3" if solid else "col1", "c": "col4" if solid else "col2"}.get(letter)
    def lim(r):
        w = float(r["width_in"])
        if letter == "a": return SOLID_A3A * w if solid else w
        if letter == "b": return float(r[col + "_in2"])
        return float(r[col + "_in2_const"]) - float(r[col + "_in2_sd"]) * sum_d
    def ev(r):
        w, L = float(r["width_in"]), lim(r)
        if letter == "a":
            return [_chk("Sum of diameters of all cables (all 4/0 AWG or larger) <= " + ("90 percent of the tray width" if solid else "tray width"), round(sum_d, 4), round(L, 4),
                         sum_d <= L + 1e-9, sec, f"{w:g} in. tray" + (f": 0.9 x {w:g} = {round(L, 4):g} in." if solid else ""))]
        if letter == "b":
            return [_chk(f"Sum of cross-sectional areas of all cables (all smaller than 4/0 AWG) <= Column {col[-1]}", round(area, 4), L, area <= L + 1e-9, f"{sec}; Table {tab} Column {col[-1]}", f"{w:g} in. tray")]
        return [_chk(f"Sum of areas of the cables smaller than 4/0 AWG <= Column {col[-1]} (Sd = sum of diameters of the 4/0 AWG and larger cables)", round(area, 4), round(L, 4), area <= L + 1e-9,
                     f"{sec}; Table {tab} Column {col[-1]}, notes a and b", f"{w:g} in. tray: {r[col + '_in2_printed']} = {r[col + '_in2_const']} - {r[col + '_in2_sd']} x {round(sum_d, 4):g} = {round(L, 4):g} in2")]
    w, ok, checks = _pick(t, tab, width_in, ev)
    res = {"section": sec, "tray": tray, "width_in": w, "pass": ok, "basis": "width given" if width_in is not None else "narrowest width in Table 392.22(A)(1) that complies"}
    row = next((r for r in t.rows(tab) if w is not None and float(r["width_in"]) == w), None)
    if letter == "a": res.update({"sum_diameters_in": round(sum_d, 6), "allowed_sum_diameters_in": round(lim(row), 6) if row else None})
    else: res.update({**({"Sd_in": round(sum_d, 6)} if letter == "c" else {}), "area_in2": round(area, 6), "allowable_in2": round(lim(row), 6) if row else None})
    res["cables"] = cl
    A = ["Cable cross-sectional area = pi/4 x (outside diameter)^2 from the diameter given (cable datasheet). The NEC prints no multiconductor cable area (engineering practice).",
         "A cable counts as '4/0 AWG or larger' by the conductor size given for it (its largest conductor). The sizes apply to copper and aluminum alike (392.22(A)).",
         f"Multiconductor power or lighting cables, or a mixture of power, lighting, control and signal cables (392.22{part} lead-in). Control and/or signal cables only are 392.22(A)(2) / (A)(4): not covered.",
         "Where dividers are used, the fill applies to each divided section (392.22(A)): run each section with its own width.",
         f"Cables rated {cable_rating_v:g} V (2000 V or less, 392.22(A))."]
    if letter in ("a", "c"): A.append(f"The 4/0 AWG and larger cables are installed in a single layer{'' if letter == 'a' else ', with no other cables placed on them'} ({sec}): installation condition, not checked.")
    if letter == "a" and not solid: A.append("392.22(A)(1)(a): where the cable ampacity is taken from 392.80(A)(1)(c) (single layer, maintained spacing of one cable diameter), the width must also cover the spacings between cables: not checked here.")
    if tray == "wire-mesh": A.append("Wire mesh tray: the 392.22(A)(1) text names ladder and ventilated trough; the Table 392.22(A)(1) column heading adds wire mesh, so Columns 1 and 2 are used.")
    W = [] if w is not None or width_in is not None else [f"No tray width in Table 392.22(A)(1) (widest 36 in.) holds these cables under {sec}."]
    inputs = {"edition": edition, "tray": tray, "width_in": width_in, "cable_rating_v": cable_rating_v, "cables": [list(c) for c in cables]}
    return _out(inputs, res, checks, A, t, W)

def _wire(t, size, x):
    """(diameter in., area in2, source) of a single conductor: from an explicit diameter, or Chapter 9 Table 5 by insulation type."""
    try: d = float(x)
    except (TypeError, ValueError): d = None
    if d is not None:
        if d <= 0: raise ValueError("diameter must be more than 0")
        return d, math.pi / 4 * d * d, "diameter given; area = pi/4 x d^2"
    ins = str(x).upper()
    if ins not in FAMILY: raise ValueError(f"insulation {x!r}: the Chapter 9 Table 5 data here covers {', '.join(sorted(FAMILY))}. For another type give the cable outside diameter in inches instead.")
    try: r, _ = t.one("Ch9-T5", lambda r: r["family"] == FAMILY[ins] and r["size"] == size)
    except LookupError: raise LookupError(f"Chapter 9 Table 5 data has no {ins} row for {size}; give the outside diameter in inches instead") from None
    a = float(r["area_in2"])
    if r.get("diam_in"): return float(r["diam_in"]), a, f"Chapter 9 Table 5 {ins}: diameter and area"
    return math.sqrt(4 * a / math.pi), a, f"Chapter 9 Table 5 {ins} area; diameter = sqrt(4 x area / pi), because the Ch9-T5 data holds no diameter column"

def fill_single(*, conductors, tray="ladder", width_in=None, cable_rating_v=600, edition=2023):
    """Single-conductor cables in ladder, ventilated trough or wire mesh tray, 392.22(B)(1)(a) to (d).
    conductors: [(count, size, insulation type or outside diameter in.)]. width_in: check it, or None for the narrowest that complies."""
    t = Tables(edition); tray = tray.lower(); _scope(tray, cable_rating_v, "fill-single")
    if tray == "solid-bottom":
        raise ValueError("single conductors in solid bottom cable tray: 392.22(B)(1) covers ladder and ventilated trough tray (Table 392.22(B)(1): also wire mesh), and 392.22(B)(2) ventilated channel. 392.22(B) gives no fill rule for solid bottom tray. Not covered by this command.")
    if not conductors: raise ValueError("give at least one conductor: (count, size, insulation type or diameter in.)")
    cl = []
    for n, size, x in conductors:
        size, n = norm_size(size), int(n)
        if n < 1: raise ValueError("conductor count must be 1 or more")
        if ix(size) < ix("1/0"):
            raise ValueError(f"{size} AWG single conductor: 392.10(B)(1)(a) permits single-conductor cables and single insulated conductors in cable tray only in 1/0 AWG and larger. "
                             "(392.10(B)(1)(c) permits a single equipment grounding conductor of 4 AWG or larger, but 392.22(B)(1) gives no fill rule for it: leave it out of this list.)")
        d, a, src = _wire(t, size, x)
        g = "1000 kcmil or larger" if ix(size) >= ix("1000") else "250 through 900 kcmil" if ix(size) >= ix("250") else "1/0 through 4/0 AWG"
        cl.append({"count": n, "size": size, "diameter_in": round(d, 6), "area_in2": round(a, 6), "group": g, "source": src, "_d": d, "_a": a})
    grp = {c["group"] for c in cl}
    rules = (["a"] if grp == {"1000 kcmil or larger"} else ["b"] if grp == {"250 through 900 kcmil"} else ["c"] if "1000 kcmil or larger" in grp else []) + (["d"] if "1/0 through 4/0 AWG" in grp else [])
    big = [c for c in cl if c["group"] == "1000 kcmil or larger"]
    sum_d = sum(c["count"] * c["_d"] for c in cl); Sd = sum(c["count"] * c["_d"] for c in big)
    area = sum(c["count"] * c["_a"] for c in cl if c["group"] != "1000 kcmil or larger")
    tab = "392.22(B)(1)"
    def ev(r):
        w, out = float(r["width_in"]), []
        for k in rules:
            s = f"392.22(B)(1)({k})"
            if k == "a": out.append(_chk("Sum of diameters of all single conductors (all 1000 kcmil or larger) <= tray width", round(sum_d, 4), w, sum_d <= w + 1e-9, s, f"{w:g} in. tray"))
            if k == "b": L = float(r["col1_in2"]); out.append(_chk("Sum of cross-sectional areas of all single conductors (all 250 through 900 kcmil) <= Column 1", round(area, 4), L, area <= L + 1e-9, f"{s}; Table {tab} Column 1", f"{w:g} in. tray"))
            if k == "c":
                L = float(r["col2_in2_const"]) - float(r["col2_in2_sd"]) * Sd
                out.append(_chk("Sum of areas of the conductors smaller than 1000 kcmil <= Column 2 (Sd = sum of diameters of the 1000 kcmil and larger conductors)", round(area, 4), round(L, 4), area <= L + 1e-9,
                                f"{s}; Table {tab} Column 2, notes a and b", f"{w:g} in. tray: {r['col2_in2_printed']} = {r['col2_in2_const']} - {r['col2_in2_sd']} x {round(Sd, 4):g} = {round(L, 4):g} in2"))
            if k == "d": out.append(_chk("Sum of diameters of all single conductors (some are 1/0 through 4/0 AWG) <= tray width", round(sum_d, 4), w, sum_d <= w + 1e-9, s, f"{w:g} in. tray"))
        return out
    w, ok, checks = _pick(t, tab, width_in, ev)
    checks.insert(0, _chk("Single conductors 1/0 AWG or larger (smallest size the text permits in cable tray)", min((c["size"] for c in cl), key=ix), "1/0", True, "392.10(B)(1)(a)",
                          "the same item requires a type listed and marked on the surface for use in cable trays: not checked"))
    row = next((r for r in t.rows(tab) if w is not None and float(r["width_in"]) == w), None)
    res = {"rules": [f"392.22(B)(1)({k})" for k in rules], "tray": tray, "width_in": w, "pass": ok, "basis": "width given" if width_in is not None else "narrowest width in Table 392.22(B)(1) that complies"}
    if {"a", "d"} & set(rules): res["sum_diameters_in"] = round(sum_d, 6)
    if "c" in rules: res["Sd_in"] = round(Sd, 6)
    if {"b", "c"} & set(rules):
        res["area_in2"] = round(area, 6)
        res["allowable_in2"] = None if row is None else float(row["col1_in2"]) if "b" in rules else round(float(row["col2_in2_const"]) - float(row["col2_in2_sd"]) * Sd, 6)
    res["conductors"] = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cl]
    A = ["Single insulated conductors are permitted in cable tray only as 392.10(B)(1) allows (392.10), and 392.10(B)(1) sits under 392.10(B) In Industrial Establishments: where conditions of maintenance and supervision ensure that only qualified persons service the tray system. Not checked; whether the site qualifies is [JUDGMENT].",
         "The single conductors or conductor assemblies are evenly distributed across the tray (392.22(B)). The conductor sizes apply to copper and aluminum alike (392.22(B)).",
         f"Cables rated {cable_rating_v:g} V (2000 V or less, 392.22(B))."]
    if "a" in rules: A.append("392.22(B)(1)(a): the conductors are installed in a single layer; conductors bound together in circuit groups may be in other than a single layer. Not checked.")
    if "d" in rules: A.append("1/0 through 4/0 AWG present: 392.20(D) requires all single conductors in the tray in a single layer (circuit groups bound together excepted), and 392.10(B)(1)(a) limits ladder rung spacing to 225 mm (9 in.). Not checked.")
    if rules == ["d"] and "250 through 900 kcmil" in grp: A.append("1/0 through 4/0 AWG mixed with 250 through 900 kcmil and none of 1000 kcmil or larger: (b) applies only where all are 250 through 900 kcmil and (c) only with 1000 kcmil or larger present, so only (d) is checked, as the text states.")
    if any("sqrt" in c["source"] for c in cl): A.append("Conductor diameter derived from the Chapter 9 Table 5 area as sqrt(4 x area / pi): the Ch9-T5 data holds no diameter column. Give the diameter to use the printed or datasheet value.")
    if tray == "wire-mesh": A.append("Wire mesh tray: the 392.22(B)(1) text names ladder and ventilated trough; the Table 392.22(B)(1) title and heading add wire mesh.")
    W = [] if w is not None or width_in is not None else [f"No tray width in Table 392.22(B)(1) (widest 36 in.) holds these conductors under {', '.join(res['rules'])}."]
    inputs = {"edition": edition, "tray": tray, "width_in": width_in, "cable_rating_v": cable_rating_v, "conductors": [list(c) for c in conductors]}
    return _out(inputs, res, checks, A, t, W)

def tray_ampacity(*, kind, size, material="cu", temp=75, solid_cover_ft=0.0, arrangement="fill", ccc=3, required_a=None, tray="ladder", cable_rating_v=600, edition=2023):
    """Ampacity in cable tray, 392.80(A). kind: 'single' (392.80(A)(2), Table 310.17) or 'multi' (392.80(A)(1), Table 310.16).
    solid_cover_ft: longest continuous length of solid unventilated cover (0 = uncovered). arrangement: 'fill' (installed to the 392.22 fill rules),
    'spaced' (single layer, maintained space of one cable diameter: (A)(1)(c), (A)(2)(c)) or 'triangular-or-square' ((A)(2)(d))."""
    t = Tables(edition); tray = tray.lower(); material = material.lower(); size = norm_size(size); _scope(tray, cable_rating_v, "ampacity")
    if kind not in ("single", "multi"): raise ValueError("kind must be single or multi")
    if material not in ("cu", "al"): raise ValueError("material must be cu or al")
    if int(temp) not in (60, 75, 90): raise ValueError("temp must be 60, 75 or 90 (the Table 310.16 / 310.17 columns in the data)")
    if arrangement not in ARRANGE: raise ValueError(f"arrangement must be one of {', '.join(ARRANGE)}")
    if solid_cover_ft < 0: raise ValueError("solid_cover_ft must be 0 or more")
    if required_a is not None and required_a <= 0: raise ValueError("required_a must be more than 0")
    temp = int(temp); covered = solid_cover_ft > COVER_FT
    cov = f"covered: solid unventilated cover continuous for {solid_cover_ft:g} ft, more than 1.8 m (6 ft)" if covered else "uncovered"
    A, checks = [], []
    if 0 < solid_cover_ft <= COVER_FT:
        A.append(f"[JUDGMENT] A solid cover of {solid_cover_ft:g} ft is not 'continuously covered for more than 1.8 m (6 ft)', so the uncovered value is used; the text names only those two cases.")
    if kind == "single":
        if ccc != 3: raise ValueError("ccc applies to multiconductor cables: 392.80(A)(2) says the 310.15(C)(1) adjustment factors do not apply to single-conductor cables in cable tray.")
        if ix(size) < ix("1/0"):
            raise ValueError(f"{size} AWG single conductor: 392.10(B)(1)(a) permits single conductors in cable tray only in 1/0 AWG and larger, and 392.80(A)(2)(b) to (d) start at 1/0 AWG.")
        if arrangement == "triangular-or-square":
            raise ValueError("392.80(A)(2)(d): single conductors in a triangular or square configuration, uncovered tray, free airspace of not less than 2.15 x O.D.: the ampacity is that of two or three "
                             "single insulated conductors on a messenger per 310.15 (Informational Note: Table 310.20). Table 310.20 is not in the data, so no value is given.")
        if tray == "solid-bottom":
            raise ValueError("single conductors in solid bottom cable tray: " + ("Exception to (c) of 392.80(A)(2): in solid bottom tray the ampacity of spaced single conductors is determined by 310.14(B) (engineering supervision)" if arrangement == "spaced" else
                             "392.80(A)(2)(a) and (b) apply where installed according to 392.22(B), which gives no fill rule for solid bottom tray; for spaced conductors the Exception to (c) of 392.80(A)(2) sends solid bottom tray to 310.14(B)") + ". Not computed.")
        r, _ = t.one("310.17", lambda r: r["size"] == size); v = r[f"{material}{temp}"]
        if v == "": raise LookupError(f"Table 310.17 has no {material} {temp}C ampacity for {size}")
        base = float(v)
        if arrangement == "spaced" and not covered:
            sec, pct, what = "392.80(A)(2)(c)", 100, "single layer, maintained space of one cable diameter, uncovered: not over Table 310.17"
        else:
            k = "a" if ix(size) >= ix("600") else "b"; sec, pct = f"392.80(A)(2)({k})", SINGLE_PCT[k][covered]
            what = f"{'600 kcmil and larger' if k == 'a' else '1/0 AWG through 500 kcmil'}, {cov}: not over {pct} percent of Table 310.17"
            if arrangement == "spaced": A.append("392.80(A)(2)(c) applies only in uncovered tray; this tray is covered for more than 6 ft, so the covered value of (a) or (b) is used.")
        checks.append(_chk("Single conductor 1/0 AWG or larger (smallest size the text permits in cable tray)", size, "1/0", True, "392.10(B)(1)(a)"))
        A += ["Single insulated conductors are permitted in cable tray only as 392.10(B)(1) allows, under 392.10(B) In Industrial Establishments (qualified persons only). Not checked; whether the site qualifies is [JUDGMENT].",
              "The 310.15(C)(1) adjustment factors do not apply to single-conductor cables in cable tray (392.80(A)(2)); none applied."]
        if sec != "392.80(A)(2)(c)": A.append("Installed according to 392.22(B) (fill), as 392.80(A)(2)(a) and (b) require.")
        tabl, adj = "310.17", 1.0
    else:
        if arrangement == "triangular-or-square": raise ValueError("392.80(A)(2)(d) (triangular or square configuration) applies to single conductors; use kind single.")
        if arrangement == "spaced" and not covered:
            raise ValueError("392.80(A)(1)(c): multiconductor cables in a single layer in uncovered tray with maintained spacing of one cable diameter take the ambient-corrected free-air ampacity "
                             "of multiconductor cables (not more than three insulated conductors) per 310.14(B) (Informational Note: Informative Annex B, Table B.2(3)). That table is not in the data, so no value is given.")
        base, _ = t.ampacity(size, material, temp); tabl = "310.16"
        adj = t.adjustment_factor(ccc)[0] if ccc > 3 else 1.0; pct = MULTI_COVERED if covered else 100
        parts = (["(a)"] if ccc > 3 else []) + (["(b)"] if covered else [])
        sec = "392.80(A)(1)" + ("" if not parts else parts[0] if len(parts) == 1 else "(a), (b)")
        what = f"multiconductor cable, {ccc} current-carrying conductors, {cov}: Table 310.16" + (f" x {adj:g} (Table 310.15(C)(1))" if ccc > 3 else "") + (f" x {pct} percent" if covered else "")
        A.append(f"392.80(A)(1)(a): 310.15(C)(1) adjustment applies only to a cable with more than three current-carrying conductors and counts the conductors in the cable, not in the tray ({ccc} given).")
        if ccc > 3 and covered: A.append("392.80(A)(1)(a) and (b) applied together as a product: the text does not say how they combine (engineering practice).")
        if arrangement == "spaced": A.append("392.80(A)(1)(c) applies only in uncovered tray; this tray is covered for more than 6 ft, so (b) is used.")
    amp = round(base * adj * pct / 100, 2)
    checks.append(_chk(f"Ampacity in tray ({what})", amp, None, True, f"{sec}; Table {tabl}", f"Table {tabl} {material} {temp}C = {base:g} A"))
    res = {"section": sec, "kind": "single-conductor cables" if kind == "single" else "multiconductor cables", "size": size, "material": material, "temp_column_c": temp, "cover": cov,
           "table": tabl, "table_a": base, **({"adjustment_factor": adj} if kind == "multi" else {}), "percent": pct, "ampacity_a": amp}
    if required_a is not None:
        n = math.ceil(required_a / amp - 1e-9); res.update({"required_a": required_a, "per_phase": n})
        checks.append(_chk(("Conductors" if kind == "single" else "Cables") + " in parallel per phase x ampacity >= required ampacity", round(n * amp, 2), required_a, True, sec, f"{n} x {amp:g} A"))
        if n > 1: A.append("Parallel conductors: 310.10(G) applies, and 392.20(C) requires single conductors in parallel to be installed in groups of not more than one conductor per phase, neutral or grounded conductor.")
    A += [f"No ambient correction applied: the value is at the 30C basis of Table {tabl}. 392.80(A) mentions ambient correction only in (A)(1)(c) (free-air multiconductor ampacities); for another ambient apply the 310.15(B)(1) factor to this result.",
          f"Temperature column {temp}C as given: terminations limit it per 110.14(C) (Informational Note to 392.80(A)).",
          "392.80(A) makes the result subject to 310.14(A)(2): where more than one ampacity applies along the circuit (in and out of the tray), the lowest governs, except as its exception allows.",
          f"Cables rated {cable_rating_v:g} V (2000 V or less, 392.80(A))."]
    inputs = {"edition": edition, "kind": kind, "size": size, "material": material, "temp": temp, "solid_cover_ft": solid_cover_ft, "arrangement": arrangement, "tray": tray,
              "cable_rating_v": cable_rating_v, **({"ccc": ccc} if kind == "multi" else {}), **({"required_a": required_a} if required_a is not None else {})}
    return _out(inputs, res, checks, A, t)

OWN = {"fill-multi": {"cable", "width_in"}, "fill-single": {"conductor", "width_in"},
       "ampacity": {"kind", "size", "material", "temp", "solid_cover_ft", "arrangement", "ccc", "required_a"}}

def _triple(s, flag):
    p = [x.strip() for x in str(s).split(",")]
    if len(p) != 3: raise ValueError(f"{flag} takes COUNT,SIZE,{'DIAM' if flag == '--cable' else 'TYPE-or-DIAM'}, e.g. {'4,500,2.05' if flag == '--cable' else '16,500,XHHW-2'}; got {s!r}")
    return int(p[0]), p[1], p[2]

def _run(a):
    given = {k for k, v in vars(a).items() if v is not None and k in set().union(*OWN.values())}
    stray = sorted(given - OWN[a.mode])
    if stray: raise ValueError(f"{', '.join({'width_in': '--width', 'required_a': '--required'}.get(x, '--' + x.replace('_', '-')) for x in stray)} not used by {a.mode}")
    common = {"tray": a.tray, "cable_rating_v": a.cable_rating_v, "edition": a.edition}
    if a.mode == "fill-multi":
        if not a.cable: raise ValueError("fill-multi needs --cable COUNT,SIZE,DIAM (one per cable type)")
        cab = []
        for s in a.cable:
            n, size, d = _triple(s, "--cable")
            try: cab.append((n, size, float(d)))
            except ValueError: raise ValueError(f"--cable diameter must be a number in inches; got {d!r}") from None
        return fill_multi(cables=cab, width_in=a.width_in, **common)
    if a.mode == "fill-single":
        if not a.conductor: raise ValueError("fill-single needs --conductor COUNT,SIZE,TYPE-or-DIAM (one per conductor type)")
        return fill_single(conductors=[_triple(s, "--conductor") for s in a.conductor], width_in=a.width_in, **common)
    if not a.kind or not a.size: raise ValueError("ampacity needs --kind single|multi and --size")
    return tray_ampacity(**{k: getattr(a, k) for k in OWN["ampacity"] if getattr(a, k) is not None}, **common)

def _add_args(p):
    p.add_argument("mode", choices=sorted(OWN), help="fill-multi: 392.22(A)(1)/(A)(3); fill-single: 392.22(B)(1); ampacity: 392.80(A)")
    p.add_argument("--tray", default="ladder", choices=TRAYS)
    p.add_argument("--width", type=float, dest="width_in", help="fill: inside tray width to check, in. (a row of the table); omit for the narrowest width that complies")
    p.add_argument("--cable", action="append", metavar="COUNT,SIZE,DIAM", help="fill-multi: COUNT cables whose largest conductor is SIZE, cable outside diameter DIAM in. (datasheet); repeat per cable type")
    p.add_argument("--conductor", action="append", metavar="COUNT,SIZE,TYPE|DIAM", help="fill-single: COUNT single conductors of SIZE, insulation TYPE (Chapter 9 Table 5: THHN, THWN, THWN-2, XHHW, XHHW-2, XHH) or outside diameter DIAM in.; repeat")
    p.add_argument("--kind", choices=["single", "multi"], help="ampacity: single-conductor cables (392.80(A)(2), Table 310.17) or multiconductor cables (392.80(A)(1), Table 310.16)")
    p.add_argument("--size", help="ampacity: conductor size"); p.add_argument("--material", choices=["cu", "al"], help="ampacity: default cu")
    p.add_argument("--temp", type=int, choices=[60, 75, 90], help="ampacity: table temperature column, C (default 75)")
    p.add_argument("--solid-cover-ft", type=float, dest="solid_cover_ft", help="ampacity: longest continuous length of SOLID UNVENTILATED cover on the tray, ft (default 0 = uncovered; more than 6 ft = covered)")
    p.add_argument("--arrangement", choices=ARRANGE, help="ampacity: fill (default; installed to the 392.22 fill rules), spaced (single layer, maintained space of one cable diameter), triangular-or-square (392.80(A)(2)(d))")
    p.add_argument("--ccc", type=int, help="ampacity, multi: current-carrying conductors in the cable (default 3)")
    p.add_argument("--required", type=float, dest="required_a", help="ampacity: required ampacity, A: returns conductors (or cables) in parallel per phase")
    p.add_argument("--cable-rating-v", type=float, default=600, help="cable voltage rating, V (default 600); over 2000 V is refused (392.22(C), 392.80(B))")
    p.add_argument("--edition", type=int, default=2023)

CLI = {"name": "tray", "help": "cable tray fill 392.22(A)(1), (A)(3), (B)(1) and tray ampacity 392.80(A), cables rated 2000 V or less", "add_args": _add_args, "run": _run}
