"""Feature data_raceway: Ch9-T4b, Ch9-T5b, Ch9-T5A, Ch9-T8b (NEC 2023 pp. 70-716 to 70-725).
Every row is checked against the table's own arithmetic, so a misread digit shows up as a broken
identity. A failure means: re-read that cell on the scan. Never edit a value to make a check pass.
Cells where the PRINT itself breaks an identity (confirmed in two passes at 300-600 dpi) are listed in
the *_OUTLIERS sets with what is printed, and are skipped only for that one identity.
These tests do NOT prove the data right; that is the engineer's sign-off in the manifest.
Run: python3 -m unittest tests.test_data_raceway -v"""
import csv, math, os, statistics, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from neccore import Tables, lookup
RAW = os.path.join(HERE, "..", "verification", "scan_blind_2023", "data_raceway_r1")
def raw(n):
    with open(os.path.join(RAW, n)) as f: return list(csv.DictReader(f))
def ulp(s): return 10.0 ** -len(s.split(".")[1]) if "." in s else 1.0   # one unit in the last printed place
PI4, MM, MM2 = math.pi / 4, 25.4, 645.16                                    # 1 in. = 25.4 mm, 1 in2 = 645.16 mm2
# Table 4 IMC 4, 5, 6: printed mm and in. disagree; each agrees with its own area column.
# 105.4/25.4 = 4.150 vs 4.166; 131.78/25.4 = 5.188 vs 5.210; 158.36/25.4 = 6.235 vs 6.258
T4_MM_OUTLIERS = {("IMC", "4"), ("IMC", "5"), ("IMC", "6")}
# Table 5 mm2 cells that disagree with the printed in2 (mm2 is not in the data CSV; raw only):
# TF 18 prints 5.161 mm2 / 0.0088 in2 (5.161/645.16 = 0.0080); KF2 16 prints 2.839 / 0.0043 (-> 0.0044);
# KF2 12 prints 6.000 / 0.0092 (-> 0.0093). The in2 agrees with pi/4 d2 in all three.
T5_MM2_OUTLIERS = {("TF", "18"), ("KF2", "16"), ("KF2", "12")}
# Table 8 coated-copper ohm/km vs ohm/kFT: 3/0 prints 0.2610 vs 0.0797 (0.2610*0.3048 = 0.07955, 0.18 % off);
# 1500/1750/2000 print ohm/km 0.02814/0.02410/0.02109, the same as uncoated, while ohm/kFT is
# 0.00883/0.00756/0.00662 (0.02814*0.3048 = 0.00858, 2.9 % off). The kFT values fit R x cmil below.
T8_COATED_OUTLIERS = {"3/0", "1500", "1750", "2000"}

class Table4(unittest.TestCase):
    def setUp(self): self.rows = Tables(2023).rows("Ch9-T4b")
    def test_rows_match_raw_and_counts(self):
        r = [x for x in raw("ch9_t4b.csv") if x["id_in"]]                   # printed all-dash rows are omitted
        self.assertEqual([(x["type"], x["trade_size"], x["id_in"], x["area100_in2"], x["area40_in2"], x["id_mm"], x["area53_in2"], x["area31_in2"]) for x in r],
                         [(x["type"], x["trade_size"], x["id_in"], x["area100_in2"], x["area40_in2"], x["id_mm"], x["area53_in2"], x["area31_in2"]) for x in self.rows])
        n = {}; [n.__setitem__(x["type"], n.get(x["type"], 0) + 1) for x in self.rows]
        self.assertEqual(n, {"ENT": 6, "FMC": 11, "IMC": 12, "LFNC-A": 7, "LFNC-B": 7, "LFNC-C": 7, "LFMC": 11, "PVC80": 12, "PVCA": 10, "PVCEB": 6})
        self.assertEqual(len(raw("ch9_t4b.csv")), 104)                       # printed lines incl. dash rows
        self.assertTrue(all(x["xcheck"].startswith("from_scan_r1") for x in self.rows))
    def test_identities(self):
        for r in self.rows:
            k = (r["type"], r["trade_size"]); d, a = float(r["id_in"]), float(r["area100_in2"])
            self.assertAlmostEqual(PI4 * d * d, a, delta=0.0025, msg=k)                        # same tolerance as test_engine
            for p, c in ((0.40, "area40_in2"), (0.53, "area53_in2"), (0.31, "area31_in2")):
                self.assertAlmostEqual(p * a, float(r[c]), delta=0.0011, msg=(k, c))           # worst seen: 0.0008
            if k not in T4_MM_OUTLIERS: self.assertAlmostEqual(float(r["id_mm"]) / MM, d, delta=0.006, msg=k)
    def test_outliers_still_printed_that_way(self):
        got = {(r["type"], r["trade_size"]): (r["id_mm"], r["id_in"]) for r in self.rows}
        self.assertEqual([got[k] for k in sorted(T4_MM_OUTLIERS)], [("105.4", "4.166"), ("131.78", "5.210"), ("158.36", "6.258")])
    def test_lookup(self):
        # IMC trade size 2: 0.40 * 3.630 = 1.452; 0.53 * 3.630 = 1.924
        r = lookup("Ch9-T4b", type="IMC", trade_size="2")["row"]
        self.assertEqual((r["id_in"], r["area100_in2"], r["area40_in2"], r["area53_in2"]), ("2.150", "3.630", "1.452", "1.924"))
        with self.assertRaises(LookupError): lookup("Ch9-T4b", type="ENT", trade_size="3")   # printed as dashes

class Table5(unittest.TestCase):
    def setUp(self): self.rows = Tables(2023).rows("Ch9-T5b")
    def test_rows_match_raw_and_counts(self):
        self.assertEqual([(x["family"], x["type_cell"], x["size"], x["diam_in"], x["area_in2"]) for x in raw("ch9_t5b.csv")],
                         [(x["family"], x["type_cell"], x["size"], x["diam_in"], x["area_in2"]) for x in self.rows])
        n = {}; [n.__setitem__(x["family"], n.get(x["family"], 0) + 1) for x in self.rows]
        self.assertEqual(n, {"RFH2": 2, "RHH": 28, "SF2": 3, "SF1": 1, "TF": 2, "TW": 28, "RHHNC": 4, "TFN": 2, "PF": 3, "TFE": 12, "ZF": 3, "Z": 8, "KF2": 5, "KF1": 5})
        self.assertEqual(len({(x["family"], x["size"]) for x in self.rows}), 106)            # (family, size) is a key
    def test_identities(self):
        for r in raw("ch9_t5b.csv"):
            k = (r["family"], r["size"]); d, a = float(r["diam_in"]), float(r["area_in2"])
            self.assertLessEqual(abs(PI4 * d * d - a), max(0.0006, 0.002 * a), k)            # tools/scan_crosscheck.py rule
            self.assertLessEqual(abs(float(r["diam_mm"]) / MM - d), 0.5 * ulp(r["diam_in"]) + 0.5 * ulp(r["diam_mm"]) / MM, k)
            if k not in T5_MM2_OUTLIERS:   # mm2 printed to 4 significant figures at large sizes, so allow half a unit on each side
                self.assertLessEqual(abs(float(r["area_mm2"]) / MM2 - a), max(0.001 * a, 0.5 * ulp(r["area_in2"]) + 0.5 * ulp(r["area_mm2"]) / MM2), k)
    def test_outliers_still_printed_that_way(self):
        got = {(r["family"], r["size"]): (r["area_mm2"], r["area_in2"]) for r in raw("ch9_t5b.csv")}
        self.assertEqual([got[k] for k in sorted(T5_MM2_OUTLIERS)], [("6.000", "0.0092"), ("2.839", "0.0043"), ("5.161", "0.0088")])
    def test_lookup(self):
        # TW 12: pi/4 * 0.152^2 = 0.01815 -> 0.0181
        self.assertEqual(lookup("Ch9-T5b", family="TW", size="12")["row"]["area_in2"], "0.0181")
        self.assertEqual(lookup("Ch9-T5b", family="RHH", size="4/0")["row"]["area_in2"], "0.4754")
        self.assertEqual([r["type_cell"] for r in self.rows if r["family"] == "TFE" and r["size"] == "1"], ["TFE, PFAH, PFA"])

class Table5A(unittest.TestCase):
    def setUp(self): self.rows = Tables(2023).rows("Ch9-T5A")
    def test_rows_match_raw(self):
        self.assertEqual([{k: v for k, v in x.items() if k != "xcheck"} for x in self.rows], raw("ch9_t5a.csv"))
        self.assertEqual([r["size"] for r in self.rows], ["8", "6", "4", "2", "1", "1/0", "2/0", "3/0", "4/0", "250", "300", "350", "400", "500", "600", "700", "750", "900", "1000"])
    def test_identities(self):
        for r in self.rows:
            for p in ("bare", "rhh", "thw", "thhn", "xhhw"):
                mm, i = r[p + "_diam_mm"], r[p + "_diam_in"]
                if mm == "": self.assertEqual((r["size"], p), ("8", "thhn")); continue      # the only dash cells
                self.assertLessEqual(abs(float(mm) / MM - float(i)), 0.5 * ulp(i) + 0.5 * ulp(mm) / MM, (r["size"], p))
                if p == "bare": continue
                a, m2 = r[p + "_area_in2"], r[p + "_area_mm2"]
                self.assertLessEqual(abs(PI4 * float(i) ** 2 - float(a)), max(0.0006, 0.002 * float(a)), (r["size"], p))
                # mm2 vs in2: worst printed departure 0.03 % (RHH 900: 779.3/645.16 = 1.2079 vs 1.2076)
                self.assertLessEqual(abs(float(m2) / MM2 - float(a)), max(0.001 * float(a), 0.5 * ulp(a) + 0.5 * ulp(m2) / MM2), (r["size"], p))
    def test_lookup(self):
        r = lookup("Ch9-T5A", size="500")["row"]   # THHN 500: pi/4 * 0.885^2 = 0.6151
        self.assertEqual((r["thhn_diam_in"], r["thhn_area_in2"], r["xhhw_area_in2"]), ("0.885", "0.6151", "0.6082"))

class Table8(unittest.TestCase):
    def setUp(self):
        t = Tables(2023); self.rows = t.rows("Ch9-T8b"); self.cmil = {r["size"]: int(r["cmil"]) for r in t.rows("Ch9-T8")}
    def test_rows_match_raw_and_counts(self):
        r = raw("ch9_t8b.csv"); self.assertEqual(len(r), 36); self.assertEqual(len(self.rows), 36)
        for x, y in zip(r, self.rows):
            self.assertEqual(y["stranding"], "solid" if x["strand_qty"] == "1" else "stranded")
            self.assertEqual((x["size"], x["nominal_mm2"], x["od_mm"], x["area_mm2"], x["area_in2"], x["r_cu_coated_km"]), (y["size"], y["nominal_mm2"], y["od_mm"], y["overall_mm2"], y["overall_in2"], y["r_cu_coated_km"]))
            if x["cmil"]: self.assertEqual(int(x["cmil"]), self.cmil[x["size"]])          # same printed cmil as Ch9-T8
        self.assertEqual(sum(y["stranding"] == "solid" for y in self.rows), 6)              # 18 to 8 AWG print a solid and a stranded line
    def test_identities(self):
        # Note 4 (transcript line 44443): Al is 61 % IACS, so R_al / R_cu_uncoated = 1/0.61 = 1.639
        for r in self.rows:
            k, c = (r["size"], r["stranding"]), self.cmil[r["size"]]
            for a, b in (("strand_diam_mm", "strand_diam_in"), ("od_mm", "od_in")):
                if r[a]: self.assertLessEqual(abs(float(r[a]) / MM - float(r[b])), ulp(r[b]) + ulp(r[a]) / MM, (k, a))
            self.assertLessEqual(abs(float(r["overall_mm2"]) / MM2 - float(r["overall_in2"])), ulp(r["overall_in2"]) + ulp(r["overall_mm2"]) / MM2, k)
            for m in ("cu_uncoated", "cu_coated", "al"):   # ohm/km * 0.3048 = ohm/kFT, within one printed unit on each side
                if m == "cu_coated" and r["size"] in T8_COATED_OUTLIERS: continue
                km, kf = r[f"r_{m}_km"], r[f"r_{m}_kft"]
                self.assertLessEqual(abs(float(km) * 0.3048 - float(kf)), ulp(kf) + 0.3048 * ulp(km), (k, m))
            self.assertAlmostEqual(c * PI4 * 0.0254 ** 2, float(r["nominal_mm2"]), delta=0.005 * float(r["nominal_mm2"]), msg=k)   # 1 cmil = pi/4 * 0.0254^2 mm2
            # Note 5 (line 44445): overall area is the circumscribing circle. Printed stranded areas depart up to 1.1 %
            # (10 AWG: pi/4 * 2.95^2 = 6.835 vs 6.76), so 1.5 % here; catches a wrong leading digit, not a last digit.
            self.assertAlmostEqual(PI4 * float(r["od_mm"]) ** 2, float(r["overall_mm2"]), delta=0.015 * float(r["overall_mm2"]), msg=k)
            if r["stranding"] == "solid":   # solid OD in mils = sqrt(cmil): 18 AWG sqrt(1620) = 40.2 -> 0.040
                self.assertLessEqual(abs(math.sqrt(c) / 1000 - float(r["od_in"])), 0.5 * ulp(r["od_in"]), k)
                self.assertLessEqual(abs(float(r["overall_mm2"]) - float(r["nominal_mm2"])), 0.5 * ulp(r["overall_mm2"]), k)   # 8 AWG: 8.367 -> 8.37
            else:                           # n strands of d mils carry ~cmil: 18 AWG 7 * (0.39/0.0254)^2 = 1650 vs 1620
                n, d = int(r["strand_qty"]), float(r["strand_diam_mm"]) / 0.0254
                self.assertLessEqual(abs(n * d * d - c), c * (ulp(r["strand_diam_mm"]) / 0.0254 / d + 0.01), k)
            self.assertAlmostEqual(float(r["r_al_kft"]) / float(r["r_cu_uncoated_kft"]), 1 / 0.61, delta=0.02 * 1 / 0.61, msg=k)
        for col in ("r_cu_uncoated_kft", "r_cu_coated_kft", "r_al_kft"):   # R x cmil is constant per material (worst seen 2.4 %)
            for st in ("solid", "stranded"):
                v = {r["size"]: float(r[col]) * self.cmil[r["size"]] for r in self.rows if r["stranding"] == st}; m = statistics.median(v.values())
                for s, x in v.items(): self.assertAlmostEqual(x / m, 1.0, delta=0.03, msg=(col, st, s))
    def test_outliers_still_printed_that_way(self):
        got = {r["size"]: (r["r_cu_uncoated_km"], r["r_cu_coated_km"], r["r_cu_coated_kft"]) for r in self.rows if r["size"] in ("1500", "1750", "2000")}
        self.assertEqual(got, {"1500": ("0.02814", "0.02814", "0.00883"), "1750": ("0.02410", "0.02410", "0.00756"), "2000": ("0.02109", "0.02109", "0.00662")})
    def test_lookup(self):
        # 12 AWG stranded: 7 strands of 0.78 mm; ohm/km 6.50 * 0.3048 = 1.981 -> printed 1.98 ohm/kFT
        r = lookup("Ch9-T8b", size="12", stranding="stranded")["row"]
        self.assertEqual((r["strand_qty"], r["strand_diam_mm"], r["od_in"], r["r_cu_uncoated_kft"]), ("7", "0.78", "0.092", "1.98"))
        self.assertEqual(lookup("Ch9-T8b", size="12", stranding="solid")["row"]["strand_diam_mm"], "")   # printed as a dash
        self.assertEqual(lookup("Ch9-T8b", size="500")["provenance"]["status"], "provisional")

if __name__ == "__main__": unittest.main()
