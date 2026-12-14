"""Grounding and bonding golden cases (NEC 2023). Expected values worked by hand from the table data:
Table 250.66 and Table 250.102(C)(1) brackets (Cu 2 / 1/0 / 3/0 / 350 / 600 / 1100 kcmil, Al 1/0 / 3/0 / 250 /
500 / 900 / 1750 kcmil, both inclusive), Chapter 9 Table 8 areas, Table 310.16 75C ampacities.
Run: python3 -m unittest discover -s tests -v"""
import argparse, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore.grounding import size_grounding, CLI

def chk(d, start): return next(c for c in d["checks"] if c["check"].startswith(start))

class Service(unittest.TestCase):
    def test_200A_3_0_cu(self):
        # 3/0 Cu = 167,800 cmil, row "2/0 or 3/0": GEC 4 Cu (Al GEC 2); Table 250.102(C)(1) same row: 4 Cu.
        d = size_grounding(size="3/0"); r = d["result"]
        self.assertEqual((r["gec"]["table_250_66"], r["main_bonding_jumper"], r["supply_side_bonding_jumper"]["single_raceway"], r["grounded_conductor_min"]["size"]), ("4", "4", "4", "4"))
        self.assertEqual(size_grounding(size="3/0", gec_material="al")["result"]["gec"]["table_250_66"], "2")
        self.assertIn("250.24(E)", chk(d, "Grounding electrode conductor")["citation"])
        self.assertIn("250.24(C); 250.28(D)(1)", chk(d, "Main bonding jumper")["citation"])
        self.assertIn("250.24(D)(1)", chk(d, "Grounded conductor")["citation"])
        self.assertTrue(any("PROVISIONAL" in w for w in d["warnings"]))

    def test_2000A_parallel_500_over_last_bracket(self):
        # 2000 A: 500 kcmil Cu 75C = 380 A, 6 x 380 = 2280 >= 2000 (5 sets = 1900 short), one set per raceway.
        # equivalent area 6 x 500,000 = 3,000,000 cmil > 1100 kcmil: GEC 3/0 Cu (last row of Table 250.66).
        # MBJ, Note 1: 12.5% x 3,000,000 = 375,000 cmil; Table 8: 350 = 350,000 short, 400 = 400,000 -> 400 kcmil.
        # SSBJ per raceway (C)(2)(1): 500 kcmil, row over 350 through 600 -> 1/0. One jumper for all (C)(2)(2): 400 kcmil.
        # Grounded conductor in each raceway, 250.24(D)(2)(a): 500 -> 1/0, and not smaller than 1/0 -> 1/0.
        d = size_grounding(size="500", sets=6); r = d["result"]
        self.assertEqual(r["gec"]["table_250_66"], "3/0")
        self.assertEqual(r["main_bonding_jumper"], "400")
        self.assertEqual(r["supply_side_bonding_jumper"]["per_raceway"], "1/0")
        self.assertEqual(r["supply_side_bonding_jumper"]["single_jumper_all_raceways"], "400")
        self.assertEqual(r["grounded_conductor_min"], {"size": "1/0", "material": "cu", "per_raceway": True})
        mbj = chk(d, "Main bonding jumper")
        self.assertIn("12.5% x 3000000 = 375000 cmil, rounded up to 400", mbj["limit"]); self.assertIn("Note 1", mbj["citation"])
        self.assertIn("250.102(C)(2)(1)", chk(d, "Supply-side bonding jumper in each")["citation"])
        self.assertIn("250.102(C)(2)(2)", chk(d, "Supply-side bonding jumper, one jumper")["citation"])
        self.assertIn("250.24(D)(2)(a)", chk(d, "Grounded conductor")["citation"])
        # aluminum MBJ, Note 2: Cu 500 = 380 A; Al 700 = 375 short, Al 750 = 385 -> assumed 6 x 750,000 = 4,500,000 cmil Al
        # > 1750 kcmil; 12.5% = 562,500 -> Al 500 = 500,000 short, 600 = 600,000 -> 600 kcmil Al (not 12.5% of the copper area).
        d = size_grounding(size="500", sets=6, mbj_material="al")
        self.assertEqual(d["result"]["main_bonding_jumper"], "600"); self.assertIn("Notes 1 and 2", chk(d, "Main bonding jumper")["citation"])

    def test_aluminum_ungrounded_copper_jumpers(self):
        # 250 kcmil Al (205 A at 75C): Al column row "4/0 or 250" -> Cu GEC 4, Cu MBJ 4, Cu SSBJ 4; Al grounded conductor 2.
        r = size_grounding(size="250", material="al")["result"]
        self.assertEqual((r["gec"]["table_250_66"], r["main_bonding_jumper"], r["supply_side_bonding_jumper"]["single_raceway"]), ("4", "4", "4"))
        self.assertEqual(r["grounded_conductor_min"], {"size": "2", "material": "al", "per_raceway": False})
        # 4 x 600 kcmil Al in 4 raceways = 2,400,000 cmil > 1750 kcmil: Cu GEC 3/0.
        # Cu MBJ by Note 2: Al 600 = 340 A; Cu 400 = 335 short, Cu 500 = 380 -> 4 x 500,000 = 2,000,000 > 1100 kcmil;
        # 12.5% = 250,000 -> 250 kcmil Cu. (12.5% of the aluminum area would give 300,000 -> 300 kcmil.)
        # per-raceway SSBJ: 600 Al, row over 500 through 900 -> Cu 1/0. Al grounded conductor per raceway: Al 3/0 (>= 1/0).
        d = size_grounding(size="600", material="al", sets=4); r = d["result"]
        self.assertEqual((r["gec"]["table_250_66"], r["main_bonding_jumper"]), ("3/0", "250"))
        self.assertEqual((r["supply_side_bonding_jumper"]["per_raceway"], r["supply_side_bonding_jumper"]["single_jumper_all_raceways"]), ("1/0", "250"))
        self.assertEqual(r["grounded_conductor_min"]["size"], "3/0")
        self.assertIn("smallest cu with that ampacity is 500", chk(d, "Main bonding jumper")["limit"])

    def test_note2_lands_inside_table(self):
        # 7 x 3/0 Cu = 7 x 167,800 = 1,174,600 cmil > 1100 kcmil. Al jumper, Note 2: Cu 3/0 = 200 A; Al 4/0 = 180 short,
        # Al 250 = 205 -> 7 x 250,000 = 1,750,000 cmil Al, inside the "over 900 through 1750" row (inclusive) -> Al 4/0.
        d = size_grounding(size="3/0", sets=7, mbj_material="al")
        self.assertEqual(d["result"]["main_bonding_jumper"], "4/0"); self.assertTrue(chk(d, "Main bonding jumper")["citation"].endswith(", Note 2"))

    def test_single_conductor_over_last_bracket(self):
        # one 1250 kcmil Cu: 12.5% x 1,250,000 = 156,250 cmil; 2/0 = 133,100 short, 3/0 = 167,800 -> 3/0. Flagged: Note 1 says "in parallel".
        d = size_grounding(size="1250")
        self.assertEqual(d["result"]["main_bonding_jumper"], "3/0"); self.assertTrue(any("worded for conductors connected in parallel" in w for w in d["warnings"]))

    def test_two_sets_per_raceway(self):
        # 4 x 500 Cu in 2 raceways. (C)(2)(1) as written: largest conductor in the raceway, 500 -> 1/0.
        # Equivalent-area reading: 2 x 500,000 = 1,000,000, row over 600 through 1100 -> 2/0. Reported, with a warning.
        d = size_grounding(size="500", sets=4, raceways=2)
        self.assertEqual(d["result"]["supply_side_bonding_jumper"]["per_raceway"], "1/0")
        self.assertIn("it would be 2/0", chk(d, "Supply-side bonding jumper in each")["limit"])
        self.assertTrue(any("2 sets share each raceway" in w for w in d["warnings"]))
        with self.assertRaises(ValueError): size_grounding(size="500", sets=3, raceways=2)

class SeparatelyDerived(unittest.TestCase):
    def test_75kVA(self):
        # 75 kVA 208Y/120: 75,000 / (1.732 x 208) = 208.2 A; secondary taken as one set of 250 kcmil Cu (255 A at 75C), an input.
        # 250 kcmil, row over 3/0 through 350: GEC 2 Cu, SBJ 2 Cu, SSBJ 2 Cu, grounded conductor 2 Cu (SBJ at first disconnect).
        d = size_grounding(system="transformer", size="250"); r = d["result"]
        self.assertEqual((r["gec"]["table_250_66"], r["system_bonding_jumper"], r["supply_side_bonding_jumper"]["single_raceway"], r["grounded_conductor_min"]["size"]), ("2", "2", "2", "2"))
        self.assertIn("250.30(A)(5)", chk(d, "Grounding electrode conductor")["citation"])
        self.assertIn("250.30(A)(1); 250.28(D)(1)", chk(d, "System bonding jumper")["citation"])
        self.assertIn("250.30(A)(2)(1)", chk(d, "Supply-side bonding jumper")["citation"])
        self.assertIn("250.30(A)(3)(a)", chk(d, "Grounded conductor")["citation"])
        # SBJ at the source: 250.30(A)(3) sets no grounded-conductor minimum. Source and disconnect in one enclosure: no SSBJ.
        self.assertIsNone(size_grounding(system="transformer", size="250", sbj_at_source=True)["result"]["grounded_conductor_min"])
        self.assertIsNone(size_grounding(system="transformer", size="250", separate_enclosures=False)["result"]["supply_side_bonding_jumper"])

    def test_1000kVA(self):
        # 1000 kVA 480Y/277: 1,000,000 / (1.732 x 480) = 1202.8 A; secondary taken as 4 x 600 kcmil Cu (4 x 420 = 1680 A), 4 raceways.
        # 2,400,000 cmil > 1100 kcmil: GEC 3/0 Cu. SBJ: 12.5% x 2,400,000 = 300,000 = 300 kcmil exactly (boundary inclusive).
        # per-raceway SSBJ: 600 is the top of the "over 350 through 600" row -> 1/0. One jumper: 300 kcmil. Grounded per raceway 1/0.
        d = size_grounding(system="transformer", size="600", sets=4); r = d["result"]
        self.assertEqual((r["gec"]["table_250_66"], r["system_bonding_jumper"]), ("3/0", "300"))
        self.assertEqual((r["supply_side_bonding_jumper"]["per_raceway"], r["supply_side_bonding_jumper"]["single_jumper_all_raceways"]), ("1/0", "300"))
        self.assertEqual(r["grounded_conductor_min"]["size"], "1/0"); self.assertIn("250.30(A)(3)(b)", chk(d, "Grounded conductor")["citation"])

    def test_generator_cites_250_35(self):
        # 500 kcmil Cu: row over 350 through 600 -> GEC 1/0, SBJ 1/0.
        d = size_grounding(system="generator", size="500")
        self.assertEqual((d["result"]["gec"]["table_250_66"], d["result"]["system_bonding_jumper"]), ("1/0", "1/0"))
        self.assertTrue(all(c["citation"].startswith("250.35(A); ") for c in d["checks"]))

    def test_sds_cap_differs_from_service(self):
        # 10 AWG Cu ungrounded: table row "2 or smaller" gives 8 AWG. A separately derived system's SSBJ and grounded conductor
        # are not required to be larger than the derived ungrounded conductors (250.30(A)(2), (A)(3)) -> 10. The service text has
        # no such limit -> 8. The system bonding jumper (250.28(D)(1)) has none either -> 8.
        s = size_grounding(size="10")["result"]; x = size_grounding(system="transformer", size="10")["result"]
        self.assertEqual((s["supply_side_bonding_jumper"]["single_raceway"], s["grounded_conductor_min"]["size"]), ("8", "8"))
        self.assertEqual((x["supply_side_bonding_jumper"]["single_raceway"], x["grounded_conductor_min"]["size"], x["system_bonding_jumper"]), ("10", "10", "8"))

class Electrodes(unittest.TestCase):
    # 6 x 500 Cu: Table 250.66 gives 3/0 Cu or 250 Al.
    def g(self, electrodes, **kw): return size_grounding(size="500", sets=6, electrodes=electrodes, **kw)["result"]["gec"]
    def test_rod_pipe_plate(self):
        for e in ("rod", "pipe", "plate"): self.assertEqual(self.g([e])["required"], "6")             # 250.66(A): 6 Cu
        self.assertEqual(self.g(["rod"], gec_material="al")["required"], "4")                            # 250.66(A): 4 Al
        self.assertEqual(size_grounding(size="3/0", electrodes=["rod"])["result"]["gec"]["required"], "6")   # table 4 > cap 6 -> 6
        self.assertEqual(size_grounding(size="2", electrodes=["rod"])["result"]["gec"]["required"], "8")     # table 8 < cap 6 -> 8 stands
    def test_concrete_encased(self):
        self.assertEqual(self.g(["concrete_encased"])["required"], "4")                                  # 250.66(B): 4 Cu
        self.assertEqual(self.g(["concrete_encased"], gec_material="al")["required"], "250")             # no aluminum limit in the text
    def test_ground_ring(self):
        self.assertEqual(self.g(["ground_ring"], ring_size="2")["required"], "2")                        # 250.66(C): ring conductor 2
        self.assertEqual(self.g(["ground_ring"], ring_size="4/0")["required"], "3/0")                    # ring larger than table: table
        with self.assertRaises(ValueError): self.g(["ground_ring"])
        d = size_grounding(size="500", sets=6, electrodes=["ground_ring"], ring_size="4")
        self.assertTrue(any("2 AWG copper minimum" in w for w in d["warnings"]))                        # 250.52(A)(4)
    def test_combinations_take_the_largest(self):
        # 250.64(F): GEC sized for the largest required among the electrodes connected to it.
        g = self.g(["water_pipe", "rod"]); self.assertEqual((g["required"], g["by_electrode_type"]["rod"]["size"]), ("3/0", "6"))
        self.assertEqual(self.g(["rod", "concrete_encased"])["required"], "4")
        self.assertEqual(self.g(["in_ground_support"])["required"], "3/0")

class Cli(unittest.TestCase):
    def test_cli_runs(self):
        p = argparse.ArgumentParser(); CLI["add_args"](p)
        out = CLI["run"](p.parse_args(["--size", "600", "--sets", "4", "--system", "transformer", "--electrodes", "rod,concrete_encased"]))
        self.assertEqual((out["result"]["system_bonding_jumper"], out["result"]["gec"]["required"]), ("300", "4"))

if __name__ == "__main__": unittest.main()
