"""Golden cases from NEC 2023 Informative Annex D: the code's own worked examples, so the expected
values do not come from the model that wrote the engine. Inputs and expectations load from
tests/annexd_cases.json, which records what the Annex prints (transcript line or scan page).
Where the engine disagrees with the Annex the test is an expectedFailure stating both values and a
reading of why; the engine is not changed to match. references/annexd.md maps every example to the
capability that would reproduce it.
Run: python3 -m unittest discover -s tests -v"""
import json, math, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from neccore import Tables, size_feeder
from neccore.data import SIZES

with open(os.path.join(HERE, "annexd_cases.json")) as f: CASES = {c["id"]: c for c in json.load(f)["cases"]}
def G(cid, k): return CASES[cid]["given"][k]
def R(cid, k): return CASES[cid]["results"][k]["value"]

def min_size(t, amps, material, temp):
    """Smallest Table 310.16 size whose ampacity in the given column is >= amps."""
    for s in SIZES:
        try:
            if t.ampacity(s, material, temp)[0] >= amps - 1e-9: return s
        except LookupError: pass   # column prints no value for this size
    raise LookupError(f"no {material} {temp}C size carries {amps} A")

def conductor(**kw): return size_feeder(**kw)["result"]["conductor"]

class CaseFile(unittest.TestCase):
    def test_every_example_encoded_with_sources(self):
        # 19 example headings in Annex D (lines 45529-46799); D6, D7 and D13 are split into their printed parts.
        self.assertEqual(list(CASES), ["D1(a)", "D1(b)", "D2(a)", "D2(b)", "D2(c)", "D3", "D3(a)", "D4(a)", "D4(b)", "D5(a)", "D5(b)", "D6(A)", "D6(B)",
                                       "D7(a)", "D7(b)", "D7(c)", "D8", "D9", "D10", "D11", "D12", "D13(a)", "D13(b)", "D13(c)", "D13(d)"])
        for cid, c in CASES.items():
            for k in ("title", "exercises", "capability", "drivable", "lines", "given", "results", "table_values", "flags"): self.assertIn(k, c, cid)
            for k, r in list(c["results"].items()) + [(tv["kind"], tv) for tv in c["table_values"]]:
                self.assertTrue("line" in r or "scan_page" in r, f"{cid} {k} has no source")
                if "line" in r: self.assertTrue(45513 <= r["line"] <= 46869, f"{cid} {k} line {r['line']} is outside Annex D")

class TableValues(unittest.TestCase):
    """Every table value the Annex quotes, checked against data/2023 where the table is loaded."""
    def test_quoted_table_values(self):
        t = Tables(2023); checked = skipped = 0
        for cid, c in CASES.items():
            for tv in c["table_values"]:
                k = tv["kind"]
                if k == "not_in_data": skipped += 1; continue
                if k == "ampacity": got = t.ampacity(tv["size"], tv["material"], tv["temp"])[0]
                elif k == "ambient_factor": got = t.ambient_factor(tv["ambient_c"], tv["temp"])[0]
                elif k == "adjustment_factor": got = t.adjustment_factor(tv["ccc"])[0]
                elif k == "egc": got = t.egc(tv["ocpd"], tv["material"])[0]
                elif k == "motor_flc": got = t.motor_flc(tv["hp"], tv["volts"])[0]
                elif k == "motor_pct": got = float(t.one("430.52(C)(1)", lambda r: r["key"] == tv["key"])[0][tv["column"]])
                elif k == "next_std": got = t.next_ocpd(tv["amps"])[0]
                elif k == "largest_std_not_over": got = max(s for s in t.std_ocpd() if s <= tv["pct"] / 100 * tv["of_a"] + 1e-9)
                elif k == "min_size": got = min_size(t, tv["amps"], tv["material"], tv["temp"])
                elif k == "wire_area": got = round(t.wire_area(tv["size"], tv["family"])[0], 3)
                elif k == "wire_diameter": got = round(math.sqrt(4 * t.wire_area(tv["size"], tv["family"])[0] / math.pi), 3)   # Ch9-T5 data holds area only
                else: raise AssertionError(f"{cid}: no checker for kind {k}")
                with self.subTest(case=cid, kind=k, src=tv.get("line", tv.get("scan_page"))): self.assertEqual(got, tv["value"])
                checked += 1
        self.assertEqual((checked, skipped), (44, 23))   # 23 quoted values sit in tables not loaded (220.x, 392.22, 430.22(E), 620.14, 630.11, 310.12(A))

    def test_D7c_table_matches_310_16_at_75C(self):
        # Annex D7 table (scan p.847, identical to Table 310.12(A), scan p.186): smallest size whose 75C ampacity >= 83% of the rating.
        t = Tables(2023); pct = G("D7(c)", "pct_of_rating") / 100
        for rating, cu, al in R("D7(c)", "rows"):
            for m, want in (("cu", cu), ("al", al)):
                with self.subTest(rating=rating, material=m): self.assertEqual(min_size(t, pct * rating, m, 75), want)

class D3Store(unittest.TestCase):
    def test_feeder_ocpd_and_conductor(self):
        # Annex lines 45905-45921. Sign and show window (7,200 VA) take 125%; the 9,120 VA general lighting already includes it
        # (Table 220.42(A) unit load, line 45909), so it goes in as noncontinuous with the 12,200 VA receptacle load.
        # design = (12200 + 9120)/240 + 1.25*7200/240 = 88.83 + 37.5 = 126.33 A -> 150 A; 1 AWG Cu 75C (130) >= 126.33, 2 AWG (115) short.
        v = G("D3", "voltage")
        r = size_feeder(voltage=v, phases=G("D3", "phases"), continuous_a=G("D3", "continuous_needing_125pct_va") / v,
                        noncontinuous_a=(G("D3", "noncontinuous_va") + G("D3", "continuous_125pct_already_included_va")) / v,
                        material="cu", term_temp=G("D3", "termination_c"))["result"]
        self.assertEqual(round(r["design_a"]), R("D3", "ocpd_basis_a"))
        self.assertEqual((r["ocpd_a"], r["conductor"]), (R("D3", "ocpd_a"), R("D3", "conductor")))

class D3aIndustrial(unittest.TestCase):
    def feeder(self, **kw):
        k = G("D3(a)", "voltage") * math.sqrt(3)   # VA to A, 3-phase
        args = dict(voltage=G("D3(a)", "voltage"), continuous_a=G("D3(a)", "continuous_va") / k, noncontinuous_a=G("D3(a)", "noncontinuous_va") / k,
                    material="cu", insulation=G("D3(a)", "insulation"), term_temp=G("D3(a)", "termination_c"), ambient_c=G("D3(a)", "ambient_c"),
                    ccc=G("D3(a)", "ccc_in_raceway"), neutral_is_ccc=True)
        args.update(kw); return size_feeder(**args)["result"]

    def test_ocpd_conductor_derating_egc(self):
        # continuous 56,600 VA = 68.08 A, noncontinuous 38,900 VA = 46.79 A; design 46.79 + 1.25*68.08 = 131.89 A (Annex 132) -> 150 A.
        # conditions of use: 1/0 XHHW-2 170*0.96*0.70 = 114.24 < 114.87 A load; 2/0 195*0.672 = 131.04 (Annex 131) passes.
        # 240.4(B): next standard above 131.04 is 150. EGC for 150 A from Table 250.122 is 6 AWG. Raceway fill is not asserted
        # (the engine fills one circuit per raceway; the Annex has two feeders in one raceway and does not size it).
        r = self.feeder()
        self.assertEqual(round(r["design_a"]), R("D3(a)", "ocpd_min_a"))
        self.assertEqual((r["ocpd_a"], r["conductor"], r["egc"]), (R("D3(a)", "ocpd_a"), R("D3(a)", "conductor"), R("D3(a)", "egc")))
        self.assertEqual(round(r["ampacity"]["derated"]), R("D3(a)", "conductor_adjusted_ampacity_a"))
        self.assertEqual(r["ampacity"]["base_per_set"], R("D3(a)", "conductor_ampacity_2_0_90c_a"))

    def test_100pct_rated_ocpd(self):
        # 215.3 Exception: OCPD >= load 114.87 A -> 125 A (Annex line 45959)
        self.assertEqual(self.feeder(ocpd_100pct_rated=True)["ocpd_a"], R("D3(a)", "ocpd_100pct_a"))

    def test_termination_governs_at_normal_temperature(self):
        # line 45977: 30C and no neutrals (6 CCC, 0.80): 1 AWG 145*0.8 = 116 >= 114.87 passes the raceway, but its 75C 130 A < 131.89,
        # so the termination result 1/0 governs.
        a = G("D3(a)", "alt_case")
        r = self.feeder(ambient_c=a["ambient_c"], ccc=a["ccc_in_raceway"], neutral=a["neutrals_in_feeders"], neutral_is_ccc=False)
        self.assertEqual(r["conductor"], R("D3(a)", "alt_30c_no_neutral_conductor"))

class D7DwellingService(unittest.TestCase):
    """310.12: dwelling service conductors may carry 83% of the service rating. size_feeder has no 310.12 option, so two framings:
    load-only (the 83% ampacity fed as the load, OCPD chosen by the engine) and rating-as-OCPD (the service rating fed as --ocpd)."""
    # cells where the engine, given ocpd=rating, picks one size larger than the Annex (worked 2026-12-12):
    # Cu 100 A: 4 has 85 A at 75C, next standard 90 < 100 -> engine 3.   Cu 110 A: 3 (100 A) -> next 100 < 110 -> engine 2.
    # Cu 175 A: 1/0 (150 A) -> 150 < 175 -> engine 2/0.  Cu 200 A: 2/0 (175) -> 175 < 200 -> 3/0.  Cu 225 A: 3/0 (200) -> 200 < 225 -> 4/0.
    # Cu 400 A: 400 kcmil (335) -> 350 < 400 -> 500.  Al 100 A: 2 (90) -> 90 < 100 -> 1.  Al 110 A: 1 (100) -> 100 < 110 -> 1/0.
    # Al 300 A: 350 (250) -> 250 < 300 -> 400.  Al 400 A: 600 (340) -> 350 < 400 -> 700.
    DIFF_310_12 = {(100, "cu"), (110, "cu"), (175, "cu"), (200, "cu"), (225, "cu"), (400, "cu"), (100, "al"), (110, "al"), (300, "al"), (400, "al")}

    def cells(self):
        pct = G("D7(c)", "pct_of_rating") / 100
        for rating, cu, al in R("D7(c)", "rows"):
            for m, want in (("cu", cu), ("al", al)): yield rating, pct * rating, m, want

    def test_D7a_83pct_rule(self):
        self.assertAlmostEqual(G("D7(a)", "service_rating_a") * G("D7(a)", "pct_of_rating") / 100, R("D7(a)", "required_ampacity_a"))

    def test_D7a_load_only(self):
        # 145.25 A: 1/0 Cu 75C 150 (1 AWG 130 short); 3/0 Al 75C 155 (2/0 Al 135 short)
        for m in ("cu", "al"):
            with self.subTest(material=m):
                self.assertEqual(conductor(voltage=G("D7(a)", "voltage"), phases=1, noncontinuous_a=R("D7(a)", "required_ampacity_a"), material=m), R("D7(a)", f"conductor_{m}"))

    def test_D7c_load_only(self):
        for rating, amps, m, want in self.cells():
            with self.subTest(rating=rating, material=m): self.assertEqual(conductor(voltage=G("D7(c)", "voltage"), phases=1, noncontinuous_a=amps, material=m), want)

    def test_D7c_rating_as_ocpd_where_engine_agrees(self):
        for rating, amps, m, want in self.cells():
            if (rating, m) in self.DIFF_310_12: continue
            with self.subTest(rating=rating, material=m): self.assertEqual(conductor(voltage=240, phases=1, noncontinuous_a=amps, material=m, ocpd=rating), want)

    @unittest.expectedFailure
    def test_D7c_rating_as_ocpd_310_12_relief(self):
        # ENGINE vs ANNEX (10 of 22 cells, listed above; the 175 A Cu cell is D7(a): Annex 1/0, engine 2/0).
        # Reading: the Annex applies 310.12, which lets an 83%-ampacity conductor sit on the full service rating. The engine has no
        # 310.12 option and applies 240.4(B) against the rating, so where the next standard size above the conductor's 75C ampacity
        # is below the rating it upsizes. Option the engine lacks, not a table error (test_D7c_table_matches_310_16_at_75C passes).
        for rating, amps, m, want in self.cells():
            if (rating, m) not in self.DIFF_310_12: continue
            with self.subTest(rating=rating, material=m): self.assertEqual(conductor(voltage=240, phases=1, noncontinuous_a=amps, material=m, ocpd=rating), want)

    @unittest.expectedFailure
    def test_D7b_correction_applied_to_90C_ampacity(self):
        # ENGINE vs ANNEX: 175 A service, 145.25 A, 38C, XHHW-2. Annex 2/0 Cu and 4/0 Al; engine 1/0 Cu and 3/0 Al.
        # Annex: 145.25/0.91 = 159.6 A, then looked up in the 75C column (2/0 Cu 175, 4/0 Al 180; 1/0 Cu 150 and 3/0 Al 155 short).
        # Engine: 1/0 Cu 170*0.91 = 154.7 >= 145.25 with 75C 150 >= 145.25; 3/0 Al 175*0.91 = 159.25 with 75C 155, both pass.
        # Reading: different assumption. 310.12's last paragraph (transcript line 13325) and 110.14(C) (line 6359) let the correction
        # apply to the 90C ampacity, which is what the engine does; the Annex result is one size conservative in both materials.
        # (With ocpd=175 the engine gives 2/0 Cu, matching only by way of 240.4(B), and still 3/0 Al.)
        for m in ("cu", "al"):
            with self.subTest(material=m):
                self.assertEqual(conductor(voltage=G("D7(b)", "voltage"), phases=1, noncontinuous_a=R("D7(b)", "required_ampacity_a"), material=m,
                                           insulation=G("D7(b)", "insulation"), ambient_c=G("D7(b)", "ambient_c")), R("D7(b)", f"conductor_{m}"))

class BranchCircuits(unittest.TestCase):
    def test_range_branch_circuit_conductors(self):
        # Annex amperes as printed, 60C and 75C terminations both (110.14(C)(1)(a) defaults to 60C at 100 A or less):
        # D4(a) 33 A -> 35 A device; 10 AWG limited to 30 A by 240.4(D) -> 8 AWG.  D4(b) 27 A -> 30 A; 10 AWG (60C 30) -> 10 AWG.
        # D5(a) 38 A -> 40 A; 10 AWG limited to 30 A -> 8 AWG.            D5(b) 31 A -> 35 A -> 8 AWG.
        # The Annex cites 210.19(C) (40 A minimum for ranges of 8-3/4 kW or more); the engine gets the same size through 240.4(D).
        for cid in ("D4(a)", "D4(b)", "D5(a)", "D5(b)"):
            for tt in (60, 75):
                with self.subTest(case=cid, term_temp=tt):
                    self.assertEqual(conductor(voltage=G(cid, "voltage"), phases=1, noncontinuous_a=R(cid, "range_circuit_a"), term_temp=tt), R(cid, "range_circuit_conductor"))

    def test_D5b_space_heating_circuits(self):
        # 29 A over two 20-A 2-pole circuits (even split assumed): 14 AWG limited to 15 A by 240.4(D) -> 12 AWG.
        cid = "D5(b)"
        self.assertEqual(conductor(voltage=G(cid, "voltage"), phases=1, noncontinuous_a=R(cid, "space_heating_a") / G(cid, "space_heating_circuits"),
                                   ocpd=G(cid, "space_heating_circuit_ocpd_a")), R(cid, "space_heating_conductor"))

if __name__ == "__main__": unittest.main()
