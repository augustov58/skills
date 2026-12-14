"""Motor circuit golden cases (NEC 2023 Article 430). Expected values worked by hand from the table
data in data/2023 and the percentages in the 2023 text (references/motor.md has the line numbers).
Run: python3 -m unittest discover -s tests -v"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore.motor import size_motor_circuit, size_motor_feeder

SQ = "squirrel_cage_other_than_design_b"; EE = "design_b_energy_efficient_premium"
def scgf(**kw): return size_motor_circuit(**kw)["result"]["scgf"]

class AnnexD8(unittest.TestCase):
    """Informative Annex D, Example D8 (transcript lines 46611-46661): 480 V feeder, one 25 hp Design B
    squirrel-cage (nameplate 32 A, SF 1.15) and two 30 hp wound-rotor (nameplate 38 A, secondary 65 A, 40C rise).
    Differences from the Annex are rounding only: the Annex prints 43 A (42.5), 81 A (81.25), 48 A (47.5)."""
    def test_25hp(self):
        r = size_motor_circuit(hp=25, voltage=480, motor_type=SQ, device="nontime_delay_fuse", fla=32, service_factor=1.15)["result"]
        # FLC 34 (Table 430.250, 460 V column for a 480 V system); 34 x 1.25 = 42.5 (Annex: 43); overload 32 x 1.25 = 40.0
        self.assertEqual((r["flc_a"], r["min_conductor_ampacity_a"], r["overload"]["max_trip_a"]), (34.0, 42.5, 40.0))
        # nontime-delay fuse 300% x 34 = 102 -> 110 (Annex: 110); 400% x 34 = 136 -> 125 (Annex: 125)
        s = r["scgf"]; self.assertEqual((s["max_by_table_a"], s["rating_a"], s["exception_max_standard_a"]), (102.0, 110, 125))
        # time-delay fuse 175% x 34 = 59.5 -> 60 (Annex: 60); 225% x 34 = 76.5 -> 70 (Annex: 70)
        s = scgf(hp=25, voltage=480, motor_type=SQ, device="dual_element_fuse")
        self.assertEqual((s["max_by_table_a"], s["rating_a"], s["exception_max_standard_a"]), (59.5, 60, 70))
        # inverse time breaker 250% x 34 = 85 -> 90 (Annex feeder example (b): 90); 400% (FLC <= 100 A) x 34 = 136 -> 125
        s = scgf(hp=25, voltage=480, motor_type=SQ, device="inverse_time_breaker")
        self.assertEqual((s["max_by_table_a"], s["rating_a"], s["exception_pct"], s["exception_max_standard_a"]), (85.0, 90, 400, 125))
    def test_30hp_wound_rotor(self):
        r = size_motor_circuit(hp=30, voltage=480, motor_type="wound_rotor", device="nontime_delay_fuse", fla=38, temp_rise_c=40, secondary_fla=65)["result"]
        # FLC 40; 40 x 1.25 = 50 (Annex: 50); secondary 65 x 1.25 = 81.25 (Annex: 81); overload 38 x 1.25 = 47.5 (Annex: 48)
        self.assertEqual((r["flc_a"], r["min_conductor_ampacity_a"], r["wound_rotor_secondary"]["min_ampacity_a"], r["overload"]["max_trip_a"]), (40.0, 50.0, 81.25, 47.5))
        # 150% x 40 = 60, a standard rating. Increased: fuse 400% = 160 -> 150; time-delay 225% = 90 -> 90; breaker 400% = 160 -> 150 (Annex: 150, 90, 150)
        for dev, xstd in (("nontime_delay_fuse", 150), ("dual_element_fuse", 90), ("inverse_time_breaker", 150)):
            s = scgf(hp=30, voltage=480, motor_type="wound_rotor", device=dev)
            self.assertEqual((s["rating_a"], s["rating_basis"], s["exception_max_standard_a"]), (60, "table value is a standard rating", xstd), dev)
    def test_feeder(self):
        ms = [{"hp": 25, "motor_type": SQ}, {"hp": 30, "motor_type": "wound_rotor"}, {"hp": 30, "motor_type": "wound_rotor"}]
        # (a) nontime-delay fuse: 110 + 40 + 40 = 190 -> 175 (Annex: 175)
        r = size_motor_feeder(motors=ms, voltage=480, feeder_device="nontime_delay_fuse")["result"]
        self.assertEqual((r["feeder_device_max_a"], r["feeder_device_a"]), (190.0, 175))
        # 430.24 (not printed in the Annex): 1.25 x 40 + 40 + 34 = 124 A -> 1 AWG Cu 75C (130); 2 AWG is 115
        self.assertEqual((r["min_conductor_ampacity_a"], r["conductor"]), (124.0, "1"))
        # (b) inverse time breaker: 90 + 40 + 40 = 170 -> 150 (Annex: 150)
        r = size_motor_feeder(motors=ms, voltage=480, feeder_device="inverse_time_breaker")["result"]
        self.assertEqual((r["feeder_device_max_a"], r["feeder_device_a"]), (170.0, 150))

class Branch(unittest.TestCase):
    def test_d8_25hp_conductor_egc_raceway(self):
        d = size_motor_circuit(hp=25, voltage=460, motor_type=SQ, device="nontime_delay_fuse", fla=32, length_ft=150); r = d["result"]
        # 42.5 A: 10 AWG Cu 75C = 35 fails, 8 AWG = 50. EGC for 110 A is the 200 A row (6 Cu), capped at the 8 AWG circuit conductor.
        self.assertEqual((r["conductor"], r["egc"], r["egc_basis_a"]), ("8", "8", 110))
        # fill 4 x 0.0366 = 0.1464 in2 -> EMT 3/4 (0.213); 1/2 holds 0.122
        self.assertEqual((r["raceway"]["trade_size"], r["raceway"]["conductor_area_in2"]), ("3/4", 0.1464))
        # Z = 0.78 x 0.85 + 0.065 x 0.52678 = 0.69724; VD at nameplate 32 A = 1.732 x 32 x 0.69724 x 0.15 = 5.797 V = 1.26 % of 460
        self.assertAlmostEqual(r["voltage_drop"]["vd_volts"], 5.797, places=2)
        self.assertEqual(r["disconnect"]["min_current_rating_a"], 39.1)                  # 1.15 x 34
        self.assertTrue(all(c["pass"] for c in d["checks"]))
    def test_instantaneous_trip_design_b_ee(self):
        r = size_motor_circuit(hp=50, voltage=460, motor_type=EE, device="instantaneous_trip_breaker")["result"]; s = r["scgf"]
        # FLC 65: 1100% = 715; if it will not start, 1700% = 1105; breaker continuous rating >= 1.15 x 65 = 74.75
        self.assertEqual((s["table_pct"], s["max_setting_a"], s["increased_max_setting_a"], s["continuous_rating_min_a"]), (1100, 715.0, 1105.0, 74.75))
        # conductor 81.25: 6 AWG = 65 fails, 4 AWG = 85. EGC per 250.122(D)(2): dual-element 175% x 65 = 113.75 -> 125 A -> 200 A row -> 6 Cu
        self.assertEqual((r["conductor"], r["egc_basis_a"], r["egc"]), ("4", 125, "6"))
    def test_instantaneous_trip_other_motor(self):
        s = scgf(hp=50, voltage=460, motor_type=SQ, device="instantaneous_trip_breaker")
        self.assertEqual((s["max_setting_a"], s["increased_max_setting_a"]), (520.0, 845.0))        # 800% and 1300% of 65
    def test_motor_short_circuit_protector(self):
        r = size_motor_circuit(hp=50, voltage=460, motor_type=SQ, device="motor_short_circuit_protector")["result"]
        self.assertEqual((r["scgf"]["trip_limit_pct"], r["scgf"]["trip_limit_a"]), (1300, 845.0))   # 1300% x 65
        self.assertEqual((r["egc_basis_a"], r["egc"]), (125, "6"))                                 # same dual-element basis as above
    def test_time_delay_class_cc_and_no_exception_room(self):
        # 2 hp 460 V FLC 3.4; Class CC uses the nontime-delay column (note 1): 300% = 10.2 -> 15 A fuse.
        # 400% = 13.6: the largest standard fuse under it is 10 A, below 15, so the exception gives nothing more.
        s = scgf(hp=2, voltage=460, motor_type=SQ, device="time_delay_class_cc")
        self.assertEqual((s["table_pct"], s["max_by_table_a"], s["rating_a"], s["exception_max_a"], s["exception_max_standard_a"]), (300, 10.2, 15, 13.6, None))
    def test_fuse_additional_standard_ratings(self):
        # 1-1/2 hp 460 V FLC 3.0: dual-element 175% = 5.25 -> 6 A (240.6(A) additional fuse rating); breaker 250% = 7.5 -> 10 A
        self.assertEqual(scgf(hp="1-1/2", voltage=460, motor_type=SQ, device="dual_element_fuse")["rating_a"], 6)
        self.assertEqual(scgf(hp="1-1/2", voltage=460, motor_type=SQ, device="inverse_time_breaker")["rating_a"], 10)
    def test_single_phase_small_conductor(self):
        d = size_motor_circuit(hp=2, voltage=230, kind="1ph", motor_type="single_phase", device="inverse_time_breaker", term_temp=60, length_ft=100); r = d["result"]
        # Table 430.248 2 hp 230 V = 12 A; 12 x 1.25 = 15 -> 14 AWG Cu 60C = 15
        self.assertEqual((r["flc_a"], r["min_conductor_ampacity_a"], r["conductor"]), (12.0, 15.0, "14"))
        # breaker 250% x 12 = 30, a standard rating; 400% = 48 -> 45. 14 AWG on 30 A is permitted (240.4(G)), not limited to 15 A by 240.4(D)
        self.assertEqual((r["scgf"]["rating_a"], r["scgf"]["exception_max_standard_a"]), (30, 45))
        # EGC for 30 A is the 60 A row (10 Cu), capped at the 14 AWG circuit conductor
        self.assertEqual(r["egc"], "14")
        # 2 wires + EGC = 3 x 0.0097 = 0.0291 in2 -> EMT 1/2
        self.assertEqual(r["raceway"]["trade_size"], "1/2")
        # Z(14 Cu steel) = 3.1 x 0.85 + 0.073 x 0.52678 = 2.67346; VD = 2 x 12 x 2.67346 x 0.1 = 6.416 V = 2.79 % of 230
        self.assertAlmostEqual(r["voltage_drop"]["vd_pct"], 2.79, places=2)
        self.assertEqual(r["disconnect"]["min_current_rating_a"], 13.8)                 # 1.15 x 12
        self.assertTrue(any("24.0 A" in n and "15.0 A" in n and "430.109(C)" in n for n in r["disconnect"]["notes"]))   # 2 x 12; 12 / 0.8
    def test_voltage_drop_upsize(self):
        # same motor at 150 ft: 14 AWG gives 2 x 12 x 2.67346 x 0.15 = 9.62 V = 4.18 %; 12 AWG Z = 2.0 x 0.85 + 0.068 x 0.52678 = 1.73582
        # -> 2 x 12 x 1.73582 x 0.15 = 6.249 V = 2.717 %. EGC: 10 Cu capped at 14, then in proportion 14 -> 12 (and capped at 12).
        r = size_motor_circuit(hp=2, voltage=230, kind="1ph", motor_type="single_phase", device="inverse_time_breaker", term_temp=60, length_ft=150)["result"]
        self.assertEqual((r["min_size_for_ampacity"], r["conductor"], r["governing"], r["egc"]), ("14", "12", "voltage drop", "12"))
        self.assertAlmostEqual(r["voltage_drop"]["vd_pct"], 2.717, places=2)
    def test_overload_rows(self):
        # no SF or rise marking -> all other motors: 115% x 10 = 11.5; modified 130% x 10 = 13.0
        o = size_motor_circuit(hp=5, voltage=460, motor_type=SQ, device="inverse_time_breaker", fla=10)["result"]["overload"]
        self.assertEqual((o["row"], o["max_trip_a"], o["modified_max_trip_a"]), ("all_other", 11.5, 13.0))
        o = size_motor_circuit(hp=5, voltage=460, motor_type=SQ, device="inverse_time_breaker", fla=10, service_factor=1.0, temp_rise_c=40)["result"]["overload"]
        self.assertEqual((o["row"], o["max_trip_a"], o["modified_max_trip_a"]), ("temp_rise", 12.5, 14.0))
    def test_overload_needs_nameplate(self):
        d = size_motor_circuit(hp=5, voltage=460, motor_type=SQ, device="inverse_time_breaker")
        self.assertIsNone(d["result"]["overload"]); self.assertTrue(any("430.6(A)(2)(1)" in w for w in d["warnings"]))
    def test_dc_and_synchronous(self):
        # Table 430.247 5 hp 240 V = 20 A; breaker 150% = 30; 25 A -> 12 AWG Cu 75C (25)
        d = size_motor_circuit(hp=5, voltage=240, kind="dc", motor_type="dc_constant_voltage", device="inverse_time_breaker", length_ft=100); r = d["result"]
        self.assertEqual((r["flc_a"], r["scgf"]["rating_a"], r["conductor"], r["voltage_drop"]), (20.0, 30, "12", None))
        # synchronous 100 hp 460 V unity PF = 101 A; at 0.8 PF x 1.25 = 126.25 A
        self.assertEqual(size_motor_circuit(hp=100, voltage=460, motor_type="synchronous", device="inverse_time_breaker", sync_pf=0.8)["result"]["flc_a"], 126.25)
    def test_nameplate_governs_and_errors(self):
        r = size_motor_circuit(hp=10, voltage=460, motor_type=SQ, device="inverse_time_breaker", fla=17, nameplate_governs=True)["result"]
        self.assertEqual((r["flc_a"], r["flc_basis"], r["min_conductor_ampacity_a"]), (17.0, "nameplate", 21.25))
        with self.assertRaises(ValueError): size_motor_circuit(hp=10, voltage=460, motor_type=SQ, device="inverse_time_breaker", nameplate_governs=True)
        with self.assertRaises(ValueError): size_motor_circuit(hp=100, voltage=2300, motor_type=SQ, device="inverse_time_breaker")
        with self.assertRaises(ValueError): size_motor_circuit(hp=2, voltage=230, kind="1ph", motor_type=SQ, device="inverse_time_breaker")
        with self.assertRaises(ValueError): size_motor_circuit(hp=10, voltage=400, motor_type=SQ, device="inverse_time_breaker")

class Feeder(unittest.TestCase):
    def test_instantaneous_branch_and_other_load(self):
        ms = [{"hp": 50, "motor_type": EE, "device": "instantaneous_trip_breaker"}, {"hp": 25, "motor_type": SQ, "device": "inverse_time_breaker"},
              {"hp": 10, "motor_type": SQ, "device": "dual_element_fuse"}]
        d = size_motor_feeder(motors=ms, voltage=460, feeder_device="inverse_time_breaker", continuous_a=20, noncontinuous_a=10); r = d["result"]
        # 50 hp instantaneous-trip taken at the feeder type's column (430.62(A) Ex. 1): 250% x 65 = 162.5, no rounding
        # 25 hp breaker 250% x 34 = 85 -> 90; 10 hp FLC 14 dual-element 175% = 24.5 -> 25
        self.assertEqual([m["branch_max_a"] for m in r["motors"]], [162.5, 90, 25])
        # 162.5 + 34 + 14 + (10 + 1.25 x 20) = 245.5 -> 225 A (250 would exceed)
        self.assertEqual((r["feeder_device_max_a"], r["feeder_device_a"]), (245.5, 225))
        # 430.24: 1.25 x 65 + 34 + 14 + 10 + 1.25 x 20 = 164.25 -> 1/0 (150) fails, 2/0 Cu 75C = 175
        self.assertEqual((r["min_conductor_ampacity_a"], r["conductor"]), (164.25, "2/0"))
    def test_equal_branch_devices_count_once(self):
        # two 30 hp wound-rotor on breakers: 150% x 40 = 60 each; one is the largest: 60 + 40 = 100 -> 100. Conductor 1.25 x 40 + 40 = 90 -> 3 AWG (100); 4 AWG is 85
        r = size_motor_feeder(motors=[{"hp": 30, "motor_type": "wound_rotor"}] * 2, voltage=460, feeder_device="inverse_time_breaker")["result"]
        self.assertEqual((r["feeder_device_max_a"], r["feeder_device_a"], r["min_conductor_ampacity_a"], r["conductor"]), (100.0, 100, 90.0, "3"))

class RacewayProvenance(unittest.TestCase):
    def test_imc_row_is_attributed_to_the_table_that_holds_it(self):
        # IMC is in Ch9-T4b (the other Table 4 raceway types), not Ch9-T4 (EMT, RMC, PVC40)
        r = size_motor_circuit(hp="50", voltage=460, motor_type=SQ, device="inverse_time_breaker", conduit="IMC")
        self.assertEqual(r["result"]["raceway"]["trade_size"], "1")       # 3 x 4 AWG + 6 AWG THHN = 0.2979 in2 <= IMC 1 in. 40% 0.384 in2
        self.assertIn("Ch9-T4b", r["data_provenance"]); self.assertNotIn("Ch9-T4", r["data_provenance"])

class ReviewFindings(unittest.TestCase):
    def test_tied_branch_devices_give_one_answer_in_any_order(self):
        # 30 hp squirrel cage: 250% x 40 A = 100 A. 50 hp wound rotor: 150% x 65 A = 97.5 -> 100 A. The devices tie.
        # 430.62(A): one of them is considered the largest. Counting the 30 hp device: 100 + 65 = 165 A -> 150 A (the larger permitted sum).
        a, b = {"hp": "30", "motor_type": SQ}, {"hp": "50", "motor_type": "wound_rotor"}
        r1 = size_motor_feeder(motors=[a, b], voltage=480, feeder_device="inverse_time_breaker")
        r2 = size_motor_feeder(motors=[b, a], voltage=480, feeder_device="inverse_time_breaker")
        for r in (r1, r2):
            self.assertEqual((r["result"]["feeder_device_max_a"], r["result"]["feeder_device_a"]), (165.0, 150))
            self.assertTrue([x for x in r["assumptions"] if "tie" in x and "125" in x])     # the other reading (140 A -> 125 A) is stated
    def test_capped_exception_limit_is_labelled_as_a_cap(self):
        # 200 hp 460 V: FLC 240 A. 400% x 240 = 960 A, but (b)(1) covers nontime-delay fuses only up to 600 A.
        c = [x for x in size_motor_circuit(hp="200", voltage=460, motor_type=SQ, device="nontime_delay_fuse")["checks"] if x["check"].startswith("SCGF device absolute maximum")][0]
        self.assertIn("960", c["limit"]); self.assertIn("600 A", c["limit"])

if __name__ == "__main__": unittest.main()
