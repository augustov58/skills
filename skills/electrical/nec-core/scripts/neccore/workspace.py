"""workspace: minimum working space about equipment at 1000 V or less to ground, NEC 110.26(A).
Depth comes from Table 110.26(A)(1) (data, via Tables). Width, height, how depth is measured and what
each Condition means are 110.26(A)(1) to (A)(3) and the table note, paraphrased from the transcript;
the transcript line for every number below is in references/data_ampacity.md."""
from .data import Tables
from .engine import _chk

CONDITION = {   # Table 110.26(A)(1) note
    1: "Live parts exposed on one side of the working space; the opposite side has neither live nor grounded parts, or live parts on both sides are effectively guarded by insulating material.",
    2: "Live parts exposed on one side of the working space; grounded parts on the opposite side. Concrete, brick or tile walls count as grounded.",
    3: "Live parts exposed on both sides of the working space."}
WIDTH_MIN_IN = 30    # 110.26(A)(2): 762 mm (30 in.)
HEIGHT_MIN_IN = 78   # 110.26(A)(3): 2.0 m (6-1/2 ft)

def ft_in(inches):
    ft, i = divmod(int(inches), 12); return f"{ft} ft" + (f" {i} in" if i else "")

def workspace(volts_to_ground, condition, edition=2023):
    t = Tables(edition); v = float(volts_to_ground); condition = int(condition)
    if condition not in CONDITION: raise ValueError("condition must be 1, 2 or 3 (Table 110.26(A)(1) note)")
    if v < 0: raise ValueError("voltage to ground must be >= 0 V")
    top = max(float(r["volts_hi"]) for r in t.rows("110.26(A)(1)"))
    if v > top: raise ValueError(f"{v:g} V to ground is over the {top:g} V that 110.26(A) and Table 110.26(A)(1) cover; Part III (110.32, Table 110.34(A)) applies and is not covered here")
    r, p = t.one("110.26(A)(1)", lambda r: v <= float(r["volts_hi"]))
    depth = int(r[f"cond{condition}_in"]); band = f"{r['volts_lo']}-{r['volts_hi']} V"
    assumptions = [
        "Input is the nominal voltage to ground as defined in Article 100: on a grounded system the voltage from the conductor to the grounded point (277 V on a 480Y/277 V system); on an ungrounded system the greatest voltage between the conductor and any other conductor.",
        f"Condition {condition} chosen by the user. Which Condition applies depends on what faces the equipment across the working space and is judgment.",
        "No reduction applied: 110.26(A)(1)(a) dead-front assemblies (no space at back or sides when everything is reachable from elsewhere; 30 in. horizontal where rear access to nonelectrical parts is needed), (A)(1)(b) smaller spaces by special permission at 30 V rms / 42 V peak / 60 V dc or less, (A)(1)(c) Condition 2 clearance between dead-front equipment across an aisle in existing buildings under written procedures.",
        "Height exceptions not applied: 110.26(A)(3) Exception No. 1 (open-rack batteries, top clearance per 480.10(D)), No. 2 (existing dwelling units, service equipment or enclosed panelboards 200 A or less), No. 3 (meters in meter sockets may extend beyond other equipment)."]
    warnings = []
    if v < float(r["volts_lo"]): warnings.append(f"{v:g} V falls between the printed ranges; the higher range ({band}) was used.")
    prov = t.provenance_summary()
    if any(x["status"] != "verified" for x in prov.values()):
        warnings.append("Table 110.26(A)(1) is PROVISIONAL (not yet verified by the engineer against the code book). Treat the depth as [DATA-PROVISIONAL].")
    return {"inputs": {"edition": edition, "volts_to_ground": v, "condition": condition},
            "result": {"depth_in": depth, "depth": ft_in(depth), "voltage_range": band,
                       "depth_rule": {"text": "Minimum clear depth in the direction of access to live parts, measured from exposed live parts, or from the enclosure front or opening where the live parts are enclosed.", "citation": "110.26(A)(1); Table 110.26(A)(1)"},
                       "condition": {"number": condition, "meaning": CONDITION[condition], "citation": "Table 110.26(A)(1), Note"},
                       "width": {"min_in": WIDTH_MIN_IN, "text": f"Width of the equipment or {WIDTH_MIN_IN} in., whichever is greater; the space must also let equipment doors or hinged panels open at least 90 degrees.", "citation": "110.26(A)(2)"},
                       "height": {"min_in": HEIGHT_MIN_IN, "text": f"Clear from the grade, floor or platform up to {ft_in(HEIGHT_MIN_IN)} ({HEIGHT_MIN_IN} in.) or the height of the equipment, whichever is greater; associated equipment or supports above or below (such as a housekeeping pad) may project up to 6 in. beyond the front of the equipment.", "citation": "110.26(A)(3)"}},
            "checks": [_chk("Nominal voltage to ground within Table 110.26(A)(1)", v, top, True, "110.26(A); Table 110.26(A)(1)")],
            "assumptions": assumptions, "warnings": warnings, "data_provenance": prov}

def _args(p):
    p.add_argument("--volts-to-ground", type=float, required=True, help="nominal voltage to ground (277 for 480Y/277 V)")
    p.add_argument("--condition", type=int, required=True, choices=[1, 2, 3]); p.add_argument("--edition", type=int, default=2023)
CLI = {"name": "workspace", "help": "minimum working space depth, width and height, 110.26(A) (1000 V or less to ground)",
       "add_args": _args, "run": lambda a: workspace(a.volts_to_ground, a.condition, a.edition)}
