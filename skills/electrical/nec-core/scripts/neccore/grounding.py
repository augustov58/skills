"""Grounding and bonding conductors at a service or a separately derived system (NEC 2023 Article 250):
grounding electrode conductor (Table 250.66 and the 250.66(A) to (C) electrode-type limits), main or system
bonding jumper (250.28(D)), supply-side bonding jumper (250.102(C), 250.30(A)(2)) and the grounded
conductor's minimum size (250.24(D), 250.30(A)(3)). Every section and its transcript line is listed in
references/grounding.md. Bracket limits and the 12.5% figure come from the table data, not this file."""
from .data import Tables, SIZES, norm_size
from .engine import _chk

SDS = ("transformer", "generator")
ELECTRODES = {"water_pipe": "250.52(A)(1)", "in_ground_support": "250.52(A)(2)", "concrete_encased": "250.52(A)(3)", "ground_ring": "250.52(A)(4)",
              "rod": "250.52(A)(5)", "pipe": "250.52(A)(5)", "other_listed": "250.52(A)(6)", "plate": "250.52(A)(7)", "other_underground": "250.52(A)(8)"}
ROD_CAP = {"cu": "6", "al": "4"}   # 250.66(A): rod, pipe, plate
CEE_CAP = {"cu": "4"}              # 250.66(B): the text states a copper size only
RING_MIN = "2"                     # 250.52(A)(4): ground ring of bare copper not smaller than 2 AWG
PARALLEL_MIN = "1/0"               # 250.24(D)(2), 250.30(A)(3)(b)
_i = SIZES.index

def _t250_66(t, size, mat, n, gmat):
    r, _ = t.bracket("250.66", size, mat, n); lim = r[f"{mat}_upto"]
    return r[f"gec_{gmat}"], f"{n} x {size} {mat} = {t.cmil(size)[0] * n} cmil; Table 250.66 row " + ("over the last bracket" if lim == "over" else f"through {lim}")

def _t250_102(t, size, mat, n, jmat, temp):
    """Table 250.102(C)(1) by largest conductor or equivalent parallel area; past the last bracket, Notes 1 and 2.
    Returns (size, arithmetic note, citation suffix, warnings)."""
    r, _ = t.bracket("250.102(C)(1)", size, mat, n); area = t.cmil(size)[0] * n
    note = f"{n} x {size} {mat} = {area} cmil"
    if r[f"{mat}_upto"] != "over": return r[jmat], f"{note}; row through {r[f'{mat}_upto']}", "", []
    warns, cite = [], ", Note 1"
    if n == 1: warns.append(f"Notes 1 and 2 of Table 250.102(C)(1) are worded for conductors connected in parallel; the table row sends a single {size} {mat} conductor to them, so Note 1 was applied.")
    note += ", over the last bracket"
    if jmat != mat:   # Note 2: size on assumed conductors of the jumper's material with equivalent ampacity
        amp = t.ampacity(size, mat, temp)[0]; eq = None
        for s in SIZES:
            try:
                if t.ampacity(s, jmat, temp)[0] >= amp: eq = s; break
            except LookupError: pass
        if eq is None: raise ValueError(f"Table 250.102(C)(1) Note 2: no single {jmat} conductor in Table 310.16 reaches {amp:g} A at {temp}C, so the equivalent cannot be formed; use a {mat} jumper")
        r, _ = t.bracket("250.102(C)(1)", eq, jmat, n); area = t.cmil(eq)[0] * n; cite = ", Notes 1 and 2"
        note += (f"; Note 2: {size} {mat} carries {amp:g} A at {temp}C, smallest {jmat} with that ampacity is {eq} "
                 f"({t.ampacity(eq, jmat, temp)[0]:g} A), {n} x {eq} {jmat} = {area} cmil")
        if r[f"{jmat}_upto"] != "over": return r[jmat], f"{note}; row through {r[f'{jmat}_upto']}", ", Note 2", warns
    pct = float(r[jmat].replace("pct", "")); need = area * pct / 100
    pick, _ = t.one("Ch9-T8", lambda x: int(x["cmil"]) >= need - 1e-6)
    note += f"; {pct:g}% x {area} = {need:g} cmil, rounded up to {pick['size']} ({pick['cmil']} cmil, Chapter 9 Table 8)"
    return pick["size"], note, cite, warns

def size_grounding(*, size, system="service", material="cu", sets=1, raceways=None, gec_material="cu", mbj_material="cu", ssbj_material="cu",
                   grounded_material=None, electrodes=None, ring_size=None, sbj_at_source=False, separate_enclosures=True, ampacity_temp=75, edition=2023):
    t = Tables(edition); system = system.lower(); size = norm_size(size); material = material.lower()
    grounded_material = (grounded_material or material).lower(); electrodes = [e.lower() for e in (electrodes or [])]
    if system not in ("service",) + SDS: raise ValueError("system must be service, transformer or generator")
    for m in (material, gec_material, mbj_material, ssbj_material, grounded_material):
        if m not in ("cu", "al"): raise ValueError("materials must be cu or al (al = aluminum or copper-clad aluminum)")
    bad = [e for e in electrodes if e not in ELECTRODES]
    if bad: raise ValueError(f"unknown electrode type(s) {bad}; have {sorted(ELECTRODES)}")
    defaulted = raceways is None
    if defaulted: raceways = 1 if sets == 1 else sets
    if sets < 1 or raceways < 1 or sets % raceways: raise ValueError("sets and raceways must be >= 1 and sets a multiple of raceways")
    if sets > 1 and _i(size) < _i(PARALLEL_MIN): raise ValueError("parallel conductors must be 1/0 or larger (310.10(G)(1))")
    if "ground_ring" in electrodes and ring_size is None: raise ValueError("ground_ring needs ring_size (the ring conductor, 250.66(C))")
    ring_size = norm_size(ring_size) if ring_size is not None else None
    sds = system in SDS; per = sets // raceways; gen = "250.35(A); " if system == "generator" else ""
    checks, warnings = [], []
    assumptions = ["Grounded ac system of 1000 V or less (Part X, 250.186, and impedance grounding, 250.36, not applied).",
                   "Not a 3-phase 3-wire delta: there the grounded conductor needs ampacity not less than the ungrounded conductors (250.24(D)(3), 250.30(A)(3)(c)).",
                   "Grounded conductor minimum here is the fault-path minimum only; its size for load (neutral, 220.61) is not computed."]
    if defaulted and sets > 1: assumptions.append(f"Raceways not given: each of the {sets} parallel sets assumed in its own raceway or cable.")
    def cap(j, why):   # SDS: not required to be larger than the derived ungrounded conductors
        if sds and _i(j) > _i(size): return size, f"; capped at the derived ungrounded conductor size {size} ({why})"
        return j, ""
    res = {"system": system, "separately_derived": sds}
    # --- grounding electrode conductor -----------------------------------------
    gec, note = _t250_66(t, size, material, sets, gec_material)
    gcite = gen + ("250.30(A)(5); 250.66" if sds else "250.24(E); 250.66") + "; Table 250.66" + ((" (equivalent area for parallel conductors" + ("; Note 1)" if not sds else ")")) if sets > 1 else "")
    checks.append(_chk(f"Grounding electrode conductor ({gec_material}), Table 250.66", gec, note, True, gcite))
    lims = {}
    for e in ELECTRODES:
        if e in ("rod", "pipe", "plate"): lims[e] = (min(gec, ROD_CAP[gec_material], key=_i), "250.66(A)", "not required larger than " + ROD_CAP[gec_material] + f" {gec_material}; also the sole jumper to a supplemental rod, pipe or plate, 250.53(E)")
        elif e == "concrete_encased":
            lims[e] = (min(gec, CEE_CAP[gec_material], key=_i), "250.66(B)", "not required larger than 4 cu") if gec_material in CEE_CAP else \
                      (gec, "250.66(B)", "the text gives a copper limit only, so the Table 250.66 aluminum size stands; aluminum may not contact concrete unless it has an extruded polymeric covering, 250.64(A)(1)")
        elif e == "ground_ring":
            lims[e] = (min(gec, ring_size, key=_i), "250.66(C)", f"not required larger than the ring conductor {ring_size}") if ring_size else (gec, "250.66(C)", "not required larger than the ring conductor (ring size not given)")
        else: lims[e] = (gec, "250.66; Table 250.66", "no reduced size in 250.66(A) to (C)")
    res["gec"] = {"material": gec_material, "table_250_66": gec, "by_electrode_type": {e: {"size": v[0], "citation": f"{v[1]}; {ELECTRODES[e]}", "note": v[2]} for e, v in lims.items()}}
    if electrodes:
        for e in electrodes:
            s, c, n = lims[e]; checks.append(_chk(f"Conductor or bonding jumper to {e} electrode", s, gec, True, f"{c}; {ELECTRODES[e]}; 250.53(C)", n))
        req = max((lims[e][0] for e in electrodes), key=_i); res["gec"]["required"] = req
        checks.append(_chk("Grounding electrode conductor to the electrode system (largest required among electrodes connected)", req, gec, True, gcite + "; 250.64(F)", f"electrodes present: {', '.join(electrodes)}"))
        if "ground_ring" in electrodes and _i(ring_size) < _i(RING_MIN): warnings.append(f"ground ring conductor {ring_size} is smaller than the 2 AWG copper minimum of 250.52(A)(4).")
        if gec_material == "al": warnings.append("aluminum GEC: 250.64(A) applies (bare or covered without an extruded polymeric covering: not where corrosive or in direct contact with concrete; outside, not terminated within 450 mm (18 in.) of the earth).")
    else:
        res["gec"]["required"] = gec
        assumptions.append("Electrode types not given: the Table 250.66 size is used, which satisfies every electrode type; 250.66(A) to (C) may permit smaller (see result.gec.by_electrode_type).")
    assumptions.append("Installation and protection rules of 250.64 (Table 250.66 Note 3) are not checked.")
    # --- main / system bonding jumper ------------------------------------------
    bj, note, sfx, w = _t250_102(t, size, material, sets, mbj_material, ampacity_temp); warnings += w
    name = "System bonding jumper" if sds else "Main bonding jumper"
    checks.append(_chk(f"{name} ({mbj_material})", bj, note, True, gen + ("250.30(A)(1); 250.28(D)(1)" if sds else "250.24(C); 250.28(D)(1)") + "; Table 250.102(C)(1)" + sfx))
    res["main_bonding_jumper" if not sds else "system_bonding_jumper"] = bj
    assumptions.append("One enclosure: " + ("250.28(D)(3) (SDS supplying several enclosures) not applied." if sds else "250.28(D)(2) (service of more than one enclosure) not applied."))
    # --- supply-side bonding jumper --------------------------------------------
    pre = gen + ("250.30(A)(2)(1); " if sds else "")
    ss = {"material": ssbj_material}
    if sds and not separate_enclosures:
        ss = None; assumptions.append("Source and first disconnecting means in one enclosure: no supply-side bonding jumper between enclosures (250.30(A)(2)).")
    elif raceways == 1:
        j, note, sfx, w = _t250_102(t, size, material, sets, ssbj_material, ampacity_temp); warnings += w; j, cn = cap(j, "250.30(A)(2)")
        ss["single_raceway"] = j
        checks.append(_chk(f"Supply-side bonding jumper, single raceway ({ssbj_material})", j, note + cn, True, pre + "250.102(C)(1); Table 250.102(C)(1)" + sfx))
    else:
        j, note, sfx, w = _t250_102(t, size, material, 1, ssbj_material, ampacity_temp); warnings += w; j, cn = cap(j, "250.30(A)(2)")
        if per > 1:
            alt = _t250_102(t, size, material, per, ssbj_material, ampacity_temp)[0]
            note += f"; read as the equivalent area of the {per} sets in each raceway it would be {alt}"
            warnings.append(f"{per} sets share each raceway: 250.102(C)(2)(1) bases the per-raceway jumper on the largest conductor in the raceway ({j}); the table heading's equivalent-area reading gives {alt}. Engineer to decide.")
        ss["per_raceway"] = j
        checks.append(_chk(f"Supply-side bonding jumper in each of {raceways} raceways ({ssbj_material})", j, note + cn, True, pre + "250.102(C)(2)(1); Table 250.102(C)(1)" + sfx))
        j, note, sfx, w = _t250_102(t, size, material, sets, ssbj_material, ampacity_temp); warnings += w
        ss["single_jumper_all_raceways"] = j
        checks.append(_chk(f"Supply-side bonding jumper, one jumper bonding all {raceways} raceways ({ssbj_material})", j, note, True, pre + "250.102(C)(2)(2); Table 250.102(C)(1)" + sfx))
    if ss and sds: ss["note"] = "wire type; a bus-type jumper needs at least the same cross-sectional area (250.30(A)(2)(2))"
    res["supply_side_bonding_jumper"] = ss
    # --- grounded conductor minimum ----------------------------------------------
    if sds and sbj_at_source:
        res["grounded_conductor_min"] = None
        assumptions.append("System bonding jumper at the source: 250.30(A)(3) sets no minimum for the grounded conductor (it applies only if the bonding jumper is not at the source).")
    else:
        if sds: assumptions.append("System bonding jumper at the first disconnecting means, not at the source, so the grounded conductor minimum of 250.30(A)(3) applies.")
        if raceways == 1:
            g, note, sfx, w = _t250_102(t, size, material, sets, grounded_material, ampacity_temp); warnings += w
            cite = gen + ("250.30(A)(3)(a)" if sds else "250.24(D)(1)") + "; Table 250.102(C)(1)" + sfx
            if sets > 1: warnings.append("parallel sets in one raceway: a paralleled grounded conductor must be 1/0 or larger per conductor (310.10(G)(1)); the size shown is the single-conductor equivalent.")
        else:
            g, note, sfx, w = _t250_102(t, size, material, 1, grounded_material, ampacity_temp); warnings += w
            if per > 1: note += f"; basis (b), equivalent area of the {per} sets in each raceway, gives {_t250_102(t, size, material, per, grounded_material, ampacity_temp)[0]}"
            if _i(g) < _i(PARALLEL_MIN): g, note = PARALLEL_MIN, note + "; raised to the 1/0 minimum for grounded conductors in parallel (" + ("250.30(A)(3)(b))" if sds else "250.24(D)(2))")
            cite = gen + ("250.30(A)(3)(b)" if sds else "250.24(D)(2)(a)") + "; Table 250.102(C)(1)" + sfx
        g, cn = cap(g, "250.30(A)(3)")
        res["grounded_conductor_min"] = {"size": g, "material": grounded_material, "per_raceway": raceways > 1}
        checks.append(_chk(f"Grounded conductor minimum ({grounded_material})" + (f", in each of {raceways} raceways" if raceways > 1 else ""), g, note + cn, True, cite))
    if mbj_material != material or ssbj_material != material or gec_material != material:
        assumptions.append(f"Different materials within the tables: entered in the {material} ungrounded-conductor column and read from the jumper's material column. Past the last bracket, Note 2 of Table 250.102(C)(1) converts to equivalent-ampacity conductors using the {ampacity_temp}C column of Table 310.16 (the note names no temperature) and the same number of sets.")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return {"inputs": {"edition": edition, "system": system, "size": size, "material": material, "sets": sets, "raceways": raceways, "gec_material": gec_material,
                       "mbj_material": mbj_material, "ssbj_material": ssbj_material, "grounded_material": grounded_material, "electrodes": electrodes,
                       "ring_size": ring_size, "sbj_at_source": sbj_at_source, "separate_enclosures": separate_enclosures, "ampacity_temp": ampacity_temp},
            "result": res, "checks": checks, "assumptions": assumptions, "warnings": list(dict.fromkeys(warnings)), "data_provenance": prov}

def _add_args(p):
    p.add_argument("--system", default="service", choices=["service", "transformer", "generator"], help="transformer/generator = separately derived system (250.30)")
    p.add_argument("--size", required=True, help="ungrounded conductor size per set, e.g. 3/0 or 500")
    p.add_argument("--material", default="cu", choices=["cu", "al"]); p.add_argument("--sets", type=int, default=1)
    p.add_argument("--raceways", type=int, default=None, help="raceways or cables the sets run in (default: one per set)")
    for k in ("gec", "mbj", "ssbj"): p.add_argument(f"--{k}-material", default="cu", choices=["cu", "al"])
    p.add_argument("--grounded-material", default=None, choices=["cu", "al"], help="default: same as ungrounded")
    p.add_argument("--electrodes", default="", help="comma list: " + ",".join(ELECTRODES)); p.add_argument("--ring-size", default=None)
    p.add_argument("--sbj-at-source", action="store_true", help="SDS: system bonding jumper at the source (no 250.30(A)(3) minimum)")
    p.add_argument("--one-enclosure", action="store_false", dest="separate_enclosures", help="SDS: source and first disconnect share an enclosure")
    p.add_argument("--ampacity-temp", type=int, default=75, choices=[60, 75, 90]); p.add_argument("--edition", type=int, default=2023)

def _run(a):
    kw = {k: v for k, v in vars(a).items() if k != "cmd"}; kw["electrodes"] = [e for e in kw["electrodes"].split(",") if e]
    return size_grounding(**kw)

CLI = {"name": "grounding", "help": "GEC, main/system bonding jumper, supply-side bonding jumper, grounded conductor minimum (Art. 250)", "add_args": _add_args, "run": _run}
