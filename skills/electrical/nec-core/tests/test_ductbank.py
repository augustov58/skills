"""Underground duct bank ampacity: Tables 315.60(C)(11)/(C)(12) (2001-35,000 V) and Annex B Table B.2(7) (0-2000 V).
Expected values worked by hand from the data rows (data/2023/t315_60_c11.csv, t315_60_c12.csv, tB_2_7.csv,
tB_2_7_ambient.csv = the r1 scan reading of pages 213, 214 and 769); arithmetic in the comments.
Ambient (MV): Equation 315.60(D)(4), I' = I sqrt((Tc - Ta') / (Tc - Ta)) with Ta = 20 C (315.60(F)(1)).
Depth: 6 percent per foot deeper than 30 in. to the top of the bank (315.60(D)(2)(b), 315.60(F)(7)), pro rata for part of a foot.
Run: python3 -m unittest discover -s tests -v"""
import csv, math, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(REPO, "scripts"))
from neccore import Tables
from neccore.ductbank import ductbank

MV15 = dict(voltage_class="15kv", material="cu", size="500", temp=90)   # 5001-35,000 V column, 500 kcmil Cu, MV-90
def R(d): return d["result"]
def chk(d, word): return [c for c in d["checks"] if word in c["check"]]

class Data(unittest.TestCase):
    def test_data_equals_r1_reading(self):
        # every cell of data/2023 is reader 1's cell; only the header names differ
        t = Tables(2023); raw = os.path.join(REPO, "verification", "scan_blind_2023", "ductbank_r1")
        for tid, name in (("315.60(C)(11)", "t315_60_c11.csv"), ("315.60(C)(12)", "t315_60_c12.csv"), ("315.60(D)(4)", "t315_60_d4.csv"),
                          ("B.2(7)", "tB_2_7.csv"), ("B.2(7)-ambient", "tB_2_7_correction_factors.csv")):
            with open(os.path.join(raw, name)) as f: cells = list(csv.reader(f))[1:]
            self.assertEqual([[v for k, v in r.items() if k != "xcheck"] for r in t.rows(tid)], cells, tid)
            self.assertTrue(all(r["xcheck"].startswith("from_scan_r1") for r in t.rows(tid)))
        self.assertEqual([len(t.rows(x)) for x in ("315.60(C)(11)", "315.60(C)(12)", "315.60(D)(4)", "B.2(7)", "B.2(7)-ambient")], [42, 42, 19, 21, 5])
    def test_tables_fall_with_more_circuits_and_rise_with_size(self):
        t = Tables(2023)
        for tid in ("315.60(C)(11)", "315.60(C)(12)"):
            rows = t.rows(tid)
            for col in ("v2001_5000_90", "v2001_5000_105", "v5001_35000_90", "v5001_35000_105"):
                for c in ("one", "three", "six"):
                    v = [float(r[col]) for r in rows if r["circuits"] == c and r[col]]; self.assertEqual(v, sorted(v), (tid, col, c))
                by = {(r["circuits"], r["size"]): r[col] for r in rows}
                for s in {r["size"] for r in rows}:
                    if by[("one", s)]: self.assertTrue(float(by[("one", s)]) > float(by[("three", s)]) > float(by[("six", s)]), (tid, col, s))

class MediumVoltage(unittest.TestCase):
    def test_15kv_500cu_mv90_basis_1_3_6(self):
        # Table 315.60(C)(11), 5001-35,000 V, 90 C, 500 kcmil: one circuit 465, three 370, six 290.
        # 20 C earth -> sqrt((90 - 20) / (90 - 20)) = 1; 30 in. depth -> 1.0. Corrected = base.
        for n, a in ((1, 465.0), (3, 370.0), (6, 290.0)):
            r = R(ductbank(circuits=n, **MV15))
            self.assertEqual((r["base_ampacity_a"], r["ambient_factor"], r["depth_factor"], r["ampacity_per_circuit_a"]), (a, 1.0, 1.0, a), n)
        self.assertIn("Detail 3", R(ductbank(circuits=6, **MV15))["arrangement"])
    def test_ex2_750cu_mv105_six_25c_42in_13_8kv(self):
        # base six circuits, 750 kcmil Cu, 5001-35,000 V, 105 C = 375 A.
        # ambient sqrt((105 - 25) / (105 - 20)) = sqrt(80/85) = 0.970143; depth 42 - 30 = 12 in. = 1 ft -> 1 - 0.06 = 0.94.
        # I = 375 x 0.970143 x 0.94 = 341.975 A. MVA = sqrt(3) x 13.8 x 341.975 / 1000 = 8.1740.
        d = ductbank(voltage_class="15kv", material="cu", size="750", temp=105, circuits=6, ambient_c=25, depth_in=42, kv=13.8); r = R(d)
        self.assertEqual(r["base_ampacity_a"], 375.0); self.assertAlmostEqual(r["ambient_factor"], 0.9701, places=4)
        self.assertAlmostEqual(r["depth_factor"], 0.94, places=6); self.assertAlmostEqual(r["ampacity_per_circuit_a"], 341.98, places=2)
        self.assertAlmostEqual(r["mva_per_circuit"], 8.174, places=3)
        # 110.40: terminations at the 90 C rating unless identified; the 90 C cell for the same row is 350
        self.assertTrue(any("110.40" in a and "350" in a for a in d["assumptions"]))
    def test_ex3_5kv_750al_mv90_three_25c_48in(self):
        # Table 315.60(C)(12), three circuits, 750 kcmil Al, 2001-5000 V, 90 C = 370 A.
        # ambient sqrt((90 - 25) / (90 - 20)) = sqrt(65/70) = 0.963624; depth 48 - 30 = 18 in. = 1.5 ft -> 1 - 0.09 = 0.91.
        # I = 370 x 0.963624 x 0.91 = 324.45 A
        d = ductbank(voltage_class="5kv", material="al", size="750", temp=90, circuits=3, ambient_c=25, depth_in=48); r = R(d)
        self.assertEqual(r["base_ampacity_a"], 370.0); self.assertAlmostEqual(r["depth_factor"], 0.91, places=6)
        self.assertAlmostEqual(r["ampacity_per_circuit_a"], 324.45, places=2)
        self.assertIn("315.60(C)(12)", r["table"]); self.assertTrue(any("assumption" in a.lower() and "part of a foot" in a for a in d["assumptions"]))
    def test_colder_earth_raises_ampacity(self):
        # 10 C: sqrt((90 - 10) / (90 - 20)) = sqrt(80/70) = 1.069045 -> 465 x 1.069045 = 497.11 A
        self.assertAlmostEqual(R(ductbank(circuits=1, ambient_c=10, **MV15))["ampacity_per_circuit_a"], 497.11, places=2)
    def test_depth_rules(self):
        # shallower than 30 in.: no adjustment (315.60(D)(2)); deeper parts under 25 percent of the run: none ((D)(2)(a))
        self.assertEqual(R(ductbank(circuits=1, depth_in=24, **MV15))["depth_factor"], 1.0)
        d = ductbank(circuits=1, depth_in=48, deep_pct=20, **MV15)
        self.assertEqual(R(d)["depth_factor"], 1.0); self.assertIn("315.60(D)(2)(a)", chk(d, "Depth")[0]["citation"])
        # exactly 25 percent is not "less than 25 percent": 18 in. deeper -> 0.91 -> 465 x 0.91 = 423.15 A
        r = R(ductbank(circuits=1, depth_in=48, deep_pct=25, **MV15)); self.assertAlmostEqual(r["ampacity_per_circuit_a"], 423.15, places=2)
    def test_load_in_mva_and_circuit_count(self):
        # 15 MVA at 13.8 kV: 15000 / (sqrt(3) x 13.8) = 627.55 A. Three circuits, 370 A each: 627.55 / 370 = 1.70 -> N = 2, N+1 = 3 <= 3.
        d = ductbank(circuits=3, kv=13.8, load_mva=15, **MV15); r = R(d)
        self.assertAlmostEqual(r["load_a"], 627.55, places=2)
        self.assertEqual((r["one_circuit_carries_load"], r["circuits_n"], r["circuits_n_plus_1"]), (False, 2, 3))
        self.assertTrue(all(c["pass"] for c in chk(d, "N+1")))
        # 1000 A on six circuits at 290 A: 1000 / 290 = 3.45 -> N = 4, N+1 = 5 <= 6
        r = R(ductbank(circuits=6, load_a=1000, **MV15)); self.assertEqual((r["circuits_n"], r["circuits_n_plus_1"]), (4, 5))
        # 400 A on one circuit at 465 A: carried by one circuit, N = 1, but N+1 = 2 exceeds the one loaded circuit the value is for
        d = ductbank(circuits=1, load_a=400, **MV15)
        self.assertEqual((R(d)["one_circuit_carries_load"], R(d)["circuits_n"], R(d)["circuits_n_plus_1"]), (True, 1, 2))
        self.assertFalse(chk(d, "N+1")[0]["pass"])
    def test_bad_inputs(self):
        with self.assertRaises(ValueError): ductbank(circuits=1, voltage_class="5kv", material="cu", size="500", temp=90, kv=13.8)   # 13.8 kV on a 2001-5000 V cable
        with self.assertRaises(ValueError): ductbank(circuits=1, load_mva=5, **MV15)                                                    # MVA without kV
        with self.assertRaises(ValueError): ductbank(circuits=1, voltage_class="15kv", material="cu", size="500")                       # MV-90 or MV-105 not stated

class Refusals(unittest.TestCase):
    def refused(self, cite, **kw):
        with self.assertRaises(ValueError) as cm: ductbank(**kw)
        msg = str(cm.exception); self.assertTrue(msg.startswith("REFUSED"), msg); self.assertIn(cite, msg); self.assertIn("Neher-McGrath", msg)
        return msg
    def test_basis_departures(self):
        self.refused("315.60(F)(4)", circuits=3, rho=120, **MV15)                     # thermal resistivity other than Rho 90
        self.refused("315.60(F)(3)", circuits=3, load_factor=75, **MV15)              # load factor other than 100 percent
        self.refused("315.60(F)(2)", circuits=9, **MV15)                              # more than six circuits
        self.refused("315.60(F)(2)", circuits=2, **MV15)                              # no detail for two circuits
        self.refused("315.60(F)(2)", circuits=3, arrangement="other", **MV15)         # a different arrangement
        msg = self.refused("315.60(F)(5)", circuits=3, voltage_class="15kv", material="cu", size="500", temp=75)
        self.assertIn("315.60(B)", msg)
    def test_cells_not_in_table(self):
        self.refused("dash", circuits=1, voltage_class="15kv", material="cu", size="8", temp=90)          # printed dash
        msg = self.refused("no row", circuits=1, voltage_class="15kv", material="cu", size="300", temp=90)  # no 300 kcmil row; no interpolation
        self.assertIn("interpolat", msg)
    def test_low_voltage_refusals(self):
        self.refused("B.2(7)", voltage_class="lv", material="cu", size="500", circuits=6, rho=100)              # no RHO 100 column
        self.refused("B.2(7)", voltage_class="lv", material="cu", size="500", circuits=6, ambient_c=35)         # correction block ends at 30 C
        msg = self.refused("B.5", voltage_class="lv", material="cu", size="500", circuits=2); self.assertIn("310.14(B)", msg)

class LowVoltage(unittest.TestCase):
    def test_ex4_500cu_six_ducts_rho90_25c(self):
        # Table B.2(7) copper, 6 ducts (Detail 3), RHO 90 / LF 100, 500 kcmil = 273 A; 21-25 C factor 0.95 -> 273 x 0.95 = 259.35 A
        d = ductbank(voltage_class="lv", material="cu", size="500", circuits=6, rho=90, load_factor=100, ambient_c=25); r = R(d)
        self.assertEqual((r["base_ampacity_a"], r["ambient_factor"]), (273.0, 0.95)); self.assertAlmostEqual(r["ampacity_per_circuit_a"], 259.35, places=2)
        w = " ".join(d["warnings"]); self.assertIn("informative", w); self.assertIn("310.14(B)", w); self.assertIn("310.15(A)", w)
    def test_columns_bands_and_depth(self):
        # RHO 60 / LF 50 column, Al 4/0, 3 ducts = 219 A at 20 C (factor 1.00)
        self.assertEqual(R(ductbank(voltage_class="lv", material="al", size="4/0", circuits=3, rho=60, load_factor=50))["ampacity_per_circuit_a"], 219.0)
        # 25.5 C lies between the 21-25 and 26-30 bands: the warmer band is used, 0.90 -> 341 x 0.90 = 306.9 A (Cu 500, 3 ducts, RHO 90)
        self.assertAlmostEqual(R(ductbank(voltage_class="lv", material="cu", size="500", circuits=3, ambient_c=25.5))["ampacity_per_circuit_a"], 306.9, places=2)
        # 42 in. to the top of the bank: Annex B B.3(b) 6 percent per foot -> 341 x 0.94 = 320.54 A; MVA at 0.48 kV = sqrt(3) x 0.48 x 320.54 / 1000 = 0.2665
        d = ductbank(voltage_class="lv", material="cu", size="500", circuits=3, depth_in=42, kv=0.48); r = R(d)
        self.assertAlmostEqual(r["ampacity_per_circuit_a"], 320.54, places=2); self.assertAlmostEqual(r["mva_per_circuit"], 0.2665, places=4)
        self.assertIn("B.3(b)", chk(d, "Depth")[0]["citation"])

class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(REPO, "scripts", "nec.py"), "ductbank", *args], capture_output=True, text=True)
    def test_text_end_to_end(self):
        p = self.run_cli("--class", "15kv", "--size", "500", "--temp", "90", "--circuits", "3")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("nec-core ductbank | NEC 2023 | tag values from this output [CALC-PROVISIONAL]", p.stdout)
        self.assertIn("base_ampacity_a: 370.0", p.stdout); self.assertIn("ampacity_per_circuit_a: 370.0", p.stdout)
        self.assertIn("315.60(C)(11)", p.stdout); self.assertIn("TABLES USED  315.60(C)(11)", p.stdout)
        p = self.run_cli("--class", "15kv", "--size", "500", "--temp", "90", "--circuits", "3", "--rho", "120")
        self.assertEqual(p.returncode, 2); self.assertIn("REFUSED", p.stdout); self.assertIn("315.60(B)", p.stdout)

if __name__ == "__main__": unittest.main()
