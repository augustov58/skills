"""392.22 cable tray fill and 392.80(A) tray ampacity. Expected values worked by hand from the data rows.
Table 392.22(A)(1) in2 (data/2023/t392_22_a1.csv), by width in.:
  Column 1: 2=2.5 4=4.5 6=7.0 8=9.5 9=10.5 12=14.0 16=18.5 18=21.0 20=23.5 24=28.0 30=35.0 36=42.0; Column 2 = same constant - 1.2 Sd
  Column 3: 2=2.0 4=3.5 6=5.5 8=7.0 9=8.0 12=11.0 16=14.5 18=16.5 20=18.5 24=22.0 30=27.5 36=33.0; Column 4 = same constant - 1 Sd
Table 392.22(B)(1) in2 (t392_22_b1.csv): Column 1: 2=2.0 4=4.5 6=6.5 8=8.5 9=9.5 12=13.0 16=17.5 18=19.5 20=21.5 24=26.0 30=32.5 36=39.0;
  Column 2 = same constant - 1.1 Sd
Chapter 9 Table 5 XHHW areas (ch9_t5.csv): 1/0=0.1825 4/0=0.3197 250=0.3904 500=0.6984 900=1.2351 1000=1.3519 in2.
  Ch9-T5 data holds no diameter column, so the code derives d = sqrt(4 A / pi): 1/0 -> 0.482044, 4/0 -> 0.638008, 1000 -> 1.311980.
Multiconductor cable area = pi/4 x d^2: d 1.10 -> 0.950332, d 1.55 -> 1.886919.
Table 310.17 Cu 75C (t310_17.csv): 1/0=230 500=620 600=690 750=785. Table 310.16 Cu 75C (t310_16.csv): 500=380.
Table 310.15(C)(1): 4-6 conductors = 80 percent.
Run: python3 -m unittest discover -s tests -v"""
import json, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from neccore.tray import fill_multi, fill_single, tray_ampacity
NEC = [sys.executable, os.path.join(HERE, "..", "scripts", "nec.py")]

def chk(d, cite): return [c for c in d["checks"] if c["citation"].startswith(cite)]

class FillMulti(unittest.TestCase):
    def test_mixture_ladder_column_2(self):
        # 4 cables with 500 kcmil (>= 4/0) d 2.05 + 6 cables with 2 AWG (< 4/0) d 1.10, ladder 24 in.: 392.22(A)(1)(c).
        # Sd = 4 x 2.05 = 8.2; Column 2 at 24 in. = 28 - 1.2 x 8.2 = 28 - 9.84 = 18.16 in2
        # smaller cables: 6 x 0.950332 = 5.70199 in2 <= 18.16 -> pass
        r = fill_multi(tray="ladder", cables=[(4, "500", 2.05), (6, "2", 1.10)], width_in=24)
        x = r["result"]
        self.assertEqual((x["section"], x["width_in"], x["pass"]), ("392.22(A)(1)(c)", 24.0, True))
        self.assertAlmostEqual(x["Sd_in"], 8.2, places=6); self.assertAlmostEqual(x["allowable_in2"], 18.16, places=6)
        self.assertAlmostEqual(x["area_in2"], 5.70199, places=4)
        c = chk(r, "392.22(A)(1)(c)")[0]; self.assertTrue(c["pass"]); self.assertIn("28 - (1.2 Sd)", c["note"])
    def test_all_4_0_and_larger_sum_of_diameters(self):
        # 12 cables with 4/0 conductors, d 1.55: all 4/0 or larger -> (A)(1)(a): 12 x 1.55 = 18.6 in. <= width.
        # 18 in. < 18.6 fails; 20 in. is the smallest row that holds it.
        x = fill_multi(tray="ladder", cables=[(12, "4/0", 1.55)])["result"]
        self.assertEqual((x["section"], x["width_in"], x["pass"]), ("392.22(A)(1)(a)", 20.0, True)); self.assertAlmostEqual(x["sum_diameters_in"], 18.6, places=6)
        self.assertFalse(fill_multi(tray="ladder", cables=[(12, "4/0", 1.55)], width_in=18)["result"]["pass"])
    def test_3_0_is_below_the_4_0_boundary(self):
        # same cables with 3/0 conductors: all smaller than 4/0 -> (A)(1)(b): 12 x 1.886919 = 22.6430 in2 vs Column 1.
        # 18 in. = 21.0 < 22.643; 20 in. = 23.5 holds it
        x = fill_multi(tray="ladder", cables=[(12, "3/0", 1.55)])["result"]
        self.assertEqual((x["section"], x["width_in"]), ("392.22(A)(1)(b)", 20.0)); self.assertAlmostEqual(x["area_in2"], 22.64303, places=4)
        self.assertEqual(x["allowable_in2"], 23.5)
    def test_solid_bottom_90_percent(self):
        # (A)(3)(a): 18.6 in. <= 0.9 x width. 20 in. -> 18.0 fails; 24 in. -> 21.6 passes
        x = fill_multi(tray="solid-bottom", cables=[(12, "4/0", 1.55)])["result"]
        self.assertEqual((x["section"], x["width_in"]), ("392.22(A)(3)(a)", 24.0)); self.assertAlmostEqual(x["allowed_sum_diameters_in"], 21.6, places=6)
        self.assertFalse(fill_multi(tray="solid-bottom", cables=[(12, "4/0", 1.55)], width_in=20)["result"]["pass"])
    def test_solid_bottom_columns_3_and_4(self):
        # (A)(3)(b): 6 x 0.950332 = 5.70199 in2; Column 3: 6 in. = 5.5 short, 8 in. = 7.0
        x = fill_multi(tray="solid-bottom", cables=[(6, "2", 1.10)])["result"]
        self.assertEqual((x["section"], x["width_in"], x["allowable_in2"]), ("392.22(A)(3)(b)", 8.0, 7.0))
        # (A)(3)(c): 2 x 4/0 d 1.55 -> Sd = 3.1; 4 x 2 AWG d 1.10 -> 3.80133 in2.
        # Column 4: 6 in. = 5.5 - 3.1 = 2.4 short; 8 in. = 7.0 - 3.1 = 3.9 >= 3.80133
        x = fill_multi(tray="solid-bottom", cables=[(2, "4/0", 1.55), (4, "2", 1.10)])["result"]
        self.assertEqual((x["section"], x["width_in"]), ("392.22(A)(3)(c)", 8.0)); self.assertAlmostEqual(x["allowable_in2"], 3.9, places=6)
    def test_nothing_fits(self):
        # 30 cables of d 1.55 with 4/0: 46.5 in. > 36 in., the widest row
        r = fill_multi(tray="ladder", cables=[(30, "4/0", 1.55)])
        self.assertEqual((r["result"]["width_in"], r["result"]["pass"]), (None, False)); self.assertTrue(r["warnings"])
    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, r"392\.22\(A\)\(5\)"): fill_multi(tray="ventilated-channel", cables=[(1, "2", 1.1)])
        with self.assertRaisesRegex(ValueError, r"392\.22\(A\)\(6\)"): fill_multi(tray="solid-channel", cables=[(1, "2", 1.1)])
        with self.assertRaisesRegex(ValueError, r"392\.22\(C\)"): fill_multi(tray="ladder", cables=[(1, "2", 1.1)], cable_rating_v=5000)
        with self.assertRaisesRegex(ValueError, r"not a row of Table 392\.22\(A\)\(1\)"): fill_multi(tray="ladder", cables=[(1, "2", 1.1)], width_in=10)

class FillSingle(unittest.TestCase):
    def test_250_to_900_column_1(self):
        # sixteen 500 kcmil XHHW-2: (B)(1)(b), 16 x 0.6984 = 11.1744 in2; Column 1: 9 in. = 9.5 short, 12 in. = 13.0
        x = fill_single(tray="ladder", conductors=[(16, "500", "XHHW-2")])["result"]
        self.assertEqual((x["width_in"], x["pass"], x["rules"]), (12.0, True, ["392.22(B)(1)(b)"])); self.assertAlmostEqual(x["area_in2"], 11.1744, places=6)
    def test_250_boundary(self):
        # 250 kcmil: (b), 12 x 0.3904 = 4.6848 in2; 4 in. = 4.5 short, 6 in. = 6.5
        x = fill_single(tray="ladder", conductors=[(12, "250", "XHHW")])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(b)"], 6.0))
        # 4/0: (d), sum of diameters 12 x 0.638 = 7.656 in. (explicit diameter) -> 8 in.
        x = fill_single(tray="ladder", conductors=[(12, "4/0", 0.638)])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(d)"], 8.0)); self.assertAlmostEqual(x["sum_diameters_in"], 7.656, places=6)
        # same from Chapter 9 Table 5: 12 x 0.638008 = 7.6561
        x = fill_single(tray="ladder", conductors=[(12, "4/0", "XHHW-2")])["result"]
        self.assertAlmostEqual(x["sum_diameters_in"], 7.6561, places=3); self.assertEqual(x["width_in"], 8.0)
    def test_1_0_boundary(self):
        # 1/0 is the smallest single conductor permitted in tray (392.10(B)(1)(a)); 6 x 0.482044 = 2.89226 in. -> 4 in.
        r = fill_single(tray="ladder", conductors=[(6, "1/0", "XHHW-2")])
        self.assertEqual((r["result"]["rules"], r["result"]["width_in"]), (["392.22(B)(1)(d)"], 4.0))
        self.assertTrue(chk(r, "392.10(B)(1)(a)")[0]["pass"])
        with self.assertRaisesRegex(ValueError, r"392\.10\(B\)\(1\)\(a\)"): fill_single(tray="ladder", conductors=[(6, "1", "XHHW-2")])
    def test_900_and_1000_boundary(self):
        # 900 kcmil only: (b), 10 x 1.2351 = 12.351 in2 -> 12 in. (13.0)
        x = fill_single(tray="ladder", conductors=[(10, "900", "XHHW")])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(b)"], 12.0))
        # 1000 kcmil only: (a), 12 x 1.312 = 15.744 in. -> 16 in.
        x = fill_single(tray="ladder", conductors=[(12, "1000", 1.312)])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(a)"], 16.0)); self.assertAlmostEqual(x["sum_diameters_in"], 15.744, places=6)
        # from Table 5: 12 x 1.311980 = 15.74376 in.
        self.assertAlmostEqual(fill_single(tray="ladder", conductors=[(12, "1000", "XHHW")])["result"]["sum_diameters_in"], 15.7438, places=3)
    def test_1000_with_smaller_column_2(self):
        # 3 x 1000 d 1.312 -> Sd = 3.936; 6 x 900 XHHW = 6 x 1.2351 = 7.4106 in2.
        # Column 2: 9 in. = 9.5 - 1.1 x 3.936 = 9.5 - 4.3296 = 5.1704 short; 12 in. = 13.0 - 4.3296 = 8.6704 holds it
        x = fill_single(tray="ladder", conductors=[(3, "1000", 1.312), (6, "900", "XHHW")])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(c)"], 12.0))
        self.assertAlmostEqual(x["Sd_in"], 3.936, places=6); self.assertAlmostEqual(x["allowable_in2"], 8.6704, places=6); self.assertAlmostEqual(x["area_in2"], 7.4106, places=6)
    def test_1_0_to_4_0_mixed_with_larger(self):
        # 3 x 4/0 d 0.638 + 3 x 500 d 0.943: not all 250-900, no 1000 -> only (d): 1.914 + 2.829 = 4.743 in. -> 6 in.
        x = fill_single(tray="ladder", conductors=[(3, "4/0", 0.638), (3, "500", 0.943)])["result"]
        self.assertEqual((x["rules"], x["width_in"]), (["392.22(B)(1)(d)"], 6.0)); self.assertAlmostEqual(x["sum_diameters_in"], 4.743, places=6)
        # with a 1000 kcmil present both (c) and (d) apply
        x = fill_single(tray="ladder", conductors=[(3, "1000", 1.312), (3, "4/0", 0.638)])["result"]
        self.assertEqual(x["rules"], ["392.22(B)(1)(c)", "392.22(B)(1)(d)"])
    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, r"392\.22\(B\)\(2\)"): fill_single(tray="ventilated-channel", conductors=[(3, "500", "XHHW")])
        with self.assertRaisesRegex(ValueError, r"392\.22\(C\)"): fill_single(tray="ladder", conductors=[(3, "500", "XHHW")], cable_rating_v=2400)
        with self.assertRaisesRegex(ValueError, r"not a row of Table 392\.22\(B\)\(1\)"): fill_single(tray="ladder", conductors=[(3, "500", "XHHW")], width_in=15)
        with self.assertRaisesRegex(ValueError, r"392\.22\(B\)"): fill_single(tray="solid-bottom", conductors=[(3, "500", "XHHW")])

class Ampacity(unittest.TestCase):
    def amp(self, **kw): return tray_ampacity(**kw)["result"]
    def test_600_and_larger(self):
        # 750 Cu 75C: 785 x 0.75 = 588.75 uncovered; 785 x 0.70 = 549.5 with solid unventilated cover over 6 ft
        x = self.amp(kind="single", size="750", temp=75)
        self.assertEqual((x["section"], x["table_a"], x["percent"], x["ampacity_a"]), ("392.80(A)(2)(a)", 785.0, 75, 588.75))
        x = self.amp(kind="single", size="750", temp=75, solid_cover_ft=20)
        self.assertEqual((x["percent"], x["ampacity_a"]), (70, 549.5))
        # 600 is the bottom of (a): 690 x 0.75 = 517.5
        self.assertEqual(self.amp(kind="single", size="600")["ampacity_a"], 517.5)
    def test_500_and_smaller(self):
        # 500 Cu 75C: 620 x 0.65 = 403.0; covered 620 x 0.60 = 372.0
        x = self.amp(kind="single", size="500", temp=75)
        self.assertEqual((x["section"], x["percent"], x["ampacity_a"]), ("392.80(A)(2)(b)", 65, 403.0))
        self.assertEqual(self.amp(kind="single", size="500", solid_cover_ft=10)["ampacity_a"], 372.0)
        # 1/0 is the bottom of (b): 230 x 0.65 = 149.5; 1 AWG is below the smallest size permitted in tray
        self.assertEqual(self.amp(kind="single", size="1/0")["ampacity_a"], 149.5)
        with self.assertRaisesRegex(ValueError, r"392\.10\(B\)\(1\)\(a\)"): self.amp(kind="single", size="1")
    def test_cover_length_threshold(self):
        # covered means continuously covered for MORE than 6 ft: 6 ft is still the uncovered value
        self.assertEqual(self.amp(kind="single", size="750", solid_cover_ft=6)["ampacity_a"], 588.75)
        self.assertEqual(self.amp(kind="single", size="750", solid_cover_ft=6.5)["ampacity_a"], 549.5)
    def test_spaced_single_layer(self):
        # (c): 100 percent of Table 310.17 -> 785
        x = self.amp(kind="single", size="750", arrangement="spaced")
        self.assertEqual((x["section"], x["percent"], x["ampacity_a"]), ("392.80(A)(2)(c)", 100, 785.0))
        with self.assertRaisesRegex(ValueError, r"Exception to \(c\).*310\.14\(B\)"): self.amp(kind="single", size="750", arrangement="spaced", tray="solid-bottom")
    def test_triangular_needs_table_310_20(self):
        with self.assertRaisesRegex(ValueError, r"392\.80\(A\)\(2\)\(d\).*Table 310\.20"): self.amp(kind="single", size="750", arrangement="triangular-or-square")
    def test_conductors_per_phase(self):
        # 2000 A / 588.75 A = 3.397 -> 4 per phase
        x = self.amp(kind="single", size="750", required_a=2000)
        self.assertEqual(x["per_phase"], 4)
    def test_multiconductor(self):
        # 500 Cu 75C Table 310.16 = 380: uncovered, 3 CCC -> 380; covered -> 0.95 x 380 = 361.0; 6 CCC -> 0.80 x 380 = 304.0
        x = self.amp(kind="multi", size="500")
        self.assertEqual((x["table_a"], x["percent"], x["ampacity_a"]), (380.0, 100, 380.0))
        self.assertEqual(self.amp(kind="multi", size="500", solid_cover_ft=8)["ampacity_a"], 361.0)
        x = self.amp(kind="multi", size="500", ccc=6); self.assertEqual((x["adjustment_factor"], x["ampacity_a"]), (0.8, 304.0))
        with self.assertRaisesRegex(ValueError, r"392\.80\(A\)\(1\)\(c\).*310\.14\(B\)"): self.amp(kind="multi", size="500", arrangement="spaced")
    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, r"392\.80\(B\)"): self.amp(kind="single", size="500", cable_rating_v=5000)
        with self.assertRaisesRegex(ValueError, r"channel"): self.amp(kind="single", size="500", tray="ventilated-channel")

class Cli(unittest.TestCase):
    def test_text_mode(self):
        out = subprocess.run(NEC + ["tray", "ampacity", "--kind", "single", "--size", "750", "--material", "cu", "--temp", "75"], capture_output=True, text=True, check=True).stdout
        self.assertIn("nec-core tray", out); self.assertIn("588.75", out); self.assertIn("[392.80(A)(2)(a)", out)
    def test_fill_json_and_refusal(self):
        out = subprocess.run(NEC + ["--json", "tray", "fill-multi", "--cable", "4,500,2.05", "--cable", "6,2,1.10", "--width", "24"], capture_output=True, text=True, check=True).stdout
        self.assertAlmostEqual(json.loads(out)["result"]["allowable_in2"], 18.16, places=6)
        p = subprocess.run(NEC + ["tray", "fill-single", "--tray", "ventilated-channel", "--conductor", "3,500,XHHW-2"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2); self.assertIn("392.22(B)(2)", p.stdout)

if __name__ == "__main__": unittest.main()
