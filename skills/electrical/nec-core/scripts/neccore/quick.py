"""Single-question commands: derated ampacity, raceway fill for any bundle, voltage drop of a given conductor, EGC, standard ratings.
Same data and helpers as the feeder chain, exposed one step at a time so that no lookup-plus-arithmetic is done in prose."""
from .data import Tables, SIZES, norm_size, FAMILY, INS_TEMP
from .engine import _chk, conductor_ampacity, voltage_drop, CONDUIT_CLASS

def _out(t, inputs, result, checks, assumptions=(), warnings=()):
    prov = t.provenance_summary(); warnings = list(warnings)
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return {"inputs": inputs, "result": result, "checks": checks, "assumptions": list(assumptions), "warnings": warnings, "data_provenance": prov}

def ampacity(*, size, material="cu", insulation="THHN", term_temp=75, ambient_c=30, ccc=3, sets=1, edition=2023):
    t = Tables(edition); insulation = insulation.upper(); size = norm_size(size)
    if insulation not in INS_TEMP: raise ValueError(f"insulation must be one of {sorted(INS_TEMP)}")
    if ccc < 1: raise ValueError("ccc must be >= 1")
    if sets < 1: raise ValueError("sets must be >= 1")
    a = conductor_ampacity(t, size, material, insulation, term_temp, ambient_c, ccc, sets)
    assumptions = [f"{ccc} current-carrying conductors in the raceway or cable; a neutral counts only where 310.15(E) makes it current-carrying."]
    if term_temp == 75 and SIZES.index(size) <= SIZES.index("1"):
        assumptions.append("75C termination column used. 110.14(C)(1)(a) defaults to 60C for circuits rated 100 A or less and for terminations marked for 14 AWG through 1 AWG, unless the equipment is listed and marked for 75C. Confirm the marking or rerun with --term-temp 60.")
    if term_temp == 90:
        assumptions.append("90C termination column used. 110.14(C)(1) allows ampacity above the 60C or 75C value only where the equipment is listed and identified for use with such conductors. Confirm the listing or rerun with --term-temp 75.")
    warnings = [f"{sets} sets of {size} AWG: conductors smaller than 1/0 AWG are outside 310.10(G)(1), which permits parallel conductors only in sizes 1/0 AWG and larger (its two exceptions are narrow: read the card)."] if sets > 1 and SIZES.index(size) < SIZES.index("1/0") else []
    checks = [_chk("Corrected and adjusted ampacity", a["derated"], f"{a['base_per_set']} x {a['ambient_factor']} x {a['adjustment_factor']}" + (f" x {sets} sets" if sets > 1 else ""), True,
                   "Table 310.16; 310.15(B)(1), Table 310.15(B)(1)(1); 310.15(C)(1), Table 310.15(C)(1)", f"factors applied to the {a['ins_temp_c']}C ampacity (110.14(C))"),
              _chk("Usable ampacity not more than the termination-temperature ampacity", a["allowable"], a["termination"], True, "110.14(C)(1)", f"{min(term_temp, a['ins_temp_c'])}C column")]
    return _out(t, {"size": size, "material": material, "insulation": insulation, "term_temp": term_temp, "ambient_c": ambient_c, "ccc": ccc, "sets": sets}, {"usable_ampacity_a": a["allowable"], **a}, checks, assumptions, warnings)

def fill(*, conduit, wires, edition=2023):
    """wires: list of (count, size, insulation). Smallest trade size of `conduit` that holds them."""
    t = Tables(edition); conduit = conduit.upper(); n = 0; area = 0.0; parts = []
    for cnt, size, ins in wires:
        ins = ins.upper()
        if ins not in FAMILY: raise ValueError(f"insulation {ins!r} not in the wire-area data; have {sorted(FAMILY)}")
        a = t.wire_area(size, FAMILY[ins])[0]; n += int(cnt); area += int(cnt) * a; parts.append({"count": int(cnt), "size": norm_size(size), "insulation": ins, "area_each_in2": a})
    pct, _ = t.fill_pct(n)
    cap = lambda r: float(r["area40_in2"]) if abs(pct - 0.40) < 1e-9 else float(r["area100_in2"]) * pct
    rows = t.conduits(conduit); pick = next((r for r in rows if cap(r) >= area - 1e-9), None)
    if pick: t.prov(t.conduit_table(conduit), pick)
    res = {"type": conduit, "trade_size": pick["trade_size"] if pick else None, "conductors": n, "conductor_area_in2": round(area, 4), "fill_pct_limit": int(pct * 100),
           "allowable_fill_in2": round(cap(pick), 4) if pick else None, "wires": parts}
    return _out(t, {"conduit": conduit, "wires": [list(w) for w in wires]}, res, [_chk("Raceway fill", round(area, 4), res["allowable_fill_in2"], bool(pick), "Chapter 9 Table 1, Table 4, Table 5")],
                ["Every conductor listed is counted, equipment grounding conductors included (Chapter 9, Notes to Tables, Note 3).", "Insulated conductors of the type given; a bare EGC has a different area (Chapter 9 Table 8)."],
                [] if pick else [f"no {conduit} trade size in the data holds {area:.3f} in2 at {int(pct * 100)}% fill."])

def vdrop(*, size, amps, length_ft, voltage, material="cu", conduit="EMT", phases=3, pf=None, sets=1, vd_limit_pct=None, edition=2023):
    t = Tables(edition); conduit = conduit.upper(); size = norm_size(size)
    conduit = {"STEEL": "steel", "PVC": "pvc", "ALUMINUM": "al", "AL": "al"}.get(conduit, conduit)   # the three Table 9 conduit columns by name
    if conduit not in CONDUIT_CLASS and conduit not in ("steel", "pvc", "al"): raise ValueError(f"conduit must be steel, PVC or aluminum (the Chapter 9 Table 9 columns) or one of {sorted(CONDUIT_CLASS)}")
    if phases not in (1, 3): raise ValueError("phases must be 1 or 3")
    if not voltage or voltage <= 0: raise ValueError("voltage must be > 0")
    if amps <= 0 or length_ft <= 0: raise ValueError("amps and length must be > 0")
    if sets < 1: raise ValueError("sets must be >= 1")
    pf_note = [] if pf is not None else ["Power factor 0.85 assumed (none given)."]
    pf = 0.85 if pf is None else pf
    if not 0 < pf <= 1: raise ValueError("pf must be greater than 0 and not more than 1")
    warn = [f"{voltage:g} V is a line-to-neutral voltage but phases=3 was given: computed as a three-phase circuit at {voltage:g} V line-to-line. For a single-phase circuit rerun with --phases 1."] if phases == 3 and voltage in (120, 277, 347) else []
    v = voltage_drop(t, size, material, conduit, amps, length_ft, voltage, phases, pf, sets)
    checks = [_chk("Voltage drop" + (" within design limit" if vd_limit_pct is not None else ""), v["vd_pct"], vd_limit_pct, vd_limit_pct is None or v["vd_pct"] <= vd_limit_pct,
                   "Chapter 9 Table 9 Note 2; 215.2(A)(2) Informational Note No. 2 (recommendation only)", f"{v['vd_volts']} V at {amps} A, {length_ft} ft one way, pf {pf}")]
    return _out(t, {"size": size, "material": material, "conduit": {"al": "aluminum"}.get(conduit, conduit), "amps": amps, "length_ft": length_ft, "voltage": voltage, "phases": phases, "pf": pf, "sets": sets}, v, checks,
                [f"Effective Z = R x pf + X x sin(acos(pf)); {'1.732' if phases == 3 else '2'} x I x Z x L. { {'al': 'aluminum'}.get(CONDUIT_CLASS.get(conduit, conduit), CONDUIT_CLASS.get(conduit, conduit)) } conduit column; voltage is line-to-line for 3-phase."] + pf_note, warn)

def egc(*, ocpd, material="cu", ampacity_size=None, installed_size=None, edition=2023):
    t = Tables(edition); size, _ = t.egc(ocpd, material); res = {"table_egc": size, "egc": size, "material": material}
    checks = [_chk("EGC by overcurrent device rating", size, f"{ocpd} A", True, "250.122(A); Table 250.122")]; warnings = []
    if ampacity_size and installed_size:
        a, b = norm_size(ampacity_size), norm_size(installed_size)
        if SIZES.index(b) > SIZES.index(a):
            need = t.cmil(size)[0] * t.cmil(b)[0] / t.cmil(a)[0]; up = next(s for s in SIZES if t.cmil(s)[0] >= need - 1e-6)
            res.update(egc=up, required_cmil=round(need)); checks.append(_chk("EGC increased in proportion to the ungrounded conductors", up, f">= {round(need)} cmil ({a} to {b})", True, "250.122(B); Chapter 9 Table 8"))
        elif SIZES.index(b) < SIZES.index(a):
            warnings.append(f"installed size {b} is smaller than the size ampacity requires ({a}): no proportional increase applies. Check the two sizes.")
    return _out(t, {"ocpd": ocpd, "material": material, "ampacity_size": ampacity_size, "installed_size": installed_size}, res, checks,
                ["EGC need not be larger than the circuit conductors (250.122(A)). Parallel runs: full-size EGC in each raceway (250.122(F))."], warnings)

def rating(*, amps, edition=2023):
    t = Tables(edition); std = t.std_ocpd(); up, _ = t.next_ocpd(amps); lower = [s for s in std if s <= amps + 1e-9]
    res = {"amps": amps, "is_standard": any(abs(s - amps) < 1e-9 for s in std), "next_standard_at_or_above": up, "largest_standard_not_exceeding": lower[-1] if lower else None}
    return _out(t, {"amps": amps}, res, [_chk("Standard ampere rating", up, f">= {amps} A", True, "240.6(A); Table 240.6(A)")],
                ["Table 240.6(A) ratings (fuses and inverse-time breakers). 240.6(A) also makes 1, 3, 6 and 601 A standard for fuses only.", "Whether rounding up or down is permitted depends on the rule being applied (240.4(B), 430.52(C)(1), 450.3 notes, 240.21 taps)."])

def _wire(s):
    p = s.split(",")
    if len(p) != 3: raise ValueError("--wire takes COUNT,SIZE,INSULATION, e.g. 4,3/0,THHN")
    return int(p[0]), p[1], p[2]
def _a_amp(p):
    p.add_argument("--size", required=True); p.add_argument("--material", default="cu", choices=["cu", "al"]); p.add_argument("--insulation", default="THHN")
    p.add_argument("--term-temp", type=int, default=75, choices=[60, 75, 90]); p.add_argument("--ambient", type=float, default=30, dest="ambient_c")
    p.add_argument("--ccc", type=int, default=3); p.add_argument("--sets", type=int, default=1); p.add_argument("--edition", type=int, default=2023)
def _a_fill(p):
    p.add_argument("--conduit", required=True); p.add_argument("--wire", action="append", required=True, type=_wire, dest="wires", help="COUNT,SIZE,INSULATION; repeat for each group")
    p.add_argument("--edition", type=int, default=2023)
def _a_vd(p):
    p.add_argument("--size", required=True); p.add_argument("--amps", type=float, required=True); p.add_argument("--length", type=float, required=True, dest="length_ft")
    p.add_argument("--voltage", type=float, required=True); p.add_argument("--material", default="cu", choices=["cu", "al"]); p.add_argument("--conduit", default="EMT", help="steel, PVC or aluminum (the Table 9 columns), or a raceway type: EMT, RMC, IMC, PVC40, PVC80")
    p.add_argument("--phases", type=int, required=True, choices=[1, 3], help="1 = single-phase (2 x I x Z x L), 3 = three-phase (1.732 x I x Z x L)")
    p.add_argument("--pf", type=float, default=None, help="load power factor; 0.85 is assumed and stated when omitted"); p.add_argument("--sets", type=int, default=1)
    p.add_argument("--vd-limit", type=float, default=None, dest="vd_limit_pct"); p.add_argument("--edition", type=int, default=2023)
def _a_egc(p):
    p.add_argument("--ocpd", type=float, required=True); p.add_argument("--material", default="cu", choices=["cu", "al"])
    p.add_argument("--ampacity-size", help="size that ampacity alone required"); p.add_argument("--installed-size", help="size actually installed (larger, e.g. for voltage drop)")
    p.add_argument("--edition", type=int, default=2023)
def _a_rating(p): p.add_argument("--amps", type=float, required=True); p.add_argument("--edition", type=int, default=2023)
_kw = lambda a: {k: v for k, v in vars(a).items() if k != "cmd"}
CLI = [{"name": "ampacity", "help": "usable ampacity of one conductor size after correction, adjustment and termination limit", "add_args": _a_amp, "run": lambda a: ampacity(**_kw(a))},
       {"name": "fill", "help": "smallest raceway for any bundle of conductors", "add_args": _a_fill, "run": lambda a: fill(**_kw(a))},
       {"name": "vdrop", "help": "voltage drop of a given conductor (Chapter 9 Table 9 effective Z)", "add_args": _a_vd, "run": lambda a: vdrop(**_kw(a))},
       {"name": "egc", "help": "equipment grounding conductor for a device rating, with proportional increase", "add_args": _a_egc, "run": lambda a: egc(**_kw(a))},
       {"name": "rating", "help": "standard ampere rating at or above, and not exceeding, a current", "add_args": _a_rating, "run": lambda a: rating(**_kw(a))}]
