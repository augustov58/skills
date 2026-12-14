"""Motor circuits, NEC 2023 Article 430 Parts II to V and IX: one motor on its own branch circuit
(size_motor_circuit) and several motors on one feeder (size_motor_feeder). Every percentage and
threshold below was read in the 2023 corrected transcript; references/motor.md lists the line that
states each one. Table values come through Tables so provenance is recorded."""
from .data import Tables, SIZES, FAMILY, INS_TEMP, hp_value
from .engine import _chk, conductor_ampacity, voltage_drop, CONDUIT_CLASS

KIND_TABLE = {"dc": "430.247", "1ph": "430.248", "2ph": "430.249", "3ph": "430.250"}
# titles of Tables 430.248 to 430.250: listed currents permitted for these system voltage ranges (430.247 has none)
VRANGE = {"1ph": [(110, 120, 115), (220, 240, 230)],
          "2ph": [(110, 120, 115), (220, 240, 230), (440, 480, 460), (550, 600, 575), (2300, 2400, 2300)]}
VRANGE["3ph"] = VRANGE["2ph"]
SYNC_PF = {1.0: 1.0, 0.9: 1.1, 0.8: 1.25}            # Table 430.250 footnote: 90 and 80 percent PF synchronous motors
CCC = {"3ph": 3, "1ph": 2, "dc": 2, "2ph": 4}
DEVICES = ("nontime_delay_fuse", "time_delay_class_cc", "dual_element_fuse", "inverse_time_breaker", "instantaneous_trip_breaker", "motor_short_circuit_protector")
FEEDER_DEVICES = ("nontime_delay_fuse", "dual_element_fuse", "inverse_time_breaker")
FUSES = ("nontime_delay_fuse", "time_delay_class_cc", "dual_element_fuse")
COLUMN = {"nontime_delay_fuse": "nontime_delay_fuse", "time_delay_class_cc": "nontime_delay_fuse",   # Table 430.52(C)(1) note 1
          "dual_element_fuse": "dual_element_fuse", "inverse_time_breaker": "inverse_time_breaker", "instantaneous_trip_breaker": "instantaneous_trip_breaker"}
FUSE_EXTRA = (1, 3, 6, 601)                            # 240.6(A): additional standard ratings for fuses
DESIGN_B_EE = "design_b_energy_efficient_premium"

def _std(t, fuse): return sorted(set(t.std_ocpd()) | (set(FUSE_EXTRA) if fuse else set()))
def _prov240(t, x):
    if x is not None and x in t.std_ocpd(): t.one("240.6(A)", lambda r: int(r["amps"]) == x)
    return x
def _up(t, a, fuse): return _prov240(t, next((v for v in _std(t, fuse) if v >= a - 1e-9), None))            # next higher standard (or equal)
def _down(t, a, fuse): return _prov240(t, max((v for v in _std(t, fuse) if v <= a + 1e-9), default=None))   # largest standard not exceeding
def _r(x): return None if x is None else round(x, 3)

def _check_kind(kind, motor_type, voltage):
    if kind not in KIND_TABLE: raise ValueError(f"kind must be one of {sorted(KIND_TABLE)}")
    if float(voltage) > 1000: raise ValueError("over 1000 V: Parts II, III and IV do not apply (430.21, 430.31(B), 430.51); Part XI is not implemented")
    if (kind == "1ph") != (motor_type == "single_phase") or (kind == "dc") != (motor_type == "dc_constant_voltage"):
        raise ValueError(f"motor_type {motor_type!r} does not match kind {kind!r}")
    if motor_type == "synchronous" and kind != "3ph": raise ValueError("synchronous FLC columns exist only in Table 430.250 (3ph)")

def _flc(t, hp, voltage, kind, motor_type, fla, nameplate_governs, sync_pf, A, W):
    """Current for conductors, switch rating and SCGF device [430.6(A)]. Returns (amps, basis, citation)."""
    if nameplate_governs:
        if fla is None: raise ValueError("nameplate_governs needs the nameplate FLA (430.6(A)(2)(2))")
        A.append("Engineer declared a low-speed (<1200 RPM), high-torque, canned-pump or multispeed motor: nameplate current used for conductors, switch and SCGF device (430.6(A)(2)(2)). Multispeed per-winding rules 430.22(B), 430.52(C)(4) are not applied.")
        return float(fla), "nameplate", "430.6(A)(2)(2)"
    table = KIND_TABLE[kind]; v = float(voltage); cols = t.rows(table)[0]
    if f"v{int(v)}" not in cols or v != int(v):
        m = next(((lo, hi, c) for lo, hi, c in VRANGE.get(kind, []) if lo <= v <= hi), None)
        if m is None: raise ValueError(f"{voltage} V is not a rated-voltage column of Table {table} nor in a system range its title allows")
        A.append(f"{voltage} V system: Table {table} {m[2]} V column used (the table title permits its currents for the {m[0]} to {m[1]} V range).")
        v = m[2]
    sync = motor_type == "synchronous"
    try: flc, _ = t.motor_flc(hp, v, kind, synchronous=sync)
    except LookupError as e:
        if fla is None: raise
        W.append(f"{e}. Nameplate FLA {fla} A used. 430.6(A)(2)(3) names conductor sizing only; using it for the switch and SCGF device too is an assumption.")
        return float(fla), "nameplate", "430.6(A)(2)(3)"
    if sync:
        p = 1.0 if sync_pf is None else float(sync_pf)
        if p not in SYNC_PF: raise ValueError("sync_pf must be 1.0, 0.9 or 0.8")
        if sync_pf is None: A.append("Synchronous motor taken as unity power factor; for 0.9 or 0.8 PF the table value is multiplied by 1.1 or 1.25 (Table 430.250 footnote). Rerun with sync_pf.")
        flc *= SYNC_PF[p]
    return flc, f"Table {table}", "430.6(A)(1)"

def _pick(t, need, material, insulation, term_temp, ambient_c, ccc):
    for s in SIZES[SIZES.index("14" if material == "cu" else "12"):]:      # 430.22(G): not smaller than 14 AWG
        try: a = conductor_ampacity(t, s, material, insulation, term_temp, ambient_c, ccc, 1)
        except LookupError: continue
        if a["allowable"] >= need - 1e-9: return s, a
    raise ValueError(f"no single conductor up to 2000 kcmil has {need:.2f} A ampacity; parallel motor circuits are not implemented")

def _scgf(t, motor_type, device, flc):
    """430.52(C): maximum rating or setting, the standard rating that results, and what the exceptions allow."""
    row, _ = t.one("430.52(C)(1)", lambda r: r["key"] == motor_type)
    hi = 1700 if motor_type == DESIGN_B_EE else 1300
    notes = ["The device must carry the motor starting current (430.52(B)).",
             "A lower maximum marked on the equipment or in the manufacturer's overload relay table governs (430.52(C)(2))."]
    if motor_type == "synchronous": notes.append("Low-torque, low-speed synchronous motors (usually 450 rpm or lower) starting unloaded need no more than 200% (Table 430.52(C)(1) note 3).")
    if device == "motor_short_circuit_protector":
        notes.append("Permitted only as part of a listed combination motor controller with coordinated overload and SCGF protection in each conductor (430.52(C)(7)).")
        return {"device": device, "trip_limit_pct": hi, "trip_limit_a": _r(hi / 100 * flc), "notes": notes}, \
               [_chk("MSCP opens above this current", _r(hi / 100 * flc), f"{hi}% of FLC", True, "430.52(C)(7)")]
    pct = int(row[COLUMN[device]])
    if device == "instantaneous_trip_breaker":
        notes += ["Must be adjustable and part of a listed combination motor controller with coordinated overload and SCGF protection in each conductor (430.52(C)(3)(a)).",
                  f"Above {pct}% only where that setting will not start the motor, up to {hi}% (430.52(C)(3)(b)(2)); where an engineering analysis shows {pct}% will not start it, the {pct}% setting need not be tried first (430.52(C)(3)(b)(2)c).",
                  "Continuous current rating of the breaker not less than 115% of FLC (430.58, 430.110(A))."]
        if flc <= 8: notes.append("FLC 8 A or less: a breaker of 15 A or less continuous rating in a listed combination motor controller may be set up to the value marked on the controller (430.52(C)(3)(b)(3)).")
        res = {"device": device, "table_pct": pct, "max_setting_a": _r(pct / 100 * flc), "increased_pct": hi, "increased_max_setting_a": _r(hi / 100 * flc),
               "continuous_rating_min_a": _r(1.15 * flc), "notes": notes}
        return res, [_chk("Instantaneous-trip setting", res["max_setting_a"], f"{pct}% of FLC (Table 430.52(C)(1))", True, "430.52(C)(3)(b)(1); Table 430.52(C)(1)"),
                     _chk("Instantaneous-trip setting if table value will not start the motor", res["increased_max_setting_a"], f"{hi}% of FLC", True, "430.52(C)(3)(b)(2)")]
    fuse = device in FUSES; calc = pct / 100 * flc; rating = _up(t, calc, fuse)
    if device == "inverse_time_breaker": xp, cite = (400 if flc <= 100 else 300), "430.52(C)(1)(b)(3)"
    elif device == "dual_element_fuse": xp, cite = 225, "430.52(C)(1)(b)(2)"
    else: xp, cite = 400, "430.52(C)(1)(b)(1)"
    xmax = xraw = xp / 100 * flc
    if device == "nontime_delay_fuse": xmax = min(xmax, 600)                  # (b)(1) covers nontime-delay fuses not exceeding 600 A
    xlim = f"{xp}% x FLC = {_r(xraw)} A" + (f", limited to 600 A: {cite} covers nontime-delay fuses not exceeding 600 A" if xmax < xraw else "")
    res = {"device": device, "table_pct": pct, "max_by_table_a": _r(calc), "rating_a": rating,
           "rating_basis": "table value is a standard rating" if abs(rating - calc) < 1e-9 else "next higher standard rating permitted (430.52(C)(1)(a))",
           "exception_pct": xp, "exception_max_a": _r(xmax), "exception_max_standard_a": _down(t, xmax, fuse), "notes": notes}
    if fuse and 3 * flc >= 601 and (_down(t, 3 * flc, True) or 0) > rating:
        res["fuse_601_6000_a"] = {"pct": 300, "max_a": _r(3 * flc), "max_standard_a": _down(t, 3 * flc, True), "citation": "430.52(C)(1)(b)(4)"}
    if res["exception_max_standard_a"] is not None and res["exception_max_standard_a"] <= rating:
        res["exception_max_standard_a"] = None; notes.append(f"No standard rating above {rating} A is within the {xp}% limit ({cite}).")
    else: notes.append(f"Exception maximum applies only where the {rating} A device will not carry the starting current ({cite}); the EGC must then be sized from the larger rating (250.122(D)(1)).")
    return res, [_chk("SCGF device rating", rating, _r(calc), True, "430.52(C)(1); Table 430.52(C)(1); 430.52(C)(1)(a); Table 240.6(A)", f"{pct}% x {_r(flc)} A FLC = {_r(calc)} A; {res['rating_basis']}"),
                 _chk("SCGF device absolute maximum if the motor will not start", res["exception_max_standard_a"], xlim, True, cite)]

def _overload(t, fla, sf, rise, hp, A, W):
    if fla is None:
        W.append("No nameplate FLA given: overload not computed. Separate overload protection is selected from the nameplate current (430.6(A)(2)(1)); the table FLC is not a substitute.")
        return None, []
    def match(r):
        if r["min_service_factor"]: return sf is not None and float(sf) >= float(r["min_service_factor"]) - 1e-9
        if r["max_temp_rise_c"]: return rise is not None and float(rise) <= float(r["max_temp_rise_c"]) + 1e-9
        return True
    r1, _ = t.one("430.32(A)(1)", match); rc, _ = t.one("430.32(C)", match)
    if sf is None and rise is None: A.append("No marked service factor or temperature rise given: overload taken from the 'all other motors' row (430.32(A)(1)). Rerun with sf / temp_rise if marked.")
    hv = hp_value(hp)
    if hv <= 1: A.append("Motor 1 hp or less: overload required per 430.32(B) if automatically started, 430.32(D) if not; the value shown is for a separate overload device (430.32(B)(1)).")
    p, pc = int(r1["pct"]), int(rc["pct"])
    res = {"nameplate_fla": float(fla), "row": r1["key"], "pct": p, "max_trip_a": _r(p / 100 * fla), "modified_pct": pc, "modified_max_trip_a": _r(pc / 100 * fla),
           "note": "Separate overload device; thermal protector, integral or impedance protection (430.32(A)(2) to (A)(4), (B)(2) to (B)(4)) not evaluated."}
    cite = "430.32(A)(1)" if hv > 1 else "430.32(B)(1), 430.32(A)(1)"
    return res, [_chk("Overload trip or rating", res["max_trip_a"], f"{p}% of nameplate FLA {fla} A", True, cite),
                 _chk("Overload trip if the above will not start the motor or carry the load", res["modified_max_trip_a"], f"{pc}% of nameplate FLA", True, "430.32(C)")]

def _raceway(t, conduit, size, egc, n_wires, insulation, W):
    fam = FAMILY[insulation]; n = n_wires + 1
    try:
        area = n_wires * t.wire_area(size, fam)[0] + t.wire_area(egc, fam)[0]; pct, _ = t.fill_pct(n)
        cap = lambda r: float(r["area40_in2"]) if abs(pct - 0.40) < 1e-9 else float(r["area100_in2"]) * pct
        pick = next((r for r in t.conduits(conduit) if cap(r) >= area - 1e-9), None)
        if pick: t.prov(t.conduit_table(conduit), pick)
        else: W.append(f"no {conduit} trade size in data fits {area:.4f} in2 at {int(pct*100)}% fill.")
        rw = {"type": conduit, "trade_size": pick["trade_size"] if pick else None, "conductor_area_in2": round(area, 4),
              "allowable_fill_in2": round(cap(pick), 4) if pick else None, "fill_pct_limit": int(pct * 100), "conductors_per_raceway": n}
        return rw, [_chk("Raceway fill", rw["conductor_area_in2"], rw["allowable_fill_in2"], bool(pick), "Chapter 9 Table 1, Table 4, Table 5", "insulated EGC of the same insulation family")]
    except LookupError as e:
        W.append(f"raceway fill not computed: {e}"); return None, []

def _validate(material, insulation, conduit):
    if material not in ("cu", "al"): raise ValueError("material must be cu or al")
    if insulation not in INS_TEMP: raise ValueError(f"insulation must be one of {sorted(INS_TEMP)}")
    if conduit is not None and conduit not in CONDUIT_CLASS: raise ValueError(f"conduit must be one of {sorted(CONDUIT_CLASS)}")

def _common_assumptions(t, material, term_temp, size, rating, A, W):
    if term_temp == 75 and (SIZES.index(size) <= SIZES.index("1") or (rating is not None and rating <= 100)):
        A.append("75C terminations assumed. 110.14(C)(1)(a) limits circuits of 100 A or less and 14-1 AWG terminations to 60C unless the equipment is listed and marked for 75C; "
                 "motors marked design letter B, C or D permit 75C ampacity at the motor (110.14(C)(1)(a)(4)). Confirm the controller and device markings or rerun with term_temp=60.")
    if material == "al": W.append("Motor controller terminals take copper unless identified for another conductor (430.9(B)). Confirm the controller is marked for aluminum.")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        W.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return prov

def size_motor_circuit(*, hp, voltage, motor_type, device, kind="3ph", fla=None, service_factor=None, temp_rise_c=None, nameplate_governs=False,
                       secondary_fla=None, sync_pf=None, material="cu", insulation="THHN", term_temp=75, ambient_c=30, ccc=None, conduit="EMT",
                       length_ft=None, pf=0.85, vd_limit_pct=3.0, edition=2023):
    t = Tables(edition); material = material.lower(); insulation = insulation.upper(); conduit = conduit.upper()
    _validate(material, insulation, conduit); _check_kind(kind, motor_type, voltage)
    if device not in DEVICES: raise ValueError(f"device must be one of {DEVICES}")
    if secondary_fla is not None and motor_type != "wound_rotor": raise ValueError("secondary_fla applies to wound-rotor motors only")
    A, W, checks = [], [], []
    if ccc is None: ccc = CCC[kind]
    A.append("Continuous duty assumed (430.22; Table 430.22(E) note). Short-time or intermittent duty (430.22(E), 430.33) is not implemented.")
    # --- full-load current [430.6(A)] -------------------------------------------
    flc, basis, fcite = _flc(t, hp, voltage, kind, motor_type, fla, nameplate_governs, sync_pf, A, W)
    checks.append(_chk("Full-load current for conductors, switch and SCGF device", _r(flc), basis, True, fcite,
                       "table value used instead of the nameplate current (430.6(A)(1)); nameplate FLA is used only for overload (430.6(A)(2)(1))" if basis != "nameplate" else "nameplate current governs"))
    # --- branch-circuit conductors [430.22] ----------------------------------------
    need = 1.25 * flc; size, amp = _pick(t, need, material, insulation, term_temp, ambient_c, ccc); min_size = size
    A.append("430.22 ampacity (125% of FLC) is applied to the corrected and adjusted ampacity and to the termination-temperature ampacity alike; Article 430 has no split like 210.19(A)(1)/215.2(A)(2).")
    A.append("430.22(G)(1)/(G)(2) 18 and 16 AWG permissions not applied: minimum 14 AWG.")
    # --- SCGF device [430.52] --------------------------------------------------------
    scgf, c = _scgf(t, motor_type, device, flc); checks += c
    # --- voltage drop (recommendation only) -----------------------------------------
    vd, governing, vd_amps = None, "ampacity (430.22)", (float(fla) if fla is not None else flc)
    if length_ft and kind in ("3ph", "1ph"):
        A.append(f"Voltage drop computed at {'nameplate FLA' if fla is not None else 'table FLC'} {_r(vd_amps)} A on the {voltage} V input voltage.")
        while True:
            try: vd = voltage_drop(t, size, material, conduit, vd_amps, length_ft, float(voltage), 3 if kind == "3ph" else 1, pf, 1)
            except LookupError: vd = None; W.append(f"Chapter 9 Table 9 has no row for {size}; voltage drop not computed."); break
            if vd_limit_pct is None or vd["vd_pct"] <= vd_limit_pct: break
            i = SIZES.index(size)
            if i + 1 >= len(SIZES): W.append("voltage drop limit not met at 2000 kcmil."); break
            size = SIZES[i + 1]; governing = "voltage drop"
        if vd: checks.append(_chk("Voltage drop within design limit", vd["vd_pct"], vd_limit_pct, vd_limit_pct is None or vd["vd_pct"] <= vd_limit_pct,
                                  "Chapter 9 Table 9 Note 2; 210.19 Informational Note (recommendation only)", f"{vd['vd_volts']} V at {_r(vd_amps)} A, {length_ft} ft, pf {pf}"))
    elif length_ft: W.append(f"Voltage drop not computed for {kind}: Chapter 9 Table 9 is for 3-phase AC impedance.")
    amp = conductor_ampacity(t, size, material, insulation, term_temp, ambient_c, ccc, 1)
    checks.append(_chk("Conductor ampacity >= 125% of FLC", amp["allowable"], _r(need), amp["allowable"] >= need - 1e-9, "430.22; 110.14(C)(1); 310.15(B), 310.15(C)(1)",
                       f"{size} {material}: corrected/adjusted {amp['derated']} A, termination {amp['termination']} A"))
    checks.append(_chk("Conductor not smaller than 14 AWG", size, "14", True, "430.22(G)"))
    checks.append(_chk("Conductor protection by the motor SCGF device", scgf.get("rating_a"), amp["allowable"], True, "240.4(G); Table 240.4(G) (Article 430 Parts II to VII)",
                       "the SCGF device may exceed the conductor ampacity; 240.4(B) next-size-up and 240.4(D) small-conductor limits do not govern motor branch circuits"))
    sec = None
    if secondary_fla is not None:
        sneed = 1.25 * float(secondary_fla); ssize, samp = _pick(t, sneed, material, insulation, term_temp, ambient_c, 3)
        sec = {"secondary_fla": float(secondary_fla), "min_ampacity_a": _r(sneed), "conductor": ssize, "ampacity": samp}
        checks.append(_chk("Wound-rotor secondary conductor ampacity >= 125% of secondary FLC", samp["allowable"], _r(sneed), True, "430.23(A)"))
        A.append("Wound-rotor secondary: continuous duty, resistor in the controller (430.23(B), (C) not applied).")
    # --- overload [430.32] -------------------------------------------------------------
    ol, c = _overload(t, None if fla is None else float(fla), service_factor, temp_rise_c, hp, A, W); checks += c
    # --- disconnecting means [430.110] ---------------------------------------------------
    disc = {"min_current_rating_a": _r(1.15 * flc), "hp_rating_min": hp_value(hp),
            "notes": ["A motor-circuit switch must be listed and horsepower rated (430.109(A)(1)).",
                      "A listed unfused motor-circuit switch rated not less than the motor horsepower may have a current rating below 115% of FLC (430.110(A) Exception)."]}
    if hp_value(hp) <= 2 and float(voltage) <= 300:
        disc["notes"].append(f"Stationary motor 2 hp or less at 300 V or less: a general-use switch rated at least {_r(2 * flc)} A (twice FLC), or an AC general-use snap switch "
                             f"rated at least {_r(flc / 0.8)} A (FLC not more than 80% of its rating), or a listed manual motor controller marked 'Suitable as Motor Disconnect' (430.109(C)).")
    checks.append(_chk("Disconnecting means current rating", disc["min_current_rating_a"], f"115% of FLC {_r(flc)} A", True, "430.110(A); 430.6(A)(1)"))
    # --- equipment grounding conductor [250.122(D)] --------------------------------------
    if device in ("instantaneous_trip_breaker", "motor_short_circuit_protector"):
        row, _ = t.one("430.52(C)(1)", lambda r: r["key"] == motor_type); dp = int(row["dual_element_fuse"])
        egc_basis = _up(t, dp / 100 * flc, True)
        ecite, enote = "250.122(D)(2); 250.122(A)", (f"sized from the maximum dual-element fuse: {dp}% x {_r(flc)} A = {_r(dp / 100 * flc)} A -> {egc_basis} A. "
                                                    "250.122(D)(2) cites '430.52(C)(1), Exception No. 1', which the 2023 text numbers 430.52(C)(1)(a)")
    else:
        egc_basis = scgf["rating_a"]; ecite, enote = "250.122(D)(1); 250.122(A)", f"Table 250.122 at the {egc_basis} A SCGF device rating"
    egc, _ = t.egc(egc_basis, material)
    if size != min_size:
        need_c = t.cmil(egc)[0] * t.cmil(size)[0] / t.cmil(min_size)[0]
        egc = next(s for s in SIZES if t.cmil(s)[0] >= need_c - 1e-6); ecite += ", 250.122(B)"
        enote += f"; increased in proportion to ungrounded conductors ({min_size} to {size}), needs >= {round(need_c)} cmil"
    if SIZES.index(egc) > SIZES.index(size): egc, enote = size, enote + "; capped at circuit conductor size (250.122(A))"
    checks.append(_chk("EGC size", egc, enote, True, ecite))
    # --- raceway -------------------------------------------------------------------------
    raceway, c = _raceway(t, conduit, size, egc, CCC[kind], insulation, W); checks += c
    prov = _common_assumptions(t, material, term_temp, size, scgf.get("rating_a"), A, W)
    return {"inputs": {"edition": edition, "hp": hp, "voltage": voltage, "kind": kind, "motor_type": motor_type, "device": device, "fla": fla, "service_factor": service_factor,
                       "temp_rise_c": temp_rise_c, "nameplate_governs": nameplate_governs, "secondary_fla": secondary_fla, "sync_pf": sync_pf, "material": material,
                       "insulation": insulation, "term_temp": term_temp, "ambient_c": ambient_c, "ccc": ccc, "conduit": conduit, "length_ft": length_ft, "pf": pf, "vd_limit_pct": vd_limit_pct},
            "result": {"flc_a": _r(flc), "flc_basis": basis, "min_conductor_ampacity_a": _r(need), "conductor": size, "min_size_for_ampacity": min_size, "governing": governing,
                       "material": material, "insulation": insulation, "ampacity": amp, "scgf": scgf, "overload": ol, "disconnect": disc, "egc": egc, "egc_basis_a": egc_basis,
                       "raceway": raceway, "voltage_drop": vd, "wound_rotor_secondary": sec},
            "checks": checks, "assumptions": A, "warnings": W, "data_provenance": prov}

def size_motor_feeder(*, motors, voltage, feeder_device, kind="3ph", continuous_a=0.0, noncontinuous_a=0.0, material="cu", insulation="THHN",
                      term_temp=75, ambient_c=30, ccc=None, edition=2023):
    """motors: list of {"hp", "motor_type", optional "device" (branch SCGF device), "fla", "nameplate_governs", "sync_pf"}."""
    t = Tables(edition); material = material.lower(); insulation = insulation.upper()
    _validate(material, insulation, None)
    if feeder_device not in FEEDER_DEVICES: raise ValueError(f"feeder_device must be one of {FEEDER_DEVICES}")
    if not motors: raise ValueError("at least one motor")
    A, W, checks, rows = [], [], [], []
    if ccc is None: ccc = CCC[kind]
    for i, m in enumerate(motors):
        _check_kind(kind, m["motor_type"], voltage)
        dev = m.get("device")
        if dev is not None and dev not in DEVICES: raise ValueError(f"motor {i}: device must be one of {DEVICES}")
        flc, basis, _ = _flc(t, m["hp"], voltage, kind, m["motor_type"], m.get("fla"), m.get("nameplate_governs", False), m.get("sync_pf"), A, W)
        row, _ = t.one("430.52(C)(1)", lambda r: r["key"] == m["motor_type"])
        if dev in ("instantaneous_trip_breaker", "motor_short_circuit_protector"):
            pct = int(row[COLUMN[feeder_device]]); bval = pct / 100 * flc
            how = f"{pct}% ({feeder_device} column) x {_r(flc)} A = {_r(bval)} A (430.62(A) Exception No. 1: {dev} taken at the feeder device type's maximum percentage)"
        else:
            if dev is None: A.append(f"Motor {i} ({m['hp']} hp): branch device type not given; taken as the feeder device type {feeder_device}, as Annex D Example D8 does.")
            d = dev or feeder_device; pct = int(row[COLUMN[d]]); bval = _up(t, pct / 100 * flc, d in FUSES)
            how = f"{pct}% ({d}) x {_r(flc)} A = {_r(pct / 100 * flc)} A -> {bval} A (430.52(C)(1), (C)(1)(a))"
        rows.append({"hp": m["hp"], "motor_type": m["motor_type"], "branch_device": dev, "flc_a": _r(flc), "flc_basis": basis, "branch_max_a": _r(bval), "branch_basis": how})
    # --- conductors [430.24] --------------------------------------------------------------
    big = max(range(len(rows)), key=lambda i: rows[i]["flc_a"])                       # highest rated motor by table FLC (430.17)
    others = sum(r["flc_a"] for i, r in enumerate(rows) if i != big)
    need = 1.25 * rows[big]["flc_a"] + others + noncontinuous_a + 1.25 * continuous_a
    size, amp = _pick(t, need, material, insulation, term_temp, ambient_c, ccc)
    checks.append(_chk("Feeder conductor ampacity", amp["allowable"], _r(need), True, "430.24; 430.17; 110.14(C)(1); 310.15(B), 310.15(C)(1)",
                       f"125% x {rows[big]['flc_a']} A (highest rated motor) + {_r(others)} A other motors + {noncontinuous_a} A noncontinuous + 125% x {continuous_a} A continuous"))
    A.append("Continuous duty and simultaneous operation assumed for every motor (430.24 Exceptions No. 1 and No. 3 and 430.26 demand factors not applied).")
    # --- feeder protective device [430.62(A), 430.63] -------------------------------------
    # Equal ratings: one counts as the largest (430.62(A)); the text does not say which. Any of them may be chosen, so the permitted
    # maximum is the larger sum: the tied device whose motor has the lowest FLC is taken as the largest. The answer no longer depends on input order.
    top = max(r["branch_max_a"] for r in rows); tied = [i for i, r in enumerate(rows) if r["branch_max_a"] == top]
    lg = min(tied, key=lambda i: (rows[i]["flc_a"], i)); alt = max(tied, key=lambda i: (rows[i]["flc_a"], -i))
    oth = sum(r["flc_a"] for i, r in enumerate(rows) if i != lg); other_load = noncontinuous_a + 1.25 * continuous_a
    if rows[alt]["flc_a"] != rows[lg]["flc_a"]:
        amax = top + sum(r["flc_a"] for i, r in enumerate(rows) if i != alt) + other_load
        A.append(f"Branch devices tie at {top} A on motors with different full-load currents. 430.62(A) says one of them is considered the largest without saying which; "
                 f"the {rows[lg]['hp']} hp motor's device is taken, which gives the larger permitted sum. Taking the {rows[alt]['hp']} hp motor's device instead gives "
                 f"{_r(amax)} A -> {_down(t, amax, feeder_device in FUSES)} A [JUDGMENT].")
    fmax = rows[lg]["branch_max_a"] + oth + other_load; fsel = _down(t, fmax, feeder_device in FUSES)
    cite = "430.62(A); Table 430.52(C)(1); Table 240.6(A)" + ("; 430.63" if other_load else "")
    checks.append(_chk("Feeder protective device not greater than largest branch device + other motor FLCs" + (" + other loads" if other_load else ""), fsel, _r(fmax),
                       fsel is not None and fsel <= fmax + 1e-9, cite, f"largest branch device {rows[lg]['branch_max_a']} A ({rows[lg]['hp']} hp) + {_r(oth)} A other motors"
                       + (f" + {_r(other_load)} A other load" if other_load else "") + "; next lower standard rating (no next-size-up permission in 430.62)"))
    if other_load: A.append("Other load counted at noncontinuous + 125% of continuous (215.3). 430.63 words the sum as a rating 'not less than'; the engine treats it as the 430.62(A) maximum, as Annex D8 does for motor-only feeders [JUDGMENT].")
    A.append("Branch devices increased under 430.52(C)(1)(b) or (C)(3)(b)(2) are not used for the feeder maximum (Annex D8 method).")
    notes = ["Where the feeder conductors have more ampacity than 430.24 requires, the feeder device may be based on the conductor ampacity (430.62(B)).",
             "The feeder device may exceed the conductor ampacity (240.4(G); Table 240.4(G), Article 430 Part V)."]
    prov = _common_assumptions(t, material, term_temp, size, fsel, A, W)
    return {"inputs": {"edition": edition, "motors": motors, "voltage": voltage, "kind": kind, "feeder_device": feeder_device, "continuous_a": continuous_a,
                       "noncontinuous_a": noncontinuous_a, "material": material, "insulation": insulation, "term_temp": term_temp, "ambient_c": ambient_c, "ccc": ccc},
            "result": {"motors": rows, "highest_rated_motor": big, "min_conductor_ampacity_a": _r(need), "conductor": size, "ampacity": amp,
                       "feeder_device_max_a": _r(fmax), "feeder_device_a": fsel, "largest_branch_device_motor": lg, "notes": notes},
            "checks": checks, "assumptions": list(dict.fromkeys(A)), "warnings": list(dict.fromkeys(W)), "data_provenance": prov}

# ---- CLI ------------------------------------------------------------------------------------
TYPES = ["single_phase", "ac_polyphase_other_than_wound_rotor", "squirrel_cage_other_than_design_b", DESIGN_B_EE, "synchronous", "wound_rotor", "dc_constant_voltage"]
def _common_args(p):
    p.add_argument("--voltage", type=float, required=True, help="rated motor voltage (table column) or a system voltage in a range the table title allows")
    p.add_argument("--kind", default="3ph", choices=sorted(KIND_TABLE)); p.add_argument("--material", default="cu", choices=["cu", "al"])
    p.add_argument("--insulation", default="THHN"); p.add_argument("--term-temp", type=int, default=75, choices=[60, 75, 90])
    p.add_argument("--ambient", type=float, default=30, dest="ambient_c"); p.add_argument("--ccc", type=int, default=None); p.add_argument("--edition", type=int, default=2023)
def _args(p):
    p.add_argument("--hp", required=True, help="e.g. 25 or 1-1/2"); _common_args(p)
    p.add_argument("--type", required=True, dest="motor_type", choices=TYPES, help="Table 430.52(C)(1) row")
    p.add_argument("--device", required=True, choices=DEVICES, help="branch-circuit short-circuit and ground-fault protective device")
    p.add_argument("--fla", type=float, default=None, help="nameplate full-load current (overload; also conductors etc. with --nameplate-governs)")
    p.add_argument("--sf", type=float, default=None, dest="service_factor"); p.add_argument("--temp-rise", type=float, default=None, dest="temp_rise_c")
    p.add_argument("--nameplate-governs", action="store_true", help="low-speed (<1200 RPM), high-torque, canned-pump or multispeed motor [430.6(A)(2)]")
    p.add_argument("--secondary-fla", type=float, default=None, help="wound-rotor secondary full-load current"); p.add_argument("--sync-pf", type=float, default=None, choices=[1.0, 0.9, 0.8])
    p.add_argument("--conduit", default="EMT"); p.add_argument("--length", type=float, default=None, dest="length_ft")
    p.add_argument("--pf", type=float, default=0.85); p.add_argument("--vd-limit", type=float, default=3.0, dest="vd_limit_pct")
def _run(a): return size_motor_circuit(**{k: v for k, v in vars(a).items() if k != "cmd"})
CLI = {"name": "motor", "help": "single motor branch circuit (Article 430)", "add_args": _args, "run": _run}

def _fargs(p):
    _common_args(p); p.add_argument("--feeder-device", required=True, choices=FEEDER_DEVICES)
    p.add_argument("--motor", action="append", nargs="+", required=True, metavar="KEY=VALUE",
                   help="repeat per motor: hp=25 type=squirrel_cage_other_than_design_b [device=...] [fla=32] [nameplate_governs=1] [sync_pf=0.9]")
    p.add_argument("--continuous", type=float, default=0.0, dest="continuous_a"); p.add_argument("--noncontinuous", type=float, default=0.0, dest="noncontinuous_a")
def _frun(a):
    ms = []
    for toks in a.motor:
        d = dict(x.split("=", 1) for x in toks); m = {"hp": d.pop("hp"), "motor_type": d.pop("type")}
        if "device" in d: m["device"] = d.pop("device")
        if "fla" in d: m["fla"] = float(d.pop("fla"))
        if "sync_pf" in d: m["sync_pf"] = float(d.pop("sync_pf"))
        if "nameplate_governs" in d: m["nameplate_governs"] = d.pop("nameplate_governs").lower() in ("1", "true", "yes")
        if d: raise ValueError(f"unknown motor keys {sorted(d)}")
        ms.append(m)
    kw = {k: v for k, v in vars(a).items() if k not in ("cmd", "motor")}; return size_motor_feeder(motors=ms, **kw)
FEEDER_CLI = {"name": "motor-feeder", "help": "several motors on one feeder (430.24, 430.62)", "add_args": _fargs, "run": _frun}
