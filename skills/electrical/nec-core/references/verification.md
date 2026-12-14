# Data verification status (NEC 2023)

## How the data got here

1. First pass: values entered by the model.
2. OCR pass: every row compared (`tools/ocr_crosscheck.py`) against the text layer of the
   uncorrected "NEC 2023 Typeset" PDF of 2026-11-11. Weak: that OCR is garbled inside tables.
3. Geometry pass: conduit area = pi/4 x ID^2, 40% column = 0.4 x area, wire area = pi/4 x d^2.
4. Scan pass, 2026-12-11: every table was transcribed from the source-scan page images by readers
   that had no access to `data/2023`, and the result diffed against the data
   (`tools/scan_crosscheck.py verification/scan_blind_2023`). Result: all 259 rows then in the data
   matched; 0 values changed. The scan prints 6 rows the data lacked, now added (below).
   The transcription also satisfies the tables' own redundant columns: Table 4 mm vs in. and
   area vs diameter 36/36, Table 5 area vs diameter 52/52, Table 8 mm2 vs circular mils 30/30,
   Table 9 ohm/km vs ohm/1000 ft 164/164 and printed effective Z vs 0.85R + 0.527X 121/121.
5. Not done: sign-off by the engineer against the printed code. Until then every table is
   `provisional`. Steps 2 to 4 were all done by the model; agreement between them is evidence, not
   verification. The scan is a 150 dpi copy; sign off against the printed book or NFPA's own viewer.

Row flags in the `xcheck` column, joined with `+`: `ocr_exact`, `ocr_gapped`, `no_ocr` (OCR pass),
`math_ok` (geometry pass), `definition` (kcmil x 1000), `scan_ok` (matches the blind scan
transcription), `SCAN_DIFF` (does not; none at present), `added_from_scan` (row absent from the
first pass, entered from the scan).
`tools/ocr_crosscheck.py --write` rewrites the whole column and drops the scan flags; if you ever
rerun it, run `tools/scan_crosscheck.py verification/scan_blind_2023 --write` afterwards.

## Article 430 motor tables (added 2026-12-12)

No first pass from recall. Two readers transcribed scan pages 353 and 365 to 367 independently and
blind; their five files are identical (90 rows), and `data/2023/t430_*.csv` is that transcription.
Flag: `from_scan+scan_ok`. The 115, 200, 208 and 460 V columns equal a fixed ratio times the 230 V
column in 129 of 130 cells; the exception is printed that way: Table 430.249, 7-1/2 hp, 460 V
reads 9.0 (19 / 2 = 9.5). Look at that cell when signing off. In Table 430.250 the 200 hp, 115 V
cell is printed blank rather than as a dash; it is empty in the data like the other dashes.
Not loaded: 430.22(E), 430.37.

## Tables added by the build team (2026-12-12)

No first pass from recall. Each table was transcribed from the scan by one reader (raw files in
`verification/scan_blind_2023/<feature>_r1/`), then by a second, independent reader who had no
access to the first reading (`..._r2/`). `tools/scan_crosscheck.py` requires the two readings to
agree cell by cell and each data row to carry the reading's values. Flag: `from_scan_r1+r2_ok`
(`from_scan_r1` alone means a second reading is still owed; `R2_DIFF` means the readers disagree).

Cells to look at when signing off:

- 310.15(B)(1)(2), 91-100 C row, Fahrenheit range: the first digit group is a broken glyph. Reader 1
  wrote `?`, reader 2 read 195 at 900 dpi, and the previous row ends at 194. Stored as 195. The
  Fahrenheit columns are not used by any calculation.
- 310.15(B)(1)(2), 21-25 C at 75 C: printed `1.2` with no trailing zero.
- 430.251(A), 10 hp at 115 V: printed 1000 (the 230 V value times two would be 600).
- Ch9-T4b IMC trade sizes 4, 5 and 6: the printed mm and inch internal diameters disagree by about
  0.4% (105.4 mm vs 4.166 in.). Both kept as printed.
- Ch9-T8b coated copper, 1500 to 2000 kcmil: the ohm/km values printed equal the uncoated ones,
  while the ohm/kFT values are about 2.9% higher. Kept as printed.
- Ch9-T5b: three printed in² areas do not match their mm² (RFH-1 block 18 AWG, KF-2 16 and 12 AWG).
- Tables 450.3(A) and (B): note marks are stored beside each percentage; check them as well as
  the numbers, because Note 1 (next higher standard rating) applies only to marked cells.

## What the scan pass changed

Rows added (were missing, so the engine reported "no trade size fits" or "fill not computed"):

- Ch9-T4 EMT trade sizes 5 and 6. The 2023 EMT sub-table runs through trade size 6.
- Ch9-T5 XHHW/XHHW-2/XHH 1250, 1500, 1750, 2000 kcmil. The THHN block stops at 1000 kcmil in print.

Citations corrected in `scripts/neccore/engine.py` (first pass used 2020 numbering):

| Was | 2023 text | Subject |
|---|---|---|
| 215.2(A)(1)(a) | 215.2(A)(1) | conductor ampacity >= noncontinuous + 125% continuous |
| 215.2(A)(1)(b) | 215.2(A)(2) | ampacity after adjustment or correction factors |
| 215.2 informational note | 215.2(A)(2) Informational Note No. 2 | 3% / 5% voltage drop |
| 215.2(A)(1) and 215.3 exceptions | 215.2(A)(1) Exception No. 1; 215.3 Exception | 100%-rated assembly |

Rows that had no OCR corroboration and now match the scan: all of Ch9-T9; 310.16 8 and 6 AWG;
310.15(B)(1)(1) 11-15 C and 16-20 C; 250.122 4000 A (500 Cu, 750 Al) and 6000 A (800 Cu,
1250 Al); 250.102(C)(1) over 600 through 1100; Ch9-T1 53% and 31%; Ch9-T4 EMT 2-1/2 (5.858, the
OCR's 5.898 was wrong) and RMC 1, 1-1/4, 2, 3; Ch9-T5 THHN 1/0; Ch9-T8 4 and 1 AWG; 240.6(A) 10 A.

One cell the blind reader could not read with certainty: Ch9-T9, 8 AWG, XL steel conduit (broken
glyph, best read 0.065). The printed ohm/km value 0.213 x 0.3048 = 0.0649 and the printed
effective Z of 0.70 both require 0.065. Look at this cell when signing off Table 9.

## Section citations used by the engine

Confirmed against the corrected transcript (`NEC 2023 (Corrected).md`): 110.14(C)(1)(a) and (b),
215.2(A)(1) with Exception No. 1, 215.2(A)(2), 215.2(A)(2) Informational Note No. 2, 215.3 and its
Exception, 240.4(B), 240.4(C), 240.4(D)(4) to (D)(8) (15/20/30 A copper, 15/25 A aluminum),
250.122(A), 250.122(B), 250.122(F), 310.10(G)(1), 310.10(G)(2), 310.15(B), 310.15(C)(1),
Chapter 9 Table 9 Note 2. The engine does not implement 240.4(D)(1) to (D)(3) (18 and 16 AWG
copper, 14 AWG copper-clad aluminum).

## Sign-off checklist

For each table open the printed code at the page shown, check every row of the CSV, then set
`"status": "verified", "verified_by": "<initials>", "verified_on": "<date>"` for that table in
`data/2023/manifest.json`.

| Table | Printed page | Scan page | Rows | File |
|---|---|---|---|---|
| 240.6(A) | 70-124 | 127 | 38 | t240_6_a.csv |
| 250.66 | 70-149 | 152 | 7 | t250_66.csv |
| 250.102(C)(1) | 70-152 | 155 | 7 | t250_102_c1.csv |
| 250.122 | 70-158 | 161 | 19 | t250_122.csv |
| 310.15(B)(1)(1) | 70-185 | 188 | 16 | t310_15_b1_1.csv |
| 310.15(C)(1) | 70-186 | 189 | 6 | t310_15_c1.csv |
| 310.16 | 70-187 | 190 | 30 | t310_16.csv |
| Ch9-T1 | 70-715 | 718 | 3 | ch9_t1.csv |
| Ch9-T4 EMT / RMC / PVC 40 | 70-716 / 70-718 / 70-719 | 719 / 721 / 722 | 12 / 12 / 12 | ch9_t4.csv |
| Ch9-T5 THHN / XHHW | 70-721 to 70-722 / 70-722 to 70-723 | 724-725 / 725-726 | 24 / 28 | ch9_t5.csv |
| Ch9-T8 (circular mils) | 70-725 | 728 | 30 | ch9_t8.csv |
| Ch9-T9 | 70-726 | 729 | 21 | ch9_t9.csv |
| 430.52(C)(1) | 70-350 | 353 | 7 | t430_52_c1.csv |
| 430.247 | 70-362 | 365 | 23 | t430_247.csv |
| 430.248 | 70-363 | 366 | 12 | t430_248.csv |
| 430.249 | 70-363 | 366 | 21 | t430_249.csv |
| 430.250 | 70-364 | 367 | 27 | t430_250.csv |
| 110.26(A)(1) | 70-68 | 71 | 3 | t110_26_a1.csv |
| 310.15(B)(1)(2) | 70-185 | 188 | 25 | t310_15_b1_2.csv |
| 310.17 | 70-188 | 191 | 30 | t310_17.csv |
| 430.32(A)(1) (untitled list) | 70-346 | 349 | 3 | t430_32_a1.csv |
| 430.32(C) (untitled list) | 70-347 | 350 | 3 | t430_32_c.csv |
| 430.72(B)(2) | 70-353 | 356 | 6 | t430_72_b2.csv |
| 430.251(A) | 70-364 | 367 | 9 | t430_251_a.csv |
| 430.251(B) | 70-365 | 368 | 27 | t430_251_b.csv |
| 450.3(A) | 70-373 | 376 | 5 | t450_3_a.csv |
| 450.3(B) | 70-374 | 377 | 2 | t450_3_b.csv |
| Ch9-T4b (ENT, FMC, IMC, LFNC-A/B/C, LFMC, PVC80, PVCA, PVCEB) | 70-716 to 70-720 | 719-723 | 89 | ch9_t4b.csv |
| Ch9-T5b (other insulation types) | 70-720 to 70-723 | 723-726 | 106 | ch9_t5b.csv |
| Ch9-T5A (compact conductors) | 70-724 | 727 | 19 | ch9_t5a.csv |
| Ch9-T8b (stranding, diameter, DC resistance) | 70-725 | 728 | 36 | ch9_t8b.csv |

Tables from `data/2023/manifest.d/*.json` are signed off in that fragment file, not in
`manifest.json`. Rule cards (`rules/2023/*.md`) carry their own `status: provisional` line; check a
card against the printed section and change that line to `verified`. `tools/check_rules.py` proves
a card's headings, line ranges, numbers and citations exist in the 2023 text, not that the
paraphrase is right.

Then run the tests and repackage from the repo root:

```
python3 -m unittest discover -s tests
python3 tools/scan_crosscheck.py verification/scan_blind_2023
python3 tools/check_rules.py     # needs the corrected transcript on this machine
cd .. && zip -r nec-core.skill nec-core -x 'nec-core/.git/*' -x '*/__pycache__/*' -x 'nec-core/evals/*'
```

## Not loaded yet

310.12(A), 310.18 to 310.21, 430.22(E), 430.37, Table 240.4(G), Table 300.5(A), Article 220 demand
tables, Table 4's 60% column, Annex C. Printed page 70-114 (end of 230.82 to the start of 230.95)
is missing from the source scan, so the 230.90 card covers only (A) and (B).

## Open questions for the engineer (collected from the builders, 2026-12-12)

Each one is a place where the script had to pick a reading. The output already flags most of them as
an assumption or `[JUDGMENT]`; the answer decides whether the default stays.

Changes a number:

- **Transformers (450.3).** Does the Note 1 next-size-up apply to cells that carry no note mark (the
  script rounds those down)? Which winding selects Table 450.3(A) versus (B)? Is Note 3 of 450.3(B)
  read as 600% / 400%? The "less than 9 A" and "less than 2 A" primary columns overlap.
- **Taps (240.21).** What "ampacity" means for a tap (the script uses the lower of the derated and
  the termination value). Does 240.4(D) still cap the terminating device on a small tap conductor?
  `--term-rating` for a main-lug panel versus a main-breaker panel. Scope of the bare "Exception"
  under 240.21(C)(2).
- **Motors (430).** 430.63 says "not less than"; the script treats the sum as a maximum, as Annex D8
  does. 430.62(A) when the installed branch device is larger than the table value. 430.62(A)
  Exception No. 1 with no rounding. 125% is applied to the derated ampacity too. Default branch
  device in `motor-feeder`. Voltage-drop basis (nameplate FLA when given, else table FLC).
- **Short circuit.** EMT defaults to the steel column of Table 9, which is the non-conservative side
  for fault current. A missing X/R is treated as pure reactance. Motor contribution model.
- **Grounding (250).** A single conductor over 1100 kcmil under Table 250.102(C)(1) Note 1. Sets
  sharing a raceway. Aluminum GEC limits.
- **Annex D.** D7(b) applies correction to the 75 C column where the engine uses the 90 C ampacity;
  should the engine get a 310.12 (dwelling service) mode? D3(a) copper and 6 conductors are inferred.

Raised by the independent review (2026-12-12), defaults kept:

- 430.62(A) tie: two branch devices of the same rating on motors with different FLCs. The script takes
  the one that gives the larger permitted sum and prints the other reading.
- 250.30 cap "not required to be larger than the derived ungrounded conductors" when the jumper is
  aluminum and the conductors copper: compared by size designation, not by conductance.
- A 601 A fuse reported as the dual-element maximum under 430.52(C)(1)(b)(2): 601 A is a standard
  fuse rating, but it belongs to the 601-6000 A class that (b)(4) governs.
- 450.3(A) Note 1(1) for adjustable breakers at 1000 V or less: rounded to Table 240.6(A), though
  available trip settings are a product list.
- Over 1000 V the transformer check now reports "no device rating selected" (not a pass): the
  commercially available ratings Note 1(2) refers to are not in the data.

Raised by the second independent review (feeder engine and quick commands, 2026-12-12), defaults kept:

- Ambient between two whole-degree rows of Table 310.15(B)(1)(1) (for example 40.5C): the hotter
  row's factor is used.
- 250.122(A) "not required to be larger than the circuit conductors": applied per set for parallel
  runs, against one set's conductor size.
- 215.2(A)(1) and (A)(2): the 125 percent ampacity is checked against the termination-temperature
  column and the corrected and adjusted ampacity against the load without the 125 percent.
- 240.4(D) small-conductor limits are applied to the device rating whatever the corrected and
  adjusted ampacity is.
- Fill for one or two conductors in the `Ch9-T4b` raceway types uses the 100 percent area times the
  Table 1 percentage, not the printed one-wire and two-wire columns (no result differed).
- 110.14(C)(1)(a): the 60C default is flagged for a device of 100 A or less and for 14 through 1 AWG
  conductors on a larger device. The text speaks of terminations "marked for 14 AWG through 1 AWG";
  the conductor size is used as the trigger because the marking is not an input.
- `vdrop` warns when a 120, 277 or 347 V circuit is run as three-phase. `feeder` still defaults to
  three-phase when `--phases` is omitted and echoes it in `inputs`.

Printed values that look odd (data kept as printed, two readers agree):

- Table 430.251(A), 10 hp at 115 V prints 1000 (the 230 V value times two would be 600).
- Table 4, IMC: the metric and inch diameters disagree at three trade sizes.
- Table 8: coated copper 1500 to 2000 kcmil ohm/km equals the uncoated value.
- Table 5: three in2 areas do not match their mm2 values.
- Annex D prints 99,000 VA in D3(a) and 12.15 in2 in D13(b); D5 rounds differently from its own rule.

Text and cross-references:

- 250.24(D) cites "250.24(C)(1)", which does not exist; 250.122(D)(2) and Annex D8 still cite
  "430.52(C)(1), Exception No. 1", which the 2023 text numbers 430.52(C)(1)(a).
- 230.90: heading and lead-in are on printed page 70-114, missing from the scan (the one rule-card gap).
- Does 240.87 reach fuses? Placement of the 430.52 multispeed exception. Item lettering in
  695.4(B)(3). Do the 110.26(A) exceptions belong to (A)(3)? Table 450.3(B) Note 2 lacks the
  breaker/fuse mixing sentence. Should Table 300.5(A) be loaded?

Where the 2023 text differed from what the builders expected from memory: 240.21(B) and (C) bar the
240.4(B) next size up for taps; the 110.16(B) threshold is 1000 A; Table 240.6(A) starts at 10 A
with 1, 3, 6 and 601 A as extra fuse ratings; the rooftop adder applies under 19 mm (3/4 in.);
250.28(D) has no 12.5% rule (it is Table 250.102(C)(1) Note 1).
