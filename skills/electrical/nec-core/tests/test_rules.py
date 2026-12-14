"""Rule cards: the `rule` command's three modes, the missing-section answer, and the transcript checker.
Run: python3 -m unittest discover -s tests -v"""
import importlib.util, json, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(REPO, "scripts"))
from neccore.rules import rule, load, norm_section
spec = importlib.util.spec_from_file_location("check_rules", os.path.join(REPO, "tools", "check_rules.py"))
CR = importlib.util.module_from_spec(spec); spec.loader.exec_module(CR)
TRANSCRIPT = os.environ.get("NEC_TRANSCRIPT", CR.DEFAULT_T)

def cli(*args):
    p = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "nec.py"), "--json", "rule", *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)

class Show(unittest.TestCase):
    def test_card_as_json(self):
        c = rule("240.4(B)")
        self.assertTrue(c["found"]); self.assertEqual(c["section"], "240.4(B)"); self.assertEqual(c["edition"], 2023)
        self.assertEqual(c["status"], "provisional"); self.assertEqual(c["tag"], "[RULE-PROVISIONAL]")
        self.assertEqual(c["title"], "Overcurrent Devices Rated 800 Amperes or Less")
        self.assertIn("800 amperes", [n["value"] for n in c["numbers"]])
        for k in ("source_lines", "related", "summary", "body"): self.assertTrue(c[k], k)
        self.assertIn("## Exceptions", c["body"])
    def test_spelling_variants(self):
        for s in ("240.4(b)", "240.4 (B)", "240.4B", " 240.4(B) "): self.assertEqual(rule(s)["section"], "240.4(B)", s)
        self.assertEqual(norm_section("250.122(f)(1)(A)"), "250.122(F)(1)(a)")
        self.assertRaises(ValueError, norm_section, "tap rule")
    def test_cli(self):
        rc, out = cli("240.21(B)"); self.assertEqual(rc, 0); self.assertTrue(out["found"]); self.assertEqual(out["title"], "Feeder Taps")

class Search(unittest.TestCase):
    def test_tap(self):
        out = rule(search="tap"); secs = [c["section"] for c in out["cards"]]
        self.assertIn("240.21(B)", secs); self.assertIn("240.21(C)", secs); self.assertEqual(out["count"], len(secs))
        for c in out["cards"]: self.assertEqual(set(c), {"section", "title", "summary"})
    def test_all_words_must_match(self):
        both = {c["section"] for c in rule(search="generator conductors")["cards"]}
        gen = {c["section"] for c in rule(search="generator")["cards"]}
        self.assertIn("445.13", both); self.assertTrue(both <= gen)
        self.assertEqual(rule(search="zzqx-no-such-word")["count"], 0)
    def test_cli(self):
        rc, out = cli("--search", "ground-fault protection"); self.assertEqual(rc, 0); self.assertIn("230.95", [c["section"] for c in out["cards"]])

class List(unittest.TestCase):
    def test_lists_every_card_in_code_order(self):
        out = rule(list_all=True); secs = [c["section"] for c in out["cards"]]
        n = len([f for f in os.listdir(os.path.join(REPO, "rules", "2023")) if f.endswith(".md")])
        self.assertEqual(out["count"], n); self.assertEqual(len(secs), n)
        self.assertLess(secs.index("110.9"), secs.index("110.10")); self.assertLess(secs.index("110.10"), secs.index("110.14(C)"))
        self.assertLess(secs.index("240.4(H)"), secs.index("240.6")); self.assertLess(secs.index("250.122(A)"), secs.index("250.122(G)"))
    def test_cli(self):
        rc, out = cli("--list"); self.assertEqual(rc, 0); self.assertEqual(out["count"], len(load()))

class Missing(unittest.TestCase):
    def test_reported_not_invented(self):
        out = rule("240.92(B)")
        self.assertFalse(out["found"]); self.assertEqual(out["requested"], "240.92(B)")
        self.assertIn("No rule card for 240.92(B)", out["message"]); self.assertIn("[JUDGMENT]", out["message"])
        for k in ("body", "numbers", "title", "containing_card"): self.assertNotIn(k, out)
        cards = load(); self.assertTrue(out["nearest"])
        for n in out["nearest"]: self.assertIn(n["section"], cards); self.assertTrue(n["section"].startswith("240."))
    def test_parent_card_offered_for_a_deeper_subsection(self):
        out = rule("240.6(C)")
        self.assertFalse(out["found"]); self.assertEqual(out["nearest"][0]["section"], "240.6")
        self.assertEqual(out["nearest"][0]["relation"], "contains the requested section"); self.assertEqual(out["containing_card"]["section"], "240.6")
    def test_split_section_lists_its_cards(self):
        out = rule("240.4"); self.assertFalse(out["found"])
        self.assertIn("240.4(B)", [n["section"] for n in out["nearest"] if n["relation"] == "part of the requested section"])
    def test_article_with_no_cards(self):
        out = rule("600.5"); self.assertFalse(out["found"]); self.assertEqual(out["nearest"], [])
    def test_cli(self):
        rc, out = cli("999.99"); self.assertEqual(rc, 0); self.assertFalse(out["found"])

@unittest.skipUnless(os.path.exists(TRANSCRIPT), "corrected transcript not on this machine")
class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(TRANSCRIPT, encoding="utf-8") as f: cls.L = f.read().split("\n")
    def test_all_cards_pass(self):
        p = subprocess.run([sys.executable, os.path.join(REPO, "tools", "check_rules.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout); self.assertIn("fail: 0", p.stdout)
        self.assertNotIn("FAIL", p.stdout)
    def test_only_declared_gap_is_230_90(self):
        gaps = [s for s, c in load().items() if c.get("source_gap")]; self.assertEqual(gaps, ["230.90"])
    def test_checker_catches_a_wrong_number(self):
        c = dict(load()["240.4(B)"]); c["numbers"] = [{"value": "900 amperes", "cite": "240.4(B)(3)", "meaning": "x"}]
        errs, _ = CR.check(c, self.L); self.assertTrue(any("900" in e for e in errs), errs)
    def test_checker_catches_wrong_lines_and_title(self):
        c = dict(load()["240.4(B)"]); c["source_lines"] = [(9843, 9844)]
        self.assertTrue(CR.check(c, self.L)[0])
        c = dict(load()["240.4(B)"]); c["title"] = "Next Size Up"
        self.assertTrue(any("title" in e for e in CR.check(c, self.L)[0]))
    def test_checker_catches_a_truncated_range(self):
        c = dict(load()["240.21(B)"]); c["source_lines"] = [(10045, 10046), (10051, 10100)]
        self.assertTrue(any("stops inside" in e for e in CR.check(c, self.L)[0]))
    def test_checker_catches_a_foreign_citation(self):
        c = dict(load()["240.4(B)"]); c["numbers"] = [{"value": "800 amperes", "cite": "240.4(C)", "meaning": "x"}]
        self.assertTrue(any("outside" in e for e in CR.check(c, self.L)[0]))

class ReviewFindings(unittest.TestCase):
    def test_containing_card_does_not_vouch_for_the_subdivision(self):
        m = rule("250.122(B)(1)")["message"]      # 250.122(B) has no (1) in the 2023 text
        self.assertNotIn("contains 250.122(B)(1)", m); self.assertIn("not confirm", m)

if __name__ == "__main__": unittest.main()
