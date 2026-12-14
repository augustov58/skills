"""data_ampacity: Tables 110.26(A)(1), 310.15(B)(1)(2), 310.17, 430.72(B)(2), 430.251(A), 430.251(B) and the
`workspace` command. The redundancy tests use relations the printed tables obey (Equation 310.15(B)(1), the
notes to Table 430.72(B)(2), fixed voltage ratios); they catch a misread cell, they do not prove the data is
right. A failure is a cell to look at on the scan page again, not a value to change from memory.
Run: python3 -m unittest discover -s tests -v"""
import csv, json, math, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from neccore import Tables, lookup
from neccore.workspace import workspace
RAW = os.path.join(ROOT, "verification", "scan_blind_2023", "data_ampacity_r1")
def raw(n):
    with open(os.path.join(RAW, n), newline="") as f: return list(csv.DictReader(f))
def half_ulp(v): return 0.5 * 10 ** -(len(v.split(".")[1]) if "." in v else 0)   # half a unit in the last printed place

class Data(unittest.TestCase):
    def setUp(self): self.t = Tables(2023)
    def test_row_counts_match_print(self):
        # rows counted on scan pages 71, 188, 191, 356, 367, 368
        for tid, n in (("110.26(A)(1)", 3), ("310.15(B)(1)(2)", 25), ("310.17", 30), ("430.72(B)(2)", 6), ("430.251(A)", 9), ("430.251(B)", 27)):
            self.assertEqual(len(self.t.rows(tid)), n, tid)
    def test_data_is_the_raw_transcription(self):
        # data/2023 re-encodes verification/.../data_ampacity_r1 without changing a value
        for tid, n, cols in (("310.17", "r_310_17.csv", ("cu60", "cu75", "cu90", "al60", "al75", "al90")),
                             ("430.251(A)", "r_430_251_a.csv", ("hp", "v115", "v208", "v230")),
                             ("430.251(B)", "r_430_251_b.csv", ("hp", "v115", "v200", "v208", "v230", "v460", "v575")),
                             ("310.15(B)(1)(2)", "r_310_15_b1_2.csv", ("f60", "f75", "f90", "f150", "f200", "f250"))):
            for d, r in zip(self.t.rows(tid), raw(n)): self.assertEqual([d[c] for c in cols], [r[c] for c in cols], tid)
        for d, r in zip(self.t.rows("310.17"), raw("r_310_17.csv")):
            self.assertEqual(d["size"], r["size"].rstrip("*"))
            if r["size_right"]: self.assertEqual(r["size_right"], r["size"])   # the size column is printed again on the right

    # ---- 110.26(A)(1) ---------------------------------------------------------------------------
    def test_110_26_depth_order_and_units(self):
        rows = self.t.rows("110.26(A)(1)")
        for a, b in zip(rows, rows[1:]): self.assertEqual(int(b["volts_lo"]), int(a["volts_hi"]) + 1)
        for r in rows: self.assertTrue(int(r["cond1_in"]) <= int(r["cond2_in"]) <= int(r["cond3_in"]))
        for c in ("cond1_in", "cond2_in", "cond3_in"):
            v = [int(r[c]) for r in rows]; self.assertEqual(v, sorted(v), c)
        # printed metric value vs printed feet: soft conversions (900 mm ~ 3 ft = 914 mm, 1.0 m ~ 3 ft 6 in = 1067 mm), within 7 %
        for d, r in zip(rows, raw("r_110_26_a1.csv")):
            for k in (1, 2, 3):
                m = r[f"condition_{k}"].split(" (")[0]; mm = float(m.split()[0]) * (1000 if m.endswith(" m") else 1)
                self.assertLess(abs(mm - int(d[f"cond{k}_in"]) * 25.4), 0.07 * int(d[f"cond{k}_in"]) * 25.4, (r, k))

    # ---- 310.15(B)(1)(2) ------------------------------------------------------------------------
    def test_310_15_b1_2_equation(self):
        # Equation 310.15(B)(1): F = sqrt((Tc - Ta') / (Tc - 40)), evaluated at the top of each ambient range
        # (e.g. 60C, 41-45C: sqrt(15/20) = 0.866 -> 0.87; 150C, 131-140C: sqrt(10/110) = 0.3015 -> 0.30).
        # A factor is printed as a dash exactly when the top of the range reaches the conductor rating.
        n = 0
        for r in self.t.rows("310.15(B)(1)(2)"):
            ta = float(r["amb_hi_c"])
            for tc in (60, 75, 90, 150, 200, 250):
                v = r[f"f{tc}"]
                if ta >= tc: self.assertEqual(v, "", (r["amb_lo_c"], tc)); continue
                n += 1; self.assertLessEqual(abs(math.sqrt((tc - ta) / (tc - 40)) - float(v)), half_ulp(v) + 1e-9, (r["amb_lo_c"], tc, v))
        self.assertEqual(n, 107)
    def test_310_15_b1_2_ranges(self):
        rows = self.t.rows("310.15(B)(1)(2)")
        for a, b in zip(rows, rows[1:]):
            self.assertEqual(int(b["amb_lo_c"]), int(a["amb_hi_c"]) + 1)
            if b["amb_lo_f"] != "?": self.assertEqual(int(b["amb_lo_f"]), int(a["amb_hi_f"]) + 1)
        for r in rows: self.assertEqual(int(r["amb_hi_f"]), round(int(r["amb_hi_c"]) * 9 / 5 + 32))   # 100C -> 212F
        self.assertEqual([r["amb_lo_f"] for r in rows if r["amb_lo_c"] == "91"], ["195"])   # broken glyph on the scan: reader 1 wrote ?, reader 2 read 195 at 900 dpi; previous row ends at 194
        for c in ("f60", "f75", "f90", "f150", "f200", "f250"):
            v = [float(r[c]) for r in rows if r[c]]; self.assertEqual(v, sorted(v, reverse=True), c)

    # ---- 310.17 ---------------------------------------------------------------------------------
    def test_310_17_order_and_vs_310_16(self):
        rows = self.t.rows("310.17")
        for c in ("cu60", "cu75", "cu90", "al60", "al75", "al90"):
            v = [float(r[c]) for r in rows if r[c]]; self.assertEqual(v, sorted(v), c)
        for r in rows:
            if r["cu60"]: self.assertTrue(float(r["cu60"]) < float(r["cu75"]) < float(r["cu90"]), r["size"])
            if r["al60"]: self.assertTrue(float(r["al60"]) < float(r["al75"]) < float(r["al90"]), r["size"])
            for k in (60, 75, 90):
                if r[f"al{k}"]: self.assertLess(float(r[f"al{k}"]), float(r[f"cu{k}"]), r["size"])
        # free air carries more than raceway: every 310.17 cell exceeds the 310.16 cell, and the dashes fall in the same places
        t16 = {r["size"]: r for r in self.t.rows("310.16")}; n = 0
        for r in rows:
            for c in ("cu60", "cu75", "cu90", "al60", "al75", "al90"):
                self.assertEqual(bool(r[c]), bool(t16[r["size"]][c]), (r["size"], c))
                if r[c]: n += 1; self.assertGreater(float(r[c]), float(t16[r["size"]][c]), (r["size"], c))
        self.assertEqual(n, 167)
        self.assertEqual(lookup("310.17", size="500 kcmil")["row"]["cu75"], "620")

    # ---- 430.72(B)(2) ---------------------------------------------------------------------------
    def test_430_72_b2_notes(self):
        # Note 2: 400 % of Table 310.17 60C; Note 3: 300 % of Table 310.16 60C. The printed numbers for 14-10 AWG obey both:
        # 14 Cu: B = 4 x 25 = 100, C = 3 x 15 = 45; 12 Al: B = 4 x 25 = 100, C = 3 x 15 = 45; 10 Al: B = 4 x 35 = 140, C = 3 x 25 = 75.
        t16 = {r["size"]: r for r in self.t.rows("310.16")}; t17 = {r["size"]: r for r in self.t.rows("310.17")}; n = 0
        for r in self.t.rows("430.72(B)(2)"):
            s = r["size_awg"]
            for m in ("cu", "al"):
                b, c = r[f"b_within_enclosure_{m}"], r[f"c_beyond_enclosure_{m}"]
                if b.isdigit() and t17[s][f"{m}60"]: n += 1; self.assertEqual(int(b), 4 * int(t17[s][f"{m}60"]), (s, m))
                if c.isdigit() and t16[s][f"{m}60"]: n += 1; self.assertEqual(int(c), 3 * int(t16[s][f"{m}60"]), (s, m))
        self.assertEqual(n, 10)   # 18 and 16 AWG have no 60C ampacity in either table, so their 25/40 and 7/10 are not derivable
        r = lookup("430.72(B)(2)", size_awg="larger_than_10")["row"]
        self.assertEqual([r[k] for k in r if k != "size_awg"], ["note1", "note1", "note2", "note2", "note3", "note3"])

    # ---- 430.251(A)/(B) -------------------------------------------------------------------------
    def _ratios(self, tid, pairs):
        off, n = [], 0
        for r in self.t.rows(tid):
            for col, base, f in pairs:
                if not r[col] or not r[base]: continue
                n += 1
                if abs(float(r[base]) * f - float(r[col])) > half_ulp(r[col]) + half_ulp(r[base]) * f + 1e-9: off.append((r["hp"], col, r[col]))
        return off, n
    def test_430_251_a_ratios(self):
        # 115 V = 2 x 230 V; 208 V = 230 V x 230/208 (e.g. 1/2 hp: 29.4 x 1.1058 = 32.51 -> 32.5).
        # One printed exception: 10 hp, 115 V reads 1000 at 450 and 600 dpi, where 2 x 300 = 600. Look at it when signing off.
        off, n = self._ratios("430.251(A)", (("v115", "v230", 2.0), ("v208", "v230", 230 / 208)))
        self.assertEqual((off, n), ([("10", "v115", "1000")], 18))
    def test_430_251_b_ratios(self):
        # 115 = 2 x 230; 200 = 1.15 x 230; 208 = 230 x 230/208; 460 = 230 / 2; 575 = 0.8 x 460
        # (e.g. 25 hp: 365 x 1.15 = 419.75 -> 420; 365 / 2 = 182.5 -> 183; 183 x 0.8 = 146.4 -> 146)
        off, n = self._ratios("430.251(B)", (("v115", "v230", 2.0), ("v200", "v230", 1.15), ("v208", "v230", 230 / 208), ("v460", "v230", 0.5), ("v575", "v460", 0.8)))
        self.assertEqual((off, n), ([], 95))
        for tid in ("430.251(A)", "430.251(B)"):
            rows = self.t.rows(tid)
            for col in (c for c in rows[0] if c not in ("hp", "xcheck")):
                v = [float(r[col]) for r in rows if r[col]]; self.assertEqual(v, sorted(v), f"{tid} {col}")
        self.assertEqual(lookup("430.251(B)", hp="7-1/2")["row"]["v460"], "63.5")

class Workspace(unittest.TestCase):
    def test_depths(self):
        # Table 110.26(A)(1): 0-150 V 36/36/36 in; 151-600 V 36/42/48 in; 601-1000 V 36/48/60 in
        for v, c, d in ((120, 1, 36), (120, 3, 36), (150, 3, 36), (151, 2, 42), (277, 2, 42), (277, 3, 48), (480, 1, 36), (600, 3, 48), (601, 2, 48), (1000, 3, 60)):
            self.assertEqual(workspace(v, c)["result"]["depth_in"], d, (v, c))
        r = workspace(277, 2)["result"]
        self.assertEqual((r["depth"], r["width"]["min_in"], r["height"]["min_in"]), ("3 ft 6 in", 30, 78))
        self.assertEqual((r["width"]["citation"], r["height"]["citation"]), ("110.26(A)(2)", "110.26(A)(3)"))
        self.assertIn("grounded parts on the opposite side", r["condition"]["meaning"])
    def test_edges(self):
        out = workspace(150.5, 3)   # between printed ranges -> higher range
        self.assertEqual(out["result"]["depth_in"], 48); self.assertTrue(any("between the printed ranges" in w for w in out["warnings"]))
        for v, c in ((1001, 2), (-1, 1), (277, 4)):
            with self.assertRaises(ValueError): workspace(v, c)
        self.assertTrue(any("PROVISIONAL" in w for w in out["warnings"]))
    def test_cli(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "nec.py"), "--json", "workspace", "--volts-to-ground", "277", "--condition", "3"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr); self.assertEqual(json.loads(p.stdout)["result"]["depth_in"], 48)
if __name__ == "__main__": unittest.main()
