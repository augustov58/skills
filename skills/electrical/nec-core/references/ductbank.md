# Underground duct bank ampacity: Tables 315.60(C)(11), 315.60(C)(12) and Annex B Table B.2(7) (NEC 2023)

`scripts/neccore/ductbank.py`, function `ductbank`, CLI `ductbank`.

## What it does

Ampacity per circuit of three single conductors per duct (one circuit per duct) in an underground
duct bank with 1, 3 or 6 loaded ducts, from table data only:

- **2001-35,000 V** (`--class 2001-5000` or `5kv`; `--class 5001-35000` or `8kv`, `15kv`, `25kv`,
  `35kv`): Table 315.60(C)(11) copper or 315.60(C)(12) aluminum, column by cable voltage class and
  conductor rating (`--temp 90` = MV-90, `--temp 105` = MV-105; required).
- **0-2000 V** (`--class 0-2000` or `lv`): Informative Annex B Table B.2(7), column by material,
  ducts and RHO / load factor (60/50, 90/100, 120/100). The output warns that Annex B is
  informative and is usable only as an ampacity determined under engineering supervision
  (310.14(A)(1), 310.14(B)); the code table route for 0-2000 V is 310.15(A) (Tables 310.16 to
  310.21, command `feeder`).

`--circuits` (alias `--ducts`) 1, 3, 6 = Figure 315.60(D)(3) or Figure B.2(1) Detail 1, 2, 3.

Output (`result`): the table and column, the arrangement detail, `base_ampacity_a`,
`ambient_factor` with `ambient_basis` (inputs shown), `depth_factor` with `depth_basis`,
`ampacity_per_circuit_a` = base x ambient x depth. With `--kv`: `mva_per_circuit` =
sqrt(3) x kV x A / 1000. With `--load-a` or `--load-mva` (needs `--kv`): `load_a`,
`one_circuit_carries_load`, `circuits_n` (load / per-circuit ampacity, rounded up) and
`circuits_n_plus_1`, with a check that N+1 does not exceed the loaded circuits the per-circuit
value is for (all N+1 taken as loaded in the bank: engineering practice, stated).

### How the text is applied

- **Ambient, 2001-35,000 V: the equation, not the table.** 315.60(C) sends any ambient other than
  the table's to 315.60(D)(4), which allows Table 315.60(D)(4) or the equation
  I' = I sqrt((Tc - Ta') / (Tc - Ta)). Table 315.60(D)(4)'s heading (scan page 220) says its factors
  are for ambients other than 40 C (104 F), the in-air basis of 315.60(E)(2); at 16-20 C they are
  above 1.00, so on a table based on 20 C earth (315.60(F)(1)) they would raise the value at its own
  basis. The equation with Ta = 20 C, Tc = 90 or 105 C is the reading that fits; the output shows Tc,
  Ta, Ta' and the factor. This is a reading of the text and is listed in `assumptions`. Table
  315.60(D)(4) is loaded for `lookup` only.
- **Ambient, 0-2000 V:** the correction block printed at the foot of Table B.2(7) (6-10 to 26-30 C).
  A temperature between two printed rows (for example 25.5 C) takes the warmer row (stated).
  Outside 6-30 C: refused.
- **Depth.** Basis: 30 in. (750 mm) to the top of the duct bank (315.60(F)(7); Figure B.2(1) Note 1
  for Table B.2(7)). Not deeper: factor 1.00 (315.60(D)(2) last sentence; B.3(b) last sentence).
  Deeper over less than 25 percent of the run (`--deep-pct`): 1.00 (315.60(D)(2)(a); B.3(a), which
  is worded for parts deepened to avoid obstructions). Otherwise 315.60(D)(2)(b) / B.3(b):
  factor = 1 - 0.06 x (inches deeper / 12). **Assumption** (stated in the output): linear, in
  proportion for a part of a foot, not compounded; the text does not say how a part of a foot is
  treated. Default `--deep-pct 100` (the whole run at that depth) is stated in the output.
- **MV-105 terminations.** 110.40 lets terminations be based on the 90 C rating and ampacity of
  these tables unless otherwise identified; the output gives the 90 C cell of the same row.
- **Refusals.** Anything outside the table basis raises `REFUSED: <reason> [<section>]` (CLI exit 2)
  and names the route: ampacity calculated under engineering supervision (315.60(A)(1), Equation
  315.60(B); for 0-2000 V 310.14(A)(1), Equation 310.14(B)) with a Neher-McGrath program such as
  CYMCAP or ELEK. Refused: Rho other than 90 or load factor other than 100 percent
  (2001-35,000 V; 315.60(F)(3), (F)(4)); a RHO / LF pair Table B.2(7) does not print; conductor
  temperature other than 90 or 105 C (315.60(F)(5)) or other than 75 C for Table B.2(7); more than
  six circuits, or 2, 4 or 5 circuits (315.60(F)(2); for 0-2000 V the message names B.5);
  `--arrangement other` (anything not as drawn in Details 1 to 3); a size with no row; a printed
  dash (8 AWG in the 5001-35,000 V columns). No table cell is extrapolated or interpolated.

## What it does not do

- Tables 315.60(C)(1) to (C)(10) (in air), (C)(13), (C)(14) (three-conductor cable in duct),
  (C)(15) to (C)(20) (direct buried); Tables B.2(1) to B.2(6), B.2(8) to B.2(11); Figures B.2(2) to
  B.2(4) (0-5000 V, 4, 5 or 9 cables per phase); Figure B.2(1) Detail 4 (nine ducts).
- Equations 315.60(B) and 310.14(B); Figure B.3 Rho / load-factor interpolation (B.3, B.7); B.5
  factors for two or four ducts in one row.
- 315.60(D)(1) shield grounding (does not apply to (C)(11), (C)(12)); 315.60(D)(3) reduced spacing
  at enclosure entries (no derating; not modelled).
- Mutual heating from an adjacent duct bank. Annex B B.2 says 1.5 m (5 ft) between centerlines of
  the closest ducts, or 1.2 m (4 ft) between envelopes, is sufficient to prevent derating; a closer
  bank is `--arrangement other`.
- Minimum cover (305.15 for over 1000 V; 300.5), termination temperature limits for 0-2000 V
  (110.14(C)), voltage drop, short-circuit rating, conductor protection, a neutral or EGC in the duct.

## CLI

```
python3 scripts/nec.py ductbank --class 15kv --material cu --size 750 --temp MV-105 --circuits 6 --ambient 25 --depth-in 42 --kv 13.8
python3 scripts/nec.py ductbank --class lv --material cu --size 500 --circuits 6 --rho 90 --load-factor 100 --ambient 25
python3 scripts/nec.py ductbank --class 15kv --size 500 --temp 90 --circuits 3 --kv 13.8 --load-mva 15     # N and N+1
python3 scripts/nec.py lookup "315.60(C)(11)" circuits=six size=750                                     # raw row
```

Inputs: `--class`, `--material cu|al`, `--size`, `--temp` (2001 V and up), `--circuits`/`--ducts`,
`--ambient` (C, default 20), `--depth-in` (default 30), `--deep-pct` (default 100), `--rho`
(default 90), `--load-factor` (default 100), `--arrangement figure|other`, `--kv`, `--load-a`,
`--load-mva`.

Medium voltage example (first command):

```
nec-core ductbank | NEC 2023 | tag values from this output [CALC-PROVISIONAL]
INPUTS  voltage_class=15kv, material=cu, size=750, temp=MV-105, circuits=6, ambient_c=25.0, depth_in=42.0, deep_pct=100, rho=90, load_factor=100, arrangement=figure, kv=13.8
RESULT
  table: Table 315.60(C)(11) (copper), 5001-35,000 V column, MV-105 (105 C)
  arrangement: Figure 315.60(D)(3) Detail 3: 6 loaded circuits, three single conductors per duct
  base_ampacity_a: 375.0
  ambient_factor: 0.9701
  ambient_basis: Equation 315.60(D)(4): sqrt((Tc - Ta') / (Tc - Ta)) = sqrt((105 - 25) / (105 - 20)); Tc 105 C (315.60(F)(5)), Ta 20 C table earth (315.60(F)(1)), Ta' 25 C
  depth_factor: 0.94
  depth_basis: 42 in. to the top of the bank; 12 in. deeper than the 30 in. basis: 1 ft x 6 percent = 6 percent off [315.60(D)(2)(b); basis 30 in. per 315.60(F)(7)]
  ampacity_per_circuit_a: 341.98
  mva_per_circuit: 8.174
CHECKS (a FAIL is a finding to report)
  PASS  Thermal resistivity (Rho) at the table basis: 90 vs 90  [315.60(F)(4)]
  PASS  Load factor at the table basis, percent: 100 vs 100  [315.60(F)(3)]
  PASS  Conductor temperature rating in the table: 105 vs 90 or 105  [315.60(F)(5)]
  PASS  Arrangement per Figure 315.60(D)(3): Detail 3 vs Detail 1, 2 or 3  [315.60(F)(2)]
  PASS  Depth to the top of the duct bank, in.: 42.0 vs 30  [315.60(D)(2)(b)]  (12 in. deeper than the 30 in. basis: 1 ft x 6 percent = 6 percent off)
ASSUMPTIONS (state each one that the question did not settle)
  - Ambient corrected with Equation 315.60(D)(4), not Table 315.60(D)(4). [...] Reading of the text.
  - Assumption: the 6 percent per 300 mm (1 ft) derating is applied in proportion for a part of a foot and is not compounded [...]
  - The whole run is taken at 42 in. If the deeper parts total less than 25 percent of the run length, give --deep-pct (315.60(D)(2)(a)).
  - MVA per circuit = sqrt(3) x kV x A / 1000: three-phase, kV line-to-line.
  - Each duct holds the three conductors of one circuit (table title) [...]
  - 110.40 permits terminations to be based on the 90 C rating and ampacity of these tables unless otherwise identified: the 90 C value in this row is 350 A before correction. [...]
  - 315.60(A)(2): where another part of the circuit has a lower ampacity [...] Minimum cover is not checked (315.60(F)(6) points to 305.15).
TABLES USED  315.60(C)(11)  (not yet signed off by the engineer: all)
```

Low voltage example (second command):

```
nec-core ductbank | NEC 2023 | tag values from this output [CALC-PROVISIONAL]
INPUTS  voltage_class=lv, material=cu, size=500, circuits=6, ambient_c=25.0, depth_in=30, deep_pct=100, rho=90.0, load_factor=100.0, arrangement=figure
RESULT
  table: Table B.2(7) (copper), 0-2000 V, RHO 90 / LF 100, 75 C conductor
  arrangement: Figure B.2(1) Detail 3: 6 loaded circuits, three single conductors per duct
  base_ampacity_a: 273.0
  ambient_factor: 0.95
  ambient_basis: Table B.2(7) correction factors, 21-25 C row (table based on 20 C earth)
  depth_factor: 1.0
  depth_basis: 30 in. to the top of the bank; not deeper than the 30 in. basis: no adjustment [B.3(b); basis 30 in. per Figure B.2(1) Note 1]
  ampacity_per_circuit_a: 259.35
CHECKS (a FAIL is a finding to report)
  PASS  Table column for RHO / load factor: 90 / 100 vs 60 / 50, 90 / 100, 120 / 100  [Table B.2(7)]
  PASS  Arrangement per Figure B.2(1): Detail 3 vs Detail 1, 2 or 3  [Table B.2(7) title]
  PASS  Depth to the top of the duct bank, in.: 30 vs 30  [B.3(b)]  (not deeper than the 30 in. basis: no adjustment)
ASSUMPTIONS (state each one that the question did not settle)
  - [...] 310.14(A)(2) [...] 75 C conductor temperature (table title) [...]
WARNINGS
  - Annex B is informative: it is not part of the requirements of the NEC (Annex B preamble). 310.15(A) sets 0-2000 V ampacities from Tables 310.16 through 310.21 only; 310.14(A)(1) allows ampacities determined under engineering supervision as provided in 310.14(B), and Annex B (B.1) is application information for ampacities calculated under engineering supervision. Use this value only as an ampacity determined under engineering supervision; without that, the code route is Table 310.16 with 310.15(B) and 310.15(C) (command: feeder).
TABLES USED  B.2(7), B.2(7)-ambient  (not yet signed off by the engineer: all)
```

Refused case (`--rho 120`, exit code 2):

```
ERROR: REFUSED: thermal resistivity Rho 120: the tables are based on Rho 90 [315.60(F)(4)]. No table value is extrapolated or interpolated. Route: ampacity calculated under engineering supervision (315.60(A)(1), Equation 315.60(B)) with a Neher-McGrath program such as CYMCAP or ELEK (IEEE 835 per 315.60(C) Informational Note No. 1).
```

## Data

| Table id | File | Printed page | Scan page |
|---|---|---|---|
| 315.60(C)(11) | `t315_60_c11.csv` | 70-210 | 213 |
| 315.60(C)(12) | `t315_60_c12.csv` | 70-211 | 214 |
| 315.60(D)(4) | `t315_60_d4.csv` | 70-217 | 220 |
| B.2(7) | `tB_2_7.csv` | 70-766 | 769 |
| B.2(7)-ambient | `tB_2_7_ambient.csv` | 70-766 | 769 |

Each data row is reader 1's row (`verification/scan_blind_2023/ductbank_r1/`), cell for cell, with
`xcheck = from_scan_r1`; only the header names differ. Two blind readers agree on all 1019 table
cells (row labels, sizes, ranges and values). Figures 315.60(D)(3) and B.2(1) were also transcribed
by both (207 dimension fields, no difference) but are not loaded as data; the code uses only their
30 in. depth note. Printed oddities both readers report and the scan shows: Table B.2(7) aluminum
3 AWG, RHO 60 / LF 50, prints 83 (3 ducts) and 84 (6 ducts), the only place where 6 ducts exceed
3 ducts; kept as printed. Status `provisional` until the engineer signs off.

## Sources

Transcript: `NEC 2023 (Corrected).md`. 315.60 is on source pages 209-220 (printed 70-206 to
70-217); Annex B text on pages 763-764 (70-760, 70-761), Table B.2(7) on page 769 (70-766),
Figure B.2(1) on page 773 (70-770).

| Code text used | Value in code | Transcript line |
|---|---|---|
| 315.60(A)(1) tables or engineering supervision per (B) and (C) | refusal route | 14473 |
| 315.60(A)(2) lowest ampacity along the circuit; Exception lesser of 3.0 m (10 ft) or 10 percent | assumption text | 14477, 14479 |
| 315.60(B) Equation 315.60(B) under engineering supervision | refusal route | 14483-14501 |
| 315.60(C) Tables (C)(1)-(C)(20) for 2001 V to 35,000 V; other ambient per (D)(4) | tables used; ambient | 14507 |
| 315.60(C) Informational Note No. 1, IEEE 835 | refusal text | 14509 |
| 315.60(D)(2) depth modified from a figure or table; no adjustment where decreased | factor 1.00 when not deeper | 14531 |
| 315.60(D)(2)(a) deeper parts less than 25 percent of the run | `PART_PCT = 25` | 14533 |
| 315.60(D)(2)(b) 6 percent per 300 mm (1 ft) deeper, all values of rho | `PER_FT = 0.06` | 14535 |
| 315.60(D)(4) Table 315.60(D)(4) or the equation | equation used | 14547 |
| Equation 315.60(D)(4) I' = I sqrt((Tc - Ta') / (Tc - Ta)) and its terms | `fa` | 14551-14563 |
| Table 315.60(D)(4) heading: factors for ambient other than 40 C (104 F) | reason the table is not used | 14715 (title); heading on scan page 220 |
| 315.60(E)(2) in-air ambient 40 C (104 F) | reason the table is not used | 14577 |
| 315.60(F) underground tables (C)(11)-(C)(20) | scope | 14581 |
| 315.60(F)(1) ambient earth 20 C (68 F) | `EARTH_C = 20` (Ta) | 14583 |
| 315.60(F)(2) arrangement per Figure 315.60(D)(3) | circuits 1, 3, 6; refusals | 14585 |
| 315.60(F)(3) 100 percent load factor | refusal otherwise | 14587 |
| 315.60(F)(4) thermal resistance (Rho) 90 | refusal otherwise | 14589 |
| 315.60(F)(5) conductor temperatures 90 C and 105 C | `--temp`; Tc | 14591 |
| 315.60(F)(6) minimum cover per 305.15 | not checked (stated) | 14593 |
| 315.60(F)(7) maximum 750 mm (30 in.) to the top of duct banks | `BASIS_IN = 30` | 14595 |
| Table 315.60(C)(11), (C)(12) titles (three single conductors per duct) and notes (basis 315.60(F)) | assumption text | 14637, 14641, 14645, 14649 |
| Figure 315.60(D)(3) caption (Details 1, 2, 3 = one, three, six ducts on scan page 219) | arrangement text | 14709 |
| 110.40 terminations at the 90 C rating and ampacity unless otherwise identified | MV-105 assumption | 6793 |
| 310.14(A)(1) tables per 310.15 or engineering supervision per 310.14(B) | Annex B warning; refusal route | 13335 |
| 310.14(A)(2) lowest ampacity; Exception 3.0 m (10 ft) or 10 percent | assumption text | 13341, 13343 |
| 310.14(B) Equation 310.14(B) under engineering supervision | refusal route | 13363 |
| 310.15(A) 0-2000 V ampacities from Tables 310.16 through 310.21 | Annex B warning | 13383 |
| Annex B preamble: informative, not part of the requirements | Annex B warning | 44761 |
| B.1 application information for ampacities calculated under engineering supervision | Annex B warning | 44763 |
| B.2 ampacities calculated by Neher and McGrath (AIEE 57-660); adjacent banks 1.5 m (5 ft) / 1.2 m (4 ft) | refusal text; not-done list | 44765 |
| B.3 Rho and load factor modified with Figure B.3 | refusal text | 44787 |
| B.3(a) deeper parts (to avoid obstructions) less than 25 percent of the run | `PART_PCT = 25` | 44793 |
| B.3(b) 6 percent per increased 300 mm (foot); no change where decreased | `PER_FT = 0.06` | 44795 |
| B.5 two or four ducts in one horizontal row | named in the refusal | 44799-44803 |
| Table B.2(7) title: 20 C (68 F) earth, Figure B.2(1), 75 C (167 F) conductor | Ta basis, 75 C | 44887 |
| Figure B.2(1) caption; Note 1: maximum 750 mm (30 in.) to the top of duct banks | `BASIS_IN = 30` for B.2(7) | 44921 (caption); note on scan page 773 |
