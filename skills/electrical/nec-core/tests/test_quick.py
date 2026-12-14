"""Quick commands. Expected values worked by hand from the table values (arithmetic in the comments).
Run: python3 -m unittest discover -s tests"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore.quick import ampacity, fill, vdrop, egc, rating

class Quick(unittest.TestCase):
    def test_ampacity_derated(self):
        # 500 kcmil Cu THHN: 90C 430 A; 36-40C ambient at 90C 0.91; 4-6 conductors 80%: 430 x 0.91 x 0.80 = 313.04; 75C column 380
        r = ampacity(size="500", ambient_c=40, ccc=6)["result"]
        self.assertEqual((r["base_per_set"], r["ambient_factor"], r["adjustment_factor"], r["derated"], r["termination"], r["usable_ampacity_a"]), (430.0, 0.91, 0.8, 313.04, 380.0, 313.04))
    def test_ampacity_termination_governs(self):
        # 3/0 Cu THHN, 30C, 3 conductors: 90C 225 A, no factors; 75C terminations cap it at 200 A
        self.assertEqual(ampacity(size="3/0")["result"]["usable_ampacity_a"], 200.0)
    def test_fill_mixed_bundle(self):
        # four 3/0 THHN (0.2679) + one 6 THHN (0.0507) = 1.1223 in2; EMT 40%: 1-1/2 = 0.814 (no), 2 = 1.342
        r = fill(conduit="EMT", wires=[(4, "3/0", "THHN"), (1, "6", "THHN")])["result"]
        self.assertEqual((r["conductor_area_in2"], r["trade_size"], r["fill_pct_limit"], r["allowable_fill_in2"]), (1.1223, "2", 40, 1.342))
    def test_fill_two_wires_31pct(self):
        # two 500 kcmil THHN (0.7073 each) = 1.4146 in2 at 31%: RMC 2-1/2 = 4.866 x 0.31 = 1.508 (yes); 2 = 3.408 x 0.31 = 1.056 (no)
        r = fill(conduit="RMC", wires=[(2, "500", "THHN")])["result"]
        self.assertEqual((r["conductor_area_in2"], r["trade_size"], r["fill_pct_limit"]), (1.4146, "2-1/2", 31))
    def test_fill_other_raceway_types(self):
        # four 3/0 THHN + one 6 THHN = 1.1223 in2. Table 4 40% columns: PVC Schedule 80 trade size 2 = 1.150 (fits), 1-1/2 = 0.684; IMC 1-1/2 = 0.890 (no), 2 = 1.452
        w = [(4, "3/0", "THHN"), (1, "6", "THHN")]
        self.assertEqual([fill(conduit=c, wires=w)["result"]["trade_size"] for c in ("PVC80", "IMC")], ["2", "2"])
        # three 500 kcmil THHN (0.7073) + one 3 AWG THHN (0.0973) = 2.2192 in2: IMC 2-1/2 = 2.054 (no), 3 = 3.169; PVC80 2-1/2 = 1.647 (no), 3 = 2.577
        o = fill(conduit="IMC", wires=[(3, "500", "THHN"), (1, "3", "THHN")])
        self.assertEqual((o["result"]["conductor_area_in2"], o["result"]["trade_size"]), (2.2192, "3")); self.assertIn("Ch9-T4b", o["data_provenance"])
        with self.assertRaisesRegex(LookupError, "not in Chapter 9 Table 4"): fill(conduit="XYZ", wires=w)
    def test_vdrop(self):
        # 1/0 Cu in steel: Z = 0.12 x 0.85 + 0.055 x 0.5268 = 0.13097; 1.732 x 76 x 0.13097 x 0.3 = 5.172 V = 2.49 % of 208
        r = vdrop(size="1/0", amps=76, length_ft=300, voltage=208, vd_limit_pct=3)
        self.assertAlmostEqual(r["result"]["vd_volts"], 5.172, places=2); self.assertAlmostEqual(r["result"]["vd_pct"], 2.49, places=2); self.assertTrue(r["checks"][0]["pass"])
        # 3 AWG: Z = 0.25 x 0.85 + 0.059 x 0.5268 = 0.24358; 9.619 V = 4.62 % -> fails a 3 % limit
        self.assertFalse(vdrop(size="3", amps=76, length_ft=300, voltage=208, vd_limit_pct=3)["checks"][0]["pass"])
    def test_egc(self):
        # 225 A is not a table row: next row, 300 A -> 4 Cu, 2 Al
        self.assertEqual((egc(ocpd=225)["result"]["egc"], egc(ocpd=225, material="al")["result"]["egc"]), ("4", "2"))
        # 100 A -> 8 AWG (16,510 cmil); conductors 3 AWG (52,620) upsized to 1/0 (105,600): 16,510 x 105,600/52,620 = 33,133 cmil -> 4 AWG (41,740; 6 AWG is 26,240)
        r = egc(ocpd=100, ampacity_size="3", installed_size="1/0")["result"]
        self.assertEqual((r["table_egc"], r["egc"], r["required_cmil"]), ("8", "4", 33133))
    def test_rating(self):
        # 162.5 A: next standard 175, largest not exceeding 150; 225.5 A -> 250 / 225; 10 A is in the 2023 table
        self.assertEqual([rating(amps=x)["result"][k] for x in (162.5, 225.5) for k in ("next_standard_at_or_above", "largest_standard_not_exceeding")], [175, 150, 250, 225])
        self.assertTrue(rating(amps=10)["result"]["is_standard"]); self.assertFalse(rating(amps=110.5)["result"]["is_standard"])
class ReviewFindings(unittest.TestCase):
    def test_ampacity_caveats(self):
        w = ampacity(size="1", sets=2)["warnings"]; self.assertTrue([x for x in w if "310.10(G)(1)" in x])          # 1 AWG may not be paralleled
        a = ampacity(size="8")["assumptions"]; self.assertTrue([x for x in a if "110.14(C)(1)(a)" in x])             # 50 A is the 75C value; 60C is the default
        with self.assertRaises(ValueError): ampacity(size="500", ccc=0)
    def test_vdrop_takes_the_table_9_conduit_words(self):
        # Table 9 has three conduit columns: PVC, aluminum, steel. An engineer's schedule says "steel", not "RMC".
        # 600 kcmil aluminum in steel conduit: R 0.038, X 0.048; Z = 0.038 x 0.85 + 0.048 x 0.5268 = 0.05759
        r = vdrop(size="600", amps=1600, sets=5, length_ft=290, voltage=480, material="al", conduit="steel", pf=0.85)["result"]
        self.assertEqual((r["r_ohm_per_kft"], r["x_ohm_per_kft"]), (0.038, 0.048)); self.assertAlmostEqual(r["vd_pct"], 1.928, places=3)
        # 500 kcmil aluminum in aluminum conduit: R 0.048, X 0.039 (no raceway type in the skill maps to this column)
        r = vdrop(size="500", amps=1200, sets=4, length_ft=260, voltage=480, material="al", conduit="aluminum", pf=0.80)["result"]
        self.assertEqual((r["r_ohm_per_kft"], r["x_ohm_per_kft"]), (0.048, 0.039)); self.assertAlmostEqual(r["vd_pct"], 1.739, places=3)
        self.assertEqual(vdrop(size="500", amps=300, length_ft=380, voltage=480, conduit="PVC", pf=0.9)["result"]["r_ohm_per_kft"], 0.027)
        with self.assertRaises(ValueError) as e: vdrop(size="500", amps=300, length_ft=380, voltage=480, conduit="copper")
        self.assertIn("steel", str(e.exception)); self.assertIn("aluminum", str(e.exception))
    def test_vdrop_inputs(self):
        for kw in ({"length_ft": -150}, {"length_ft": 150, "pf": 1.2}, {"length_ft": 150, "pf": 0}, {"length_ft": 150, "amps": -16}):
            with self.assertRaises(ValueError, msg=str(kw)): vdrop(**{"size": "12", "amps": 16, "voltage": 120, "phases": 1, **kw})
        # 120 V two-wire: 2 x 16 x (2.0 x 0.85 + 0.068 x 0.5268) x 0.150 = 8.332 V = 6.943 %
        r = vdrop(size="12", amps=16, length_ft=150, voltage=120, phases=1); self.assertAlmostEqual(r["result"]["vd_pct"], 6.943, places=2)
        self.assertTrue([x for x in r["assumptions"] if "0.85" in x and "assumed" in x])                              # the default power factor is stated
        self.assertTrue([x for x in vdrop(size="12", amps=16, length_ft=150, voltage=120, phases=3)["warnings"] if "single-phase" in x])
    def test_egc_installed_smaller_than_ampacity_size_warns(self):
        self.assertTrue([x for x in egc(ocpd=400, ampacity_size="500", installed_size="3/0")["warnings"] if "smaller" in x])

if __name__ == "__main__": unittest.main()
