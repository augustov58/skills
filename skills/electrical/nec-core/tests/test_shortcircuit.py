"""Hand-worked fault current cases. Arithmetic in the comments, from the inputs and Chapter 9 Table 9 rows
(ohms to neutral per 1000 ft): 500 Cu steel R 0.029 X 0.048; 600 Cu PVC R 0.023 X 0.039; 4/0 Al steel R 0.10 X 0.051;
2/0 Cu PVC R 0.10 X 0.043; 250 Cu PVC R 0.052 X 0.041. sqrt3 = 1.7320508. These prove the arithmetic and the base
conversions; they do not prove the Table 9 data (that is the engineer's sign-off)."""
import json, math, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from neccore.shortcircuit import fault_current

XF = dict(xfmr_kva=1500, xfmr_pri_v=12470, xfmr_sec_v=480, xfmr_pct_z=5.75)
R500 = {"size": "500", "material": "cu", "conduit": "EMT", "sets": 5, "length_ft": 50}
def nodes(d): return {n["node"]: n for n in d["result"]["nodes"]}

class Fault(unittest.TestCase):
    def test_infinite_bus_transformer_only(self):
        # Zbase = 0.48^2 kV / 1.5 MVA = 0.1536 ohm; Zt = 0.0575 x 0.1536 = 0.008832 ohm (pure X: no X/R given)
        # I = 480 / (sqrt3 x 0.008832) = 31377.7 A; same as FLA / Z = 1804.22 / 0.0575
        d = fault_current(infinite_bus=True, **XF); n = nodes(d)
        self.assertEqual(list(n), ["xfmr_sec"])
        self.assertAlmostEqual(n["xfmr_sec"]["z_ohm"], 0.008832, places=7)
        self.assertAlmostEqual(n["xfmr_sec"]["i_sym_a"], 31377.7, delta=0.1)
        self.assertEqual(n["xfmr_sec"]["pure_reactance_default_effect"]["transformer"], "no effect: it is the only impedance in the path")
        self.assertTrue(any("infinite bus" in a and "Overstates" in a for a in d["assumptions"]))

    def test_utility_limited_transformer(self):
        # Zs = 0.48^2 / 500 MVA = 0.0004608 ohm, pure X (no source X/R).  Xfmr X/R 6: Rt = 0.008832 / sqrt37 = 0.00145197, Xt = 6 Rt = 0.00871183
        # R = 0.00145197, X = 0.00871183 + 0.0004608 = 0.00917263, |Z| = 0.00928684 -> I = 277.128 / 0.00928684 = 29841.0 A
        # source node: 500e6 / (sqrt3 x 12470) = 23149.6 A on Zs = 12470^2 / 500e6 = 0.3110018 ohm
        d = fault_current(source_mva=500, xfmr_xr=6, **XF); n = nodes(d)
        self.assertAlmostEqual(n["source"]["i_sym_a"], 23149.6, delta=0.1); self.assertAlmostEqual(n["source"]["z_ohm"], 0.3110018, places=6)
        self.assertAlmostEqual(n["xfmr_sec"]["r_ohm"], 0.0014520, places=7); self.assertAlmostEqual(n["xfmr_sec"]["x_ohm"], 0.0091726, places=7)
        self.assertAlmostEqual(n["xfmr_sec"]["i_sym_a"], 29841.0, delta=0.1)
        self.assertEqual(n["xfmr_sec"]["contributions_ohm"]["utility"], [0.0, 0.0004608])   # referred by (480/12470)^2
        # the same source given as kA at 12.47 kV gives the same answer
        same = fault_current(source_ka=500e6 / (math.sqrt(3) * 12470) / 1000, xfmr_xr=6, **XF)
        self.assertAlmostEqual(nodes(same)["xfmr_sec"]["i_sym_a"], 29841.0, delta=0.1)
        # pure-X source against a transformer at atan(6): default overstates iff true X/R >= tan(2 atan6 - 90) = (36 - 1) / 12 = 2.917
        self.assertEqual(n["xfmr_sec"]["pure_reactance_default_effect"]["utility"], "overstates fault current if the true X/R >= 2.92, understates it if lower")
        # with both defaulted each sees the other as pure X: magnitudes add, so it understates
        both = nodes(fault_current(source_mva=500, **XF))["xfmr_sec"]["pure_reactance_default_effect"]
        self.assertTrue(both["utility"].startswith("understates") and both["transformer"].startswith("understates"))

    def test_transformer_plus_one_run(self):
        # run: 500 Cu in steel (EMT), 5 sets, 50 ft: R = 0.029 x 0.05 / 5 = 0.00029, X = 0.048 x 0.05 / 5 = 0.00048
        # R = 0.00145197 + 0.00029 = 0.00174197, X = 0.00871183 + 0.00048 = 0.00919183, |Z| = 0.00935544 -> I = 29622.1 A
        d = fault_current(infinite_bus=True, xfmr_xr=6, runs=[R500], **XF); n = nodes(d)
        self.assertEqual(n["run1"]["contributions_ohm"]["run1"], [0.00029, 0.00048])
        self.assertAlmostEqual(n["run1"]["i_sym_a"], 29622.1, delta=0.1)
        self.assertTrue(any(a.startswith("EMT taken as steel") for a in d["assumptions"]))
        self.assertTrue(any("75 C" in a and "understates" in a for a in d["assumptions"]))
        # transformer pure X against the cable (X/R 0.048/0.029 = 1.655): threshold (1.655^2 - 1) / (2 x 1.655) = 0.526
        e = nodes(fault_current(infinite_bus=True, runs=[R500], **XF))["run1"]["pure_reactance_default_effect"]["transformer"]
        self.assertEqual(e, "overstates fault current if the true X/R >= 0.53, understates it if lower")
        # boundary at a 45 deg cable angle: 300 Cu PVC X/R 0.041/0.044 = 0.93 (below 45, any X/R); 350 Cu PVC 0.040/0.038 = 1.0526: (1.108 - 1)/2.105 = 0.051
        eff = lambda s: nodes(fault_current(infinite_bus=True, runs=[dict(R500, size=s, conduit="PVC")], **XF))["run1"]["pure_reactance_default_effect"]["transformer"]
        self.assertEqual(eff("300"), "overstates fault current for any true X/R")
        self.assertEqual(eff("350"), "overstates fault current if the true X/R >= 0.05, understates it if lower")

    def test_two_runs_in_series_with_parallel_sets(self):
        # 2000 kVA 13200-480 V 5.75% X/R 8; source 250 MVA X/R 10.
        # Zs = 0.48^2/250 = 0.0009216: Rs = 0.0009216/sqrt101 = 0.0000917, Xs = 0.0009170
        # Zt = 0.0575 x 0.2304/2 = 0.006624: Rt = 0.006624/sqrt65 = 0.0008216, Xt = 0.0065728
        # run1 600 Cu PVC 6 sets 40 ft: R = 0.023 x 0.04/6 = 0.0001533, X = 0.039 x 0.04/6 = 0.00026
        # run2 4/0 Al EMT(steel) 2 sets 120 ft: R = 0.10 x 0.12/2 = 0.006, X = 0.051 x 0.12/2 = 0.00306
        # xfmr_sec R 0.0009133 X 0.0074899 |Z| 0.0075454 -> 36728.3 A, L-L 480/(2|Z|) = 31807.7
        # run1     R 0.0010666 X 0.0077499 |Z| 0.0078229 -> 35425.1 A
        # run2     R 0.0070666 X 0.0108099 |Z| 0.0129148 -> 21458.3 A, X/R 1.53
        runs = [{"size": "600", "material": "cu", "conduit": "PVC40", "sets": 6, "length_ft": 40}, {"size": "4/0", "material": "al", "conduit": "EMT", "sets": 2, "length_ft": 120}]
        d = fault_current(source_mva=250, source_xr=10, xfmr_kva=2000, xfmr_pri_v=13200, xfmr_sec_v=480, xfmr_pct_z=5.75, xfmr_xr=8, runs=runs,
                          ratings={"xfmr_sec": 65, "run1": 35, "run2": 22}, line_to_line=True); n = nodes(d)
        self.assertAlmostEqual(n["source"]["i_sym_a"], 10934.7, delta=0.1)                 # 250e6 / (sqrt3 x 13200)
        for k, i in (("xfmr_sec", 36728.3), ("run1", 35425.1), ("run2", 21458.3)): self.assertAlmostEqual(n[k]["i_sym_a"], i, delta=0.1, msg=k)
        self.assertAlmostEqual(n["xfmr_sec"]["i_line_to_line_a"], 31807.7, delta=0.1)
        self.assertEqual(n["run2"]["x_over_r"], 1.53)
        self.assertNotIn("pure_reactance_default_effect", n["run2"])
        self.assertEqual([c["pass"] for c in d["checks"]], [True, False, True])            # 35.425 kA exceeds a 35 kA rating
        self.assertTrue(all("110.9" in c["citation"] and "110.10" in c["citation"] for c in d["checks"]))

    def test_limits(self):
        # zero-length run reproduces the transformer-terminal value
        n = nodes(fault_current(infinite_bus=True, xfmr_xr=6, runs=[dict(R500, length_ft=0)], **XF))
        self.assertEqual(n["run1"]["i_sym_a"], n["xfmr_sec"]["i_sym_a"])
        # doubling sets halves the conductor impedance: 5 sets 0.00029/0.00048 -> 10 sets 0.000145/0.00024
        a = nodes(fault_current(infinite_bus=True, runs=[R500], **XF))["run1"]["contributions_ohm"]["run1"]
        b = nodes(fault_current(infinite_bus=True, runs=[dict(R500, sets=10)], **XF))["run1"]["contributions_ohm"]["run1"]
        self.assertAlmostEqual(b[0], a[0] / 2, places=9); self.assertAlmostEqual(b[1], a[1] / 2, places=9)
        # and twice the length on twice the sets is the same node
        c = nodes(fault_current(infinite_bus=True, runs=[dict(R500, sets=10, length_ft=100)], **XF))["run1"]
        self.assertEqual(c["i_sym_a"], nodes(fault_current(infinite_bus=True, runs=[R500], **XF))["run1"]["i_sym_a"])

    def test_no_transformer_utility_value(self):
        # 50 kA at 480 V, X/R 4: Zs = 480/(sqrt3 x 50000) = 0.0055426, Rs = Zs/sqrt17 = 0.0013443, Xs = 0.0053771
        # 250 Cu PVC 1 set 100 ft: R 0.0052, X 0.0041 -> R 0.0065443, X 0.0094771, |Z| 0.0115170 -> 24062.4 A
        n = nodes(fault_current(source_ka=50, source_xr=4, voltage=480, runs=[{"size": "250", "material": "cu", "conduit": "PVC40", "sets": 1, "length_ft": 100}]))
        self.assertAlmostEqual(n["source"]["i_sym_a"], 50000.0, delta=0.1)
        self.assertAlmostEqual(n["run1"]["i_sym_a"], 24062.4, delta=0.1)

    def test_motor_contribution(self):
        # bus xfmr_sec: I_sys 31377.7 + 4 x 500 = 2000 -> 33377.7 A; Thevenin scale s = 31377.7/33377.7 = 0.9400798
        # L-L at that bus: 480 / (2 x 0.008832 x 0.9400798) = 28906.0
        # run1: R = 0.00145197 s + 0.00029 = 0.00165497, X = 0.00871183 s + 0.00048 = 0.00866982, |Z| = 0.00882636
        #       I_sys = 277.128/0.00882636 = 31397.8 (includes upstream motors through the run) + 4 x 300 = 1200 -> 32597.8
        d = fault_current(infinite_bus=True, xfmr_xr=6, runs=[R500], motor_fla={"xfmr_sec": 500, "run1": 300}, motor_multiplier=4, line_to_line=True, **XF); n = nodes(d)
        self.assertEqual((n["xfmr_sec"]["i_motor_a"], n["xfmr_sec"]["i_total_a"]), (2000.0, 33377.7))
        self.assertAlmostEqual(n["xfmr_sec"]["thevenin_scale_after_motors"], 0.9400798, places=7)
        self.assertAlmostEqual(n["xfmr_sec"]["i_line_to_line_a"], 28906.0, delta=0.1)
        self.assertAlmostEqual(n["run1"]["i_sym_a"], 31397.8, delta=0.1); self.assertAlmostEqual(n["run1"]["i_total_a"], 32597.8, delta=0.1)
        self.assertTrue(any("motor_multiplier" in a and "overstates" in a for a in d["assumptions"]))

    def test_single_phase(self):
        # 50 kVA 7200-240 V 2%: Zt = 0.02 x 240^2 / 50000 = 0.02304 ohm -> 240 / 0.02304 = 10416.7 A (= FLA 208.33 / 0.02)
        # 2/0 Cu PVC 100 ft, loop of 2 conductors: R = 2 x 0.10 x 0.1 = 0.02, X = 2 x 0.043 x 0.1 = 0.0086
        # R 0.02, X 0.02304 + 0.0086 = 0.03164, |Z| 0.0374311 -> 240 / 0.0374311 = 6411.8 A
        d = fault_current(infinite_bus=True, xfmr_kva=50, xfmr_pri_v=7200, xfmr_sec_v=240, xfmr_pct_z=2, phases=1,
                          runs=[{"size": "2/0", "material": "cu", "conduit": "PVC40", "sets": 1, "length_ft": 100}]); n = nodes(d)
        self.assertAlmostEqual(n["xfmr_sec"]["i_sym_a"], 10416.7, delta=0.1); self.assertAlmostEqual(n["run1"]["i_sym_a"], 6411.8, delta=0.1)
        # cable angle atan(0.0086/0.02) = 23.3 deg < 45, so the pure-X transformer default overstates for any X/R
        self.assertEqual(n["run1"]["pure_reactance_default_effect"]["transformer"], "overstates fault current for any true X/R")
        self.assertTrue(any("center-tapped" in w for w in d["warnings"]))

    def test_input_errors(self):
        for kw in (dict(infinite_bus=True, source_ka=10, **XF), dict(infinite_bus=True, voltage=480), dict(source_ka=10),
                   dict(infinite_bus=True, motor_fla={"xfmr_sec": 100}, **XF), dict(infinite_bus=True, ratings={"run3": 10}, **XF),
                   dict(infinite_bus=True, xfmr_kva=1500, xfmr_pri_v=12470, xfmr_sec_v=480)):
            with self.assertRaises(ValueError, msg=str(kw)): fault_current(**kw)
        with self.assertRaises(LookupError): fault_current(infinite_bus=True, runs=[dict(R500, size="2000")], **XF)   # no Table 9 row

    def test_cli(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "nec.py"), "--json", "fault", "--infinite-bus", "--kva", "1500", "--pri-v", "12470",
                              "--sec-v", "480", "--pct-z", "5.75", "--xfmr-xr", "6", "--run", "500,cu,EMT,5,50", "--rating", "run1=30"], capture_output=True, text=True, check=True)
        d = json.loads(out.stdout); self.assertAlmostEqual(nodes(d)["run1"]["i_sym_a"], 29622.1, delta=0.1); self.assertTrue(d["checks"][0]["pass"])

if __name__ == "__main__": unittest.main()
