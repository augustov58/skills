# data_raceway: Chapter 9 Tables 4, 5, 5A and 8 (the parts not loaded before)

Data only. Four tables are transcribed from the scan of NEC 2023 Chapter 9 and registered in
`data/2023/manifest.d/data_raceway.json`. The feature adds no Python module and no CLI command. The
generic `lookup`, `t.rows(id)` and `t.one(id, pred)` read the tables. Every table is
`provisional` until the engineer signs it off.

**What it does not do.** It does not touch `Ch9-T4`, `Ch9-T5` or `Ch9-T8`, and `feeder` sizes
raceways for EMT, RMC, IMC, PVC40 and PVC80 with `Ch9-T5` (THHN, XHHW) conductors only. It does not
transcribe the following:
- the Table 4 60 % column;
- any Table 4 mm² area column;
- the Table 4 trade sizes printed as dashes.

| Table id | File | Rows | Printed pages | Scan pages |
|---|---|---|---|---|
| `Ch9-T4b` | `ch9_t4b.csv` | 89 | 70-716 to 70-720 | 719-723 |
| `Ch9-T5b` | `ch9_t5b.csv` | 106 | 70-720 to 70-723 | 723-726 |
| `Ch9-T5A` | `ch9_t5a.csv` | 19 | 70-724 | 727 |
| `Ch9-T8b` | `ch9_t8b.csv` | 36 | 70-725 | 728 |

The raw transcription, exactly as read, is in `verification/scan_blind_2023/data_raceway_r1/`, one
CSV per table. In those files, a printed dash is an empty cell and an illegible cell would be `?`.
No cell was illegible. The raw files keep the dash rows and the columns the data files leave out:
- Table 4: the metric designator;
- Table 5: the mm and mm² columns;
- Table 8: the printed circular mils.

## CLI usage

```
python3 scripts/nec.py lookup Ch9-T4b type=IMC trade_size=2
python3 scripts/nec.py lookup Ch9-T5b family=TW size=12
python3 scripts/nec.py lookup Ch9-T5A size=500
python3 scripts/nec.py lookup Ch9-T8b size=12 stranding=stranded
python3 scripts/nec.py columns Ch9-T8b
```

`size` is normalised (`500 kcmil` = `500`). `trade_size` must be written as in the CSV (`1-1/4`, `3/8`).

## Ch9-T4b: conduit and tubing (Table 4)

**Columns:**
- `type`, `trade_size`;
- `id_in` and `id_mm`, the nominal internal diameter;
- `area100_in2`, the total area;
- `area40_in2`, the over-2-wires column;
- `area53_in2`, the 1-wire column;
- `area31_in2`, the 2-wires column;
- `xcheck`.

Values are as printed. For example, ENT prints `1.36` and `1.59` in. with two decimals and `52` mm with none.

| `type` | Printed sub-table heading | Lines printed | Rows written | Dash lines omitted |
|---|---|---|---|---|
| `ENT` | Article 362, ENT | 9 | 6 | 2-1/2, 3, 3-1/2 |
| `FMC` | Article 348, FMC | 11 | 11 | none |
| `IMC` | Article 342, IMC | 13 | 12 | 3/8 |
| `LFNC-A` | Article 356, LFNC-A (footnote: 356.2(1)) | 7 | 7 | none |
| `LFNC-B` | Article 356, LFNC-B (footnote: 356.2(2)) | 7 | 7 | none |
| `LFNC-C` | Article 356, LFNC-C (footnote: 356.2(3)) | 7 | 7 | none |
| `LFMC` | Article 350, LFMC | 13 | 11 | 5, 6 |
| `PVC80` | Article 352, rigid PVC, Schedule 80 | 13 | 12 | 3/8 |
| `PVCA` | Article 352, Type A rigid PVC | 12 | 10 | 5, 6 |
| `PVCEB` | Article 352, Type EB rigid PVC | 12 | 6 | 1/2, 3/4, 1, 1-1/4, 1-1/2, 2-1/2 |
| total | | 104 | 89 | 15 |

**Page spans:**
- ENT: 70-716.
- FMC: 70-716 to 70-717.
- IMC, LFNC-A, LFNC-B: 70-717.
- LFNC-C, LFMC: 70-718.
- PVC80: 70-718 to 70-719.
- PVCA: 70-719.
- PVCEB: 70-719 to 70-720.

## Ch9-T5b: insulated conductors and fixture wires (Table 5)

**Columns:**
- `family`, a short code I assigned;
- `type_cell`, the Type cell exactly as printed, including its asterisks and their placement;
- `size`, `diam_in`, `area_in2`, `xcheck`.

Each printed line belongs to exactly one family, and (`family`, `size`) is unique. A type that is
printed in several cells (TW, RHH*, XF, Z, TFE) appears under more than one family. To find every
row for one type, match its token in `type_cell`. For example, RHH* (without outer cover) at size 6
and larger is the shared TW cell.

| `family` | `type_cell` as printed (sizes) | Lines printed = written |
|---|---|---|
| `RFH2` | RFH-2, FFH-2, RFHH-2 (18, 16) | 2 |
| `RHH` | RHH, RHW, RHW-2 (14 to 2000) | 28 |
| `SF2` | SF-2, SFF-2 (18, 16, 14) | 3 |
| `SF1` | SF-1, SFF-1 (18) | 1 |
| `TF` | RFH-1, TF, TFF, XF, XFF (18); TF, TFF, XF, XFF (16) | 2 |
| `TW` | TW, XF, XFF, THHW, THW, THW-2 (14); TW, THHW, THW, THW-2 (12, 10, 8); TW, THW, THHW, THW-2, RHH*, RHW*, RHW-2* (6 to 2000) | 1 + 3 + 24 = 28 |
| `RHHNC` | RHH*, RHW*, RHW-2* (14, 8); RHH*, RHW*, RHW-2*, XF, XFF (12); `RHH,* RHW,* RHW-2,* XF, XFF` (10) | 4 |
| `TFN` | TFN, TFFN (18, 16) | 2 |
| `PF` | PF, PGFF, PGF, PFF, PTF, PAF, PTFF, PAFF (18, 16); the same plus TFE, FEP, PFA, FEPB, PFAH (14) | 3 |
| `TFE` | TFE, FEP, PFA, FEPB, PFAH (12 to 2); TFE, PFAH, PFA (1); TFE, PFA, PFAH, Z (1/0 to 4/0) | 7 + 1 + 4 = 12 |
| `ZF` | ZF, ZFF, ZHF (18, 16); Z, ZF, ZFF, ZHF (14) | 3 |
| `Z` | Z (12 to 1) | 8 |
| `KF2` | KF-2, KFF-2 (18 to 10) | 5 |
| `KF1` | KF-1, KFF-1 (18 to 10) | 5 |
| total | | 106 |

**Pages.** The THHN and XHHW blocks are already in `Ch9-T5` and are not repeated here.
- 70-720: RFH2 through TF 18.
- 70-721: TF 16 through TFN.
- 70-722: PF through Z.
- 70-723: KF2 and KF1.

The asterisk means RHH, RHW and RHW-2 without outer covering (transcript line 44417).

## Ch9-T5A: compact conductors (Table 5A)

**Columns.** One row per printed size: 8, 6, 4, 2, 1, 1/0 to 4/0, 250, 300, 350, 400, 500, 600,
700, 750, 900, 1000. The table prints no 3 AWG and no 800 kcmil. Each row has:
- `bare_diam_mm`, `bare_diam_in`;
- `<t>_diam_mm`, `<t>_diam_in`, `<t>_area_mm2`, `<t>_area_in2` for `t` = `rhh`, `thw`, `thhn`, `xhhw`.

**Column groups.** These are the printed groups "Type RHH*", "Types THW and THHW", "Type THHN" and
"Type XHHW". The data uses the short codes above. The RHH asterisk means without outer covering
(line 44425). Dimensions are from industry sources (line 44427).

**Dash cells.** THHN at size 8 is printed as dashes and is left empty. 19 lines were printed and 19 written.

## Ch9-T8b: conductor properties (Table 8)

**Columns:**
- `size`;
- `stranding` (`solid` when the printed quantity is 1, else `stranded`);
- `nominal_mm2`, the printed size area;
- `strand_qty`, `strand_diam_mm`, `strand_diam_in`. The strand diameter is empty on solid lines, where it is printed as a dash.
- `od_mm`, `od_in`, `overall_mm2`, `overall_in2`;
- `r_cu_uncoated_km`, `r_cu_uncoated_kft`, `r_cu_coated_km`, `r_cu_coated_kft`, `r_al_km`, `r_al_kft`. These are DC ohms at 75 °C, per km and per 1000 ft.

The circular mils stay in `Ch9-T8`. The printed values match it in every row where they are printed.
Kcmil sizes print a dash for circular mils.

**Lines.**
- Sizes 18, 16, 14, 12, 10 and 8 each print a solid line and a stranded line.
- Sizes 6 to 2000 print one stranded line each.
- Total: 6 × 2 + 24 = 36 lines printed and written.

To look up a size that has two lines, give `stranding=` as well as the size.

## Reading method and checks

**Rendering.** Pages were rendered with PyMuPDF from the marked-up PDF in bands. Pass 1 was done at 300 to 400 dpi.

**Pass 2.** Every row was read again from fresh crops at a different zoom:
- Table 4: 600 dpi, three column groups.
- Table 5: 500 dpi for values, 450 dpi for type cells and sizes.
- Table 5A: 550 dpi.
- Table 8: 500 dpi. Its nominal mm² column was read again at 350 dpi.

The two passes are identical in every cell. Both passes were done by the same reader, and pass 2
was read with pass 1 already known, so they are not independent blind readings. The second blind
reader is still needed.

**Tests.** `tests/test_data_raceway.py` checks every row against identities taken from the tables.
"ulp" below means one unit in the last printed place.

| Table | Identity | Tolerance |
|---|---|---|
| 4 | pi/4 × ID² = 100 % area | 0.0025 in² (as in `tests/test_engine.py`) |
| 4 | 40, 53, 31 % columns = that share of the 100 % area | 0.0011 in² |
| 4 | mm / 25.4 = in. | 0.006 in. (as in `tools/scan_crosscheck.py`) |
| 5 | pi/4 × d² = area | max(0.0006, 0.2 %) (as in `tools/scan_crosscheck.py`) |
| 5 | mm / 25.4 = in. | half an ulp on each side |
| 5 | mm² / 645.16 = in² | max(0.1 %, half an ulp on each side). Some mm² cells print only 4 significant figures. |
| 5A | pi/4 × d² = area | max(0.0006, 0.2 %) |
| 5A | mm / 25.4 = in. | half an ulp on each side |
| 5A | mm² / 645.16 = in² | max(0.1 %, half an ulp on each side) |
| 8 | mm / 25.4 = in.; mm² / 645.16 = in²; ohm/km × 0.3048 = ohm/kFT | one ulp on each side |
| 8 | circular mils × pi/4 × 0.0254² = nominal mm² | 0.5 % |
| 8 | solid lines: OD in mils = √cmil | half an ulp |
| 8 | solid lines: overall area = nominal area | half an ulp |
| 8 | stranded lines: strands × d² = circular mils | ulp/d + 1 % |
| 8 | pi/4 × OD² = overall area (circumscribing circle) | 1.5 % |
| 8 | R(Al) / R(Cu uncoated) = 1/0.61 | 2 % |
| 8 | R × circular mils is the same for every size, per column and solid/stranded | 3 % of the median |

A changed digit fails at least one test. This was checked by changing one digit in each of six
places.

**Cells where the print itself departs.** Each was confirmed in both passes and at 400 to 600 dpi.
They are kept as printed and excluded only from the one identity they break.
- **Table 4, IMC 4, 5, 6.** The printed mm and in. diameters disagree. 105.4 mm / 25.4 = 4.150 vs
  4.166 in.; 131.78 → 5.188 vs 5.210; 158.36 → 6.235 vs 6.258. Each column is consistent with its
  own area column (mm² 8725, 13639, 19696 vs in² 13.631, 21.32, 30.76).
- **Table 5 mm² vs in².**
  - RFH-1/TF/TFF/XF/XFF 18: 5.161 mm² vs 0.0088 in² (5.161/645.16 = 0.0080).
  - KF-2 16: 2.839 vs 0.0043 (→ 0.0044).
  - KF-2 12: 6.000 vs 0.0092 (→ 0.0093).
  - In all three, the in² agrees with pi/4 × d².
- **Table 8 coated copper.**
  - 1500, 1750 and 2000 print ohm/km 0.02814, 0.02410 and 0.02109, the same as uncoated. The
    ohm/kFT values are 0.00883, 0.00756 and 0.00662, which convert to 0.0290, 0.0248 and 0.0217
    ohm/km, so the departure is about 2.9 %. The kFT values fit the R × circular mils check.
  - 3/0 prints 0.2610 against 0.0797 (0.18 %).
- **Table 8, smaller departures that pass the stated tolerances.**
  - Stranded overall area vs pi/4 × OD² is up to 1.1 % off. Example: 10 AWG prints 2.95 mm and 6.76 mm², but pi/4 × 2.95² = 6.835.
  - 12 AWG stranded prints 0.006 in², while 4.25 / 645.16 = 0.0066.
  - 500 kcmil prints 336 mm², while pi/4 × 20.65² = 334.9.

## Sources

Transcript: `NEC 2023 (Corrected).md`. PDF pages are 1-based scan pages of `NEC 2023 Searchable (Marked up).pdf`.

| What | Transcript line(s) | Scan page(s) |
|---|---|---|
| Table list: Table 4 starts 70-716, Table 5 70-720, Table 5A 70-724, Table 8 70-725 | 1477, 1479, 1481, 1483 | |
| Chapter 9 Note 6: Tables 5 and 5A give conductor dimensions and Table 4 gives raceway dimensions for mixed-size fill | 44341 | |
| Chapter 9 Note 8: bare conductor dimensions may be taken from Table 8 | 44345 | |
| Chapter 9 Note 10: Table 5 is worst case concentric-lay; compact stranding is in Table 5A; actual values may be used | 44349 | |
| Table 4 title and image stubs | 44357, 44351-44393 | 719-723 |
| LFNC-A/B/C footnotes (356.2(1), (2), (3)) | 44371, 44373, 44381 | 720, 721 |
| LFNC types (1), (2), (3) = LFNC-A, -B, -C in the Article 100 definition | 4465-4471 | |
| Article headings used for the type codes: 342 IMC, 348 FMC, 350 LFMC, 352 PVC, 356 LFNC, 362 ENT | 15779, 16015, 16125, 16219, 16613, 16907 | 719-723 (sub-table headings read from pixels) |
| Table 5 title, image stubs, footnote on RHH* | 44395, 44397-44415, 44417 | 723-726 |
| Table 5A title, image stub, footnotes | 44421, 44423, 44425, 44427 | 727 |
| Table 8 title, image stub | 44431, 44433 | 728 |
| Table 8 Note 4: Cu 100 % and Al 61 % IACS (used for the Al/Cu check) | 44443 | |
| Table 8 Note 5: Class B stranded OD and area are the circumscribing circle (used for the OD-area check) | 44445 | |

**Text vs memory.** The Table 4 footnotes cite 356.2(1) to (3). Article 356 in this transcript
has no 356.2 (its text starts at 356.1, then 356.6, at line 16617 onward). The LFNC types are
defined in Article 100 (lines 4465-4471). The footnote cross-reference is therefore stale in the
print. The type codes follow the sub-table headings, which are unaffected.
