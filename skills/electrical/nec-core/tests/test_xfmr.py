"""Transformer overcurrent protection, 450.3(A)/(B). Expected values worked by hand from the table cells as read on scan
pages 376 and 377 (verification/scan_blind_2023/xfmr_r1) and Table 240.6(A); arithmetic in the comments.
Rated current I = kVA x 1000 / (sqrt(3) x V) three-phase, kVA x 1000 / V single-phase."""
import csv, os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore import Tables
from neccore.xfmr import transformer_protection as tp
HERE = os.path.dirname(os.path.abspath(__file__))

def sides(d): r = d["result"]; return r["primary"], r["secondary"]

class Data(unittest.TestCase):
    def test_tables_equal_raw_transcription(self):
        # every percentage and note mark in data/2023 is the r1 scan reading, cell for cell
        t = Tables(2023); raw = os.path.join(HERE, "..", "verification", "scan_blind_2023", "xfmr_r1")
        def cells(name):
            with open(os.path.join(raw, name)) as f: rows = list(csv.reader(f))[1:]
            out = []
            for r in rows:
                for c in r:
                    m = re.fullmatch(r"(\d+)%(?:\^(\d))?", c)
                    if m: out.append((m.group(1), m.group(2) or ""))
                    elif c == "Not required": out.append(("not_required", ""))
            return out
        for tab, name, cols in (("450.3(A)", "x_450_3_a.csv", ("pri_cb", "pri_fuse", "sec_hv_cb", "sec_hv_fuse", "sec_lv")),
                                ("450.3(B)", "x_450_3_b.csv", ("pri_ge9", "pri_lt9", "pri_lt2", "sec_ge9", "sec_lt9"))):
            data = [(r[c], r[c + "_note"]) for r in t.rows(tab) for c in cols]
            self.assertEqual(data, cells(name), tab)
        self.assertEqual((len(t.rows("450.3(A)")), len(t.rows("450.3(B)"))), (5, 2))

class LowVoltage(unittest.TestCase):
    def test_75kva_primary_only(self):
        # I_p = 75000/(1.732*480) = 90.211 A (>= 9 A column). 125% -> 112.76 A, Note 1 -> next standard 125 A. Secondary not required.
        p, s = sides(tp(kva=75, primary_v=480, secondary_v=208, scheme="primary"))
        self.assertEqual((p["pct"], p["limit_a"], p["max_device_a"], s["required"]), (125.0, 112.76, 125, False))
        self.assertIn("Note 1", p["max_device_basis"])
    def test_75kva_primary_and_secondary(self):
        # primary 250% x 90.211 = 225.53 A, no note on the cell -> largest standard not above = 225 A
        # secondary I = 75000/(1.732*208) = 208.18 A; 125% -> 260.22 A, Note 1 -> 300 A
        p, s = sides(tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary"))
        self.assertEqual((p["pct"], p["limit_a"], p["max_device_a"]), (250.0, 225.53, 225))
        self.assertEqual((s["pct"], s["limit_a"], s["max_device_a"]), (125.0, 260.22, 300))
        self.assertTrue(any("Note 3" in x for x in p["permits"])); self.assertTrue(any("Note 2" in x for x in s["permits"]))
    def test_500kva_both_schemes(self):
        # I_p = 601.41 A, I_s = 1387.86 A
        # primary only: 125% -> 751.76 A, Note 1 -> 800 A
        p, s = sides(tp(kva=500, primary_v=480, secondary_v=208, scheme="primary", device="fuse"))
        self.assertEqual((p["limit_a"], p["max_device_a"], s["required"]), (751.76, 800, False))
        # primary and secondary: primary 250% -> 1503.52 A -> round down to 1200 A (1600 exceeds); secondary 125% -> 1734.83 A, Note 1 -> 2000 A
        p, s = sides(tp(kva=500, primary_v=480, secondary_v=208, scheme="primary_secondary"))
        self.assertEqual((p["limit_a"], p["max_device_a"], s["limit_a"], s["max_device_a"]), (1503.52, 1200, 1734.83, 2000))
    def test_note3_thermal_overload(self):
        # Note 3, Z 4.5% (not more than 6%): 6 x 90.211 = 541.27 A -> no Note 1 -> 500 A. Z 8%: 4 x 90.211 = 360.84 -> 350 A
        p, _ = sides(tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", thermal_overload=True, impedance_pct=4.5))
        self.assertEqual((p["pct"], p["limit_a"], p["max_device_a"]), (600.0, 541.27, 500))
        p, _ = sides(tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", thermal_overload=True, impedance_pct=8))
        self.assertEqual((p["pct"], p["max_device_a"]), (400.0, 350))
        d = tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", thermal_overload=True, impedance_pct=12)
        self.assertEqual(sides(d)[0]["pct"], 250.0); self.assertTrue(any("up to 10%" in w for w in d["warnings"]))
    def test_adjustable_breaker_gets_no_round_up(self):
        # Table 450.3(B) Note 1 covers fuses and nonadjustable breakers only: setting stays at 260.22 A
        _, s = sides(tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", device="adjustable_breaker"))
        self.assertEqual(s["max_device_a"], 260.22)

class SmallTransformer(unittest.TestCase):
    def test_under_9_amperes(self):
        # 3 kVA 1-ph 480 V: I_p = 6.25 A (< 9 A column) 167% -> 10.44 A, no note -> 10 A breaker
        p, _ = sides(tp(kva=3, phases=1, primary_v=480, secondary_v=240, scheme="primary"))
        self.assertEqual((p["column"], p["pct"], p["limit_a"], p["max_device_a"]), ("Primary Protection, Currents Less Than 9 Amperes", 167.0, 10.44, 10))
        # 1 kVA 1-ph 480 V: I_p = 2.083 A; 167% -> 3.48 A. Fuse: 3 A (240.6(A) text adds 1, 3, 6, 601). Breaker: nothing in Table 240.6(A) fits.
        p, _ = sides(tp(kva=1, phases=1, primary_v=480, secondary_v=120, scheme="primary", device="fuse"))
        self.assertEqual((p["limit_a"], p["max_device_a"]), (3.48, 3))
        d = tp(kva=1, phases=1, primary_v=480, secondary_v=120, scheme="primary", device="breaker")
        self.assertIsNone(sides(d)[0]["max_device_a"]); self.assertFalse(d["checks"][0]["pass"])
    def test_under_2_amperes(self):
        # 0.5 kVA 1-ph 480 V: I_p = 1.042 A -> 'Less Than 2 Amperes' column. Primary only 300% -> 3.125 A -> 3 A fuse
        p, _ = sides(tp(kva=0.5, phases=1, primary_v=480, secondary_v=120, scheme="primary", device="fuse"))
        self.assertEqual((p["pct"], p["limit_a"], p["max_device_a"]), (300.0, 3.12, 3))
        # with secondary: primary 250% -> 2.60 A -> 1 A fuse; I_s = 4.167 A (< 9) 167% -> 6.96 A -> 6 A fuse
        p, s = sides(tp(kva=0.5, phases=1, primary_v=480, secondary_v=120, scheme="primary_secondary", device="fuse"))
        self.assertEqual((p["limit_a"], p["max_device_a"], s["pct"], s["limit_a"], s["max_device_a"]), (2.6, 1, 167.0, 6.96, 6))

class MediumVoltage(unittest.TestCase):
    # 1500 kVA 13.8 kV - 480Y/277 V, Z 5.75%: I_p = 1500000/(1.732*13800) = 62.756 A, I_s = 1804.22 A
    K = dict(kva=1500, primary_v=13800, secondary_v=480, impedance_pct=5.75)
    def test_any_location(self):
        # row Any location / Not more than 6%: primary CB 600% -> 376.53 A, Note 1(2) (commercially available, not in data) -> None
        # primary fuse 300% -> 188.27 A; secondary 1000 V or less 125% -> 2255.27 A, Note 1(1) -> 2500 A
        p, s = sides(tp(scheme="primary_secondary", **self.K))
        self.assertEqual((p["pct"], p["limit_a"], p["max_device_a"]), (600.0, 376.53, None))
        self.assertEqual((s["pct"], s["limit_a"], s["max_device_a"]), (125.0, 2255.27, 2500))
        p, _ = sides(tp(scheme="primary_secondary", device="fuse", **self.K)); self.assertEqual((p["pct"], p["limit_a"]), (300.0, 188.27))
        # Z 8%: CB 400% -> 251.02 A
        self.assertEqual(sides(tp(scheme="primary_secondary", **dict(self.K, impedance_pct=8)))[0]["limit_a"], 251.02)
        # primary-only is not offered in any location: the check fails and the secondary maximum is still reported
        d = tp(scheme="primary", **self.K)
        self.assertFalse(next(c for c in d["checks"] if c["check"] == "Primary-only protection permitted")["pass"]); self.assertTrue(sides(d)[1]["required"])
    def test_supervised_primary_and_secondary(self):
        # row Supervised / Not more than 6%: primary CB 600% (no Note 1) -> 376.53 A; secondary 250% x 1804.22 = 4510.55 A, no Note 1 -> 4000 A
        p, s = sides(tp(scheme="primary_secondary", supervised=True, **self.K))
        self.assertEqual((p["max_device_a"], s["pct"], s["limit_a"], s["max_device_a"], s["omission_permitted"]), (376.53, 250.0, 4510.55, 4000, False))
        _, s = sides(tp(scheme="primary_secondary", supervised=True, thermal_overload=True, **self.K))
        self.assertTrue(s["omission_permitted"])   # Note 5
    def test_supervised_primary_only(self):
        # row Supervised / Any: CB 300% -> 188.27 A, fuse 250% -> 156.89 A, secondary Not required; impedance not needed
        p, s = sides(tp(kva=1500, primary_v=13800, secondary_v=480, scheme="primary", supervised=True))
        self.assertEqual((p["pct"], p["limit_a"], s["required"]), (300.0, 188.27, False))
        p, _ = sides(tp(kva=1500, primary_v=13800, secondary_v=480, scheme="primary", supervised=True, device="fuse"))
        self.assertEqual((p["pct"], p["limit_a"]), (250.0, 156.89))
    def test_mv_secondary_and_electronic_fuse(self):
        # 5000 kVA 34.5 kV - 13.8 kV, Z 7%, any location: I_p = 83.674 A, I_s = 209.185 A
        # primary CB 400% -> 334.70 A; secondary over 1000 V CB 250% -> 522.96 A, fuse 225% -> 470.67 A
        p, s = sides(tp(kva=5000, primary_v=34500, secondary_v=13800, impedance_pct=7, scheme="primary_secondary"))
        self.assertEqual((p["limit_a"], s["pct"], s["limit_a"]), (334.7, 250.0, 522.96)); self.assertIn("470.67 A", s["permits"][0])
        _, s = sides(tp(kva=5000, primary_v=34500, secondary_v=13800, impedance_pct=7, scheme="primary_secondary", sec_device="fuse"))
        self.assertEqual((s["pct"], s["limit_a"]), (225.0, 470.67))
        p, _ = sides(tp(kva=5000, primary_v=34500, secondary_v=13800, impedance_pct=7, scheme="primary_secondary", device="electronic_fuse"))
        self.assertEqual(p["pct"], 400.0); self.assertIn("Note 4", p["pct_why"])   # breaker column
    def test_out_of_table(self):
        with self.assertRaises(ValueError): tp(scheme="primary_secondary", **dict(self.K, impedance_pct=11))   # no row over 10%
        with self.assertRaises(ValueError): tp(kva=1500, primary_v=13800, secondary_v=480, scheme="primary_secondary")   # impedance needed
        with self.assertRaises(ValueError): tp(kva=75, primary_v=480, secondary_v=208, scheme="primary", device="electronic_fuse")

class ReviewFindings(unittest.TestCase):
    """Defects found by the independent review, 2026-12-12."""
    def test_supervised_primary_only_with_thermal_overload_uses_the_impedance_row(self):
        # 500 kVA, 4160 V: I = 500000 / (sqrt(3) x 4160) = 69.39 A. Supervised, 5% Z: primary breaker 600% = 416.36 A,
        # secondary may be omitted under Note 5 when thermal overload protection is asserted.
        d = tp(kva=500, primary_v=4160, secondary_v=480, scheme="primary", impedance_pct=5, supervised=True, thermal_overload=True)
        pri, sec = sides(d)
        self.assertEqual(d["result"]["row"], "Supervised locations only / Not more than 6%")
        self.assertEqual((pri["pct"], pri["limit_a"]), (600.0, 416.36)); self.assertTrue(sec["omission_permitted"])
        self.assertFalse([c for c in d["checks"] if c["check"] == "Primary-only protection permitted" and not c["pass"]])
        self.assertFalse([w for w in d["warnings"] if "no effect" in w])
        # without the thermal overload assertion the 'Any' row (300%) still applies
        self.assertEqual(sides(tp(kva=500, primary_v=4160, secondary_v=480, scheme="primary", impedance_pct=5, supervised=True))[0]["pct"], 300.0)
    def test_note_cited_when_a_note_sets_the_percentage(self):
        d = tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", thermal_overload=True, impedance_pct=4.5)
        self.assertIn("Table 450.3(B) Note 3", d["checks"][0]["citation"])           # 600% comes from Note 3, not the 250% cell
        d = tp(kva=1500, primary_v=13800, secondary_v=480, scheme="primary_secondary", impedance_pct=5.75, device="electronic_fuse")
        self.assertIn("Table 450.3(A) Note 4", d["checks"][0]["citation"])           # a fuse on the breaker column only because of Note 4
    def test_no_rating_found_is_not_a_pass(self):
        d = tp(kva=1500, primary_v=13800, secondary_v=480, scheme="primary_secondary", impedance_pct=6)
        c = d["checks"][0]; self.assertIsNone(c["value"]); self.assertFalse(c["pass"])
    def test_impedance_must_be_positive(self):
        for z in (0, -3):
            with self.assertRaises(ValueError): tp(kva=75, primary_v=480, secondary_v=208, scheme="primary_secondary", thermal_overload=True, impedance_pct=z)

if __name__ == "__main__": unittest.main()
