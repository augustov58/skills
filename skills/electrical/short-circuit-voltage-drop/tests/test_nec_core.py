"""voltage_drop.py takes its NEC values from nec-core; short_circuit.py does not need it."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "..", "scripts"); sys.path.insert(0, S)


def alone(script, *args):
    """Run a script from a copy of this skill on a machine without nec-core."""
    with tempfile.TemporaryDirectory() as t:
        d = os.path.join(t, "skill", "scripts"); shutil.copytree(S, d, ignore=shutil.ignore_patterns("__pycache__"))
        p = os.path.join(d, "necdata.py")
        with open(p, encoding="utf-8") as f: src = f.read()
        with open(p, "w", encoding="utf-8") as f: f.write(src.replace("/mnt/skills/*/nec-core", "/nonexistent/nec-core"))
        env = {k: v for k, v in os.environ.items() if k != "NEC_CORE"}; env["HOME"] = env["USERPROFILE"] = t
        return subprocess.run([sys.executable, os.path.join(d, script), *args], env=env, capture_output=True, text=True)


def vdrop(*args):
    p = subprocess.run([sys.executable, os.path.join(S, "voltage_drop.py"), "--length-ft", "50", "--voltage", "480", *args, "--format", "json"], capture_output=True, text=True)
    return json.loads(p.stdout)


class T(unittest.TestCase):
    def test_1awg_six_conductors_118a(self):
        # 145 A x 0.80 = 116 A < 118 A. The 2014 handbook value (150) gave 120 A and passed.
        r = vdrop("--amps", "118", "--size", "1", "--ccc", "6")
        self.assertEqual((r["ampacity_allowed_a"], r["ampacity_ok"]), (116.0, False)); self.assertTrue(any("AMPACITY FAIL" in f for f in r["flags"]))
    def test_the_ten_corrected_cells(self):
        want = {("cu", "14", 60): 15, ("cu", "12", 60): 20, ("cu", "3", 90): 115, ("cu", "1", 90): 145, ("cu", "600", 60): 350,
                ("al", "12", 60): 15, ("al", "8", 60): 35, ("al", "6", 90): 55, ("al", "300", 60): 195, ("al", "300", 90): 260}
        import necdata; n = necdata.Ampacity()
        for (m, s, c), a in want.items(): self.assertEqual(n.by_temp(m, s)[c], a, (m, s, c))
    def test_ambient_below_26c(self):   # printed page 70-185; the old table was one row off here
        import necdata; n = necdata.Ampacity()
        for amb, row in ((10, (1.29, 1.20, 1.15)), (12, (1.22, 1.15, 1.12)), (18, (1.15, 1.11, 1.08)), (24, (1.08, 1.05, 1.04)), (28, (1.0, 1.0, 1.0))):
            self.assertEqual(tuple(n.ambient_factor(amb, c) for c in (60, 75, 90)), row, amb)
        with self.assertRaises(ValueError): n.ambient_factor(60, 60)
    def test_every_size_in_the_volt_loss_table_has_an_ampacity(self):
        import necdata, spd_tables; n = necdata.Ampacity()
        for m, by in spd_tables.VOLT_LOSS.items():
            for sizes in by.values():
                for s in sizes: self.assertEqual(len(n.by_temp(m, s)), 3)
    def test_without_nec_core(self):
        p = alone("voltage_drop.py", "--amps", "40", "--length-ft", "50", "--voltage", "480", "--size", "6")
        self.assertNotEqual(p.returncode, 0); self.assertIn("nec-core was not found", p.stderr); self.assertEqual(p.stdout, "")
        p = alone("short_circuit.py", "--kva", "1500", "--percent-z", "3.5", "--secondary-v", "480", "--length-ft", "25", "--size", "500", "--per-phase", "6", "--conduit", "steel")
        self.assertEqual(p.returncode, 0, p.stderr); self.assertIn("SHORT-CIRCUIT REPORT", p.stdout)
    def test_handbook_regression(self):
        self.assertIn("0 FAILED", subprocess.run([sys.executable, os.path.join(S, "verify_spd.py")], capture_output=True, text=True).stdout)


if __name__ == "__main__":
    unittest.main()
