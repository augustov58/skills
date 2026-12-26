"""size_transformer.py takes its NEC tables from nec-core."""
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


def size(*args):
    p = subprocess.run([sys.executable, os.path.join(S, "size_transformer.py"), *args, "--format", "json"], capture_output=True, text=True)
    return json.loads(p.stdout)


D480 = ("--primary-v", "480", "--primary-phase", "3", "--secondary-v", "208", "--secondary-phase", "3", "--secondary-ocpd", "yes", "--sec-length", "8")


class T(unittest.TestCase):
    def test_skill_example_unchanged(self):     # 75 kVA, 180 A load, 225 A panel: the schedule in SKILL.md
        r = size("--load-amps", "180", *D480, "--panel-bus", "225", "--spare", "0")
        self.assertEqual((r["primary"]["ocpd"], r["primary"]["conductor"], r["primary"]["egc"], r["secondary"]["ocpd"], r["secondary"]["conductor"]), (125, "2 AWG", "6 AWG", 225, "4/0 AWG"))
    def test_corrected_ampacities(self):
        import size_transformer as x; x.load_tables()
        self.assertEqual((x.ampacity_of("8 AWG", "al", 60), x.ampacity_of("600 kcmil", "cu", 60)), (35, 350))
    def test_small_aluminum_limit(self):        # 240.4(D): 12 AWG aluminum 15 A, 10 AWG aluminum 25 A. Primary FLA 12.0 A, 125% = 15.04 -> 20 A
        r = size("--kva", "10", *D480, "--conductor", "al", "--term-temp", "75"); self.assertEqual((r["primary"]["ocpd"], r["primary"]["conductor"]), (20, "10 AWG"))
    def test_ten_ampere_rating(self):           # 3 kVA, 480 V single-phase: 6.25 A x 167% = 10.4 -> 10 A, a standard rating in 2023
        r = size("--kva", "3", "--primary-v", "480", "--primary-phase", "1", "--secondary-v", "240", "--secondary-phase", "1", "--secondary-ocpd", "yes", "--sec-length", "8")
        self.assertEqual(r["primary"]["ocpd"], 10)
    def test_450_3_b_percentages_match_nec_core(self):   # these stay in the sizing logic, so check them against the table
        import necdata, size_transformer as x; x.load_tables(); t = necdata.load()[0]
        po, _ = t.one("450.3(B)", lambda r: r["method"] == "primary_only"); ps, _ = t.one("450.3(B)", lambda r: r["method"] == "primary_and_secondary")
        self.assertEqual([str(x.primary_ocpd_max(a, False, "min")[1]) for a in (1, 5, 50)], [po["pri_lt2"], po["pri_lt9"], po["pri_ge9"]])
        self.assertEqual((str(x.primary_ocpd_max(50, True, "max")[1]), ps["sec_ge9"]), (ps["pri_ge9"], "125"))
    def test_without_nec_core(self):
        p = alone("size_transformer.py", "--kva", "75", *D480); self.assertNotEqual(p.returncode, 0); self.assertIn("nec-core was not found", p.stderr); self.assertEqual(p.stdout, "")
        self.assertEqual(alone("size_transformer.py", "--help").returncode, 0)


if __name__ == "__main__":
    unittest.main()
