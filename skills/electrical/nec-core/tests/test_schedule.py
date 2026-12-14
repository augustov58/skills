"""Batch layer. The schedule must add no arithmetic: each example row must equal a direct size_feeder call
with the same inputs (written out here by hand, not parsed). Callout expectations are worked by hand
from the table data; values quoted in the comments came from `nec.py lookup`.
Run: python3 -m unittest discover -s tests -v"""
import csv, inspect, io, json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from neccore import size_feeder
from neccore.schedule import IN_COLUMNS, OUT_COLUMNS, TYPES, read_csv, run_schedule, to_csv, to_markdown

EX = os.path.join(ROOT, "examples", "schedule_in.csv")
B = dict(phases=3, material="cu", insulation="THHN", term_temp=75, ambient_c=30, sets=1, neutral=True, neutral_is_ccc=False, conduit="EMT", pf=0.85, vd_limit_pct=3.0)
KW = {   # examples/schedule_in.csv, row by row; F-10 is the deliberate error
    "F-1": {**B, "voltage": 480, "continuous_a": 850, "noncontinuous_a": 80, "length_ft": 60, "sets": 4, "conduit": "RMC", "pf": 0.9, "vd_limit_pct": 2.0, "ocpd_100pct_rated": False},
    "F-2": {"voltage": 480, "continuous_a": 180, "noncontinuous_a": 40, "length_ft": 150},
    "F-3": {**B, "voltage": 480, "continuous_a": 250, "noncontinuous_a": 60, "length_ft": 180, "ocpd_100pct_rated": False},
    "F-4": {**B, "voltage": 480, "continuous_a": 135, "noncontinuous_a": 0, "length_ft": 120, "neutral": False, "pf": 0.95},
    "F-5": {**B, "voltage": 208, "continuous_a": 120, "noncontinuous_a": 30, "length_ft": 40, "ocpd": 225, "ocpd_100pct_rated": False},
    "F-6": {**B, "voltage": 208, "continuous_a": 60, "noncontinuous_a": 20, "length_ft": 350, "ocpd_100pct_rated": False},
    "F-7": {**B, "voltage": 480, "continuous_a": 160, "noncontinuous_a": 30, "length_ft": 300, "material": "al", "insulation": "XHHW-2", "conduit": "PVC40", "ocpd_100pct_rated": False},
    "F-8": {**B, "voltage": 208, "continuous_a": 110, "noncontinuous_a": 0, "length_ft": 90, "ambient_c": 40, "neutral_is_ccc": True, "pf": 0.9, "ocpd_100pct_rated": False},
    "F-9": {**B, "voltage": 480, "continuous_a": 500, "noncontinuous_a": 0, "length_ft": 120, "sets": 2, "ocpd_100pct_rated": True},
    "F-11": {**B, "voltage": 480, "continuous_a": 280, "noncontinuous_a": 40, "length_ft": 250, "material": "al", "insulation": "XHHW-2", "conduit": "PVC40", "ocpd_100pct_rated": False},
}

class Schedule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run_schedule(read_csv(EX)); cls.rows = {r["tag"]: r for r in cls.res["result"]["rows"]}

    def test_columns_are_size_feeder_parameters(self):
        self.assertEqual(set(TYPES), set(inspect.signature(size_feeder).parameters) - {"edition"})

    def test_each_row_equals_direct_size_feeder_call(self):
        self.assertEqual(set(self.rows) - {"F-10"}, set(KW))
        for tag, kw in KW.items():
            kw = {k: float(v) if TYPES[k] is float else v for k, v in kw.items()}   # numbers arrive as float, as from `nec.py feeder`; notes print 930.0 vs 930
            d, r = size_feeder(**kw), self.rows[tag]
            self.assertEqual(r["out"], d, tag)
            x, rw, vd = d["result"], d["result"]["raceway"], d["result"]["voltage_drop"]
            self.assertEqual((r["design_a"], r["ocpd_a"], r["sets"], r["conductor"], r["egc"], r["trade_size"], r["vd_pct"], r["governing"]),
                             (x["design_a"], x["ocpd_a"], x["sets"], x["conductor"], x["egc"], rw["trade_size"], vd["vd_pct"] if vd else None, x["governing"]), tag)
            self.assertEqual(r["status"], "PASS" if all(c["pass"] for c in d["checks"]) else "FAIL", tag)
            self.assertEqual(r["assumptions"], d["assumptions"], tag)
            self.assertEqual(r["warnings"], [w for w in d["warnings"] if "PROVISIONAL" not in w], tag)

    def test_error_row_reported_in_place_and_batch_continues(self):
        rows = self.res["result"]["rows"]
        self.assertEqual([r["tag"] for r in rows], [f"F-{i}" for i in range(1, 12)])          # input order kept
        e = rows[9]; self.assertEqual((e["tag"], e["status"], e["out"], e["callout"]), ("F-10", "ERROR", None, None))
        self.assertIn("voltage", e["error"]); self.assertIn("480Y/277", e["error"])
        self.assertEqual(rows[10]["status"], "FAIL")                                             # the row after it ran; 800 kcmil Al has no Table 9 row, so its voltage-drop check fails as "not computed"
        self.assertEqual(self.res["result"]["summary"], {"rows": 11, "passed": 9, "failed": 1, "errored": 1, "with_warnings": 1,
                                                         "tables_used": 10, "tables_provisional": 10})
        # an engine exception and a missing required input are also per-row errors
        res = run_schedule([{"tag": "A", "voltage": "480", "continuous_a": "100"}, {"tag": "B", "voltage": "480", "continuous_a": "100", "insulation": "THW"},
                            {"tag": "C", "voltage": "", "continuous_a": "100"}, {"tag": "D", "voltage": "208", "noncontinuous_a": "50"}])["result"]
        self.assertEqual([r["status"] for r in res["rows"]], ["PASS", "ERROR", "ERROR", "PASS"])
        self.assertIn("insulation must be one of", res["rows"][1]["error"]); self.assertIn("voltage is required", res["rows"][2]["error"])

    def test_callouts_hand_checked(self):
        # F-1: design 80 + 1.25*850 = 1142.5 -> 240.6(A) 1200 A. Over 800 A the 4 sets must carry 1200 A at the 75C column:
        #      300 kcmil 285*4 = 1140 short; 350 kcmil 310*4 = 1240. 250.122 at 1200 A -> 3/0 Cu, full size in each raceway.
        #      Fill per raceway 4*0.5242 + 0.2679 = 2.3647 in2: RMC 2-1/2 holds 1.946, RMC 3 holds 3.000 -> 3.
        self.assertEqual(self.rows["F-1"]["callout"], '4 PARALLEL SETS, EACH: 3#350 kcmil PH + 1#350 kcmil N + 1#3/0 EGC, CU THHN, IN 3" RMC')
        # F-4: design 1.25*135 = 168.75 -> 175 A. 1/0 75C 150 short; 2/0 175. 250.122 row 200 A -> 6 Cu. No neutral:
        #      3*0.2223 + 0.0507 = 0.7176 in2: EMT 1-1/4 holds 0.598, 1-1/2 holds 0.814 -> 1-1/2.
        self.assertEqual(self.rows["F-4"]["callout"], '3#2/0 PH + 1#6 EGC, CU THHN, IN 1-1/2" EMT')
        # F-7: design 30 + 1.25*160 = 230 -> 250 A. Al 75C: 250 kcmil 205 short; 300 kcmil 230, next standard above 230 is 250 (240.4(B)).
        #      250.122 row 300 A -> 2 Al. 4*0.4536 + 0.1146 = 1.9290 in2 (XHHW): PVC40 2-1/2 holds 1.878, 3 holds 2.907 -> 3.
        self.assertEqual(self.rows["F-7"]["callout"], '3#300 kcmil PH + 1#300 kcmil N + 1#2 EGC, AL XHHW-2, IN 3" PVC40')

    def test_blank_cells_take_engine_defaults(self):
        r = run_schedule([{"Tag": "B-1", " Voltage ": "480", "continuous_a": "200", "material": "", "conduit": "  ", "sets": ""}])["result"]["rows"][0]
        self.assertEqual(r["out"], size_feeder(voltage=480.0, continuous_a=200.0))
        for d in ("material=cu", "conduit=EMT", "sets=1", "phases=3", "ccc=3", "length_ft=not given", "ocpd=not given"):
            self.assertIn(d, r["defaults"])
        self.assertEqual(self.rows["F-5"]["defaults"], ["ccc=3"])                                  # F-5 leaves only ccc blank

    def test_unknown_column_rejected(self):
        with self.assertRaises(ValueError) as cm: run_schedule([{"tag": "X", "voltage": "480", "continous_a": "100"}])
        self.assertIn("continous_a", str(cm.exception))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.csv")
            with open(p, "w") as f: f.write("tag,voltage,continuous_a,raceway\nX,480,100,EMT\n")
            with self.assertRaises(ValueError) as cm: run_schedule(read_csv(p))
            self.assertIn("raceway", str(cm.exception))

    def test_csv_and_markdown(self):
        rows = list(csv.reader(io.StringIO(to_csv(self.res))))
        self.assertEqual(rows[0], OUT_COLUMNS); self.assertEqual(len(rows), 12)
        self.assertEqual(rows[10][OUT_COLUMNS.index("status")], "ERROR")
        md = to_markdown(self.res, "schedule_in.csv")
        self.assertIn("**Summary:** 11 rows: 9 passed every check, 1 failed a check, 1 errored. Rows with warnings: 1", md)
        self.assertIn("- Warning: Chapter 9 Table 9 has no row for 800", md)
        self.assertEqual(md.count("One or more tables used are PROVISIONAL"), 1)                    # provenance carried once, not per row

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "o.csv")
            out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "nec.py"), "--json", "schedule", EX, "--out", p], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["result"]["summary"]["errored"], 1)
            with open(p) as f: self.assertEqual(f.read(), to_csv(self.res))
class ReviewFindings(unittest.TestCase):
    def test_callout_names_what_is_in_the_raceway(self):
        from neccore.schedule import callout
        # 120 V two-wire: one ungrounded and one grounded conductor, not two phase conductors
        c = callout(size_feeder(voltage=120, phases=1, noncontinuous_a=16, neutral=False))
        self.assertTrue(c.startswith("1#12 PH + 1#12 N + 1#12 EGC"), c)
        self.assertTrue(callout(size_feeder(voltage=208, phases=1, noncontinuous_a=16, neutral=False)).startswith("2#12 PH + 1#12 EGC"))
        # ccc=6 with 2 sets means one shared raceway: the engine sizes a raceway for one set only, so the callout must not print it
        c = callout(size_feeder(voltage=480, continuous_a=400, sets=2, ccc=6, neutral=False))
        self.assertIn("SHARED RACEWAY NOT SIZED", c); self.assertNotIn("EACH", c); self.assertNotIn(" IN ", c)

if __name__ == "__main__": unittest.main()
