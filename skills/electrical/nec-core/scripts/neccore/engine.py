"""Layer 1: feeder chain. Pure functions over Tables; every check carries its code citation.
Section citations in this file were entered by the model and are listed in
references/verification.md for the engineer of record to confirm against the code book."""
import math
from .data import Tables, SIZES, FAMILY, INS_TEMP, norm_size

CONDUIT_CLASS = {"EMT": "steel", "RMC": "steel", "IMC": "steel", "PVC40": "pvc", "PVC80": "pvc"}   # Chapter 9 Table 9 conduit column
SMALL = {"cu": {"14": 15, "12": 20, "10": 30}, "al": {"12": 15, "10": 25}}   # 240.4(D)

def _chk(name, value, limit, ok, cite, note=""):
    return {"check": name, "value": value, "limit": limit, "pass": bool(ok), "citation": cite, **({"note": note} if note else {})}

def conductor_ampacity(t, size, material, insulation, term_temp, ambient_c, ccc, sets):
    ins_t = INS_TEMP[insulation]
    base, _ = t.ampacity(size, material, ins_t)
    fa, _ = t.ambient_factor(ambient_c, ins_t)
    fc, _ = t.adjustment_factor(ccc)
    derated = base * fa * fc * sets
    term, _ = t.ampacity(size, material, min(term_temp, ins_t))
    term *= sets
    return {"base_per_set": base, "ins_temp_c": ins_t, "ambient_factor": fa, "adjustment_factor": fc,
            "derated": round(derated, 2), "termination": term, "allowable": round(min(derated, term), 2)}

def voltage_drop(t, size, material, conduit, amps, length_ft, voltage, phases, pf, sets):
    r, x, _ = t.impedance(size, material, CONDUIT_CLASS.get(conduit, conduit))   # a raceway type, or a Table 9 column: steel, pvc, al
    z = r * pf + x * math.sin(math.acos(pf))                      # Ch 9 Table 9, Note 2 (effective Z)
    k = math.sqrt(3) if phases == 3 else 2.0
    vd = k * (amps / sets) * z * length_ft / 1000.0
    return {"r_ohm_per_kft": r, "x_ohm_per_kft": x, "z_eff_ohm_per_kft": round(z, 5), "vd_volts": round(vd, 3), "vd_pct": round(100 * vd / voltage, 3)}

def size_feeder(*, voltage, phases=3, continuous_a=0.0, noncontinuous_a=0.0, material="cu", insulation="THHN",
                term_temp=75, ambient_c=30, ccc=None, sets=1, neutral=True, neutral_is_ccc=False, conduit="EMT",
                length_ft=None, pf=0.85, vd_limit_pct=3.0, ocpd=None, ocpd_100pct_rated=False, edition=2023):
    t = Tables(edition); material = material.lower(); insulation = insulation.upper(); conduit = conduit.upper()
    if insulation not in INS_TEMP: raise ValueError(f"insulation must be one of {sorted(INS_TEMP)}")
    if conduit not in CONDUIT_CLASS: raise ValueError(f"conduit must be one of {sorted(CONDUIT_CLASS)}")
    if phases not in (1, 3): raise ValueError("phases must be 1 or 3")
    if sets < 1: raise ValueError("sets must be >= 1")
    if material not in ("cu", "al"): raise ValueError("material must be 'cu' or 'al'")
    if not voltage or voltage <= 0: raise ValueError("voltage must be > 0")
    if continuous_a < 0 or noncontinuous_a < 0: raise ValueError("continuous_a and noncontinuous_a must be >= 0")
    if length_ft is not None and length_ft < 0: raise ValueError("length_ft must be >= 0")
    if not 0 < pf <= 1: raise ValueError("pf must be greater than 0 and not more than 1")
    hots = 3 if phases == 3 else 2
    if ccc is None: ccc = hots + (1 if (neutral and neutral_is_ccc) else 0)
    if ccc < 1: raise ValueError("ccc must be >= 1")
    assumptions, warnings, checks = [], [], []
    if phases == 1: assumptions.append("Single-phase taken as 2 circuit conductors plus a neutral when neutral=True (3-wire). For a 2-wire circuit pass neutral=False.")
    if neutral: assumptions.append("Neutral taken the same size as the ungrounded conductors; it is not sized from the neutral load.")
    if neutral and not neutral_is_ccc and ccc == hots:
        assumptions.append("Neutral not counted as a current-carrying conductor: taken as carrying only unbalanced current (310.15(E)(1)). Pass neutral_is_ccc for two phases and the neutral of a 4-wire wye system, or where the major part of the load is nonlinear (310.15(E)(2), (E)(3)).")
    if sets > 1 and ccc > 3: warnings.append(f"ccc={ccc} with sets={sets} means the sets share a raceway: the ampacity adjustment uses ccc={ccc}, but the raceway below is sized for one set only. Size the shared raceway separately.")
    load = continuous_a + noncontinuous_a
    if load <= 0: raise ValueError("load must be > 0 A")
    design = load if ocpd_100pct_rated else noncontinuous_a + 1.25 * continuous_a
    assumptions.append("OCPD assembly listed for 100% continuous operation, so the 125% multiplier is not applied (215.2(A)(1) Exception No. 1; 215.3 exception)." if ocpd_100pct_rated
                       else "Design current = noncontinuous + 125% of continuous (215.2(A)(1), 215.3).")
    # --- overcurrent device -------------------------------------------------
    if ocpd is None:
        ocpd, _ = t.next_ocpd(design)
    else:
        ocpd = int(ocpd)
        if ocpd not in t.std_ocpd(): warnings.append(f"{ocpd} A is not a standard rating in Table 240.6(A).")
    checks.append(_chk("OCPD rating >= design current", ocpd, round(design, 2), ocpd >= design - 1e-9, "215.3; Table 240.6(A)"))
    if INS_TEMP[insulation] == 75 and insulation == "XHHW":
        assumptions.append("XHHW taken at 75C (wet location rating).")
    # --- conductor selection --------------------------------------------------
    try: t.ambient_factor(ambient_c, INS_TEMP[insulation])
    except LookupError: raise ValueError(f"Table 310.15(B)(1)(1) gives no ambient correction factor for a {INS_TEMP[insulation]}C conductor ({insulation}) at {ambient_c}C ambient: this insulation cannot be used at that ambient.") from None
    cands = [s for s in SIZES if SIZES.index(s) >= SIZES.index("14" if material == "cu" else "12")]
    if sets > 1: cands = [s for s in cands if SIZES.index(s) >= SIZES.index("1/0")]
    def passes(size):
        try: a = conductor_ampacity(t, size, material, insulation, term_temp, ambient_c, ccc, sets)
        except LookupError: return None
        c = [_chk("Termination-temperature ampacity >= design current", a["termination"], round(design, 2), a["termination"] >= design - 1e-9, "215.2(A)(1); 110.14(C)(1)"),
             _chk("Corrected and adjusted ampacity >= load", a["derated"], round(load, 2), a["derated"] >= load - 1e-9, "215.2(A)(2); 310.15(B), 310.15(C)(1)",
                  "compared with the load itself; the 125% of 215.2(A)(1) is the termination check above, taken without correction or adjustment")]
        if ocpd <= 800:
            try: nxt = t.next_ocpd(a["allowable"])[0]
            except LookupError: nxt = None
            ok = nxt is not None and ocpd <= nxt
            c.append(_chk("Conductor protected by OCPD (next standard size up permitted, 800 A or less)", ocpd, nxt, ok, "240.4(B); Table 240.6(A)", f"allowable ampacity {a['allowable']} A"))
        else:
            c.append(_chk("Conductor ampacity >= OCPD rating (over 800 A)", a["allowable"], ocpd, a["allowable"] >= ocpd - 1e-9, "240.4(C)"))
        lim = SMALL[material].get(size)
        if lim is not None and sets == 1:
            c.append(_chk("Small conductor OCPD limit", ocpd, lim, ocpd <= lim, "240.4(D)"))
        return a, c
    ampacity_size = None
    for s in cands:
        res = passes(s)
        if res and all(x["pass"] for x in res[1]): ampacity_size = s; break
    if ampacity_size is None:
        raise ValueError(f"no single conductor size up to 2000 kcmil satisfies ampacity and protection with sets={sets}; increase sets.")
    size, governing = ampacity_size, "ampacity and overcurrent protection"
    # --- voltage drop (recommendation, not a requirement) ---------------------
    vd = None
    if length_ft:
        vd_cite = "Chapter 9 Table 9 Note 2; 215.2(A)(2) Informational Note No. 2 (recommendation only)"
        def _vd(s):
            try: return voltage_drop(t, s, material, conduit, load, length_ft, voltage, phases, pf, sets)
            except LookupError: return None
        vd = _vd(size)
        if vd is None:                                              # Table 9 prints no row for this size (700, 800, 900, 1250 and up)
            warnings.append(f"Chapter 9 Table 9 has no row for {size}; voltage drop not computed.")
            if vd_limit_pct is not None:
                checks.append(_chk("Voltage drop within design limit", None, vd_limit_pct, False, vd_cite, f"not computed: Table 9 has no {size} row. Use a size the table lists or the manufacturer's impedance."))
        else:
            while vd_limit_pct is not None and vd["vd_pct"] > vd_limit_pct:
                nxt = next(((s, v) for s in SIZES[SIZES.index(size) + 1:] for v in [_vd(s)] if v), None)   # skip sizes Table 9 does not print
                if nxt is None: warnings.append(f"voltage drop limit not met at {size}, the largest size in Chapter 9 Table 9; increase sets."); break
                (size, vd), governing = nxt, "voltage drop"
            checks.append(_chk("Voltage drop within design limit", vd["vd_pct"], vd_limit_pct, vd_limit_pct is None or vd["vd_pct"] <= vd_limit_pct,
                               vd_cite, f"{vd['vd_volts']} V at {load} A, {length_ft} ft, pf {pf}"))
    amp, c2 = passes(size); checks += c2
    if term_temp == 75 and (ocpd <= 100 or SIZES.index(size) <= SIZES.index("1")):
        why = "on a circuit rated 100 A or less" if ocpd <= 100 else f"with {size} AWG conductors (110.14(C)(1)(a) also covers terminations marked for 14 AWG through 1 AWG)"
        assumptions.append(f"75C terminations assumed {why}. 110.14(C)(1)(a) defaults to 60C unless the equipment is listed and marked for 75C. Confirm the marking or rerun with term_temp=60.")
    if term_temp == 90:
        assumptions.append("90C terminations assumed. 110.14(C)(1) allows ampacity above the 60C or 75C value only where the equipment is listed and identified for use with such conductors. Confirm the listing or rerun with term_temp=75.")
    if ocpd <= 800 and amp["allowable"] < ocpd - 1e-9:
        assumptions.append(f"Next standard size up relied on: {ocpd} A device on conductors with {amp['allowable']} A allowable ampacity, which covers the {load} A load (215.2(A)(2)). 240.4(B)(1) does not permit this on a branch circuit supplying more than one receptacle for cord-and-plug-connected portable loads; this circuit is taken not to be one.")
    if sets > 1:
        checks.append(_chk("Parallel conductors 1/0 AWG or larger", size, "1/0", True, "310.10(G)(1)"))
        assumptions.append("Parallel sets must be same length, material, size, insulation and termination method (310.10(G)(2)).")
        if ccc <= 3: assumptions.append("Each parallel set assumed in its own raceway.")
    # --- equipment grounding conductor -----------------------------------------
    egc, _ = t.egc(ocpd, material); egc_note = "Table 250.122 by OCPD rating"
    if size != ampacity_size:
        need = t.cmil(egc)[0] * t.cmil(size)[0] / t.cmil(ampacity_size)[0]
        egc = next(s for s in SIZES if t.cmil(s)[0] >= need - 1e-6)
        egc_note = f"increased in proportion to ungrounded conductors ({ampacity_size} to {size}), needs >= {round(need)} cmil"
    if SIZES.index(egc) > SIZES.index(size): egc, egc_note = size, egc_note + "; capped at circuit conductor size (250.122(A))"
    checks.append(_chk("EGC size", egc, egc_note, True, "250.122(A), 250.122(B)" + (", 250.122(F)" if sets > 1 else "")))
    if sets > 1: assumptions.append("Full-size EGC installed in each raceway (250.122(F)).")
    # --- raceway fill ----------------------------------------------------------
    fam = FAMILY[insulation]; n = hots + (1 if neutral else 0) + 1
    try:
        area = (n - 1) * t.wire_area(size, fam)[0] + t.wire_area(egc, fam)[0]
        pct, _ = t.fill_pct(n)
        cap = lambda r: float(r["area40_in2"]) if abs(pct - 0.40) < 1e-9 else float(r["area100_in2"]) * pct   # use the table's own 40% column
        pick = next((r for r in t.conduits(conduit) if cap(r) >= area - 1e-9), None)
        if pick: t.prov(t.conduit_table(conduit), pick)
        raceway = {"type": conduit, "trade_size": pick["trade_size"] if pick else None, "conductor_area_in2": round(area, 4),
                   "allowable_fill_in2": round(cap(pick), 4) if pick else None, "fill_pct_limit": int(pct * 100), "conductors_per_raceway": n}
        if not pick: warnings.append(f"no {conduit} trade size in data fits {area:.3f} in2 at {int(pct*100)}% fill.")
        checks.append(_chk("Raceway fill", round(area, 4), raceway["allowable_fill_in2"], bool(pick), "Chapter 9 Table 1, Table 4, Table 5",
                           "neutral same size as phase; insulated EGC of the same insulation family"))
    except LookupError as e:
        raceway = None; warnings.append(f"raceway fill not computed: {e}")
        checks.append(_chk("Raceway fill", None, None, False, "Chapter 9 Table 1, Table 4, Table 5", f"not computed: {e}"))
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return {"inputs": {"edition": edition, "voltage": voltage, "phases": phases, "continuous_a": continuous_a, "noncontinuous_a": noncontinuous_a, "material": material,
                       "insulation": insulation, "term_temp": term_temp, "ambient_c": ambient_c, "ccc": ccc, "sets": sets, "neutral": neutral, "conduit": conduit,
                       "length_ft": length_ft, "pf": pf, "vd_limit_pct": vd_limit_pct},
            "result": {"load_a": load, "design_a": round(design, 2), "ocpd_a": ocpd, "sets": sets, "conductor": size, "material": material, "insulation": insulation,
                       "governing": governing, "min_size_for_ampacity": ampacity_size, "ampacity": amp, "egc": egc, "raceway": raceway, "voltage_drop": vd},
            "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}
