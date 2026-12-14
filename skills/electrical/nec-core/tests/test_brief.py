"""The compact text output (CLI default) must lose nothing an answer needs: every result value, every check
with its citation and pass/fail, every assumption and warning. It is compared with the structured result."""
import json, os, subprocess, sys, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from neccore.brief import render
NEC = os.path.join(ROOT, "scripts", "nec.py"); EX = os.path.join(ROOT, "examples", "schedule_in.csv")
CMDS = ["feeder --voltage 208 --continuous 76 --length 300", "feeder --voltage 480 --noncontinuous 560", "ampacity --size 1 --sets 2", "egc --ocpd 225 --ampacity-size 4/0 --installed-size 350",
        "fill --conduit EMT --wire 4,3/0,THHN --wire 1,6,THHN", "vdrop --size 12 --amps 16 --length 150 --voltage 120 --phases 3", "rating --amps 162.5",
        "motor --hp 50 --voltage 460 --type design_b_energy_efficient_premium --device inverse_time_breaker",
        "motor-feeder --voltage 480 --feeder-device nontime_delay_fuse --motor hp=25 type=squirrel_cage_other_than_design_b --motor hp=30 type=wound_rotor",
        "xfmr --kva 75 --primary-v 480 --secondary-v 208 --scheme primary_secondary", "tap --rule auto --feeder-ocpd 400 --length 20 --term-rating 150",
        "grounding --system service --size 500 --sets 6", "fault --infinite-bus --kva 1000 --pri-v 12470 --sec-v 480 --pct-z 5.75 --run 500,cu,RMC,3,100", "workspace --volts-to-ground 277 --condition 2"]
def run(args, js=False):
    p = subprocess.run([sys.executable, NEC] + (["--json"] if js else []) + args.split(), capture_output=True, text=True)
    return p.returncode, p.stdout
def leaves(v):
    if isinstance(v, dict):
        for x in v.values(): yield from leaves(x)
    elif isinstance(v, (list, tuple)):
        for x in v: yield from leaves(x)
    elif v is not None and not isinstance(v, bool): yield str(v)

class Brief(unittest.TestCase):
    def test_nothing_needed_is_dropped(self):
        for c in CMDS:
            with self.subTest(cmd=c):
                rc, txt = run(c); rc2, js = run(c, True); d = json.loads(js); self.assertEqual((rc, rc2), (0, 0))
                for v in leaves(d["result"]): self.assertIn(v, txt)
                for k in d["checks"]:
                    line = [l for l in txt.split("\n") if l.startswith(("  PASS  ", "  FAIL  ")) and k["check"] in l and f"[{k['citation']}]" in l]
                    self.assertTrue(line, k["check"]); self.assertTrue(any(l.startswith("  PASS" if k["pass"] else "  FAIL") for l in line), k["check"])
                    if k.get("note"): self.assertIn(k["note"], txt)
                for a in d["assumptions"]: self.assertIn(a, txt)
                for w in d["warnings"]:
                    if "PROVISIONAL" not in w: self.assertIn(w, txt)
                self.assertIn("[CALC-PROVISIONAL]" if any(p["status"] != "verified" for p in d["data_provenance"].values()) else "[CALC]", txt.split("\n")[0])
                for t in d["data_provenance"]: self.assertIn(t, txt.split("\n")[-2] if txt.endswith("\n") else txt.split("\n")[-1])
                self.assertLess(len(txt), len(js))
    def test_lookup_rule_and_errors(self):
        rc, txt = run("lookup 310.16 size=500"); self.assertEqual(rc, 0)
        for s in ("cu75=380", "al90=350", "[DATA-PROVISIONAL]", "70-187"): self.assertIn(s, txt)
        rc, txt = run("rule 240.4(B)"); d = json.loads(run("rule 240.4(B)", True)[1])
        for s in (d["body"], d["summary"], d["tag"], d["source_lines"], d["title"]): self.assertIn(s, txt)
        self.assertLess(len(txt), len(json.dumps(d, indent=1)))
        rc, txt = run("rule 240.92(B)"); self.assertEqual(rc, 0); self.assertIn("No rule card for 240.92(B)", txt); self.assertIn("[JUDGMENT]", txt)
        rc, txt = run("rule 240.6(C)"); self.assertIn("CONTAINING CARD", txt); self.assertIn("240.6 ", txt)
        rc, txt = run("rule --search tap"); self.assertIn("240.21(B)", txt)
        rc, txt = run("feeder --voltage 480 --continuous -5"); self.assertEqual(rc, 2); self.assertTrue(txt.startswith("ERROR: "))
        rc, txt = run("feeder --voltage 480 --continuous -5", True); self.assertIn("error", json.loads(txt))
    def test_lookup_says_what_to_type(self):
        """Two eval misses: a model that got a bare "N rows match" error read the CSV files by hand and took the wrong row or column."""
        rc, txt = run("lookup Ch9-T8b size=12 stranding=Stranded"); self.assertEqual(rc, 0, txt); self.assertIn("r_cu_uncoated_kft=1.98", txt)   # filter values match in any letter case
        rc, txt = run("lookup Ch9-T8b size=12"); self.assertEqual(rc, 2); self.assertIn("stranding=solid", txt); self.assertIn("stranding=stranded", txt)   # which filter to add
        rc, txt = run("lookup Ch9-T5 family=RHW size=8"); self.assertEqual(rc, 2)
        for s in ("family=THHN", "family=XHHW", "Ch9-T5b"): self.assertIn(s, txt)                                 # the values that exist, and where the other types are
        rc, txt = run("lookup Ch9-T5b family=RHW size=8"); self.assertEqual(rc, 2)
        for s in ("family=RHH ", "family=RHHNC", "without outer covering"): self.assertIn(s, txt)
        rc, txt = run("lookup Ch9-T5b family=RHHNC size=8"); self.assertEqual(rc, 0); self.assertIn("without outer covering", txt)   # the asterisk is explained beside the value
        rc, txt = run("lookup Ch9-T8b size=12 stranding=stranded")
        self.assertEqual(len([l for l in txt.split("\n") if l.startswith("  r_cu_")]), 4)                                    # a wide row prints one column per line
        rc, txt = run("lookup Ch9-T4 type=IMC trade_size=1"); self.assertEqual(rc, 2); self.assertIn("Ch9-T4b", txt)   # a third miss: Haiku computed the area from a recalled diameter
        rc, txt = run("lookup Ch9-T4b type=EMT trade_size=1"); self.assertEqual(rc, 2); self.assertIn("Ch9-T4 ", txt)
        rc, txt = run("lookup 310.16 sise=500"); self.assertEqual(rc, 2); self.assertIn("no column 'sise'", txt)
    def test_schedule_table(self):
        rc, txt = run("schedule " + EX); d = json.loads(run("schedule " + EX, True)[1]); self.assertEqual(rc, 0)
        self.assertIn("11 rows: 9 pass, 1 fail a check, 1 error", txt)
        for r in d["result"]["rows"]:
            line = [l for l in txt.split("\n") if l.startswith(f"  {r['tag']} | ")]; self.assertEqual(len(line), 1, r["tag"])
            if r["status"] == "ERROR": self.assertIn(r["error"], line[0]); continue
            for v in (r["status"], str(r["design_a"]), str(r["ocpd_a"]), r["callout"]): self.assertIn(v, line[0])
            for c in r["failed_checks"]: self.assertIn(c, txt)
            for w in r["warnings"]: self.assertIn(w, txt)
        self.assertIn("240.4(B)(1)", txt)                                    # the grouped next-size-up note keeps its citation
        self.assertLess(len(txt), 0.1 * len(json.dumps(d, indent=1)))
if __name__ == "__main__": unittest.main()
