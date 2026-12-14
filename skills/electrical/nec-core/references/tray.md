# Cable tray fill and tray ampacity: 392.22 and 392.80(A) (NEC 2023)

`scripts/neccore/tray.py`, functions `fill_multi`, `fill_single`, `tray_ampacity`, CLI `tray` with three modes.
Cables rated 2000 V or less only.

## What it does

- **`fill-multi`**: multiconductor cables in ladder, ventilated trough or wire mesh tray (392.22(A)(1)) or
  solid bottom tray (392.22(A)(3)). Each cable type is (count, size of its largest conductor, outside
  diameter in. from the datasheet). The rule follows the sizes:
  - all cables 4/0 AWG or larger: (A)(1)(a) sum of diameters <= tray width, or (A)(3)(a) <= 90 percent of
    the width (solid bottom);
  - all smaller than 4/0 AWG: (A)(1)(b) sum of areas <= Column 1, or (A)(3)(b) <= Column 3;
  - mixed: (A)(1)(c) sum of the areas of the cables smaller than 4/0 AWG <= Column 2, or (A)(3)(c) <=
    Column 4, where Column 2 / 4 = the printed formula `constant - k x Sd` and Sd = sum of the diameters of the
    4/0 AWG and larger cables (Table 392.22(A)(1) notes a and b).
  Output: the section applied, Sd or the sum of diameters, the area of each cable and the sum checked, the
  allowable figure, pass or fail. With `--width` it checks that width; without it, it returns the narrowest
  width in the table that complies (or none, with a warning).
- **`fill-single`**: single-conductor cables in ladder, ventilated trough or wire mesh tray, 392.22(B)(1)(a)
  to (d). Each conductor type is (count, size, insulation type or outside diameter in.). Area and diameter come
  from Chapter 9 Table 5 (THHN, THWN, THWN-2, XHHW, XHHW-2, XHH); a diameter given replaces both (area =
  pi/4 x d^2). Rules, as the text states them:
  - all 1000 kcmil or larger: (a) sum of diameters <= width;
  - all 250 through 900 kcmil: (b) sum of areas <= Column 1;
  - 1000 kcmil or larger with smaller: (c) sum of areas of those smaller than 1000 kcmil <= Column 2 =
    `constant - 1.1 x Sd`, Sd = sum of diameters of the 1000 kcmil and larger;
  - any 1/0 through 4/0 AWG present: (d) sum of all diameters <= width (alone, or with (c)).
  Sizes smaller than 1/0 AWG are refused: 392.10(B)(1)(a) sets 1/0 AWG as the smallest single conductor
  permitted in tray. The check `392.10(B)(1)(a)` is in every result.
- **`ampacity`**, `--kind single`: 392.80(A)(2). Table 310.17 value (size, `--material`, `--temp` column) x:
  - (a) 600 kcmil and larger: 75 percent uncovered, 70 percent covered;
  - (b) 1/0 AWG through 500 kcmil: 65 percent uncovered, 60 percent covered;
  - (c) `--arrangement spaced` (single layer, maintained space of one cable diameter, uncovered): 100 percent.
  "Covered" = continuously covered for more than 1.8 m (6 ft) with solid unventilated covers:
  `--solid-cover-ft` more than 6. `--required` returns the conductors per phase (ceiling of required /
  ampacity). No 310.15(C)(1) adjustment (392.80(A)(2) excludes it).
- **`ampacity`**, `--kind multi`: 392.80(A)(1). Table 310.16 value x the Table 310.15(C)(1) factor when the cable
  has more than three current-carrying conductors (`--ccc`, counted in the cable, (A)(1)(a)) x 95 percent when
  covered ((A)(1)(b)). When both apply they are multiplied (engineering practice, flagged).

### Refused, with the section named (exit code 2, `ERROR: ...`)

- cables rated over 2000 V (`--cable-rating-v`): fill 392.22(C), ampacity 392.80(B);
- channel tray (`--tray ventilated-channel|solid-channel`): 392.22(A)(5), (A)(6), (B)(2);
- a `--width` that is not a row of Table 392.22(A)(1) / (B)(1);
- single conductors smaller than 1/0 AWG (392.10(B)(1)(a)); single conductors in solid bottom tray (392.22(B)
  has no rule for it; for spaced conductors the Exception to (c) of 392.80(A)(2) sends it to 310.14(B));
- `--arrangement triangular-or-square` (392.80(A)(2)(d)): needs Table 310.20, not in the data;
- multiconductor `--arrangement spaced` in uncovered tray (392.80(A)(1)(c)): free-air ampacity per 310.14(B),
  Table B.2(3), not in the data.

## What it does not do

- 392.22(A)(2) and (A)(4) (control and/or signal cables only, 50 / 40 percent of the interior area),
  392.22(A)(5), (A)(6), (B)(2) (channel tray), 392.22(C) and 392.80(B) (over 2000 V).
- 392.80(A)(3) (multiconductor and single-conductor cables in one tray, fill percentages totalling 100 percent).
- Physical conditions: single layer, nothing placed on the 4/0 AWG and larger cables, even distribution,
  ladder rung spacing (225 mm (9 in.) for 1/0 to 4/0 AWG), listing and marking for tray use, 392.20(D) single
  layer, the (A)(1)(a) spacing widths when ampacity is taken from 392.80(A)(1)(c). They are listed as
  assumptions, not checked.
- 392.10(B): single conductors in tray sit under "In Industrial Establishments" (qualified persons only).
  The script does not decide whether a site qualifies; it says so in every single-conductor result.
- Ambient correction: none applied (30C table basis). 392.80(A) refers to ambient correction only in
  (A)(1)(c); for another ambient apply 310.15(B)(1) to the result. Tables 310.18 and 310.19 (150C and up) are
  not in the data: `--temp` is 60, 75 or 90.
- Termination temperature (110.14(C)) and 310.14(A)(2) (lowest ampacity along the run) are left to the user and
  stated as assumptions.
- Diameter of a single conductor from Chapter 9 Table 5: the Ch9-T5 data holds the area only, so the diameter
  is derived as sqrt(4 x area / pi) and flagged; the code reads a `diam_in` column instead once the data has one.

## CLI

```
python3 scripts/nec.py tray fill-multi --tray ladder|ventilated-trough|wire-mesh|solid-bottom [--width IN] --cable COUNT,SIZE,DIAM [--cable ...]
python3 scripts/nec.py tray fill-single --tray ladder|ventilated-trough|wire-mesh [--width IN] --conductor COUNT,SIZE,TYPE|DIAM [--conductor ...]
python3 scripts/nec.py tray ampacity --kind single|multi --size SIZE [--material cu|al] [--temp 60|75|90] [--solid-cover-ft FT]
        [--arrangement fill|spaced|triangular-or-square] [--ccc N] [--required A] [--tray ...]
common: --cable-rating-v V (default 600), --edition 2023; add --json after nec.py for the full structure
```

### fill-multi

```
$ python3 scripts/nec.py tray fill-multi --tray ladder --width 24 --cable 4,500,2.05 --cable 6,2,1.10
nec-core tray | NEC 2023 | tag values from this output [CALC-PROVISIONAL]
INPUTS  tray=ladder, width_in=24.0, cable_rating_v=600
RESULT
  section: 392.22(A)(1)(c)
  tray: ladder
  width_in: 24.0
  pass: yes
  basis: width given
  Sd_in: 8.2
  area_in2: 5.701991
  allowable_in2: 18.16
  cables:
    - count: 4, size: 500, diameter_in: 2.05, area_in2: 3.300636, group: 4/0 AWG or larger
    - count: 6, size: 2, diameter_in: 1.1, area_in2: 0.950332, group: smaller than 4/0 AWG
CHECKS (a FAIL is a finding to report)
  PASS  Sum of areas of the cables smaller than 4/0 AWG <= Column 2 (Sd = sum of diameters of the 4/0 AWG and larger cables): 5.702 vs 18.16  [392.22(A)(1)(c); Table 392.22(A)(1) Column 2, notes a and b]  (24 in. tray: 28 - (1.2 Sd) = 28 - 1.2 x 8.2 = 18.16 in2)
ASSUMPTIONS (state each one that the question did not settle)
  - Cable cross-sectional area = pi/4 x (outside diameter)^2 from the diameter given (cable datasheet). The NEC prints no multiconductor cable area (engineering practice).
  - A cable counts as '4/0 AWG or larger' by the conductor size given for it (its largest conductor). The sizes apply to copper and aluminum alike (392.22(A)).
  - Multiconductor power or lighting cables, or a mixture of power, lighting, control and signal cables (392.22(A)(1) lead-in). Control and/or signal cables only are 392.22(A)(2) / (A)(4): not covered.
  - Where dividers are used, the fill applies to each divided section (392.22(A)): run each section with its own width.
  - Cables rated 600 V (2000 V or less, 392.22(A)).
  - The 4/0 AWG and larger cables are installed in a single layer, with no other cables placed on them (392.22(A)(1)(c)): installation condition, not checked.
TABLES USED  392.22(A)(1)  (not yet signed off by the engineer: all)
```

### fill-single

```
$ python3 scripts/nec.py tray fill-single --conductor 16,500,XHHW-2
nec-core tray | NEC 2023 | tag values from this output [CALC-PROVISIONAL]
INPUTS  tray=ladder, cable_rating_v=600
RESULT
  rules: [392.22(B)(1)(b)]
  tray: ladder
  width_in: 12.0
  pass: yes
  basis: narrowest width in Table 392.22(B)(1) that complies
  area_in2: 11.1744
  allowable_in2: 13.0
  conductors:
    - count: 16, size: 500, diameter_in: 0.94299, area_in2: 0.6984, group: 250 through 900 kcmil, source: Chapter 9 Table 5 XHHW-2 area; diameter = sqrt(4 x area / pi), because the Ch9-T5 data holds no diameter column
CHECKS (a FAIL is a finding to report)
  PASS  Single conductors 1/0 AWG or larger (smallest size the text permits in cable tray): 500 vs 1/0  [392.10(B)(1)(a)]  (the same item requires a type listed and marked on the surface for use in cable trays: not checked)
  PASS  Sum of cross-sectional areas of all single conductors (all 250 through 900 kcmil) <= Column 1: 11.1744 vs 13.0  [392.22(B)(1)(b); Table 392.22(B)(1) Column 1]  (12 in. tray)
ASSUMPTIONS (state each one that the question did not settle)
  - Single insulated conductors are permitted in cable tray only as 392.10(B)(1) allows (392.10), and 392.10(B)(1) sits under 392.10(B) In Industrial Establishments: where conditions of maintenance and supervision ensure that only qualified persons service the tray system. Not checked; whether the site qualifies is [JUDGMENT].
  - The single conductors or conductor assemblies are evenly distributed across the tray (392.22(B)). The conductor sizes apply to copper and aluminum alike (392.22(B)).
  - Cables rated 600 V (2000 V or less, 392.22(B)).
  - Conductor diameter derived from the Chapter 9 Table 5 area as sqrt(4 x area / pi): the Ch9-T5 data holds no diameter column. Give the diameter to use the printed or datasheet value.
TABLES USED  Ch9-T5, 392.22(B)(1)  (not yet signed off by the engineer: all)
```

### ampacity

```
$ python3 scripts/nec.py tray ampacity --kind single --size 750 --material cu --temp 75
nec-core tray | NEC 2023 | tag values from this output [CALC-PROVISIONAL]
INPUTS  kind=single, size=750, material=cu, temp=75, solid_cover_ft=0.0, arrangement=fill, tray=ladder, cable_rating_v=600
RESULT
  section: 392.80(A)(2)(a)
  kind: single-conductor cables
  size: 750
  material: cu
  temp_column_c: 75
  cover: uncovered
  table: 310.17
  table_a: 785.0
  percent: 75
  ampacity_a: 588.75
CHECKS (a FAIL is a finding to report)
  PASS  Single conductor 1/0 AWG or larger (smallest size the text permits in cable tray): 750 vs 1/0  [392.10(B)(1)(a)]
  PASS  Ampacity in tray (600 kcmil and larger, uncovered: not over 75 percent of Table 310.17): 588.75  [392.80(A)(2)(a); Table 310.17]  (Table 310.17 cu 75C = 785 A)
ASSUMPTIONS (state each one that the question did not settle)
  - Single insulated conductors are permitted in cable tray only as 392.10(B)(1) allows, under 392.10(B) In Industrial Establishments (qualified persons only). Not checked; whether the site qualifies is [JUDGMENT].
  - The 310.15(C)(1) adjustment factors do not apply to single-conductor cables in cable tray (392.80(A)(2)); none applied.
  - Installed according to 392.22(B) (fill), as 392.80(A)(2)(a) and (b) require.
  - No ambient correction applied: the value is at the 30C basis of Table 310.17. 392.80(A) mentions ambient correction only in (A)(1)(c) (free-air multiconductor ampacities); for another ambient apply the 310.15(B)(1) factor to this result.
  - Temperature column 75C as given: terminations limit it per 110.14(C) (Informational Note to 392.80(A)).
  - 392.80(A) makes the result subject to 310.14(A)(2): where more than one ampacity applies along the circuit (in and out of the tray), the lowest governs, except as its exception allows.
  - Cables rated 600 V (2000 V or less, 392.80(A)).
TABLES USED  310.17  (not yet signed off by the engineer: all)
```

## Sources

Transcript: `NEC 2023 (Corrected).md`. 392.10 is on source page 268 (printed 70-265); 392.22(A) to (A)(2) on 269
(70-266); Table 392.22(A)(1) and (A)(3) to (A)(6) on 270 (70-267), the (A)(6) items on 271 (70-268); 392.22(B) on 271; Table 392.22(B)(1) on
272 (70-269); 392.80(A) on 272 and 273 (70-269, 70-270). Table values: `data/2023/t392_22_a1.csv` (scan page 270),
`t392_22_b1.csv` (scan page 272), both read from the page images by two blind readers (`verification/scan_blind_2023/tray_r1`, `tray_r2`).

| Code text used | Value in code | Transcript line |
|---|---|---|
| 392.10 lead-in: single insulated conductors in tray only per 392.10(B)(1) | assumption | 18249 |
| 392.10(B): industrial establishments, qualified persons only | assumption ([JUDGMENT] whether a site qualifies) | 18253 |
| 392.10(B)(1)(a): single conductors 1/0 AWG or larger, listed and marked for tray; rung spacing 225 mm (9 in.) for 1/0 to 4/0 AWG | refusal below 1/0; check; assumption | 18257 |
| 392.10(B)(1)(c): single EGC 4 AWG or larger | named in the refusal message | 18261 |
| 392.20(C): parallel single conductors in groups of one per phase | assumption | 18313 |
| 392.20(D): 1/0 to 4/0 AWG single conductors in a single layer | assumption | 18317 |
| 392.22(A): 2000 V or less; sizes apply to Al and Cu; dividers | `MAX_V = 2000`; assumptions | 18321 |
| 392.22(A)(1) lead-in: power/lighting or mixture with control and signal | assumption | 18323 |
| 392.22(A)(1)(a): all 4/0 AWG or larger, sum of diameters <= width, single layer; spacing widths with 392.80(A)(1)(c) | check; assumptions | 18325 |
| 392.22(A)(1)(b): all smaller than 4/0 AWG, sum of areas <= Column 1 | check | 18327 |
| 392.22(A)(1)(c): smaller than 4/0 AWG area <= Column 2; 4/0 and larger single layer, nothing on them | check; assumption | 18329 |
| 392.22(A)(2): control/signal only, 50 percent, 150 mm (6 in.) | not covered | 18331 |
| Table 392.22(A)(1) title | data | 18335 (image 18337, page 270) |
| Table 392.22(A)(1) note a: Columns 2 and 4 calculated | `const - sd x Sd` from the data row | 18339 |
| Table 392.22(A)(1) note b: Sd = sum of diameters of 4/0 AWG and larger cables | Sd | 18341 |
| 392.22(A)(3)(a): solid bottom, sum of diameters <= 90 percent of width | `SOLID_A3A = 0.90` | 18345 |
| 392.22(A)(3)(b) / (c): Column 3 / Column 4 | checks | 18347 / 18349 |
| 392.22(A)(4): solid bottom control/signal only, 40 percent | not covered | 18351 |
| 392.22(A)(5), (A)(6): ventilated / solid channel | refusal | 18357-18369 |
| 392.22(B): 2000 V or less; evenly distributed; sizes apply to Al and Cu | assumptions | 18371 |
| 392.22(B)(1)(a): all 1000 kcmil or larger, sum of diameters <= width | check | 18375 |
| 392.22(B)(1)(b): all 250 through 900 kcmil, sum of areas <= Column 1 | check | 18377 |
| 392.22(B)(1)(c): 1000 kcmil and larger with smaller, area of those smaller than 1000 kcmil <= Column 2 | check | 18379 |
| 392.22(B)(1)(d): any 1/0 through 4/0 AWG, sum of all diameters <= width | check | 18381 |
| 392.22(B)(2): ventilated channel, 50, 75, 100, 150 mm (2, 3, 4, 6 in.) | refusal | 18383 |
| 392.22(C): over 2000 V | refusal | 18385 |
| Table 392.22(B)(1) title | data | 18417 (image 18419, page 272) |
| Table 392.22(B)(1) note a: Column 2 calculated | `const - sd x Sd` from the data row | 18421 |
| Table 392.22(B)(1) note b: Sd = sum of diameters of 1000 kcmil and larger | Sd | 18423 |
| 392.80(A) Informational Note: 110.14(C) | assumption | 18451 |
| 392.80(A)(1): Table 310.16 (and 310.18), subject to (a) to (c) and 310.14(A)(2) | base value; assumption | 18453 |
| 392.80(A)(1)(a): 310.15(C)(1) only for more than three CCC, counted in the cable | `--ccc`, factor if > 3 | 18455 |
| 392.80(A)(1)(b): covered more than 1.8 m (6 ft), solid unventilated, 95 percent | `COVER_FT = 6`, `MULTI_COVERED = 95` | 18467 |
| 392.80(A)(1)(c): single layer, one cable diameter spacing, free-air per 310.14(B) (ambient-corrected) | refusal; ambient note | 18469 (note 18471) |
| 392.80(A)(2): 310.14(A)(2); no 310.15(C)(1) adjustment in tray; (a) to (d) | assumptions | 18473 |
| 392.80(A)(2)(a): 600 kcmil and larger, 75 percent uncovered, 70 percent covered more than 1.8 m (6 ft) | `SINGLE_PCT["a"] = (75, 70)` | 18475 |
| 392.80(A)(2)(b): 1/0 AWG through 500 kcmil, 65 percent uncovered, 60 percent covered | `SINGLE_PCT["b"] = (65, 60)` | 18477 |
| 392.80(A)(2)(c): single layer, one cable diameter, uncovered, 1/0 AWG and larger, Table 310.17 | 100 percent | 18479 |
| 392.80(A)(2) Exception to (c): solid bottom, 310.14(B) | refusal | 18481 |
| 392.80(A)(2)(d): triangular or square, 2.15 x O.D., messenger ampacity (note: Table 310.20) | refusal | 18483 (note 18485) |
| 392.80(A)(3): combinations, 100 percent | not covered | 18487-18491 |
| 392.80(B): over 2000 V | refusal | 18493 |
| 310.14(A)(2) and its exception: lowest ampacity along the circuit | assumption | 13341, 13343 |
| 310.15(B)(1): ambient correction for other ambients | assumption | 13405 |
| 310.15(C)(1): adjustment for more than three CCC, Table 310.15(C)(1) | factor | 13431, 13487 |
