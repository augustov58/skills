"""Golden cases. Annex D line numbers refer to the corrected NEC 2023 transcript. Needs LibreOffice."""
import os, shutil, subprocess, sys, tempfile, unittest
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"); sys.path.insert(0, S)
import generate_load_calc as g, necdata
def run(**d):
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "x.xlsx"); at, _ = g.build(d, out); assert g.recalc(out), "LibreOffice needed"; return g.results(out, at)
class T(unittest.TestCase):
    def test_annex_d3_store(self):      # line 45827: 28,520 VA calculated; 30,320 VA = 126 A; 150 A device
        r = run(voltage=240, phases=1, lighting=[dict(area="Store", occupancy="Retail", sqft=4800, actual_va=7000)], receptacles=[dict(desc="Duplex", outlets=80)],
                other=[dict(desc="Show window", kind="Show window", qty=30), dict(desc="Sign", kind="Sign")])
        L = r["loads_va"]; self.assertEqual((L["General lighting"]["calculated"], L["Receptacles"]["calculated"], L["TOTAL"]["calculated"], L["TOTAL"]["sizing"]), (9120, 12200, 28520, 30320))
        self.assertEqual((round(r["sizing_a"]), r["next_standard_a"], r["status"]), (126, 150, "OK"))
    def test_annex_d3a_motors(self):    # line 45923: 5 hp and 1.5 hp at 460 V on 480 V: 7.6 A, 3 A; motor subtotal printed 10,400 (3 significant figures)
        r = run(mechanical=[dict(tag="C", size=5, unit="HP"), dict(tag="G", size=1.5, unit="HP")])["loads_va"]["Mechanical"]
        self.assertAlmostEqual(r["calculated"], 480 * 3**.5 * (7.6 * 1.25 + 3.0), delta=1); self.assertEqual(round(r["calculated"], -2), 10400)
    def test_d3a_continuous_kw(self):   # dryers 3 x 15 kW continuous: 45,000 VA, 56,250 at 125%
        r = run(mechanical=[dict(tag="D", size=15, unit="kW", qty=3, continuous=True)])["loads_va"]["Mechanical"]; self.assertEqual((r["calculated"], r["sizing"]), (45000, 56250))
    def test_warehouse_and_hotel_demand(self):  # 20,000 x 1.2 = 24,000 -> 12,500 + 5,750; 100,000 x 1.7 = 170,000 -> 12,000 + 40,000 + 24,500; ballroom 1,700 at 100%
        r = run(lighting=[dict(area="W", occupancy="Warehouse", sqft=20000)]); self.assertEqual(r["loads_va"]["General lighting"]["calculated"], 18250)
        h = "Hotel or motel, or apartment house without provisions for cooking by tenants"
        r = run(lighting=[dict(area="H", occupancy=h, sqft=100000), dict(area="Ballroom", occupancy=h, sqft=1000, demand=False)]); self.assertEqual(r["loads_va"]["General lighting"]["calculated"], 78200)
    def test_actual_lighting_governs(self):     # 10,000 x 1.25 = 12,500 > 5,000 x 1.3 = 6,500
        self.assertEqual(run(lighting=[dict(area="O", occupancy="Office", sqft=5000, actual_va=10000)])["loads_va"]["General lighting"]["calculated"], 12500)
    def test_office_receptacle_minimum(self):   # 20 outlets = 3,600 < 10,000 ft2 x 1; 100 outlets = 18,000 -> 14,000 > 10,000
        for n, v in ((20, 10000), (100, 14000)):
            self.assertEqual(run(lighting=[dict(area="O", occupancy="Office", sqft=10000)], receptacles=[dict(desc="R", office=True, outlets=n)])["loads_va"]["Receptacles"]["calculated"], v)
    def test_multioutlet_track_evse(self):      # 12 ft: 3 units or 12 units; 5 ft track: 3 x 150; 5 kVA EVSE -> 7,200, x 1.25 = 9,000
        r = run(receptacles=[dict(desc="A", assembly_ft=12), dict(desc="B", assembly_ft=12, simultaneous=True)], other=[dict(desc="T", kind="Track", qty=5)], evse=[dict(desc="E", va=5000)])["loads_va"]
        self.assertEqual((r["Receptacles"]["connected"], r["Signs, windows, track, other"]["connected"], r["EV charging"]["calculated"], r["EV charging"]["sizing"]), (2700, 450, 7200, 9000))
    def test_kitchen(self):             # 3 units at 90%: 9,300 -> 8,370; 6 units, two large: 65% of 24,000 = 15,600 < 20,000 (two largest)
        self.assertEqual(run(kitchen=[dict(desc="a", va=v) for v in (1800, 6000, 1500)])["loads_va"]["Kitchen"]["calculated"], 8370)
        self.assertEqual(run(kitchen=[dict(desc="a", va=10000, qty=2), dict(desc="b", va=1000, qty=4)])["loads_va"]["Kitchen"]["calculated"], 20000)
    def test_noncoincident_and_largest_motor(self):  # heater not counted; 40 A compressor is the highest rated motor
        r = run(mechanical=[dict(tag="M", size=15, unit="HP"), dict(tag="C", size=40, unit="A"), dict(tag="H", size=20, unit="kW", counted=False)])["loads_va"]["Mechanical"]
        self.assertAlmostEqual(r["calculated"], 480 * 3**.5 * (21 + 40 * 1.25), delta=1)
    def test_bad_input_is_flagged_not_dropped(self):
        for d in (dict(mechanical=[dict(tag="M", size=12, unit="HP")]), dict(mechanical=[dict(tag="M", size=None, unit="HP")]), dict(mechanical=[dict(tag="M", size=500, unit="HP", voltage=208)]), dict(lighting=[dict(area="L", occupancy="Corridor", sqft=100)]), dict(other=[dict(desc="Pump")])):
            r = run(**d); self.assertEqual(r["check_rows"], 1, d); self.assertTrue(r["status"].startswith("INCOMPLETE"), d)
    def test_lighting_table_columns_agree(self):   # VA/ft2 x 10.7639, rounded, is the printed VA/m2
        rows = necdata.load()[0].rows("220.42(A)"); self.assertEqual(len(rows), 29)
        for r in rows: self.assertEqual(round(float(r["va_ft2"]) * 10.7639), int(r["va_m2"]), r["occupancy"])
    def test_data_matches_raw_reading(self):
        import csv; D = os.path.join(S, "..", "data", "2023"); V = os.path.join(S, "..", "verification")
        for f in ("t220_42_a.csv", "t220_45.csv", "t220_47.csv", "t220_56.csv"):
            a, b = (list(csv.DictReader(open(os.path.join(d, f), encoding="utf-8"))) for d in (D, V)); k = "va_ft2" if "42" in f else "pct"
            self.assertEqual([r[k] for r in a], [r[k] for r in b], f)
    def test_empty(self): self.assertEqual(run()["status"], "NO LOADS ENTERED")
    def test_refuses_without_nec_core(self):
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(S, os.path.join(t, "scripts"), ignore=shutil.ignore_patterns("__pycache__")); env = {**os.environ, "HOME": t}; env.pop("NEC_CORE", None)
            p = subprocess.run([sys.executable, "-c", "import necdata; necdata.candidates=lambda: iter(()); necdata.load()"], cwd=os.path.join(t, "scripts"), env=env, capture_output=True, text=True)
            self.assertIn("nec-core was not found", p.stderr); self.assertNotEqual(p.returncode, 0)
if __name__ == "__main__": unittest.main()
