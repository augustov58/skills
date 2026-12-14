"""Underground duct bank ampacity (NEC 2023): three single conductors per duct, 1, 3 or 6 loaded ducts (one circuit per duct).
2001-35,000 V: Table 315.60(C)(11) Cu / 315.60(C)(12) Al on the 315.60(F) basis; ambient by Equation 315.60(D)(4); depth by 315.60(D)(2).
0-2000 V: Informative Annex B Table B.2(7) with its own ambient block and the B.3 depth rule; usable only as an ampacity determined
under engineering supervision (310.14(A)(1), 310.14(B)). A case outside a table's basis is refused with the section that sends it
to a calculation; no table cell is extrapolated or interpolated. Transcript line for every number: references/ductbank.md."""
import math
from .data import Tables, norm_size
from .engine import _chk

CLASS = {"0-2000": "lv", "lv": "lv", "2001-5000": "v2001_5000", "5kv": "v2001_5000",
         **{k: "v5001_35000" for k in ("5001-35000", "8kv", "15kv", "25kv", "35kv")}}
COL = {"v2001_5000": ("2001-5000 V", 5.0), "v5001_35000": ("5001-35,000 V", 35.0), "lv": ("0-2000 V", 2.0)}   # column name, highest rated kV
ROW = {1: "one", 3: "three", 6: "six"}; DETAIL = {1: 1, 3: 2, 6: 3}                    # circuits -> table row block, figure detail
LV_COL = {(60, 50): "rho60_lf50", (90, 100): "rho90_lf100", (120, 100): "rho120_lf100"}  # Table B.2(7) RHO / load factor columns
EARTH_C = 20          # 315.60(F)(1); Table B.2(7) title
BASIS_IN = 30         # 315.60(F)(7) 750 mm (30 in.) to the top of the duct bank; Figure B.2(1) Note 1 for Table B.2(7)
PER_FT = 0.06         # 315.60(D)(2)(b); B.3(b): 6 percent per 300 mm (1 ft) deeper
PART_PCT = 25         # 315.60(D)(2)(a); B.3(a): deeper parts under 25 percent of the run need no decrease
NM = "a Neher-McGrath program such as CYMCAP or ELEK"

def _refuse(why, cite, lv):
    route = ("ampacity determined under engineering supervision (310.14(A)(1), Equation 310.14(B)) with " + NM +
             " (Annex B B.2: these tables were calculated by the Neher-McGrath method; B.3 and Figure B.3 are informative)") if lv else \
            ("ampacity calculated under engineering supervision (315.60(A)(1), Equation 315.60(B)) with " + NM + " (IEEE 835 per 315.60(C) Informational Note No. 1)")
    raise ValueError(f"REFUSED: {why} [{cite}]. No table value is extrapolated or interpolated. Route: {route}.")

def ductbank(*, voltage_class, size, circuits, material="cu", temp=None, ambient_c=EARTH_C, depth_in=BASIS_IN, deep_pct=100,
             rho=90, load_factor=100, arrangement="figure", kv=None, load_a=None, load_mva=None, edition=2023):
    t = Tables(edition); material = str(material).lower(); size = norm_size(size)
    col = CLASS.get(str(voltage_class).lower().replace(" ", "").replace(",", ""))
    if col is None: raise ValueError(f"voltage_class must be one of {sorted(CLASS)}")
    lv = col == "lv"; cname, kv_max = COL[col]
    if material not in ("cu", "al"): raise ValueError("material must be cu or al")
    if arrangement not in ("figure", "other"): raise ValueError("arrangement must be figure or other")
    if int(circuits) != circuits or circuits < 1: raise ValueError("circuits must be a whole number >= 1")
    if depth_in <= 0: raise ValueError("depth_in must be > 0")
    if not 0 <= deep_pct <= 100: raise ValueError("deep_pct must be 0 to 100")
    for n, v in (("kv", kv), ("load_a", load_a), ("load_mva", load_mva)):
        if v is not None and v <= 0: raise ValueError(f"{n} must be > 0")
    if load_a is not None and load_mva is not None: raise ValueError("give load_a or load_mva, not both")
    if load_mva is not None and kv is None: raise ValueError("load_mva needs kv (line-to-line operating voltage)")
    if kv is not None and kv > kv_max: raise ValueError(f"{kv} kV is above the {cname} rating of the cables in this column; choose the column for the cable's voltage rating")
    tab = "Table B.2(7)" if lv else f"Table 315.60(C)({11 if material == 'cu' else 12})"; tid = tab[6:]
    fig = "Figure B.2(1)" if lv else "Figure 315.60(D)(3)"; arr_cite = "Table B.2(7) title" if lv else "315.60(F)(2)"
    # --- the table basis: anything else is refused ---------------------------------------------
    if arrangement == "other": _refuse(f"arrangement other than {fig} Details 1 to 3 (190 mm (7.5 in.) duct spacing as drawn)", arr_cite, lv)
    if circuits > 6: _refuse(f"{circuits} loaded circuits: the largest arrangement the table gives is six ({fig} Detail 3)", arr_cite, lv)
    if circuits not in ROW:
        b5 = "; B.5 (informative) gives factors for two or four ducts in one horizontal row, not implemented here" if lv and circuits in (2, 4) else ""
        _refuse(f"{circuits} loaded circuits: the table gives 1, 3 or 6 ({fig} Detail 1, 2, 3){b5}", arr_cite + ("; B.5" if b5 else ""), lv)
    if lv:
        if temp is not None and str(temp).upper().replace("C", "").strip() != "75": _refuse(f"conductor temperature {temp}: Table B.2(7) gives values for 75 C only", "Table B.2(7) title", lv)
        key = LV_COL.get((rho, load_factor))
        if key is None: _refuse(f"RHO {rho:g} / load factor {load_factor:g} percent: Table B.2(7) prints only RHO 60 / LF 50, RHO 90 / LF 100, RHO 120 / LF 100", "Table B.2(7) columns; B.3", lv)
        tc = 75
    else:
        if temp is None: raise ValueError("give temp 90 (MV-90) or 105 (MV-105): the conductor temperature rating")
        try: tc = int(str(temp).upper().replace("MV-", "").replace("C", "").strip())
        except ValueError: raise ValueError(f"temp {temp!r}: give 90 or 105") from None
        if tc not in (90, 105): _refuse(f"conductor temperature {tc} C: the tables are based on 90 C and 105 C conductors (Table 315.10(A) gives the rating)", "315.60(F)(5)", lv)
        if rho != 90: _refuse(f"thermal resistivity Rho {rho:g}: the tables are based on Rho 90", "315.60(F)(4)", lv)
        if load_factor != 100: _refuse(f"load factor {load_factor:g} percent: the tables are based on 100 percent", "315.60(F)(3)", lv)
    # --- base ampacity ----------------------------------------------------------------------------
    c = f"{material}_{circuits}duct_{key}" if lv else f"{col}_{tc}"
    try: r, _ = t.one(tid, (lambda r: r["size"] == size) if lv else (lambda r: r["circuits"] == ROW[circuits] and r["size"] == size))
    except LookupError: _refuse(f"{tab} has no row for {size} (sizes printed: {', '.join(dict.fromkeys(x['size'] for x in t.rows(tid)))}); a size between rows is not interpolated", tab, lv)
    if r[c] == "": _refuse(f"{tab} prints a dash for {size} in the {cname} " + ("column" if lv else f"{tc} C column ({ROW[circuits]} circuit block)"), tab, lv)
    base = float(r[c]); assumptions, warnings = [], []
    # --- ambient earth temperature ------------------------------------------------------------------
    a = float(ambient_c)
    if lv:
        band = next((b for b in t.rows("B.2(7)-ambient") if float(b["ambient_c"].split("-")[0]) - 1 < a <= float(b["ambient_c"].split("-")[1])), None)
        if band is None: _refuse(f"ambient earth {a:g} C: the Table B.2(7) correction block covers 6 to 30 C", "Table B.2(7) correction factors", lv)
        t.prov("B.2(7)-ambient", band); fa = float(band[f"{material}_{circuits}duct"])
        amb_basis = f"Table B.2(7) correction factors, {band['ambient_c']} C row (table based on {EARTH_C} C earth)"
        if a < float(band["ambient_c"].split("-")[0]): assumptions.append(f"{a:g} C lies between two rows of the Table B.2(7) correction block; the warmer row ({band['ambient_c']} C) is used.")
    else:
        if a >= tc: raise ValueError(f"ambient earth {a:g} C is not below the {tc} C conductor rating")
        fa = math.sqrt((tc - a) / (tc - EARTH_C))
        amb_basis = f"Equation 315.60(D)(4): sqrt((Tc - Ta') / (Tc - Ta)) = sqrt(({tc} - {a:g}) / ({tc} - {EARTH_C})); Tc {tc} C (315.60(F)(5)), Ta {EARTH_C} C table earth (315.60(F)(1)), Ta' {a:g} C"
        if a != EARTH_C:
            assumptions.append("Ambient corrected with Equation 315.60(D)(4), not Table 315.60(D)(4). 315.60(D)(4) allows either, but the table's factors are for ambients other than "
                               "40 C (its heading; the in-air basis of 315.60(E)(2)), so they are not 1.00 at the 20 C earth basis of the underground tables (315.60(F)(1)). Reading of the text.")
    # --- depth to the top of the duct bank -------------------------------------------------------------
    s = ("B.3" if lv else "315.60(D)(2)"); deeper = depth_in - BASIS_IN
    bcite = "Figure B.2(1) Note 1" if lv else "315.60(F)(7)"
    if deeper <= 0:
        fd, dnote, dcite = 1.0, f"not deeper than the {BASIS_IN} in. basis: no adjustment", s + ("(b)" if lv else "")
    elif deep_pct < PART_PCT:
        fd, dnote, dcite = 1.0, f"{depth_in:g} in. over {deep_pct:g} percent of the run, less than {PART_PCT} percent: no decrease" + (" (B.3(a) is worded for parts deepened to avoid obstructions)" if lv else ""), s + "(a)"
    else:
        fd = 1 - PER_FT * deeper / 12
        if fd <= 0: raise ValueError(f"{depth_in:g} in. gives a depth factor of {fd:.3f}: no ampacity")
        dnote, dcite = f"{deeper:g} in. deeper than the {BASIS_IN} in. basis: {deeper / 12:g} ft x {PER_FT * 100:g} percent = {round(PER_FT * deeper / 12 * 100, 2):g} percent off", s + "(b)"
        assumptions.append(f"Assumption: the {PER_FT * 100:g} percent per 300 mm (1 ft) derating is applied in proportion for a part of a foot and is not compounded: "
                           f"factor = 1 - {PER_FT} x (inches deeper / 12). The text does not say how a part of a foot is treated.")
        if deep_pct == 100: assumptions.append(f"The whole run is taken at {depth_in:g} in. If the deeper parts total less than {PART_PCT} percent of the run length, give --deep-pct ({s}(a)).")
    amp = base * fa * fd
    res = {"table": f"{tab} ({'copper' if material == 'cu' else 'aluminum'}), " + (f"0-2000 V, RHO {rho:g} / LF {load_factor:g}, 75 C conductor" if lv else f"{cname} column, MV-{tc} ({tc} C)"),
           "arrangement": f"{fig} Detail {DETAIL[circuits]}: {circuits} loaded circuit{'s' if circuits > 1 else ''}, three single conductors per duct",
           "base_ampacity_a": base, "ambient_factor": round(fa, 4), "ambient_basis": amb_basis, "depth_factor": round(fd, 4),
           "depth_basis": f"{depth_in:g} in. to the top of the bank; {dnote} [{dcite}; basis {BASIS_IN} in. per {bcite}]", "ampacity_per_circuit_a": round(amp, 2)}
    checks = ([_chk("Table column for RHO / load factor", f"{rho:g} / {load_factor:g}", "60 / 50, 90 / 100, 120 / 100", True, "Table B.2(7)")] if lv else
              [_chk("Thermal resistivity (Rho) at the table basis", rho, 90, True, "315.60(F)(4)"), _chk("Load factor at the table basis, percent", load_factor, 100, True, "315.60(F)(3)"),
               _chk("Conductor temperature rating in the table", tc, "90 or 105", True, "315.60(F)(5)")])
    checks += [_chk(f"Arrangement per {fig}", f"Detail {DETAIL[circuits]}", "Detail 1, 2 or 3", True, arr_cite),
               _chk("Depth to the top of the duct bank, in.", depth_in, BASIS_IN, True, dcite, dnote)]
    # --- operating voltage and load -------------------------------------------------------------------
    if kv is not None:
        res["mva_per_circuit"] = round(math.sqrt(3) * kv * amp / 1000, 4)
        assumptions.append("MVA per circuit = sqrt(3) x kV x A / 1000: three-phase, kV line-to-line.")
    if load_mva is not None: load_a = load_mva * 1000 / (math.sqrt(3) * kv)
    if load_a is not None:
        n = math.ceil(load_a / amp - 1e-9)
        res.update({"load_a": round(load_a, 2), "one_circuit_carries_load": amp >= load_a - 1e-9, "circuits_n": n, "circuits_n_plus_1": n + 1})
        checks += [_chk("One circuit carries the load", round(amp, 2), round(load_a, 2), amp >= load_a - 1e-9, tab),
                   _chk("N+1 circuits not more than the loaded circuits the per-circuit ampacity is for", n + 1, circuits, n + 1 <= circuits, arr_cite,
                        f"N = {n}; with more loaded circuits in the bank rerun with circuits 3 or 6; above six the tables do not apply")]
        assumptions.append(f"N = load / per-circuit ampacity rounded up, at the ampacity for {circuits} loaded circuit{'s' if circuits > 1 else ''}; the N+1 check takes all N+1 circuits as loaded in this bank (engineering practice).")
    # --- what the table value stands on ------------------------------------------------------------------
    assumptions.append("Each duct holds the three conductors of one circuit (table title); a neutral or grounding conductor in the duct is not addressed by the table. "
                       f"Every loaded circuit is taken at {'the column load factor' if lv else '100 percent load factor (315.60(F)(3))'}.")
    if not lv and tc == 105:
        assumptions.append(f"110.40 permits terminations to be based on the 90 C rating and ampacity of these tables unless otherwise identified: the 90 C value in this row is {r[col + '_90']} A "
                           "before correction. The MV-105 value assumes terminations identified for 105 C.")
    assumptions.append(("310.14(A)(2)" if lv else "315.60(A)(2)") + ": where another part of the circuit has a lower ampacity (riser, tray, another bank), the lowest governs, unless the lower parts total "
                       "no more than the lesser of 3.0 m (10 ft) or 10 percent of the circuit (its Exception). Minimum cover is not checked" + ("." if lv else " (315.60(F)(6) points to 305.15)."))
    if lv:
        assumptions.append("75 C conductor temperature (table title), types RHW, THHW, THW, THWN, XHHW, USE (column heads). Termination temperature limits (110.14(C)) are not checked.")
        warnings.append("Annex B is informative: it is not part of the requirements of the NEC (Annex B preamble). 310.15(A) sets 0-2000 V ampacities from Tables 310.16 through 310.21 only; "
                        "310.14(A)(1) allows ampacities determined under engineering supervision as provided in 310.14(B), and Annex B (B.1) is application information for ampacities "
                        "calculated under engineering supervision. Use this value only as an ampacity determined under engineering supervision; without that, the code route is Table 310.16 "
                        "with 310.15(B) and 310.15(C) (command: feeder).")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    inputs = {"edition": edition, "voltage_class": voltage_class, "material": material, "size": size, "temp": temp, "circuits": circuits, "ambient_c": ambient_c,
              "depth_in": depth_in, "deep_pct": deep_pct, "rho": rho, "load_factor": load_factor, "arrangement": arrangement, "kv": kv, "load_a": load_a if load_mva is None else None, "load_mva": load_mva}
    return {"inputs": inputs, "result": res, "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def _add_args(p):
    p.add_argument("--class", dest="voltage_class", required=True, help="cable voltage class: 0-2000 (or lv) = Annex B Table B.2(7); 2001-5000 (or 5kv); 5001-35000 (or 8kv, 15kv, 25kv, 35kv)")
    p.add_argument("--material", default="cu", choices=["cu", "al"]); p.add_argument("--size", required=True)
    p.add_argument("--temp", help="conductor temperature rating, 2001 V and up: 90 (MV-90) or 105 (MV-105); required there")
    p.add_argument("--circuits", "--ducts", dest="circuits", type=int, required=True, help="loaded circuits in the bank, one per duct: 1, 3 or 6 (figure Detail 1, 2, 3)")
    p.add_argument("--ambient", dest="ambient_c", type=float, default=EARTH_C, help=f"ambient earth temperature, C (default {EARTH_C} = table basis)")
    p.add_argument("--depth-in", type=float, default=BASIS_IN, help=f"depth to the top of the duct bank, in. (default {BASIS_IN} = table basis)")
    p.add_argument("--deep-pct", type=float, default=100, help="percent of the run length at that depth (default 100)")
    p.add_argument("--rho", type=float, default=90, help="soil thermal resistivity, C-cm/W (default 90)"); p.add_argument("--load-factor", type=float, default=100, help="percent (default 100)")
    p.add_argument("--arrangement", default="figure", choices=["figure", "other"], help="other = not as drawn in the figure's Details 1 to 3 (refused)")
    p.add_argument("--kv", type=float, help="operating voltage, kV line-to-line (MVA per circuit)")
    p.add_argument("--load-a", type=float, help="load, A"); p.add_argument("--load-mva", type=float, help="load, MVA (needs --kv)")
    p.add_argument("--edition", type=int, default=2023)

CLI = {"name": "ductbank", "help": "underground duct bank ampacity: Tables 315.60(C)(11)/(C)(12) (2001-35,000 V), Annex B Table B.2(7) (0-2000 V)",
       "add_args": _add_args, "run": lambda a: ductbank(**{k: v for k, v in vars(a).items() if k != "cmd"})}
