"""Layer 0: edition-keyed NEC table data. No value in this module is hard-coded; everything
comes from data/<edition>/*.csv, and every returned record carries its provenance."""
import csv, json, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
SIZES = ["18","16","14","12","10","8","6","4","3","2","1","1/0","2/0","3/0","4/0","250","300","350","400","500","600","700","750","800","900","1000","1250","1500","1750","2000"]
def norm_size(s):
    s = str(s).strip().lower().replace("kcmil", "").replace("mcm", "").replace("awg", "").replace("#", "").strip()
    if s not in SIZES: raise ValueError(f"unknown conductor size {s!r}")
    return s
def hp_value(s):
    """'1-1/2' -> 1.5, '3/4' -> 0.75, '7.5' -> 7.5 (horsepower as printed in the 430 tables or as typed)"""
    s = str(s).strip().lower().replace("hp", "").strip(); whole, _, frac = s.rpartition("-") if "/" in s else (s, "", "")
    if not frac: return float(whole)
    n, d = frac.split("/"); return (float(whole) if whole else 0.0) + float(n) / float(d)
MOTOR_TABLE = {"dc": "430.247", "1ph": "430.248", "2ph": "430.249", "3ph": "430.250"}
class Tables:
    def __init__(self, edition=2023):
        self.edition = int(edition); self.dir = os.path.join(ROOT, str(self.edition))
        if not os.path.isdir(self.dir): raise ValueError(f"no data for NEC {edition}; available: {sorted(os.listdir(ROOT))}")
        with open(os.path.join(self.dir, "manifest.json")) as f: self.manifest = json.load(f)
        frag = os.path.join(self.dir, "manifest.d")   # one JSON file per feature: {"tables": {...}}; lets features add tables without editing manifest.json
        for n in sorted(os.listdir(frag)) if os.path.isdir(frag) else []:
            if n.endswith(".json"):
                with open(os.path.join(frag, n)) as f: self.manifest["tables"].update(json.load(f)["tables"])
        self._cache = {}; self.used = {}
    def rows(self, table):
        if table not in self.manifest["tables"]: raise KeyError(f"table {table!r} not in NEC {self.edition} data; have {sorted(self.manifest['tables'])}")
        if table not in self._cache:
            with open(os.path.join(self.dir, self.manifest["tables"][table]["file"])) as f: self._cache[table] = list(csv.DictReader(f))
        return self._cache[table]
    def prov(self, table, row):
        m = self.manifest["tables"][table]
        p = {"table": table, "edition": self.edition, "status": m["status"], "xcheck": row.get("xcheck", ""), "verified_by": m["verified_by"], "verified_on": m["verified_on"], "nec_page": m["nec_page"]}
        u = self.used.setdefault(table, {"status": m["status"], "xchecks": set()}); u["xchecks"].add(p["xcheck"])
        return p
    def one(self, table, pred):
        for r in self.rows(table):
            if pred(r): return r, self.prov(table, r)
        raise LookupError(f"no row in {table} matches")
    # ---- typed accessors -------------------------------------------------
    def ampacity(self, size, material, temp):
        size = norm_size(size); r, p = self.one("310.16", lambda r: r["size"] == size)
        v = r[f"{material}{int(temp)}"]
        if v == "": raise LookupError(f"Table 310.16 has no {material} {temp}C ampacity for {size}")
        return float(v), p
    def ambient_factor(self, ambient_c, temp):
        a = float(ambient_c); a = round(a) if abs(a - round(a)) < 1e-9 else a
        r, p = self.one("310.15(B)(1)(1)", lambda r: float(r["amb_lo_c"]) <= a <= float(r["amb_hi_c"]) or (float(r["amb_lo_c"]) - 1 < a < float(r["amb_lo_c"])))
        v = r[f"f{int(temp)}"]
        if v == "": raise LookupError(f"no correction factor for {temp}C conductor at {ambient_c}C ambient")
        return float(v), p
    def adjustment_factor(self, ccc):
        if ccc <= 3: return 1.0, None
        r, p = self.one("310.15(C)(1)", lambda r: int(r["ccc_lo"]) <= ccc <= int(r["ccc_hi"]))
        return int(r["pct"]) / 100.0, p
    def std_ocpd(self):
        return [int(r["amps"]) for r in self.rows("240.6(A)")]
    def next_ocpd(self, amps):
        try: r, p = self.one("240.6(A)", lambda r: int(r["amps"]) >= amps - 1e-9)
        except LookupError: raise LookupError(f"Table 240.6(A) lists no standard rating of {amps} A or more (largest is {self.std_ocpd()[-1]} A)") from None
        return int(r["amps"]), p
    def egc(self, ocpd, material):
        try: r, p = self.one("250.122", lambda r: int(r["ocpd"]) >= ocpd)
        except LookupError: raise LookupError(f"Table 250.122 has no row for an overcurrent device of {ocpd} A (largest is {self.rows('250.122')[-1]['ocpd']} A)") from None
        return r[material], p
    def cmil(self, size):
        size = norm_size(size); r, p = self.one("Ch9-T8", lambda r: r["size"] == size)
        return int(r["cmil"]), p
    def bracket(self, table, size, material, sets=1):
        """250.66 / 250.102(C)(1): bracket by largest ungrounded conductor or equivalent parallel area."""
        area = self.cmil(size)[0] * sets; key = f"{material}_upto"
        def lim(v):   # bracket limits such as 1100 kcmil are not conductor sizes in Table 8
            return self.cmil(v)[0] if v in SIZES else int(v) * 1000
        def pred(r):
            return r[key] == "over" or area <= lim(r[key])
        return self.one(table, pred)
    def wire_area(self, size, family):
        size = norm_size(size)
        try: r, p = self.one("Ch9-T5", lambda r: r["family"] == family and r["size"] == size)
        except LookupError: raise LookupError(f"Chapter 9 Table 5 data has no {family} area for {size}") from None
        return float(r["area_in2"]), p
    def fill_pct(self, n):
        k = "1" if n == 1 else "2" if n == 2 else "over2"
        r, p = self.one("Ch9-T1", lambda r: r["n_conductors"] == k)
        return int(r["pct"]) / 100.0, p
    def conduit_table(self, ctype):
        """Table id that holds this raceway type: Ch9-T4 (EMT, RMC, PVC40) or Ch9-T4b (the other Table 4 types)."""
        tabs = [n for n in ("Ch9-T4", "Ch9-T4b") if n in self.manifest["tables"]]
        for n in tabs:
            if any(r["type"] == ctype for r in self.rows(n)): return n
        raise LookupError(f"conduit type {ctype!r} not in Chapter 9 Table 4 data; have {sorted({r['type'] for n in tabs for r in self.rows(n)})}")
    def conduits(self, ctype):
        return [r for r in self.rows(self.conduit_table(ctype)) if r["type"] == ctype]
    def impedance(self, size, material, conduit_class):
        """conduit_class: 'pvc', 'al' or 'steel'. Returns (R, X) ohms to neutral per 1000 ft."""
        size = norm_size(size)
        try: r, p = self.one("Ch9-T9", lambda r: r["size"] == size)
        except LookupError: raise LookupError(f"Chapter 9 Table 9 prints no row for {size}") from None
        x = r["x_steel"] if conduit_class == "steel" else r["x_pvc_al"]; rr = r[f"r_{material}_{conduit_class}"]
        if rr == "": raise LookupError(f"Ch9-T9 has no {material} resistance for {size}")
        return float(rr), float(x), p
    def motor_flc(self, hp, volts, kind="3ph", synchronous=False):
        """Table full-load current, amperes [430.6(A)(1)]. kind: dc, 1ph, 2ph, 3ph. volts: rated motor voltage column."""
        table = MOTOR_TABLE[kind]; h = hp_value(hp)
        r, p = self.one(table, lambda r: abs(hp_value(r["hp"]) - h) < 1e-9)
        col = ("sync_v" if synchronous else "v") + str(int(float(volts)))
        if col not in r: raise LookupError(f"Table {table} has no {col} column; have {[k for k in r if k not in ('hp', 'xcheck')]}")
        if r[col] == "": raise LookupError(f"Table {table} prints no value for {r['hp']} hp in column {col}")
        return float(r[col]), p
    def provenance_summary(self):
        return {t: {"status": u["status"], "row_xchecks": sorted(u["xchecks"])} for t, u in self.used.items()}

FAMILY = {"THHN": "THHN", "THWN": "THHN", "THWN-2": "THHN", "XHHW": "XHHW", "XHHW-2": "XHHW", "XHH": "XHHW"}
INS_TEMP = {"THHN": 90, "THWN": 75, "THWN-2": 90, "XHHW": 75, "XHHW-2": 90, "XHH": 90}

def lookup(table, edition=2023, **keys):
    """Generic single-row lookup. keys are CSV columns; values match in any letter case (size is normalised).
    When the filters do not pick exactly one row, the error lists the filters that would."""
    t = Tables(edition); rows = t.rows(table); cols = [c for c in rows[0] if c != "xcheck"]; note = t.manifest["tables"][table].get("note")
    tail = "".join(f"\n{x}" for x in ([f"Note: {note}"] if note else []))
    for k in keys:
        if k not in cols: raise LookupError(f"Table {table} has no column {k!r}. Columns: {', '.join(cols)}{tail}")
    if "size" in keys: keys["size"] = norm_size(keys["size"])
    def eq(r, k, v):
        if k == "hp" and "hp" in r:
            try: return abs(hp_value(r[k]) - hp_value(v)) < 1e-9
            except ValueError: return False
        return str(r.get(k)).lower() == str(v).lower()
    def num(x):
        try: float(x); return True
        except ValueError: return False
    def options(cands, first=()):
        """One line per candidate row, showing the columns that tell them apart (text columns when there are any)."""
        differ = [c for c in cols if c not in keys and len({r[c] for r in cands}) > 1]
        text = [c for c in differ if not all(num(r[c]) or r[c] == "" for r in cands)]
        show = list(first) + [c for c in (text or ([] if first else differ[:1])) if c not in first]
        lines = list(dict.fromkeys("  " + " ".join(f'{c}="{r[c]}"' if " " in r[c] else f"{c}={r[c]}" for c in show) for r in cands))
        return "\n".join(lines[:30]) + (f"\n  ... and {len(lines) - 30} more" if len(lines) > 30 else "")
    said = ", ".join(f"{k}={v}" for k, v in keys.items())
    hits = [r for r in rows if all(eq(r, k, v) for k, v in keys.items())]
    if not hits:
        for k, v in keys.items():                       # the filter whose value no row has, among the rows the other filters leave
            rest = {kk: vv for kk, vv in keys.items() if kk != k}; others = [r for r in rows if all(eq(r, kk, vv) for kk, vv in rest.items())]
            if others and not any(eq(r, k, v) for r in others):
                where = ("with " + ", ".join(f"{kk}={vv}" for kk, vv in rest.items())) if rest else "in the table"
                raise LookupError(f"No row in {table} has {k}={v} {where}. Rows {where}:\n{options(others, (k,))}{tail}")
        raise LookupError(f"No row in {table} matches {said}. Columns: {', '.join(cols)}{tail}")
    if len(hits) > 1: raise LookupError(f"{len(hits)} rows in {table} match {said or 'with no filter'}. Add a filter to pick one:\n{options(hits)}{tail}")
    row = {k: v for k, v in hits[0].items() if k != "xcheck"}
    return {"row": row, "provenance": t.prov(table, hits[0]), **({"note": note} if note else {})}
