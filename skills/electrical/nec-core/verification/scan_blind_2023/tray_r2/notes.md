# scan_r2: blind transcription notes

Source: `NEC 2023 Searchable (Marked up).pdf` (read-only). Each page is one 1240x1754 px scan, about 150 dpi.
Method: I rendered each table with PyMuPDF at 300 to 600 dpi, in bands and column groups, and read the pixels.
I checked ambiguous digits (3/8, 5/6, 0/8, 1/4) in three more ways:
- upscaled, thresholded crops ("crisp" Lanczos x4 to x10, threshold 135);
- native-resolution ASCII pixel dumps for the hardest cells;
- arithmetic checks (listed below).
I did not use the PDF text layer for any value, did not open any other transcription, and did not fill any cell from memory.
UNREADABLE CELLS: none (no `?` in any CSV).

## Conventions used in every CSV
- A printed em dash or blank is an empty cell.
- I dropped thousands separators: "1,500" is written 1500. Digits and trailing zeros are kept as printed, e.g. "2.0", "7" vs "7.0".
- En dashes in ranges and minus signs are written as ASCII "-" with single spaces around minus signs in formulas.
  The scan prints "5.5–Sd" without spaces in 392.22(A)(1) at the 150 mm row; it is normalized to "5.5 - Sd".
- Footnote superscripts are left out of cells and listed below.
- A size printed "2̄50" (a scan artifact on page 70-210) is the 250 kcmil row.

## 1. Table 315.60(C)(11), page 70-210 (source page 213, right column, whole table on this page)
Title: Ampacities of Three Single-Insulated Copper Conductors in Underground Electrical Ducts (Three Conductors per Electrical Duct).

Column headings:
- Conductor Size (AWG or kcmil).
- "Temperature Rating of Conductor", split into:
  - 2001–5000 Volts Ampacity: 90°C (194°F) Type MV-90 | 105°C (221°F) Type MV-105;
  - 5001–35,000 Volts Ampacity: 90°C (194°F) Type MV-90 | 105°C (221°F) Type MV-105.

Row groups (CSV column `section`):
- One Circuit [See Figure 315.60(D)(3), Detail 1.];
- Three Circuits [... Detail 2.];
- Six Circuits [... Detail 3.].
Sizes in each group: 8, 6, 4, 2, 1, 1/0–4/0, 250, 350, 500, 750, 1000. There are no 3 AWG or 300/400/600 rows.
Size 8 has a dash in both 5001–35,000 V columns.

Table note (paraphrased): see 315.60(F) for the basis of the ampacities, and Table 315.10(A) for the conductor temperature rating.

## 2. Table 315.60(C)(12), page 70-211 (source page 214, left column)
Title: Ampacities of Three Single-Insulated Aluminum Conductors in Underground Electrical Ducts (Three Conductors per Electrical Duct).
Column structure, row groups and note are the same as in (C)(11).

## 3. Figure 315.60(D)(3), page 70-216 (source page 219)
Caption: Cable Installation Dimensions for Use with Table 315.60(C)(11) Through Table 315.60(C)(20).

Details printed: 1, 2, 3, 5, 6, 7, 8, 9, 10. **There is no Detail 4 in this figure.**
- Details 2 and 3 each have an "or" alternative layout. I gave each alternative its own row (variant a / b) rather than one row per Detail.
- All dimensions are center-to-center. Several spacings are joined with " | ".
- Detail 2a draws 4 duct circles in a 2x2 grid; 3 hold cables and 1 (bottom right) is empty. The caption says three ducts.
- Detail 10: 190 mm (7.5 in.) between cables within each circuit, and 600 mm (24 in.) between the nearest cables of the two circuits.
- Details 6 and 8: 600 mm (24 in.) between the two cables or bundles.
- No burial depth is printed on any individual Detail.

Figure note (paraphrased):
- Minimum burial depth to the top of ducts or cables per 300.50.
- Maximum depth to the top of duct banks is 750 mm (30 in.).
- Maximum depth to the top of direct-buried cables is 900 mm (36 in.).

Legend:
- dotted box = backfill (earth or concrete);
- open circle = electrical duct;
- filled dot = cable or cables.

## 4. Table 315.60(D)(4), page 70-217 (source page 220)
Title: Ambient Temperature Correction Factors.

Column headings:
- Ambient Temperature (°C);
- Temperature Rating of Conductor: 90°C | 105°C;
- Ambient Temperature (°F).

Heading note (paraphrased): for ambient temperatures other than 40°C (104°F), multiply the allowable ampacities in the ampacity tables by the factor shown.
The 90°C column is a dash for 86–90, 91–95 and 96–100 °C.

## 5. Table 392.22(A)(1), page 70-267 (source page 270)
Title: Allowable Cable Fill Area for Multiconductor Cables in Ladder, Ventilated Trough, or Solid Bottom Cable Trays for Cables Rated 2000 Volts or Less.

Heading: "Maximum Allowable Fill Area for Multiconductor Cables", with these columns:
- Inside Width of Cable Tray (mm, in.).
- Ladder or Ventilated Trough or Wire Mesh Cable Trays, 392.22(A)(1):
  - Column 1, Applicable for 392.22(A)(1)(b) Only (mm², in.²);
  - Column 2ᵃ, Applicable for 392.22(A)(1)(c) Only (mm², in.²).
- Solid Bottom Cable Trays, 392.22(A)(3):
  - Column 3, Applicable for 392.22(A)(3)(b) Only (mm², in.²);
  - Column 4ᵃ, Applicable for 392.22(A)(3)(c) Only (mm², in.²).

Footnote "b" markers, as printed:
- Column 2 mm² on the 50, 100, 150 and 200 mm rows;
- Column 2 in.² on the 50 mm row only;
- Column 4 mm² on the 50 and 150 mm rows;
- Column 4 in.² on the 50 mm row only.

Footnotes (paraphrased):
- a: Column 2 and 4 fills must be calculated. Example: a 150 mm tray in Column 2 = 4500 − (30 × Sd) mm², or for a 6 in. tray 7 − (1.2 × Sd) in.².
- b: Sd in Columns 2 and 4 = the sum of the diameters, in mm, of all cables "107.2 mm (in inches, of all 4/0 AWG)" and larger multiconductor cables in the same tray with smaller cables. The odd "107.2 mm" wording is as printed.

The 225 mm row prints 6,800 (Column 1). That is not 30 × 225; it is as printed.

## 6. Table 392.22(B)(1), page 70-269 (source page 272)
Title: Allowable Cable Fill Area for Single-Conductor Cables in Ladder, Ventilated Trough, or Wire Mesh Cable Trays for Cables Rated 2000 Volts or Less.

Heading: "Maximum Allowable Fill Area for Single-Conductor Cables in Ladder, Ventilated Trough, or Wire Mesh Cable Trays", with these columns:
- Inside Width of Cable Tray (mm, in.);
- Column 1, Applicable for 392.22(B)(1)(b) Only (mm², in.²);
- Column 2ᵃ, Applicable for 392.22(B)(1)(c) Only (mm², in.²).

Tray widths in inches are printed as integers (2, 4, ... 36), unlike (A)(1), which prints 2.0, 4.0 ...
Footnote "b" markers on Column 2 mm² and in.² at the 50 and 150 mm rows.

Footnotes (paraphrased):
- a: Column 2 must be calculated. Example: a 150 mm tray = 4200 − (28 × Sd) mm², or for a 6 in. tray 6.5 − (1.1 × Sd) in.².
- b: Sd in Column 2 = the sum of the diameters, in mm, of all cables 507 mm² (in inches, of all 1000 kcmil) and larger single-conductor cables in the same tray with small cables.

The 225 mm row prints 6,100. I re-checked this on a crisp zoom. It is not 28 × 225 = 6300; it is as printed.

## 7. Table B.2(7), page 70-766 (source page 769)
Title: Ampacities of Three Single Insulated Conductors, Rated 0 Through 2000 Volts, in Underground Electrical Ducts (Three Conductors per Electrical Duct). Based on ambient earth temperature of 20°C (68°F), electrical duct arrangement in accordance with Figure B.2(1), conductor temperature 75°C (167°F).

Column headings:
- Six groups of three columns. The groups are:
  - "1 Electrical Duct [Fig. B.2(1), Detail 1]";
  - "3 Electrical Ducts [Fig. B.2(1), Detail 2]";
  - "6 Electrical Ducts [Fig. B.2(1), Detail 3]".
- Each group is headed "Types RHW, THHW, THW, THWN, XHHW, USE".
- The first three groups are COPPER and the next three are ALUMINUM OR COPPER-CLAD ALUMINUM.
- Inside each group the columns are RHO 60 LF 50 | RHO 90 LF 100 | RHO 120 LF 100.
- The size column (AWG or kcmil) is printed at both left and right edges. I kept it once.

Rows: 8, 6, 4, 3, 2, 1, 1/0–4/0, 250, 300, 350, 400, 500, 600, 700, 750, 800, 900, 1000.

Ambient-temperature correction block at the foot of the same table: it has a different column structure (one factor spanning each detail group, plus °C and °F ranges), so I put it in **tB_2_7_ambient.csv**.
- The factor is the same in all six groups: 6–10 °C (43–50 °F) 1.09; 11–15 (52–59) 1.04; 16–20 (61–68) 1.00; 21–25 (70–77) 0.95; 26–30 (79–86) 0.90.
- The block is headed "Correction Factors".

No table notes are printed below B.2(7).

**Printed anomaly (not a misread): AWG 3, aluminum, RHO 60 column.**
- Detail 2 (3 ducts) prints **83** and Detail 3 (6 ducts) prints **84**. Everywhere else in the table Detail 2 > Detail 3.
- The Detail 2 column also jumps 79 (AWG 4) → 83 (AWG 3) → 108 (AWG 2). In the copper Detail 2 column the AWG 3 value sits midway between its neighbours: 105 → 122 → 139.
- I re-read both cells at native pixel level (ASCII dump) and in crisp zooms. The first digit of each has a closed lower loop, so it is "8", not "9". The second digit of "83" has an open lower-left, so it is "3", not "8".
- Transcribed as printed. It may be a misprint in the source.

## 8. Figure B.2(1), page 70-770 (source page 773)
Caption: Cable Installation Dimensions for Use with Table B.2(5) Through Table B.2(10).

Details printed: 1, 2 (a/b), 3 (a/b), 4, 5, 6, 7, 8, 9, 10.
- Detail 4 = 675 mm × 675 mm (27 in. × 27 in.) duct bank, nine ducts in a 3x3 grid at 190 mm (7.5 in.) both ways.
- Detail 3 variant b caption prints only "675 mm × 475 mm (27 in. × 19 in.) Electrical duct bank", with no duct-count line.
- The other details match Figure 315.60(D)(3).

Notes (paraphrased):
- Note 1: minimum burial depth to the top of ducts or cables per 300.5 (printed "300.5" here vs "300.50" in Fig. 315.60(D)(3)). Maximum depth to the top of duct banks 750 mm (30 in.); to the top of direct-buried cables 900 mm (36 in.).
- Note 2: for two- and four-duct installations with ducts in a single row, see B.5.

Same legend as Figure 315.60(D)(3).

## Self-check log
- **(a) Cell counts:** every row has the same number of cells as its header, in all 9 CSVs (script check).
- **(b) Monotonic down each column:**
  - Holds in C11 and C12 within each circuit group.
  - Holds in all 18 columns of B.2(7).
  - D4 factors strictly decrease down both columns.
  - Tray fill areas rise with width.
- **(c) 105°C above the 90°C value beside it:**
  - Holds in all rows of C11 and C12 (0 violations, 162 cell pairs checked across both tables).
  - In D4, the 105°C factor is below the 90°C factor under 36–40 °C, equal (1.00) at 36–40, and above it from 41 °C on. That is the expected pattern for correction factors around a 40 °C base. 0 anomalies.
  - B.2(7) has a single 75°C rating, so instead I checked RHO60 > RHO90 > RHO120 in every group/row: 0 violations.
- **Extra checks:**
  - C12 (Al) < C11 (Cu) in every cell (162 pairs).
  - Fewer circuits give a higher ampacity in C11/C12 (108 pairs each).
  - B.2(7): Cu > Al in every cell.
  - B.2(7): Detail1 > Detail2 > Detail3 holds everywhere except the AWG 3 Al RHO60 anomaly above.
  - Ratio-smoothness scan between columns flagged only that same anomaly.
- **Re-reads:**
  - Every 3/8, 5/6, 0/8 digit in B.2(7) was re-read on crisp zooms.
  - C11/C12 were re-read at 600 dpi and on crisp zooms.
  - 392.22 tables were re-read on crisp zooms.
  - No value changed during re-reads.
