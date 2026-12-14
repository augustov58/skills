"""Transformer overcurrent protection by 450.3(A) and 450.3(B) (NEC 2023). Percentages and note marks come from the
table CSVs (read from the scan). Note conditions, the 1000 V split and the extra 240.6(A) fuse ratings are paraphrased
from the transcript; references/xfmr.md lists the line number for each."""
import math
from .data import Tables
from .engine import _chk

DEVICES = ("breaker", "adjustable_breaker", "fuse", "electronic_fuse")
FUSE_EXTRA = (1, 3, 6, 601)                         # 240.6(A) text: additional standard ratings for fuses
B_NOTE3 = ((6, 600, "six"), (10, 400, "four"))      # Table 450.3(B) Note 3: Z <= 6% -> 6 x rated current; 6% < Z <= 10% -> 4 x
COL = {"pri_cb": "Primary Protection over 1000 Volts, Circuit Breaker", "pri_fuse": "Primary Protection over 1000 Volts, Fuse Rating",
       "sec_hv_cb": "Secondary Protection, Over 1000 Volts, Circuit Breaker", "sec_hv_fuse": "Secondary Protection, Over 1000 Volts, Fuse Rating",
       "sec_lv": "Secondary Protection, 1000 Volts or Less, Circuit Breaker or Fuse Rating",
       "pri_ge9": "Primary Protection, Currents of 9 Amperes or More", "pri_lt9": "Primary Protection, Currents Less Than 9 Amperes",
       "pri_lt2": "Primary Protection, Currents Less Than 2 Amperes", "sec_ge9": "Secondary Protection, Currents of 9 Amperes or More",
       "sec_lt9": "Secondary Protection, Currents Less Than 9 Amperes"}

def _max_device(t, table, limit, marks, device, volts):
    """Largest permitted device rating for a computed limit (A). Returns (amps or None, basis, cites)."""
    if volts > 1000:   # only Table 450.3(A) reaches here
        if "1" in marks:
            return None, f"Note 1(2): the next higher commercially available rating or setting at or above {limit:.2f} A is permitted; commercially available ratings over 1000 V are not in the data", [f"Table {table} Note 1(2)"]
        return round(limit, 2), "rating or setting not more than the limit; the cell carries no Note 1, and no standard-rating list for devices over 1000 V is in the data", []
    note1 = "1" in marks and (table == "450.3(A)" or device != "adjustable_breaker")   # 450.3(B) Note 1 covers fuses and nonadjustable breakers only
    if device == "adjustable_breaker" and not note1:
        return round(limit, 2), "setting not more than the limit" + (" (Table 450.3(B) Note 1 covers only fuses and nonadjustable breakers)" if "1" in marks else ""), []
    std = sorted([(int(r["amps"]), r) for r in t.rows("240.6(A)")] + ([(a, None) for a in FUSE_EXTRA] if device == "fuse" else []), key=lambda x: x[0])
    if note1:
        a, r = next(((a, r) for a, r in std if a >= limit - 1e-9), (None, None))
        basis = (f"{limit:.2f} A is a standard rating" if a is not None and abs(a - limit) < 1e-9 else
                 f"Note 1{'(1)' if table == '450.3(A)' else ''}: next higher standard rating above {limit:.2f} A permitted")
        cites = [f"Table {table} Note 1" + ("(1)" if table == "450.3(A)" else "")]
    else:
        lo = [(a, r) for a, r in std if a <= limit + 1e-9]; a, r = lo[-1] if lo else (None, None)
        basis, cites = f"largest standard rating not above {limit:.2f} A (the cell carries no next-higher-rating note)", []
    if a is None: basis = f"no standard {'fuse' if device == 'fuse' else 'breaker'} rating in 240.6(A) fits ({basis})"
    elif r is not None: t.prov("240.6(A)", r); cites.append("Table 240.6(A)")
    else: basis += " (additional standard fuse rating, 240.6(A) text)"; cites.append("240.6(A)")
    return a, basis, cites

def _side(t, table, name, row, row_label, col, amps, device, volts, checks, warnings, pct=None, pct_why=None):
    why = f"Table {table}, row '{row_label}', column '{COL[col]}'"; marks = row[col + "_note"]
    if row[col] == "not_required":
        return {"required": False, "rated_current_a": round(amps, 2), "why": why + ": Not required"}
    if pct is None: pct, pct_why = float(row[col]), why + (f", note mark {marks}" if marks else "")
    else: marks = ""        # a note-permitted percentage replaces the cell; the cell's marks no longer apply
    limit = amps * pct / 100.0
    a, basis, cites = _max_device(t, table, limit, marks, device, volts)
    if pct_why and "Note 3" in pct_why: cites.insert(0, f"Table {table} Note 3")            # the percentage came from the note, not the cell
    if device == "electronic_fuse": cites.insert(0, f"Table {table} Note 4")                # read on the circuit-breaker column because of Note 4
    cite = "; ".join([f"450.3({table[-2]})", f"Table {table} ({row_label}; {COL[col]})"] + cites)
    checks.append(_chk(f"{name} overcurrent device, maximum rating", a, round(limit, 2), a is not None, cite, basis))            # no rating found = not evaluated, never a pass
    if a is None: warnings.append(f"{name}: no device rating selected. {basis}.")
    return {"required": True, "rated_current_a": round(amps, 2), "device": device, "column": COL[col], "pct": pct, "pct_why": pct_why,
            "note_marks": marks, "limit_a": round(limit, 2), "max_device_a": a, "max_device_basis": basis, "permits": []}

def transformer_protection(*, kva, primary_v, secondary_v, scheme, phases=3, device=None, sec_device=None, impedance_pct=None,
                           supervised=False, thermal_overload=False, edition=2023):
    """scheme: 'primary' (primary only) or 'primary_secondary'. device/sec_device: one of DEVICES (sec_device defaults to device).
    impedance_pct: transformer rated impedance, %. supervised: Table 450.3(A) Note 3 location. thermal_overload: manufacturer-
    coordinated thermal overload protection (450.3(A) Note 5; for 450.3(B) Note 3 it must also interrupt the primary current)."""
    if phases not in (1, 3): raise ValueError("phases must be 1 or 3")
    if scheme not in ("primary", "primary_secondary"): raise ValueError("scheme must be 'primary' or 'primary_secondary'")
    if min(kva, primary_v, secondary_v) <= 0: raise ValueError("kva and voltages must be > 0")
    if impedance_pct is not None and float(impedance_pct) <= 0: raise ValueError("impedance_pct must be > 0")
    t = Tables(edition); assumptions, warnings, checks = [], [], []
    if device is None:
        device = "breaker"; assumptions.append("Device type not given: circuit breaker (nonadjustable) assumed. Rerun with device='fuse' if fused; fuses add the 1, 3, 6 and 601 A standard ratings of 240.6(A).")
    sec_device = sec_device or device
    for d in (device, sec_device):
        if d not in DEVICES: raise ValueError(f"device must be one of {DEVICES}")
    k = math.sqrt(3) if phases == 3 else 1.0
    ip, isec = kva * 1000 / (primary_v * k), kva * 1000 / (secondary_v * k)
    assumptions.append(f"Rated current = kVA x 1000 / ({'sqrt(3) x ' if phases == 3 else ''}V) with V the nameplate line-to-line voltage of each winding (method, not code text).")
    hi = max(primary_v, secondary_v); table = "450.3(A)" if hi > 1000 else "450.3(B)"
    assumptions.append(f"Table {table} applies: 450.3(A) covers transformers over 1000 V nominal, 450.3(B) 1000 V nominal or less. The text does not say which winding sets the class; the higher winding voltage ({hi:g} V) is used [JUDGMENT].")
    assumptions.append("Overcurrent protection of the transformer only. Conductor protection is separate: 450.3 Informational Note No. 1 points to 240.4, 240.21, 245.26 and 245.27; not checked here.")
    if table == "450.3(A)":
        if primary_v <= 1000: raise ValueError("Table 450.3(A) primary columns are headed 'Primary Protection over 1000 Volts'; a primary of 1000 V or less feeding a secondary over 1000 V is not covered by this script.")
        loc = "supervised" if supervised else "any"
        if supervised:
            assumptions.append("Supervised location asserted by the user. Table 450.3(A) Note 3: maintenance and supervision conditions ensure only qualified persons monitor and service the transformer installation.")
        z = None if impedance_pct is None else float(impedance_pct)
        fits = lambda r: z is not None and r["location"] == loc and r["z_max_pct"] != "" and (r["z_over_pct"] == "" or z > float(r["z_over_pct"])) and z <= float(r["z_max_pct"])
        has_row = any(fits(r) for r in t.rows(table))
        # Supervised, primary only: the 'Any' row prints secondary 'Not required'. With thermal overload protection asserted, Note 5 lets the
        # secondary of an impedance row be omitted, and that row's primary percentage is the higher one.
        if supervised and scheme == "primary" and not (thermal_overload and has_row):
            row, _ = t.one(table, lambda r: r["location"] == loc and r["sec_lv"] == "not_required")
        else:
            if z is None: raise ValueError("impedance_pct is required: Table 450.3(A) selects the row by transformer rated impedance.")
            if not has_row: raise ValueError(f"Table 450.3(A) prints no '{loc}' row for {z}% impedance; its rows stop at 'not more than 10%'.")
            row, _ = t.one(table, fits)
        label = ("Supervised locations only" if supervised else "Any location") + " / " + row["impedance"]
        pcol = "pri_fuse" if device == "fuse" else "pri_cb"
        scol = ("sec_hv_fuse" if sec_device == "fuse" else "sec_hv_cb") if secondary_v > 1000 else "sec_lv"
        pri = _side(t, table, "Primary", row, label, pcol, ip, device, primary_v, checks, warnings)
        sec = _side(t, table, "Secondary", row, label, scol, isec, sec_device, secondary_v, checks, warnings)
        for side, d in ((pri, device), (sec, sec_device)):
            if d == "electronic_fuse" and side["required"]: side["pct_why"] += "; Note 4: electronically actuated fuse set per the circuit-breaker column"
        if scheme == "primary" and sec["required"] and "5" in sec["note_marks"] and thermal_overload:
            checks.append(_chk("Primary-only protection permitted", "primary only", "secondary omitted under Note 5", True, "Table 450.3(A) Note 5",
                               "thermal overload protection asserted; the secondary maximum shown applies only if secondary protection is installed"))
            assumptions.append("Thermal overload protection asserted by the user: coordinated by the manufacturer (Table 450.3(A) Note 5).")
        elif scheme == "primary" and sec["required"]:
            checks.append(_chk("Primary-only protection permitted", "primary only", "secondary protection per row", False, "Table 450.3(A)",
                               "only the 'Supervised locations only / Any' row prints secondary 'Not required'; this row prints a secondary maximum"))
            warnings.append(f"Table 450.3(A) requires secondary protection in this row ({label}); see the secondary maximum.")
        if sec["required"]:
            if "5" in sec["note_marks"]:
                sec["omission_permitted"] = bool(thermal_overload)
                sec["permits"].append("Note 5: a transformer with manufacturer-coordinated thermal overload protection may omit separate secondary protection" +
                                      (" (asserted: thermal_overload=True)" if thermal_overload else " (not asserted)"))
            fuse_col = "sec_hv_fuse" if secondary_v > 1000 else "sec_lv"
            sec["permits"].append(f"Note 2: up to six breakers or six sets of fuses grouped in one location; their ratings may total no more than one device's maximum. "
                                  f"If breakers and fuses are mixed, the total may not exceed the fuse value ({row[fuse_col]}% = {isec * float(row[fuse_col]) / 100:.2f} A).")
        if thermal_overload and "5" not in row[scol + "_note"]:
            warnings.append("thermal_overload not applied: give impedance_pct (10% or less) to use the supervised impedance rows, where Table 450.3(A) Note 5 lets the secondary protection be omitted." if supervised and scheme == "primary"
                            else "thermal_overload has no effect here: Table 450.3(A) Note 5 is marked only on the secondary cells of the supervised-location impedance rows.")
    else:
        if "electronic_fuse" in (device, sec_device): raise ValueError("Table 450.3(B) and its notes do not address electronically actuated fuses (that is Table 450.3(A) Note 4).")
        if supervised: warnings.append("supervised has no effect: Table 450.3(B) does not distinguish supervised locations.")
        assumptions.append("Not a motor control circuit transformer installed per 430.72(C)(1) through (C)(5); 450.3(B) excludes those.")
        row, _ = t.one(table, lambda r: r["method"] == ("primary_only" if scheme == "primary" else "primary_and_secondary"))
        pcol = "pri_ge9" if ip >= 9 else "pri_lt2" if ip < 2 else "pri_lt9"; scol = "sec_ge9" if isec >= 9 else "sec_lt9"
        if ip < 2: assumptions.append("Primary current under 2 A: the printed columns overlap (under 9 A includes under 2 A); the 'Currents Less Than 2 Amperes' column is applied as the more specific one [JUDGMENT].")
        pct = why = None
        if "3" in row[pcol + "_note"] and thermal_overload:
            n3 = None if impedance_pct is None else next((x for x in B_NOTE3 if float(impedance_pct) <= x[0]), None)
            if impedance_pct is None: warnings.append("Table 450.3(B) Note 3 needs the transformer impedance; not given, so the table cell is used.")
            elif n3 is None: warnings.append(f"Table 450.3(B) Note 3 reaches only impedance up to 10%; {impedance_pct}% given, so the table cell is used.")
            else:
                pct = float(n3[1]); why = (f"Table 450.3(B) Note 3: manufacturer-coordinated thermal overload protection arranged to interrupt the primary current, "
                                          f"impedance {impedance_pct}% -> not more than {n3[2]} times rated current (replaces the {row[pcol]}% cell)")
                assumptions.append("Thermal overload protection asserted by the user: coordinated by the manufacturer and arranged to interrupt the primary current (Table 450.3(B) Note 3).")
        elif thermal_overload:
            warnings.append("thermal_overload has no effect here: Table 450.3(B) Note 3 is marked only on the primary cells of the primary-and-secondary row.")
        pri = _side(t, table, "Primary", row, row["printed"], pcol, ip, device, primary_v, checks, warnings, pct, why)
        sec = _side(t, table, "Secondary", row, row["printed"], scol, isec, sec_device, secondary_v, checks, warnings)
        if "3" in row[pcol + "_note"] and pct is None:
            pri["permits"].append("Note 3: with manufacturer-coordinated thermal overload protection arranged to interrupt the primary current, primary protection up to "
                                  "six times rated current (impedance not more than 6%) or four times (more than 6% through 10%); rerun with thermal_overload and impedance_pct")
        if sec["required"]:
            sec["permits"].append("Note 2: up to six breakers or six sets of fuses grouped in one location; their ratings may total no more than one device's maximum.")
        label = row["printed"]
    if "adjustable_breaker" in (device, sec_device):
        assumptions.append("Adjustable-trip breaker: its rating is the maximum possible setting unless the adjusting means has restricted access per 240.6(C) (240.6(B)).")
    prov = t.provenance_summary()
    if any(v["status"] != "verified" for v in prov.values()):
        warnings.append("One or more tables used are PROVISIONAL (not yet verified by the engineer against the code book). Treat numbers as [CALC-PROVISIONAL].")
    return {"inputs": {"edition": edition, "kva": kva, "primary_v": primary_v, "secondary_v": secondary_v, "phases": phases, "scheme": scheme, "device": device,
                       "sec_device": sec_device, "impedance_pct": impedance_pct, "supervised": supervised, "thermal_overload": thermal_overload},
            "result": {"table": table, "row": label, "rated_current_a": {"primary": round(ip, 2), "secondary": round(isec, 2)}, "primary": pri, "secondary": sec},
            "checks": checks, "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def _add_args(p):
    p.add_argument("--kva", type=float, required=True); p.add_argument("--primary-v", type=float, required=True, dest="primary_v")
    p.add_argument("--secondary-v", type=float, required=True, dest="secondary_v"); p.add_argument("--phases", type=int, default=3, choices=[1, 3])
    p.add_argument("--scheme", required=True, choices=["primary", "primary_secondary"])
    p.add_argument("--device", choices=DEVICES, default=None); p.add_argument("--sec-device", choices=DEVICES, default=None, dest="sec_device")
    p.add_argument("--impedance", type=float, default=None, dest="impedance_pct"); p.add_argument("--supervised", action="store_true")
    p.add_argument("--thermal-overload", action="store_true", dest="thermal_overload"); p.add_argument("--edition", type=int, default=2023)
CLI = {"name": "xfmr", "help": "transformer overcurrent protection, 450.3(A)/(B)", "add_args": _add_args,
       "run": lambda a: transformer_protection(**{k: v for k, v in vars(a).items() if k != "cmd"})}
