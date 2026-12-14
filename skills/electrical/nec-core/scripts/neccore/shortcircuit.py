"""Available short-circuit current by the impedance method, hand-check level (a sanity bound for a study's output
and for equipment ratings, not a study). The method is engineering practice, not NEC text: every method choice is
an `assumptions` entry naming its effect on the result. The NEC sections that compare equipment ratings with the
available fault current are code text; they are cited, with transcript lines, in references/shortcircuit.md."""
import math
from .data import Tables, norm_size
from .engine import _chk, CONDUIT_CLASS

RACEWAY = {**CONDUIT_CLASS, "PVC": "pvc", "STEEL": "steel", "ALUMINUM": "al"}   # Ch 9 Table 9 columns: PVC, aluminum, steel conduit
RATING_CITE = "110.9 (interrupting rating); 110.10 (short-circuit current ratings)"
CODE_TEXT = [   # paraphrased; transcript lines in references/shortcircuit.md
    ("110.9", "equipment that interrupts fault current: interrupting rating at nominal voltage >= available fault current at its line terminals"),
    ("110.10", "OCPDs, total impedance, equipment short-circuit current ratings selected and coordinated so a fault is cleared without extensive damage"),
    ("110.24(A)", "service equipment, other than dwelling units: field marked with the available fault current and the calculation date; calculation documented"),
    ("110.24(B)", "after modifications that affect it: verify or recalculate, update the marking (Exception: industrial, qualified-persons-only service)"),
    ("408.6", "switchboards, switchgear, panelboards: SCCR >= available fault current; other than one- and two-family dwellings, field mark the value and date"),
    ("409.22(A)/(B)", "industrial control panels: not where available fault current exceeds marked SCCR; document the value and date"),
    ("430.83(F)", "motor controllers: not where available fault current exceeds the controller SCCR"),
    ("430.99", "motor control centers: document the available fault current and date"),
    ("440.10(A)/(B)", "multimotor and combination-load equipment controllers: not above SCCR; document the value and date"),
    ("620.16(B); 620.51(D)(1)", "elevator control panels: not above SCCR; elevator disconnect field marked with the value and date"),
    ("670.5(A)/(B)", "industrial machinery: not above SCCR; field marked with the value and date"),
    ("700.5(F); 701.5(D); 702.5(C); 708.24(F)", "transfer equipment: SCCR (for the specific OCPD protecting it) field marked on the exterior")]

def _split(z, xr):
    """|Z| into (R, X). xr None: pure reactance."""
    if xr is None: return 0.0, z
    r = z / math.sqrt(1 + xr * xr); return r, r * xr

def _xr_effect(c, name):
    """Effect, at this node, of taking element `name` as pure reactance. With the rest of the path Zo at angle t (0..90 deg),
    |Z|^2 = |Ze|^2 + |Zo|^2 + 2|Ze||Zo|cos(b - t); b = 90 gives the larger current iff the true angle b >= 2t - 90."""
    ro = sum(v[0] for k, v in c.items() if k != name); xo = sum(v[1] for k, v in c.items() if k != name)
    if ro == 0 and xo == 0: return "no effect: it is the only impedance in the path"
    if ro == 0: return "understates fault current for any finite true X/R (the rest of the path is pure reactance, so the magnitudes add)"
    phi = 2 * math.degrees(math.atan2(xo, ro)) - 90
    if phi <= 0: return "overstates fault current for any true X/R"
    return f"overstates fault current if the true X/R >= {math.tan(math.radians(phi)):.2f}, understates it if lower"

def fault_current(*, infinite_bus=False, source_ka=None, source_mva=None, source_xr=None, voltage=None,
                  xfmr_kva=None, xfmr_pri_v=None, xfmr_sec_v=None, xfmr_pct_z=None, xfmr_xr=None,
                  phases=3, runs=(), motor_fla=None, motor_multiplier=None, ratings=None, line_to_line=False, edition=2023):
    """Chain: source -> optional transformer -> conductor runs. runs: [{"size", "material", "conduit", "sets", "length_ft"}].
    motor_fla / ratings: {node: amps} / {node: kA}; nodes are "source", "xfmr_sec", "run1", "run2", ..."""
    t = Tables(edition); motor_fla = dict(motor_fla or {}); ratings = dict(ratings or {})
    if phases not in (1, 3): raise ValueError("phases must be 1 or 3")
    if [bool(infinite_bus), source_ka is not None, source_mva is not None].count(True) != 1: raise ValueError("give exactly one source: infinite_bus, source_ka or source_mva")
    xf = [xfmr_kva, xfmr_pri_v, xfmr_sec_v, xfmr_pct_z]; has_xf = xfmr_kva is not None
    if any(v is not None for v in xf) and None in xf: raise ValueError("a transformer needs xfmr_kva, xfmr_pri_v, xfmr_sec_v and xfmr_pct_z")
    if has_xf and voltage is not None: raise ValueError("voltage is only for a chain without a transformer (the source is at xfmr_pri_v)")
    if not has_xf and voltage is None: raise ValueError("without a transformer give voltage, the system voltage at the source point")
    if infinite_bus and not has_xf: raise ValueError("an infinite bus needs a transformer: with no impedance at the source the fault current there is unbounded")
    if motor_fla and motor_multiplier is None: raise ValueError("motor_fla needs motor_multiplier (no default: it is an engineering choice, the motors' initial fault current per ampere of FLA)")
    for n, v in (("source_ka", source_ka), ("source_mva", source_mva), ("source_xr", source_xr), ("voltage", voltage), ("xfmr_xr", xfmr_xr), ("motor_multiplier", motor_multiplier), *zip(("xfmr_kva", "xfmr_pri_v", "xfmr_sec_v", "xfmr_pct_z"), xf)):
        if v is not None and v <= 0: raise ValueError(f"{n} must be > 0")
    k = math.sqrt(3) if phases == 3 else 1.0       # 3-phase: I = V_LL / (sqrt3 |Z| per phase); 1-phase: I = V / |Z loop|
    loop = 1 if phases == 3 else 2                 # 1-phase fault loop runs out and back on two conductors
    defaulted = [e for e, xr in (("utility", source_xr), ("transformer", xfmr_xr)) if xr is None]
    assumptions = ["Impedance method (engineering practice, not NEC text), bolted fault: no arc or contact resistance and no impedance for buses, terminations, "
                   "overcurrent devices or CTs. Overstates fault current.",
                   "Pre-fault voltage = the nominal voltage entered (transformer rated voltages, nominal tap); no voltage factor. If the system operates above it, "
                   "the result understates fault current in proportion.",
                   "Initial symmetrical RMS current only: no DC offset (asymmetry) and no decrement. Node X/R is reported for comparison with equipment test X/R."]
    warnings, checks, nodes, elements = [], [], [], []
    c = {}   # element -> [R, X] ohms on the present voltage base, as it contributes to the Thevenin impedance at the present node
    V = xfmr_pri_v if has_xf else voltage

    def node(name, v):
        R = sum(e[0] for e in c.values()); X = sum(e[1] for e in c.values()); Z = math.hypot(R, X); i = v / (k * Z)
        rec = {"node": name, "voltage": v, "contributions_ohm": {e: [round(r, 7), round(x, 7)] for e, (r, x) in c.items()},
               "r_ohm": round(R, 7), "x_ohm": round(X, 7), "z_ohm": round(Z, 7), "x_over_r": round(X / R, 2) if R else None, "i_sym_a": round(i, 1)}
        eff = {e: _xr_effect(c, e) for e in defaulted if e in c}
        if eff: rec["pure_reactance_default_effect"] = eff
        im = motor_multiplier * float(motor_fla.pop(name)) if name in motor_fla else 0.0; s = i / (i + im)
        if im:
            for e in c.values(): e[0] *= s; e[1] *= s          # bus -> Thevenin equivalent at the system angle: |Z| x I_sys / (I_sys + I_motor)
            rec.update({"i_motor_a": round(im, 1), "thevenin_scale_after_motors": round(s, 7)})
        rec["i_total_a"] = round(i + im, 1)
        if line_to_line and phases == 3: rec["i_line_to_line_a"] = round(v / (2 * Z * s), 1)
        if name in ratings:
            ka = float(ratings.pop(name))
            checks.append(_chk(f"{name}: equipment interrupting / short-circuit current rating >= available fault current (kA sym RMS)", round((i + im) / 1000, 3), ka,
                               i + im <= ka * 1000 + 1e-9, RATING_CITE, f"node X/R {rec['x_over_r']}; the rating holds at the equipment's own test X/R"))
        nodes.append(rec)

    # --- source ---------------------------------------------------------------
    if infinite_bus:
        assumptions.append("Utility source taken as an infinite bus (zero impedance at the transformer primary). Overstates fault current: adding any impedance "
                           "with an angle between 0 and 90 degrees raises |Z|.")
    else:
        S = source_mva * 1e6 if source_mva is not None else k * V * source_ka * 1000
        zs = V * V / S; r, x = _split(zs, source_xr); c["utility"] = [r, x]
        elements.append({"element": "utility", "base_v": V, "s_sc_mva": round(S / 1e6, 4), "z_ohm": round(zs, 7), "r_ohm": round(r, 7), "x_ohm": round(x, 7),
                         "basis": ("S_sc = sqrt3 x V x I" if phases == 3 else "S_sc = V x I") + " (or MVA as entered); |Z| = V^2 / S_sc"})
        assumptions.append(f"Utility impedance |Z| = V^2 / S_sc from the source value entered at {V:g} V.")
        if phases == 1:
            assumptions.append(f"Single-phase: the source value is taken as the current for a fault across the transformer primary terminals at {V:g} V. A utility "
                               "three-phase value is a different quantity; direction not fixed. Get the value for the transformer's own connection.")
        if source_xr is None:
            assumptions.append("Source X/R not given: utility impedance taken as pure reactance. Its effect at each node is in result.nodes[].pure_reactance_default_effect.")
        node("source", V)
    # --- transformer ----------------------------------------------------------
    if has_xf:
        a2 = (xfmr_sec_v / xfmr_pri_v) ** 2
        for e in c.values(): e[0] *= a2; e[1] *= a2
        V = xfmr_sec_v; zt = xfmr_pct_z / 100 * V * V / (xfmr_kva * 1000); r, x = _split(zt, xfmr_xr); c["transformer"] = [r, x]
        elements.append({"element": "transformer", "base_v": V, "z_ohm": round(zt, 7), "r_ohm": round(r, 7), "x_ohm": round(x, 7),
                         "basis": f"|Z| = {xfmr_pct_z:g}/100 x {V:g}^2 / {xfmr_kva * 1000:g} VA; upstream impedance referred by ({xfmr_sec_v:g}/{xfmr_pri_v:g})^2"})
        assumptions.append("Transformer %Z used as entered, on its kVA rating. A unit whose tested impedance is below the entered value gives more fault current, "
                           "so in that case this understates: rerun with the lowest impedance the specification allows.")
        if xfmr_xr is None:
            assumptions.append("Transformer X/R not given: %Z taken as pure reactance. Its effect at each node is in result.nodes[].pure_reactance_default_effect.")
        node("xfmr_sec", V)
    # --- conductor runs -------------------------------------------------------
    for n, run in enumerate(runs, 1):
        size = norm_size(run["size"]); mat = str(run["material"]).lower(); rw = str(run["conduit"]).upper(); sets = int(run["sets"]); L = float(run["length_ft"])
        if mat not in ("cu", "al"): raise ValueError("material must be cu or al")
        if rw not in RACEWAY: raise ValueError(f"conduit must be one of {sorted(RACEWAY)}")
        if sets < 1 or L < 0: raise ValueError("sets must be >= 1 and length_ft >= 0")
        r1, x1, _ = t.impedance(size, mat, RACEWAY[rw]); f = loop * L / 1000.0 / sets
        c[f"run{n}"] = [r1 * f, x1 * f]
        elements.append({"element": f"run{n}", "base_v": V, "size": size, "material": mat, "conduit": rw, "table9_column": RACEWAY[rw], "sets": sets, "length_ft": L,
                         "r_ohm_per_kft": r1, "x_ohm_per_kft": x1, "r_ohm": round(r1 * f, 7), "x_ohm": round(x1 * f, 7), "basis": f"Table 9 x {loop} x {L:g} ft / 1000 / {sets} sets"})
        if V > 600: warnings.append(f"Chapter 9 Table 9 is for 600-volt cables; run{n} is on a {V:g} V base.")
        node(f"run{n}", V)
    if ratings or motor_fla: raise ValueError(f"unknown node(s) {sorted({**ratings, **motor_fla})}; nodes are {[r['node'] for r in nodes]}")
    # --- method assumptions that depend on what was used ----------------------
    if runs:
        assumptions.append("Conductor R and X from Chapter 9 Table 9, valid at 75 C (Table 9 Note 1). Conductors cooler than 75 C at fault inception have lower "
                           "resistance, so this understates fault current.")
        assumptions.append("Table 9 is for three single conductors in one conduit, cradled (Note 1); each parallel set is taken as in its own raceway in that "
                           "arrangement. Cable tray, multiconductor cable or other arrangements differ; direction not fixed by the table.")
        if any(str(r["conduit"]).upper() == "EMT" for r in runs):
            assumptions.append("EMT taken as steel conduit (Table 9 has no EMT column). If EMT behaves between the table's PVC and steel columns, this understates "
                               "fault current; rerun that run with conduit PVC for the upper bound.")
        if phases == 1:
            assumptions.append("Single-phase: conductor loop = 2 x the Table 9 per-conductor (to-neutral) values. Table 9 geometry is three conductors in conduit, "
                               "so the loop reactance is approximate; direction not fixed by the table.")
    if phases == 1:
        warnings.append("Single-phase result is the line-to-line fault across the full secondary winding. A line-to-neutral fault on a center-tapped secondary "
                        "depends on the half-winding impedance, which %Z alone does not give; it is not computed.")
    if any("i_motor_a" in r for r in nodes):
        assumptions.append(f"Motor contribution at a bus = {motor_multiplier:g} (motor_multiplier, user input, no default) x connected motor full-load amperes, added "
                           "arithmetically to the system current there (taken in phase): overstates versus a phasor sum. Downstream the bus is replaced by its "
                           "Thevenin equivalent at the system angle. Initial value: motor contribution decays, so it overstates for devices that interrupt later.")
    assumptions.append("Motor contribution included only at buses listed in motor_fla; motors connected elsewhere are ignored, which understates fault current at "
                       "and downstream of their bus.")
    if line_to_line and phases == 3:
        assumptions.append("Line-to-line value = V_LL / (2 |Z|), taking negative-sequence impedance equal to positive-sequence: true for transformers and "
                           "conductors, approximate for motors.")
    if checks:
        assumptions.append("Rating checks compare symmetrical RMS current with the rating entered. A rating is established at a test X/R; where the node X/R is "
                           "higher the usable rating is lower (engineering practice, not computed here), so a pass can overstate the margin.")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return {"inputs": {"edition": edition, "infinite_bus": bool(infinite_bus), "source_ka": source_ka, "source_mva": source_mva, "source_xr": source_xr, "voltage": voltage,
                       "xfmr_kva": xfmr_kva, "xfmr_pri_v": xfmr_pri_v, "xfmr_sec_v": xfmr_sec_v, "xfmr_pct_z": xfmr_pct_z, "xfmr_xr": xfmr_xr, "phases": phases,
                       "runs": [dict(r) for r in runs], "motor_multiplier": motor_multiplier, "line_to_line": line_to_line},
            "result": {"fault_type": "three-phase bolted, symmetrical RMS" if phases == 3 else "single-phase line-to-line bolted (full winding), symmetrical RMS",
                       "elements": elements, "nodes": nodes, "code_requirements": [{"section": s, "requirement": q} for s, q in CODE_TEXT]},
            "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def _kv(items, what):
    out = {}
    for s in items:
        key, sep, v = s.partition("=")
        if not sep: raise ValueError(f"{what} takes NODE=VALUE, got {s!r}")
        out[key.strip()] = float(v)
    return out

def _add_args(p):
    g = p.add_argument
    g("--infinite-bus", action="store_true"); g("--source-ka", type=float, help="available fault current at the source point, kA (three-phase value; single-phase value with --phases 1)")
    g("--source-mva", type=float); g("--source-xr", type=float)
    g("--voltage", type=float, help="system voltage at the source point, only when there is no transformer")
    g("--kva", type=float, dest="xfmr_kva"); g("--pri-v", type=float, dest="xfmr_pri_v"); g("--sec-v", type=float, dest="xfmr_sec_v")
    g("--pct-z", type=float, dest="xfmr_pct_z"); g("--xfmr-xr", type=float); g("--phases", type=int, default=3, choices=[1, 3])
    g("--run", action="append", default=[], metavar="SIZE,MATERIAL,CONDUIT,SETS,LENGTH_FT", help=f"repeat in order from the source; conduit one of {sorted(RACEWAY)}")
    g("--motor-fla", action="append", default=[], metavar="NODE=AMPS", help="connected motor FLA at a node (source, xfmr_sec, run1, ...)")
    g("--motor-mult", type=float, dest="motor_multiplier", help="motor fault current per ampere of FLA (required with --motor-fla)")
    g("--rating", action="append", default=[], metavar="NODE=KA", help="equipment interrupting or short-circuit current rating at a node")
    g("--line-to-line", action="store_true"); g("--edition", type=int, default=2023)

def _run(a):
    runs = []
    for s in a.run:
        f = [x.strip() for x in s.split(",")]
        if len(f) != 5: raise ValueError(f"--run takes SIZE,MATERIAL,CONDUIT,SETS,LENGTH_FT, got {s!r}")
        runs.append({"size": f[0], "material": f[1], "conduit": f[2], "sets": int(f[3]), "length_ft": float(f[4])})
    return fault_current(infinite_bus=a.infinite_bus, source_ka=a.source_ka, source_mva=a.source_mva, source_xr=a.source_xr, voltage=a.voltage,
                         xfmr_kva=a.xfmr_kva, xfmr_pri_v=a.xfmr_pri_v, xfmr_sec_v=a.xfmr_sec_v, xfmr_pct_z=a.xfmr_pct_z, xfmr_xr=a.xfmr_xr, phases=a.phases,
                         runs=runs, motor_fla=_kv(a.motor_fla, "--motor-fla"), motor_multiplier=a.motor_multiplier, ratings=_kv(a.rating, "--rating"),
                         line_to_line=a.line_to_line, edition=a.edition)

CLI = {"name": "fault", "help": "available short-circuit current by the impedance method (hand check)", "add_args": _add_args, "run": _run}
