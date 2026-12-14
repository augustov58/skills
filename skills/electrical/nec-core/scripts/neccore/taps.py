"""240.21(B) feeder taps and 240.21(C) transformer secondary conductors (NEC 2023).
Every length, fraction, ratio and condition below is from the 2023 text of 240.21; the transcript line for each
is in references/taps.md. Physical conditions the script cannot know are yes/no inputs: an unstated one leaves the
rule 'incomplete', never 'pass'. 240.21(B) and (C) both say 240.4(B) (next size up) is not permitted, so every
'device limits the load to the conductor ampacity' check is device rating <= ampacity with no rounding up."""
import argparse, math
from .data import Tables, SIZES, INS_TEMP, norm_size
from .engine import _chk, conductor_ampacity

RULES = {"b1": ("240.21(B)(1)", "Feeder tap not over 10 ft"),
         "b2": ("240.21(B)(2)", "Feeder tap not over 25 ft"),
         "b3": ("240.21(B)(3)", "Feeder tap supplying a transformer, primary plus secondary not over 25 ft"),
         "b4": ("240.21(B)(4)", "Feeder tap over 25 ft in a high-bay manufacturing building"),
         "b5": ("240.21(B)(5)", "Outside feeder tap of unlimited length"),
         "c1": ("240.21(C)(1)", "Secondary conductors protected by the primary overcurrent device"),
         "c2": ("240.21(C)(2)", "Transformer secondary conductors not over 10 ft"),
         "c3": ("240.21(C)(3)", "Industrial installation secondary conductors not over 25 ft"),
         "c4": ("240.21(C)(4)", "Outside secondary conductors"),
         "c5": ("240.21(C)(5)", "Secondary conductors from a feeder-tapped transformer (protected as in 240.21(B)(3))"),
         "c6": ("240.21(C)(6)", "Secondary conductors not over 25 ft")}
FLAG = {"within_equipment": "ends_at_supplied_equipment"}   # command-line name where the condition key reads as a different condition
COND = {"within_equipment": "Conductors do not extend beyond the switchboard, switchgear, panelboard, disconnecting means or control devices they supply (at the load end: they stop at that equipment. Leaving the enclosure where the tap is made is a different input, --leaves-enclosure)",
        "raceway_to_enclosure": "Conductors enclosed in a raceway from the tap (or transformer) to the enclosure of the enclosed switchboard, switchgear, panelboard or control devices, or to the back of an open switchboard",
        "single_ocpd": "Conductors terminate in a single circuit breaker or a single set of fuses",
        "protected": "Conductors protected from physical damage (approved raceway or other approved means)",
        "high_bay_mfg": "Feeder is in a high-bay manufacturing building",
        "qualified_only": "Conditions of maintenance and supervision ensure only qualified persons service the system",
        "no_splices": "Tap conductors continuous end to end with no splices",
        "no_penetrations": "Tap conductors do not penetrate walls, floors or ceilings",
        "outside": "Conductors outside a building or structure except at the point of load termination",
        "ocpd_at_disconnect": "Overcurrent device is an integral part of the disconnecting means or immediately adjacent to it",
        "disconnect_location": "Disconnecting means at a readily accessible location: outside, or inside nearest the point of entrance, or per 230.6 nearest the point of entrance",
        "industrial_swgr": "Industrial installation, and the secondary conductors supply switchgear or switchboards",
        "ocpds_grouped": "All overcurrent devices supplied are grouped",
        "primary_ocpd_450_3": "Primary overcurrent protection is in accordance with 450.3"}
SCOPE = {"field_installation": "Field installation (decides whether the one-tenth rule of (B)(1)(4)/(C)(2)(4) applies)",
         "leaves_enclosure": "Conductors leave the enclosure or vault in which the tap/supply connection is made (decides the one-tenth rule)",
         "mfr_instructions": "Listed equipment (such as an SPD) with manufacturer's minimum conductor sizing instructions (Exception to (1)b)"}
SEC_CONFIG = ("1ph-2w", "3ph-dd-3w", "other")
B4_MIN = {"cu": "6", "al": "4"}

def _missing(name, limit, cite, flag): return _chk(name, None, limit, False, cite, f"not stated: give {flag}")
def _div(a, d): return None if a is None else a / d
def _mul(a, b): return None if a is None or b is None else a * b

def _spec(key, k):
    """Per-rule conditions. Returns pre-built checks, ampacity floors per conductor group, size floor, assumptions."""
    F, P, L, ratio = k["feeder_ocpd"], k["primary_ocpd"], k["length_ft"], k["ratio"]
    pre, fl, notes, size_floor = [], {"tap": []}, [], None
    def num(name, val, lim, ok, cite, flag): pre.append(_missing(name, lim, cite, flag) if val is None else _chk(name, val, lim, ok(val), cite))
    def length(lim, cite, what="Conductor length"): num(f"{what} <= {lim} ft", L, lim, lambda v: v <= lim, cite, "--length")
    def cond(c, cite):
        v = k["cond"].get(c)
        pre.append(_missing(COND[c], "yes", cite, f"--{FLAG.get(c, c).replace('_', '-')} yes|no") if v is None else _chk(COND[c], "yes" if v else "no", "yes", v, cite, "physical condition, echoed from input"))
    def floor(name, req, cite, flag, grp="tap"): fl.setdefault(grp, []).append((name, req, cite, flag))
    term = "rating of the terminating overcurrent device (it must limit the load to the conductor ampacity; next size up not permitted)"
    if key in ("b1", "c2"):
        s, ex = ("240.21(B)(1)", "240.21(B)(1)(1) Exception to b") if key == "b1" else ("240.21(C)(2)", "240.21(C)(2)(1) Exception")
        length(10, s)
        floor("Ampacity >= combined calculated loads supplied", k["load_a"], s + "(1)a", "--load")
        if k["cond"].get("mfr_instructions"):
            pre.append(_chk("Ampacity per listed equipment manufacturer's minimum conductor sizing instructions", "yes", "yes", True, ex, "echoed from input; the script cannot check the instructions"))
        else: floor("Ampacity >= rating of the equipment containing the OCPD(s) supplied, or of the OCPD at the termination", k["term_rating"], s + "(1)b", "--term-rating")
        cond("within_equipment", s + "(2)"); cond("raceway_to_enclosure", s + "(3)")
        fi, le = k["cond"].get("field_installation"), k["cond"].get("leaves_enclosure")
        name, req, flag = (("Ampacity >= 1/10 of feeder OCPD rating", _div(F, 10), "--feeder-ocpd") if key == "b1" else
                           ("Ampacity >= (Vp/Vs) x 1/10 of primary OCPD rating", _mul(ratio, _div(P, 10)), "--primary-ocpd, --primary-v, --secondary-v"))
        if fi is False or le is False:
            pre.append(_chk(name, "not applicable", None, True, s + "(4)", "applies only to a field installation whose conductors leave the enclosure or vault of the tap"))
        else:
            floor(name, req, s + "(4)", flag)
            for c in ("field_installation", "leaves_enclosure"):
                if k["cond"].get(c) is None:
                    pre.append(_missing(SCOPE[c], "yes|no", s + "(4)", f"--{c.replace('_', '-')} yes|no"))
                    notes.append(f"{s}(4): one-tenth floor applied because '{c}' was not stated.")
    elif key == "b2":
        length(25, "240.21(B)(2)")
        floor("Ampacity >= 1/3 of feeder OCPD rating", _div(F, 3), "240.21(B)(2)(1)", "--feeder-ocpd")
        floor("Ampacity >= " + term, k["term_rating"], "240.21(B)(2)(2); 240.21(B)", "--term-rating")
        cond("single_ocpd", "240.21(B)(2)(2)"); cond("protected", "240.21(B)(2)(3)")
    elif key == "b3":
        floor("Primary conductor ampacity >= 1/3 of feeder OCPD rating", _div(F, 3), "240.21(B)(3)(1)", "--feeder-ocpd", "primary")
        floor("Secondary conductor ampacity >= (Vp/Vs) x 1/3 of feeder OCPD rating", _mul(ratio, _div(F, 3)), "240.21(B)(3)(2)", "--feeder-ocpd, --primary-v, --secondary-v")
        length(25, "240.21(B)(3)(3)", "Length of one primary plus one secondary conductor (excluding primary protected at its ampacity)")
        cond("protected", "240.21(B)(3)(4)")
        floor("Secondary conductor ampacity (310.14) >= " + term, k["term_rating"], "240.21(B)(3)(5); 240.21(B)", "--term-rating")
        cond("single_ocpd", "240.21(B)(3)(5)")
        notes.append("240.21(B)(3): primary and secondary conductors evaluated with the same material, insulation, termination temperature, ambient and CCC count.")
    elif key == "b4":
        cond("high_bay_mfg", "240.21(B)(4)")
        num("Building height at walls > 35 ft", k["wall_height_ft"], 35, lambda v: v > 35, "240.21(B)(4)", "--wall-height")
        cond("qualified_only", "240.21(B)(4)(1)")
        num("Horizontal tap length <= 25 ft", k["horizontal_ft"], 25, lambda v: v <= 25, "240.21(B)(4)(2)", "--horizontal")
        length(100, "240.21(B)(4)(2)", "Total tap length")
        floor("Ampacity >= 1/3 of feeder OCPD rating", _div(F, 3), "240.21(B)(4)(3)", "--feeder-ocpd")
        floor("Ampacity >= " + term, k["term_rating"], "240.21(B)(4)(4); 240.21(B)", "--term-rating")
        cond("single_ocpd", "240.21(B)(4)(4)"); cond("protected", "240.21(B)(4)(5)"); cond("no_splices", "240.21(B)(4)(6)")
        size_floor = (B4_MIN[k["material"]], "240.21(B)(4)(7)")
        cond("no_penetrations", "240.21(B)(4)(8)")
        num("Tap made at least 30 ft above the floor", k["tap_height_ft"], 30, lambda v: v >= 30, "240.21(B)(4)(9)", "--tap-height")
    elif key in ("b5", "c4"):
        s, x = ("240.21(B)(5)", "240.21(B)") if key == "b5" else ("240.21(C)(4)", "240.21(C)")
        cond("outside", s); cond("protected", s + "(1)")
        floor("Ampacity >= " + term, k["term_rating"], f"{s}(2); {x}", "--term-rating")
        cond("single_ocpd", s + "(2)"); cond("ocpd_at_disconnect", s + "(3)"); cond("disconnect_location", s + "(4)")
    elif key == "c1":
        cfg = k["secondary_config"]
        num("Secondary is single-phase 2-wire or three-phase delta-delta 3-wire", cfg, "1ph-2w|3ph-dd-3w", lambda v: v in ("1ph-2w", "3ph-dd-3w"), "240.21(C)(1); 240.4(F)", "--secondary-config")
        cond("primary_ocpd_450_3", "240.21(C)(1)")
        floor("Secondary ampacity x (Vs/Vp) >= primary OCPD rating, i.e. ampacity >= primary OCPD x (Vp/Vs)", _mul(ratio, P), "240.21(C)(1); 240.21(C)", "--primary-ocpd, --primary-v, --secondary-v")
    elif key == "c3":
        cond("industrial_swgr", "240.21(C)(3)"); length(25, "240.21(C)(3)")
        cond("qualified_only", "240.21(C)(3)(1)")
        kva, vs = k["xfmr_kva"], k["secondary_v"]
        irated = None if kva is None or vs is None else kva * 1000 / (vs * (math.sqrt(3) if k["phases"] == 3 else 1))
        if irated is not None: notes.append(f"240.21(C)(3)(2): transformer secondary current rating computed as kVA x 1000 / (Vs{' x sqrt(3)' if k['phases'] == 3 else ''}) = {round(irated, 2)} A; use the nameplate value if it differs (engineering practice).")
        floor("Ampacity >= transformer secondary current rating", irated, "240.21(C)(3)(2)", "--kva, --secondary-v")
        floor("Ampacity >= sum of the ratings of the overcurrent devices supplied (next size up not permitted)", k["sum_ocpd"], "240.21(C)(3)(2); 240.21(C)", "--sum-ocpd")
        cond("ocpds_grouped", "240.21(C)(3)(3)"); cond("protected", "240.21(C)(3)(4)")
    elif key == "c6":
        length(25, "240.21(C)(6)")
        floor("Ampacity >= (Vp/Vs) x 1/3 of primary OCPD rating", _mul(ratio, _div(P, 3)), "240.21(C)(6)(1)", "--primary-ocpd, --primary-v, --secondary-v")
        floor("Ampacity (310.14) >= " + term, k["term_rating"], "240.21(C)(6)(2); 240.21(C)", "--term-rating")
        cond("single_ocpd", "240.21(C)(6)(2)"); cond("protected", "240.21(C)(6)(3)")
    return pre, fl, size_floor, notes

def _amp(t, size, k): return conductor_ampacity(t, size, k["material"], k["insulation"], k["term_temp"], k["ambient_c"], k["ccc"], k["sets"])["allowable"]

def _min_size(t, k, need, floor=None):
    start = max(["14" if k["material"] == "cu" else "12"] + (["1/0"] if k["sets"] > 1 else []) + ([floor] if floor else []), key=SIZES.index)
    for s in SIZES[SIZES.index(start):]:
        try: a = _amp(t, s, k)
        except LookupError: continue
        if a >= need - 1e-9: return s
    return None

def _eval(t, key, k):
    pre, fl, size_floor, notes = _spec(key, k); checks, out = [], {"rule": RULES[key][0], "title": RULES[key][1]}
    for grp, floors in fl.items():
        known = [f[1] for f in floors if f[1] is not None]
        need = max(known) if known else None
        flo = size_floor[0] if size_floor and grp == "tap" else None
        mn = _min_size(t, k, need, flo) if need is not None else None
        prop = k["primary_size"] if grp == "primary" else k["size"]
        ev = norm_size(prop) if prop else mn
        amp = _amp(t, ev, k) if ev else None
        p = "primary_" if grp == "primary" else ""
        out.update({p + "required_ampacity_a": None if need is None else round(need, 2), p + "min_size": mn, p + "size_evaluated": ev, p + "ampacity_evaluated": amp})
        if need is not None and mn is None: notes.append(f"{RULES[key][0]}: no single {k['material']} conductor up to 2000 kcmil reaches {round(need, 2)} A with sets={k['sets']}.")
        for name, req, cite, flag in floors:
            if req is None: checks.append(_missing(name, None, cite, flag))
            else: checks.append(_chk(name, amp, round(req, 2), amp is not None and amp >= req - 1e-9, cite, f"{grp} conductor {ev or 'none'}"))
        if flo and ev:
            checks.append(_chk(f"Tap conductor {B4_MIN['cu']} AWG Cu or {B4_MIN['al']} AWG Al or larger", ev, flo, SIZES.index(ev) >= SIZES.index(flo), size_floor[1]))
    checks = pre + checks
    unstated = [c["check"] for c in checks if c.get("note", "").startswith("not stated")]
    failed = [c["check"] for c in checks if not c["pass"] and c["check"] not in unstated]
    out.update({"status": "fail" if failed else "incomplete" if unstated else "pass", "pass": not failed and not unstated, "failed": failed, "unstated": unstated})
    for c in checks: c["rule"] = key
    return out, checks, notes

def check_tap(*, rule="auto", feeder_ocpd=None, primary_ocpd=None, primary_v=None, secondary_v=None, length_ft=None, horizontal_ft=None,
              material="cu", insulation="THHN", term_temp=75, ambient_c=30, ccc=3, sets=1, size=None, primary_size=None, load_a=None,
              term_rating=None, sum_ocpd=None, xfmr_kva=None, phases=3, secondary_config=None, wall_height_ft=None, tap_height_ft=None,
              edition=2023, **conditions):
    """Evaluate 240.21(B)/(C) rules. rule: b1..b5, c1..c6 or 'auto'. Yes/no conditions are keyword args named as in COND/SCOPE
    (True/False/None; None = not stated). size/primary_size: proposed conductor, or None to evaluate the minimum that passes."""
    t = Tables(edition); material = material.lower(); insulation = insulation.upper(); rule = rule.lower()
    if rule != "auto" and rule not in RULES: raise ValueError(f"rule must be auto or one of {sorted(RULES)}")
    if material not in ("cu", "al"): raise ValueError("material must be cu or al")
    if insulation not in INS_TEMP: raise ValueError(f"insulation must be one of {sorted(INS_TEMP)}")
    if term_temp not in (60, 75, 90): raise ValueError("term_temp must be 60, 75 or 90")
    if phases not in (1, 3): raise ValueError("phases must be 1 or 3")
    if secondary_config is not None and secondary_config not in SEC_CONFIG: raise ValueError(f"secondary_config must be one of {SEC_CONFIG}")
    for name, v in (("feeder_ocpd", feeder_ocpd), ("primary_ocpd", primary_ocpd), ("primary_v", primary_v), ("secondary_v", secondary_v), ("length_ft", length_ft),
                    ("horizontal_ft", horizontal_ft), ("load_a", load_a), ("term_rating", term_rating), ("sum_ocpd", sum_ocpd), ("xfmr_kva", xfmr_kva),
                    ("wall_height_ft", wall_height_ft), ("tap_height_ft", tap_height_ft)):
        if v is not None and v <= 0: raise ValueError(f"{name} must be > 0")
    if sets < 1: raise ValueError("sets must be >= 1")
    bad = sorted(set(conditions) - set(COND) - set(SCOPE))
    if bad: raise ValueError(f"unknown condition(s) {bad}; known: {sorted(COND) + sorted(SCOPE)}")
    xf = primary_v is not None and secondary_v is not None
    k = {"feeder_ocpd": feeder_ocpd, "primary_ocpd": primary_ocpd, "primary_v": primary_v, "secondary_v": secondary_v, "ratio": primary_v / secondary_v if xf else None,
         "length_ft": length_ft, "horizontal_ft": horizontal_ft, "material": material, "insulation": insulation, "term_temp": term_temp, "ambient_c": ambient_c,
         "ccc": ccc, "sets": sets, "size": size, "primary_size": primary_size, "load_a": load_a, "term_rating": term_rating, "sum_ocpd": sum_ocpd,
         "xfmr_kva": xfmr_kva, "phases": phases, "secondary_config": secondary_config, "wall_height_ft": wall_height_ft, "tap_height_ft": tap_height_ft,
         "cond": {c: v for c, v in conditions.items() if v is not None}}
    skipped = {}
    if rule != "auto": keys = [rule]
    elif xf:
        keys = ["c1", "c2", "c3", "c4", "c6"] + (["b3", "c5"] if feeder_ocpd is not None else [])
        if feeder_ocpd is None: skipped.update({"b3": "no --feeder-ocpd: transformer primary not stated as a feeder tap", "c5": "follows 240.21(B)(3), which needs --feeder-ocpd"})
        skipped.update({x: "transformer case: feeder-tap rules (B)(1),(2),(4),(5) are evaluated when --primary-v/--secondary-v are omitted" for x in ("b1", "b2", "b4", "b5")})
    elif feeder_ocpd is not None:
        keys = ["b1", "b2", "b4", "b5"]
        skipped.update({x: "no --primary-v/--secondary-v: not a transformer case" for x in ("b3", "c1", "c2", "c3", "c4", "c5", "c6")})
    else: raise ValueError("auto needs --feeder-ocpd (feeder tap) or --primary-v and --secondary-v (transformer secondary)")
    rules, checks, assumptions, warnings = {}, [], [], []
    for key in keys:
        if key == "c5":
            b3 = rules.get("b3")
            if b3 is None: b3, c, n = _eval(t, "b3", k); checks += c; assumptions += n
            c5 = _chk("Secondary conductors installed in accordance with 240.21(B)(3)", b3["status"], "pass", b3["pass"], "240.21(C)(5)", "see the b3 checks")
            if b3["status"] == "incomplete": c5["note"] = "not stated: complete the b3 inputs; see the b3 checks"
            c5["rule"] = "c5"; checks.append(c5)
            rules["c5"] = {"rule": RULES["c5"][0], "title": RULES["c5"][1], "same_as": "b3", **{x: b3[x] for x in b3 if x not in ("rule", "title")}}
            continue
        r, c, n = _eval(t, key, k); rules[key] = r; checks += c; assumptions += n
    assumptions.insert(0, "Conductor ampacity = the lower of the Table 310.16 value at the insulation rating after ambient correction and CCC adjustment "
                          "(310.15(B), 310.15(C)(1)) and the Table 310.16 value at the termination temperature (110.14(C)). Reading 'ampacity' in 240.21 this way is engineering practice.")
    if any(x in keys for x in ("b3", "c1", "c2", "c5", "c6")) and xf:
        assumptions.append(f"Voltage ratio Vp/Vs = {primary_v}/{secondary_v} = {round(primary_v / secondary_v, 4)} from the nominal voltages given (line-to-line for three-phase); engineering practice.")
    evs = [r.get(x) for r in rules.values() for x in ("size_evaluated", "primary_size_evaluated") if r.get(x)]
    if term_temp == 75 and any(SIZES.index(s) <= SIZES.index("1") for s in evs):
        assumptions.append("75C terminations assumed on conductors of 1 AWG or smaller. 110.14(C)(1)(a) defaults to 60C unless the equipment is listed and identified for higher. Confirm the marking or rerun with term_temp=60.")
    assumptions.append("Not checked by the script: conductors supplied under 240.21 shall not supply another conductor except through an overcurrent device meeting 240.4 (240.21).")
    small = {"cu": {"14": 15, "12": 20, "10": 30}, "al": {"12": 15, "10": 25}}[material]
    if term_rating is not None and any(s in small and term_rating > small[s] for s in evs):
        warnings.append(f"A {', '.join(s for s in evs if s in small)} AWG {material} conductor ends in a {term_rating} A device, above its 240.4(D) limit. 240.4(E)(3) lets tap conductors be protected per 240.21; whether 240.4(D) still caps the terminating device is [JUDGMENT].")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    inputs = {x: v for x, v in k.items() if x not in ("cond", "ratio") and v is not None}; inputs.update({"rule": rule, "edition": edition, "conditions": dict(k["cond"])})
    return {"inputs": inputs,
            "result": {"mode": "auto" if rule == "auto" else "single", "satisfied": [x for x, r in rules.items() if r["status"] == "pass"],
                       "incomplete": [x for x, r in rules.items() if r["status"] == "incomplete"], "failed": [x for x, r in rules.items() if r["status"] == "fail"],
                       "not_evaluated": skipped, "rules": rules},
            "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def _yes_no(s):
    s = str(s).strip().lower()
    if s in ("yes", "y", "true", "1"): return True
    if s in ("no", "n", "false", "0"): return False
    raise ValueError(s)

def _add_args(p):
    p.add_argument("--rule", default="auto", choices=sorted(RULES) + ["auto"], help="b1..b5 = 240.21(B)(1)..(5), c1..c6 = 240.21(C)(1)..(6), auto = evaluate every applicable rule")
    for a, d, h in (("--feeder-ocpd", "feeder_ocpd", "rating of the OCPD protecting the feeder, A (B rules)"),
                    ("--primary-ocpd", "primary_ocpd", "rating of the OCPD protecting the transformer primary, A (C rules)"),
                    ("--primary-v", "primary_v", "transformer primary voltage"), ("--secondary-v", "secondary_v", "transformer secondary voltage"),
                    ("--length", "length_ft", "tap or secondary conductor length, ft ((B)(3): one primary plus one secondary; (B)(4): total)"),
                    ("--horizontal", "horizontal_ft", "horizontal tap length, ft ((B)(4))"),
                    ("--load", "load_a", "combined calculated load supplied, A ((B)(1), (C)(2))"),
                    ("--term-rating", "term_rating", "rating of the OCPD the conductors terminate in, A ((B)(1)/(C)(2): or of the equipment containing the OCPDs)"),
                    ("--sum-ocpd", "sum_ocpd", "sum of the ratings of the grouped OCPDs supplied, A ((C)(3))"),
                    ("--kva", "xfmr_kva", "transformer kVA ((C)(3) secondary current rating)"),
                    ("--wall-height", "wall_height_ft", "building height at walls, ft ((B)(4))"), ("--tap-height", "tap_height_ft", "height of the tap above the floor, ft ((B)(4))"),
                    ("--ambient", "ambient_c", "ambient temperature, C (default 30)")):
        p.add_argument(a, dest=d, type=float, default=30 if d == "ambient_c" else None, help=h)
    p.add_argument("--phases", type=int, default=3, choices=[1, 3]); p.add_argument("--secondary-config", choices=SEC_CONFIG, help="(C)(1): 1ph-2w, 3ph-dd-3w (delta-delta 3-wire) or other")
    p.add_argument("--material", default="cu", choices=["cu", "al"]); p.add_argument("--insulation", default="THHN")
    p.add_argument("--term-temp", type=int, default=75, choices=[60, 75, 90]); p.add_argument("--ccc", type=int, default=3); p.add_argument("--sets", type=int, default=1)
    p.add_argument("--size", help="proposed tap/secondary conductor size; omit to evaluate the minimum"); p.add_argument("--primary-size", help="proposed primary conductor size ((B)(3))")
    for c, h in list(COND.items()) + list(SCOPE.items()):
        p.add_argument("--" + FLAG.get(c, c).replace("_", "-"), dest=c, type=_yes_no, default=None, metavar="yes|no", help=h)
        if c in FLAG: p.add_argument("--" + c.replace("_", "-"), dest=c, type=_yes_no, default=argparse.SUPPRESS, help=argparse.SUPPRESS)   # the earlier name still works
    p.add_argument("--edition", type=int, default=2023)

CLI = {"name": "tap", "help": "feeder taps 240.21(B) and transformer secondary conductors 240.21(C)", "add_args": _add_args,
       "run": lambda a: check_tap(**{x: v for x, v in vars(a).items() if x != "cmd"})}
