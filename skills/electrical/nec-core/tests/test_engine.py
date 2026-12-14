"""Golden cases. Expected values were worked by hand from the table data (arithmetic shown in
comments), so these tests prove the engine applies the tables correctly. They do NOT prove the
table data is right: that is the engineer's sign-off in data/<edition>/manifest.json.
Run: python3 -m unittest discover -s tests -v"""
import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore import Tables, lookup, size_feeder

class Data(unittest.TestCase):
    def setUp(self): self.t = Tables(2023)
    def test_ampacity_monotonic_and_ordered(self):
        for col in ("cu60", "cu75", "cu90", "al60", "al75", "al90"):
            v = [float(r[col]) for r in self.t.rows("310.16") if r[col]]
            self.assertEqual(v, sorted(v), col)
        for r in self.t.rows("310.16"):
            if r["cu60"]: self.assertTrue(float(r["cu60"]) < float(r["cu75"]) < float(r["cu90"]))
            if r["al75"]: self.assertLess(float(r["al75"]), float(r["cu75"]))
    def test_conduit_geometry(self):
        for r in self.t.rows("Ch9-T4"):
            self.assertAlmostEqual(math.pi / 4 * float(r["id_in"]) ** 2, float(r["area100_in2"]), delta=0.0025)
            self.assertAlmostEqual(0.4 * float(r["area100_in2"]), float(r["area40_in2"]), delta=0.0011)
    def test_tables_monotonic(self):
        for name, col in (("240.6(A)", "amps"), ("250.122", "ocpd"), ("Ch9-T8", "cmil")):
            v = [float(r[col]) for r in self.t.rows(name)]; self.assertEqual(v, sorted(v), name)
        for fam in ("THHN", "XHHW"):
            v = [float(r["area_in2"]) for r in self.t.rows("Ch9-T5") if r["family"] == fam]; self.assertEqual(v, sorted(v))
    def test_lookup_carries_provenance(self):
        out = lookup("310.16", size="500 kcmil")
        self.assertEqual(out["row"]["cu75"], "380"); self.assertEqual(out["provenance"]["edition"], 2023)
        self.assertIn(out["provenance"]["status"], ("provisional", "verified"))
    def test_rows_added_from_scan(self):
        # 2023 Table 4 prints EMT through trade size 6; Table 5 prints the XHHW block through 2000 kcmil.
        self.assertEqual(lookup("Ch9-T4", type="EMT", trade_size="5")["row"]["area40_in2"], "8.085")
        self.assertEqual(lookup("Ch9-T4", type="EMT", trade_size="6")["row"]["area40_in2"], "11.663")
        self.assertAlmostEqual(self.t.wire_area("2000", "XHHW")[0], 2.6073, places=4)
    def test_motor_tables(self):
        # values as printed on NEC 2023 pp. 70-350, 70-362 to 70-364 (two blind scan transcriptions agree)
        self.assertEqual(self.t.motor_flc(50, 460)[0], 65.0)                       # 430.250
        self.assertEqual(self.t.motor_flc("7-1/2", 230, "1ph")[0], 40.0)           # 430.248
        self.assertEqual(self.t.motor_flc(7.5, 460, "2ph")[0], 9.0)                # 430.249: printed 9.0, not 19/2
        self.assertEqual(self.t.motor_flc(100, 460, synchronous=True)[0], 101.0)   # 430.250 synchronous columns
        self.assertEqual(self.t.motor_flc(5, 240, "dc")[0], 20.0)                  # 430.247
        with self.assertRaises(LookupError): self.t.motor_flc(300, 230)            # printed as a dash
        self.assertEqual(lookup("430.250", hp="1.5")["row"]["v460"], "3.0")
        r = lookup("430.52(C)(1)", key="design_b_energy_efficient_premium")["row"]
        self.assertEqual((r["dual_element_fuse"], r["instantaneous_trip_breaker"], r["inverse_time_breaker"]), ("175", "1100", "250"))
        for name in ("430.247", "430.248", "430.249", "430.250"):                  # FLC rises with horsepower in every column
            rows = self.t.rows(name)
            for col in (c for c in rows[0] if c not in ("hp", "xcheck")):
                v = [float(r[col]) for r in rows if r[col]]; self.assertEqual(v, sorted(v), f"{name} {col}")
    def test_brackets(self):
        self.assertEqual(self.t.bracket("250.66", "500", "cu")[0]["gec_cu"], "1/0")            # over 350 through 600
        self.assertEqual(self.t.bracket("250.66", "500", "cu", sets=3)[0]["gec_cu"], "3/0")    # 1500 kcmil equivalent
        self.assertEqual(self.t.bracket("250.102(C)(1)", "3/0", "cu")[0]["cu"], "4")

class Feeder(unittest.TestCase):
    def test_200A_continuous(self):
        # design 1.25*200 = 250 -> OCPD 250. 250 kcmil Cu 75C = 255 >= 250. EGC row 300 A -> 4 Cu.
        # fill 4*0.3970 + 0.0824 = 1.6704 in2 -> EMT 2-1/2 (2.343); 2 in. holds 1.342.
        # Z = 0.054*0.85 + 0.052*sin(acos 0.85) = 0.07329; VD = 1.732*200*0.07329*0.2 = 5.078 V = 1.058 %
        r = size_feeder(voltage=480, continuous_a=200, length_ft=200)["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"], r["raceway"]["trade_size"]), (250, "250", "4", "2-1/2"))
        self.assertAlmostEqual(r["raceway"]["conductor_area_in2"], 1.6704, places=4)
        self.assertAlmostEqual(r["voltage_drop"]["vd_volts"], 5.078, places=2)
    def test_next_size_up_rule(self):
        # 380 A noncontinuous -> OCPD 400. 500 kcmil = 380 A, next standard above 380 is 400: permitted at 800 A or less.
        r = size_feeder(voltage=480, noncontinuous_a=380)["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"]), (400, "500"))
    def test_over_800A_parallel(self):
        # 800 A continuous -> 1000 A OCPD, 3 sets. Need >= 1000 A: 400 kcmil 335*3 = 1005. EGC 2/0 in each raceway.
        # fill 4*0.5863 + 0.2223 = 2.5675 -> EMT 3 (3.538).
        d = size_feeder(voltage=480, continuous_a=800, sets=3); r = d["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"], r["raceway"]["trade_size"]), (1000, "400", "2/0", "3"))
        self.assertTrue(all(c["pass"] for c in d["checks"]))
        # 350 kcmil: 310*3 = 930 < 1000 must fail when forced
        self.assertEqual(size_feeder(voltage=480, continuous_a=800, sets=4)["result"]["conductor"], "250")   # 255*4 = 1020
    def test_derating_governs(self):
        # 100 A noncontinuous, 9 CCC (0.70), 40 C (0.91 for 90C): 1 AWG 145*0.637 = 92.4 fails; 1/0 170*0.637 = 108.3 passes.
        r = size_feeder(voltage=480, noncontinuous_a=100, ccc=9, ambient_c=40)["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"]), (100, "1/0", "8"))
        self.assertAlmostEqual(r["ampacity"]["derated"], 108.29, places=2)
    def test_voltage_drop_upsize_and_egc_increase(self):
        # 208 V, 100 A, 500 ft: 3 AWG by ampacity. 250 kcmil gives 3.05 %, 300 kcmil gives 5.639 V = 2.711 %.
        # EGC: 8 AWG (16510) * 300000/52620 = 94127 cmil -> 1/0 (105600); 1 AWG (83690) is short.
        r = size_feeder(voltage=208, noncontinuous_a=100, length_ft=500)["result"]
        self.assertEqual((r["min_size_for_ampacity"], r["conductor"], r["governing"], r["egc"]), ("3", "300", "voltage drop", "1/0"))
        self.assertAlmostEqual(r["voltage_drop"]["vd_pct"], 2.711, places=2)
    def test_large_xhhw_in_emt(self):
        # 600 A noncontinuous: 1250 kcmil Cu 75C = 590 < 600, so 1500 kcmil (625). EGC row 600 A -> 1 Cu.
        # fill 4*2.0156 + 0.1534 = 8.2158 in2 -> EMT 6 (11.663); EMT 5 holds 8.085.
        r = size_feeder(voltage=480, noncontinuous_a=600, insulation="XHHW-2", conduit="EMT")["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"], r["raceway"]["trade_size"]), (600, "1500", "1", "6"))
        self.assertAlmostEqual(r["raceway"]["conductor_area_in2"], 8.2158, places=4)
    def test_citations_use_2023_numbering(self):
        # 2023: 215.2(A)(1) is the 125% rule and 215.2(A)(2) is adjustment/correction. (A)(1)(a)/(b) is 2020 numbering.
        out = size_feeder(voltage=480, continuous_a=200, length_ft=200)
        text = " ".join(c["citation"] for c in out["checks"]) + " ".join(out["assumptions"])
        self.assertNotIn("(A)(1)(a)", text.replace("110.14(C)(1)(a)", "")); self.assertNotIn("(A)(1)(b)", text)
        self.assertIn("215.2(A)(1); 110.14(C)(1)", text); self.assertIn("215.2(A)(2)", text)
    def test_voltage_drop_upsize_skips_sizes_table9_lacks(self):
        # 208 V, 200 A continuous, 400 ft, Cu in EMT (steel), pf 0.85. Ampacity size 250 kcmil. Table 9 prints no 700/800/900 rows.
        # 600: Z = 0.025*0.85 + 0.048*0.5268 = 0.046536; VD = 1.732*200*0.046536*0.4 = 6.448 V = 3.100 % (> 3)
        # 750: Z = 0.021*0.85 + 0.048*0.5268 = 0.043136; VD = 5.977 V = 2.874 % -> 750 kcmil, not 700
        o = size_feeder(voltage=208, continuous_a=200, length_ft=400); r = o["result"]
        self.assertEqual((r["conductor"], r["governing"]), ("750", "voltage drop"))
        self.assertAlmostEqual(r["voltage_drop"]["vd_pct"], 2.874, places=2)
        self.assertTrue(any(c["check"].startswith("Voltage drop") and c["pass"] for c in o["checks"]))
    def test_voltage_drop_not_verifiable_fails_the_check(self):
        # 400 A noncontinuous, aluminum: 800 kcmil Al 75C = 395 < 400 -> 900 kcmil (425). Table 9 has no 900 row.
        o = size_feeder(voltage=480, noncontinuous_a=400, material="al", length_ft=100); r = o["result"]
        self.assertEqual(r["conductor"], "900"); self.assertIsNone(r["voltage_drop"])
        c = [c for c in o["checks"] if c["check"].startswith("Voltage drop")]
        self.assertEqual(len(c), 1); self.assertFalse(c[0]["pass"])
    def test_bad_inputs_are_named(self):
        with self.assertRaisesRegex(ValueError, "material"): size_feeder(voltage=480, continuous_a=100, material="copper")
        with self.assertRaisesRegex(ValueError, "voltage"): size_feeder(voltage=0, continuous_a=100, length_ft=50)
    def test_shared_raceway_parallel_sets_warn(self):
        o = size_feeder(voltage=480, continuous_a=400, sets=2, ccc=6)
        self.assertTrue(any("raceway" in w and "set" in w for w in o["warnings"]))
        self.assertTrue(any("eutral" in a and "same size" in a for a in o["assumptions"]))
    def test_small_conductor_rule(self):
        # 16 A continuous -> 20 A OCPD. 14 AWG has ampacity but is limited to 15 A, so 12 AWG.
        r = size_feeder(voltage=120, phases=1, continuous_a=16)["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"]), (20, "12"))
    def test_aluminum_and_100pct(self):
        # 400 A continuous on a 100%-rated device -> 400 A OCPD. Conductor ampacity must still carry the 400 A load:
        # Al 75C 750 = 385 and 800 = 395 fall short (the next-size-up rule protects a conductor, it does not add ampacity); 900 = 425 passes.
        r = size_feeder(voltage=480, continuous_a=400, material="al", ocpd_100pct_rated=True, conduit="PVC40")["result"]
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"]), (400, "900", "1"))
    def test_provisional_data_is_flagged(self):
        d = size_feeder(voltage=480, continuous_a=100)
        if any(v["status"] != "verified" for v in d["data_provenance"].values()):
            self.assertTrue(any("PROVISIONAL" in w for w in d["warnings"]))
class ReviewFindings(unittest.TestCase):
    """Defects found by the independent review of the engine, 2026-12-12."""
    def test_bad_numbers_are_rejected(self):
        for kw in ({"continuous_a": -50, "noncontinuous_a": 100}, {"continuous_a": 100, "length_ft": -500}, {"continuous_a": 100, "length_ft": 300, "pf": 1.2},
                   {"continuous_a": 100, "length_ft": 300, "pf": 0}, {"continuous_a": 100, "ccc": 0}):
            with self.assertRaises(ValueError, msg=str(kw)): size_feeder(voltage=480, **kw)
    def test_60c_default_also_covers_14_to_1_awg(self):
        # 101 A noncontinuous: 110 A device (over 100 A), 2 AWG Cu at 75C = 115 A. 110.14(C)(1)(a) also covers equipment marked for 14-1 AWG.
        r = size_feeder(voltage=208, noncontinuous_a=101)
        self.assertEqual((r["result"]["ocpd_a"], r["result"]["conductor"]), (110, "2"))
        self.assertTrue([a for a in r["assumptions"] if "110.14(C)(1)(a)" in a and "term_temp=60" in a])
        r = size_feeder(voltage=208, continuous_a=40, term_temp=90)
        self.assertTrue([a for a in r["assumptions"] if "90C" in a and "listed and identified" in a])
    def test_raceway_that_cannot_be_sized_fails_its_check(self):
        # 560 A on one set needs 1250 kcmil (590 A at 75C); the wire-area data stops at 1000 kcmil THHN
        r = size_feeder(voltage=480, noncontinuous_a=560)
        self.assertEqual(r["result"]["conductor"], "1250"); self.assertIsNone(r["result"]["raceway"])
        c = [x for x in r["checks"] if x["check"] == "Raceway fill"]; self.assertTrue(c); self.assertFalse(c[0]["pass"])
    def test_next_size_up_states_its_condition(self):
        # 10 AWG: 40 x 0.70 = 28 A on a 30 A device relies on 240.4(B), which is void for a multi-receptacle cord-and-plug branch circuit
        r = size_feeder(voltage=208, phases=1, noncontinuous_a=26, ccc=7, neutral=False)
        self.assertEqual((r["result"]["conductor"], r["result"]["ocpd_a"], r["result"]["ampacity"]["allowable"]), ("10", 30, 28.0))
        self.assertTrue([a for a in r["assumptions"] if "240.4(B)(1)" in a])
        self.assertFalse([a for a in size_feeder(voltage=480, continuous_a=320)["assumptions"] if "240.4(B)(1)" in a])   # 420 A conductor on 400 A: not relied on
    def test_no_correction_factor_is_said_plainly(self):
        with self.assertRaises(ValueError) as e: size_feeder(voltage=480, continuous_a=200, ambient_c=90)
        self.assertIn("correction factor", str(e.exception)); self.assertNotIn("increase sets", str(e.exception))

class WeakModelFindings(unittest.TestCase):
    """A Haiku run 'corrected' a schedule by requiring the derated ampacity to cover 125% of the continuous load. The output now says why it does not."""
    def test_derated_check_says_it_is_against_the_load(self):
        r = size_feeder(voltage=480, continuous_a=96, ccc=6, neutral=False)          # 1 AWG: 145 x 0.8 = 116 A >= 96 A load; 130 A (75C) >= 120 A design
        self.assertEqual((r["result"]["conductor"], r["result"]["ocpd_a"]), ("1", 125))
        c = [x for x in r["checks"] if x["check"].startswith("Corrected and adjusted ampacity")][0]
        self.assertIn("125%", c["note"]); self.assertIn("215.2(A)(1)", c["note"])
        a = [x for x in r["assumptions"] if "240.4(B)(1)" in x][0]; self.assertIn("96.0 A load", a)

if __name__ == "__main__": unittest.main()
