"""240.21(B)/(C) tap rules. Expected values worked by hand from data/2023/t310_16.csv.
Defaults: Cu THHN (90C), 75C terminations, 30C ambient (factor 1.00), 3 CCC, so ampacity = the 75C column
(90C value capped at 75C). 75C Cu: 8=50, 3=100, 2=115, 1=130, 2/0=175, 3/0=200, 4/0=230, 250=255, 350=310,
400=335, 500=380, 600=420. 75C Al: 10=30, 6=50, 4=65.
Run: python3 -m unittest discover -s tests -v"""
import json, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from neccore.taps import check_tap

B1 = dict(within_equipment=True, raceway_to_enclosure=True)
B2 = dict(single_ocpd=True, protected=True)
B4 = dict(high_bay_mfg=True, qualified_only=True, single_ocpd=True, protected=True, no_splices=True, no_penetrations=True)
OUT = dict(outside=True, protected=True, single_ocpd=True, ocpd_at_disconnect=True, disconnect_location=True)
C3 = dict(industrial_swgr=True, qualified_only=True, ocpds_grouped=True, protected=True)
XF = dict(primary_v=480, secondary_v=208)   # Vp/Vs = 2.30769

def rule(d, key): return d["result"]["rules"][key]
def chk(d, cite, key=None): return [c for c in d["checks"] if cite in c["citation"] and (key is None or c["rule"] == key)]

class FeederTaps(unittest.TestCase):
    def test_b1_ten_foot(self):
        # 1200 A feeder, 8 ft, load 90 A, 100 A terminating device, field installation leaving the enclosure:
        # floors 90, 100, 1200/10 = 120 -> 120 A. 2 AWG = 115 short, 1 AWG = 130.
        d = check_tap(rule="b1", feeder_ocpd=1200, length_ft=8, load_a=90, term_rating=100, field_installation=True, leaves_enclosure=True, **B1)
        r = rule(d, "b1"); self.assertEqual((r["status"], r["required_ampacity_a"], r["min_size"]), ("pass", 120.0, "1"))
        # not a field installation: the one-tenth floor does not apply -> 100 A -> 3 AWG (100)
        r = rule(check_tap(rule="b1", feeder_ocpd=1200, length_ft=8, load_a=90, term_rating=100, field_installation=False, **B1), "b1")
        self.assertEqual((r["status"], r["min_size"]), ("pass", "3"))
        # numeric fail: 2 AWG (115) < 120 on (B)(1)(4)
        d = check_tap(rule="b1", feeder_ocpd=1200, length_ft=8, load_a=90, term_rating=100, field_installation=True, leaves_enclosure=True, size="2", **B1)
        self.assertEqual(rule(d, "b1")["status"], "fail"); self.assertFalse(chk(d, "240.21(B)(1)(4)")[0]["pass"])
        # numeric fail: 12 ft > 10 ft
        d = check_tap(rule="b1", feeder_ocpd=1200, length_ft=12, load_a=90, term_rating=100, field_installation=False, **B1)
        self.assertEqual(rule(d, "b1")["failed"], ["Conductor length <= 10 ft"])
        # Exception to (1)b (listed equipment with sizing instructions): load 80 A only -> 4 AWG (85); without it, 100 A -> 3 AWG
        kw = dict(rule="b1", feeder_ocpd=1200, length_ft=8, load_a=80, term_rating=100, field_installation=False, **B1)
        self.assertEqual((rule(check_tap(mfr_instructions=True, **kw), "b1")["min_size"], rule(check_tap(**kw), "b1")["min_size"]), ("4", "3"))
    def test_b1_unstated_scope_is_conservative_and_incomplete(self):
        # leaves_enclosure not stated: the 1/10 floor is applied (min 1 AWG) and the rule cannot pass
        r = rule(check_tap(rule="b1", feeder_ocpd=1200, length_ft=8, load_a=90, term_rating=100, field_installation=True, **B1), "b1")
        self.assertEqual((r["status"], r["pass"], r["min_size"]), ("incomplete", False, "1"))
    def test_b2_twenty_five_foot(self):
        # 600 A feeder, 20 ft, 200 A terminating breaker: 600/3 = 200 and 200 -> 3/0 (200)
        r = rule(check_tap(rule="b2", feeder_ocpd=600, length_ft=20, term_rating=200, **B2), "b2")
        self.assertEqual((r["status"], r["required_ampacity_a"], r["min_size"]), ("pass", 200.0, "3/0"))
    def test_b2_no_next_size_up(self):
        # 4/0 = 230 A ending in a 250 A breaker. 1/3 rule passes (230 >= 200). Under 240.4(B) 250 A would be the next
        # standard size above 230, but 240.21(B) forbids 240.4(B) for taps: 230 < 250 fails. Minimum is 250 kcmil (255).
        d = check_tap(rule="b2", feeder_ocpd=600, length_ft=20, term_rating=250, size="4/0", **B2); r = rule(d, "b2")
        self.assertEqual((r["status"], r["min_size"]), ("fail", "250"))
        self.assertTrue(chk(d, "240.21(B)(2)(1)")[0]["pass"]); self.assertFalse(chk(d, "240.21(B)(2)(2); 240.21(B)")[0]["pass"])
    def test_b2_unstated_condition(self):
        r = rule(check_tap(rule="b2", feeder_ocpd=600, length_ft=20, term_rating=200, single_ocpd=True), "b2")
        self.assertEqual(r["status"], "incomplete"); self.assertEqual(len(r["unstated"]), 1)
    def test_b3_transformer_tap(self):
        # 150 A feeder, 480 -> 208 V, 20 ft primary + secondary, 110 A secondary breaker.
        # primary >= 150/3 = 50 -> 8 AWG (50). secondary >= 2.30769 * 50 = 115.38 and >= 110 -> 2 AWG (115) is short, 1 AWG (130).
        d = check_tap(rule="b3", feeder_ocpd=150, length_ft=20, term_rating=110, **XF, **B2); r = rule(d, "b3")
        self.assertEqual((r["status"], r["primary_min_size"], r["required_ampacity_a"], r["min_size"]), ("pass", "8", 115.38, "1"))
        # numeric fail on the voltage-ratio condition: 2 AWG secondary
        d = check_tap(rule="b3", feeder_ocpd=150, length_ft=20, term_rating=110, size="2", **XF, **B2)
        self.assertEqual(rule(d, "b3")["status"], "fail"); self.assertFalse(chk(d, "240.21(B)(3)(2)")[0]["pass"])
    def test_b4_high_bay(self):
        # 600 A feeder, 100 ft total (limit is "not over 100"), 25 ft horizontal, walls 40 ft, tap at 32 ft, 200 A breaker -> 3/0
        r = rule(check_tap(rule="b4", feeder_ocpd=600, length_ft=100, horizontal_ft=25, wall_height_ft=40, tap_height_ft=32, term_rating=200, **B4), "b4")
        self.assertEqual((r["status"], r["min_size"]), ("pass", "3/0"))
        # Al: 90 A feeder, 30 A breaker -> ampacity floor 30 A (10 AWG Al = 30) but (B)(4)(7) sets 4 AWG Al minimum.
        # proposed 6 AWG Al (50 A) passes ampacity and fails the size floor.
        d = check_tap(rule="b4", feeder_ocpd=90, length_ft=60, horizontal_ft=10, wall_height_ft=40, tap_height_ft=32, term_rating=30, material="al", size="6", **B4)
        r = rule(d, "b4"); self.assertEqual((r["status"], r["min_size"]), ("fail", "4"))
        self.assertEqual(r["failed"], ["Tap conductor 6 AWG Cu or 4 AWG Al or larger"])
    def test_b5_outside_unlimited(self):
        # 2000 A feeder, 500 ft outside, 400 A breaker. No length or feeder-fraction limit: need 400 -> 600 kcmil (420).
        d = check_tap(rule="b5", feeder_ocpd=2000, length_ft=500, term_rating=400, **OUT); r = rule(d, "b5")
        self.assertEqual((r["status"], r["min_size"]), ("pass", "600"))
        self.assertFalse(any("ft" in c["check"] or "1/3" in c["check"] for c in d["checks"]))
        # 500 kcmil (380) < 400 fails (240.4(B) would have allowed 400 A; not permitted for taps)
        self.assertEqual(rule(check_tap(rule="b5", feeder_ocpd=2000, term_rating=400, size="500", **OUT), "b5")["status"], "fail")

class SecondaryConductors(unittest.TestCase):
    def test_c1_primary_protection(self):
        # 1-phase 480 -> 240 V 2-wire, 50 A primary OCPD: ampacity >= 50 * 480/240 = 100 -> 3 AWG (100 * 240/480 = 50 >= 50)
        kw = dict(rule="c1", primary_ocpd=50, primary_v=480, secondary_v=240, primary_ocpd_450_3=True)
        r = rule(check_tap(secondary_config="1ph-2w", **kw), "c1"); self.assertEqual((r["status"], r["required_ampacity_a"], r["min_size"]), ("pass", 100.0, "3"))
        # numeric fail: 4 AWG (85 * 0.5 = 42.5 < 50)
        self.assertEqual(rule(check_tap(secondary_config="1ph-2w", size="4", **kw), "c1")["status"], "fail")
        # delta-wye or any other secondary is not protected by the primary device
        self.assertEqual(rule(check_tap(secondary_config="other", **kw), "c1")["failed"], ["Secondary is single-phase 2-wire or three-phase delta-delta 3-wire"])
    def test_c2_ten_foot_secondary(self):
        # 480 -> 208 V, 125 A primary, 8 ft, load 150 A, 200 A main: floors 150, 200, 2.30769 * 12.5 = 28.85 -> 3/0 (200)
        kw = dict(rule="c2", primary_ocpd=125, load_a=150, term_rating=200, field_installation=True, leaves_enclosure=True, **XF, **B1)
        d = check_tap(length_ft=8, **kw); r = rule(d, "c2")
        self.assertEqual((r["status"], r["min_size"]), ("pass", "3/0")); self.assertAlmostEqual(chk(d, "240.21(C)(2)(4)")[0]["limit"], 28.85, places=2)
        self.assertEqual(rule(check_tap(length_ft=12, **kw), "c2")["failed"], ["Conductor length <= 10 ft"])
    def test_c3_industrial(self):
        # 112.5 kVA 3-phase 208 V: 112500 / (208 * 1.73205) = 312.27 A; sum of grouped OCPDs 300 A.
        # 350 kcmil (310) is 2.27 A short -> 400 kcmil (335)
        kw = dict(rule="c3", xfmr_kva=112.5, sum_ocpd=300, length_ft=20, **XF, **C3)
        r = rule(check_tap(**kw), "c3"); self.assertEqual((r["status"], r["required_ampacity_a"], r["min_size"]), ("pass", 312.27, "400"))
        self.assertEqual(rule(check_tap(size="350", **kw), "c3")["failed"], ["Ampacity >= transformer secondary current rating"])
    def test_c4_outside(self):
        # 200 A breaker -> 3/0 (200); 2/0 (175) fails
        self.assertEqual(rule(check_tap(rule="c4", term_rating=200, **XF, **OUT), "c4")["min_size"], "3/0")
        self.assertEqual(rule(check_tap(rule="c4", term_rating=200, size="2/0", **XF, **OUT), "c4")["status"], "fail")
    def test_c5_follows_b3(self):
        r = rule(check_tap(rule="c5", feeder_ocpd=150, length_ft=20, term_rating=110, **XF, **B2), "c5")
        self.assertEqual((r["same_as"], r["status"], r["min_size"], r["primary_min_size"]), ("b3", "pass", "1", "8"))
    def test_c6_twenty_five_foot_secondary(self):
        # 480 -> 208 V, 125 A primary, 20 ft, 225 A breaker: 2.30769 * 125/3 = 96.15 and 225 -> 4/0 (230)
        r = rule(check_tap(rule="c6", primary_ocpd=125, length_ft=20, term_rating=225, **XF, **B2), "c6")
        self.assertEqual((r["status"], r["min_size"]), ("pass", "4/0"))
        # 350 A primary: 2.30769 * 350/3 = 269.23 > 250 kcmil (255) -> fails on the ratio condition; 250 A breaker <= 255 passes
        d = check_tap(rule="c6", primary_ocpd=350, length_ft=20, term_rating=250, size="250", **XF, **B2)
        self.assertEqual(rule(d, "c6")["failed"], ["Ampacity >= (Vp/Vs) x 1/3 of primary OCPD rating"])
        self.assertAlmostEqual(chk(d, "240.21(C)(6)(1)")[0]["limit"], 269.23, places=2)

class Auto(unittest.TestCase):
    def test_auto_feeder(self):
        # 20 ft: (B)(1) fails on length, (B)(2) passes, (B)(4) not a high bay, (B)(5) not outside
        d = check_tap(feeder_ocpd=600, length_ft=20, load_a=150, term_rating=200, outside=False, high_bay_mfg=False,
                      field_installation=True, leaves_enclosure=True, **B1, **B2)
        r = d["result"]; self.assertEqual((r["satisfied"], sorted(r["failed"])), (["b2"], ["b1", "b4", "b5"]))
        self.assertIn("c6", r["not_evaluated"])
    def test_auto_transformer(self):
        # delta-wye secondary 8 ft: (C)(2) and (C)(6) pass; (C)(1) wrong configuration; (C)(3) not industrial; (C)(4) not outside
        d = check_tap(primary_ocpd=125, length_ft=8, load_a=150, term_rating=200, secondary_config="other", field_installation=True,
                      leaves_enclosure=True, industrial_swgr=False, outside=False, **XF, **B1, **B2)
        r = d["result"]; self.assertEqual((r["satisfied"], r["failed"]), (["c2", "c6"], ["c1", "c3", "c4"]))
        self.assertEqual(set(r["not_evaluated"]) >= {"b3", "c5"}, True)
        # with the feeder OCPD the primary is a feeder tap: (B)(3) and (C)(5) are evaluated too
        d = check_tap(feeder_ocpd=150, primary_ocpd=125, length_ft=8, term_rating=110, **XF, **B2)
        self.assertEqual((rule(d, "b3")["status"], rule(d, "c5")["status"]), ("pass", "pass"))
    def test_every_check_cited_and_nothing_unstated_passes(self):
        d = check_tap(feeder_ocpd=600, length_ft=20, term_rating=200)
        for c in d["checks"]:
            self.assertTrue(c["citation"].startswith("240.21("), c)
            if c["value"] is None: self.assertFalse(c["pass"], c)
        self.assertEqual(d["result"]["satisfied"], [])
        self.assertTrue(any("110.14(C)(1)(a)" in a for a in check_tap(rule="c1", primary_ocpd=50, primary_v=480, secondary_v=240)["assumptions"]))
    def test_cli(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "nec.py"), "--json", "tap", "--rule", "b2", "--feeder-ocpd", "600", "--length", "20",
                              "--term-rating", "200", "--single-ocpd", "yes", "--protected", "yes"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out)["result"]["rules"]["b2"]["min_size"], "3/0")

class ReviewFindings(unittest.TestCase):
    def test_negative_inputs_are_rejected(self):
        with self.assertRaises(ValueError): check_tap(rule="b1", feeder_ocpd=100, length_ft=-5, load_a=10, term_rating=20)
        with self.assertRaises(ValueError): check_tap(rule="b2", feeder_ocpd=-600, length_ft=20, term_rating=20)

class WeakModelFindings(unittest.TestCase):
    """A Haiku run answered --within-equipment no because the tap leaves the switchboard it is made in, which is a different condition."""
    def test_within_equipment_wording_says_which_equipment(self):
        from neccore.taps import COND
        self.assertIn("load end", COND["within_equipment"]); self.assertIn("--leaves-enclosure", COND["within_equipment"])
    def test_flag_name_does_not_read_as_stays_inside_the_switchboard(self):
        """A later Haiku run still answered --within-equipment no for a tap that leaves the switchboard: the flag name itself reads that way."""
        nec = [sys.executable, os.path.join(HERE, "..", "scripts", "nec.py")]
        h = subprocess.run(nec + ["tap", "--help"], capture_output=True, text=True).stdout
        self.assertIn("--ends-at-supplied-equipment", h); self.assertNotIn("--within-equipment", h)
        base = ["--json", "tap", "--rule", "b1", "--feeder-ocpd", "1200", "--length", "8", "--term-rating", "100", "--raceway-to-enclosure", "yes", "--field-installation", "yes", "--leaves-enclosure", "yes"]
        new = json.loads(subprocess.run(nec + base + ["--ends-at-supplied-equipment", "yes"], capture_output=True, text=True).stdout)
        old = json.loads(subprocess.run(nec + base + ["--within-equipment", "yes"], capture_output=True, text=True).stdout)   # the old name still works
        self.assertEqual(new["result"], old["result"]); self.assertTrue(any(c["citation"] == "240.21(B)(1)(2)" and c["pass"] for c in new["checks"]))
        miss = subprocess.run(nec + base, capture_output=True, text=True).stdout
        self.assertIn("--ends-at-supplied-equipment", miss); self.assertNotIn("--within-equipment", miss)

if __name__ == "__main__": unittest.main()
