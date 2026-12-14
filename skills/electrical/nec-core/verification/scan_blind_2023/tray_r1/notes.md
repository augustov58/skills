# scan_r1: blind transcription notes

Source: NEC 2023 Searchable (Marked up).pdf. The scan is 150 dpi (1240x1754 page images). Every value was read from the pixels: PyMuPDF renders at 300 to 600 dpi, plus Lanczos or nearest-neighbour upscales of the raw embedded image for doubtful cells. The PDF text layer was used only to find the tables on each page. No other transcription was opened.

## Conventions used in all CSVs
- A printed dash (—) is an empty cell.
- Thousands separators are removed: printed "1,500" is stored as `1500`. No digit was dropped or rounded, and trailing zeros are kept (e.g. `2.0`, `1.00`).
- A printed en dash in a range or formula is stored as an ASCII hyphen: "11–15" becomes `11-15` and "1,500 – (30 Sd)" becomes `1500 - (30 Sd)`.
- A superscript footnote marker is written `^b`.

## 1. Table 315.60(C)(11): page 70-210 (source page 213, right column; the whole table is on this page)
- Title: Ampacities of Three Single-Insulated Copper Conductors in Underground Electrical Ducts (Three Conductors per Electrical Duct).
- Headings: Conductor Size (AWG or kcmil) | Temperature Rating of Conductor. Under that, 2001–5000 Volts Ampacity [90°C (194°F) Type MV-90; 105°C (221°F) Type MV-105] and 5001–35,000 Volts Ampacity [90°C Type MV-90; 105°C Type MV-105].
- Three row blocks: One Circuit [See Figure 315.60(D)(3), Detail 1.], Three Circuits [Detail 2], Six Circuits [Detail 3]. Each block has 14 sizes (8 AWG to 1000 kcmil). Size 8 has a dash in both 5001–35,000 V columns.
- Note: refer to 315.60(F) for the basis of the ampacities and Table 315.10(A) for the conductor temperature rating.
- The size "250" is printed with a smudge (it looks like "2:0"); it reads as 250 from its position in the sequence.

## 2. Table 315.60(C)(12): page 70-211 (source page 214, left column)
- Title: Ampacities of Three Single-Insulated Aluminum Conductors in Underground Electrical Ducts (Three Conductors per Electrical Duct).
- Same headings, row blocks, sizes and note as (C)(11).

## 3. Figure 315.60(D)(3): page 70-216 (source page 219)
- Title: Cable Installation Dimensions for Use with Table 315.60(C)(11) Through Table 315.60(C)(20).
- Details 1, 2, 3, 5, 6, 7, 8, 9 and 10 are printed. **There is no Detail 4 in this figure.**
- Details 2 and 3 each show two alternative layouts joined by "or". The CSV gives one row per layout (variants a and b), so it has 11 rows.
- In Detail 2a (the 2x2 square), the fourth duct position is drawn as an empty duct with no cable.
- Figure note (paraphrased): minimum burial depth to the top of the ducts or cables is per 300.50. The maximum depth to the top of an electrical duct bank is 750 mm (30 in.), and to the top of direct-buried cables it is 900 mm (36 in.).
- The depth is printed only in that note, not on each detail. The `max_depth_to_top_*_from_note` columns apply the note: 750/30 to the duct-bank details (1–3) and 900/36 to the direct-buried details (5–10).
- Legend: backfill (earth or concrete), electrical duct (open circle), cable or cables (black dot).
- The spacings are between centers, as drawn by the dimension lines. For Detail 8 the 600 mm (24 in.) is measured between the two triplex bundles. For Detail 10 it is the gap between the nearest cables of the two 3-cable groups, and each group is 190 + 190 mm.

## 4. Table 315.60(D)(4): page 70-217 (source page 220)
- Title: Ambient Temperature Correction Factors.
- Header text: for ambient temperatures other than 40°C (104°F), multiply the allowable ampacities in the ampacity tables by the factor shown.
- Columns: Ambient Temperature (°C) | Temperature Rating of Conductor 90°C, 105°C | Ambient Temperature (°F).
- The 90°C column is a dash for 86–90, 91–95 and 96–100 °C.

## 5. Table 392.22(A)(1): page 70-267 (source page 270)
- Title: Allowable Cable Fill Area for Multiconductor Cables in Ladder, Ventilated Trough, or Solid Bottom Cable Trays for Cables Rated 2000 Volts or Less.
- Headings: Inside Width of Cable Tray (mm, in.) | Maximum Allowable Fill Area for Multiconductor Cables. That splits into two groups:
  - Ladder or Ventilated Trough or Wire Mesh Cable Trays, 392.22(A)(1): Column 1, applicable for 392.22(A)(1)(b) only (mm², in.²), and Column 2^a, applicable for 392.22(A)(1)(c) only (mm², in.²).
  - Solid Bottom Cable Trays, 392.22(A)(3): Column 3, applicable for 392.22(A)(3)(b) only, and Column 4^a, applicable for 392.22(A)(3)(c) only.
- Footnote markers are reproduced exactly as printed:
  - Column 2 mm² has ^b on the 50, 100, 150 and 200 mm rows.
  - Column 2 in.² has ^b only on the 50 mm row.
  - Column 4 mm² has ^b on the 50 and 150 mm rows only.
  - Column 4 in.² has ^b only on the 50 mm row.
  - The 150 mm row of Column 4 in.² is printed "5.5–Sd" with no spaces, kept as `5.5-Sd`.
  - Column 2 in.² drops the ".0" on some rows ("7 – (1.2 Sd)", "14 – ...", "21 – ...", "28 – ...", "35 – ...", "42 – ..."), kept as printed.
- Note a (paraphrased): the fill areas in Columns 2 and 4 must be calculated. Example: a 150 mm tray in Column 2 is 4500 minus (30 × Sd) mm², or for a 6-in. tray 7 minus (1.2 × Sd) in.².
- Note b (paraphrased): Sd in Columns 2 and 4 is the sum of the diameters of all 4/0 AWG and larger multiconductor cables in the same tray with smaller cables. The scan prints "...sum of the diameters, in mm, of all cables 107.2 mm (in inches, of all 4/0 AWG) and larger...". That "107.2 mm" is reproduced as printed and looks like a print artifact.

## 6. Table 392.22(B)(1): page 70-269 (source page 272)
- Title: Allowable Cable Fill Area for Single-Conductor Cables in Ladder, Ventilated Trough, or Wire Mesh Cable Trays for Cables Rated 2000 Volts or Less.
- Headings: Inside Width of Cable Tray (mm, in.) | Maximum Allowable Fill Area for Single-Conductor Cables in Ladder, Ventilated Trough, or Wire Mesh Cable Trays. Under that are Column 1, applicable for 392.22(B)(1)(b) only (mm², in.²), and Column 2^a, applicable for 392.22(B)(1)(c) only (mm², in.²).
- The width in inches is printed as integers (2, 4, 6 ... 36), unlike (A)(1) which prints 2.0, 4.0 ...
- Footnote ^b appears in Column 2 (both mm² and in.²) on the 50 mm and 150 mm rows only.
- Note a (paraphrased): Column 2 must be calculated. Example: a 150 mm tray is 4200 minus (28 × Sd) mm², or for a 6-in. tray 6.5 minus (1.1 × Sd) in.².
- Note b (paraphrased): Sd in Column 2 is the sum of the diameters of all 1000 kcmil and larger single-conductor cables in the same tray with small cables. The scan prints "...of all cables 507 mm² (in inches, of all 1000 kcmil) and larger...".

## 7. Table B.2(7): page 70-766 (source page 769)
- Title: Ampacities of Three Single Insulated Conductors, Rated 0 Through 2000 Volts, in Underground Electrical Ducts (Three Conductors per Electrical Duct). Based on an ambient earth temperature of 20°C (68°F), electrical duct arrangement per Figure B.2(1), conductor temperature 75°C (167°F).
- Headings: Size (AWG or kcmil), printed on both the left and right edges and stored once in the CSV.
  - COPPER group and ALUMINUM OR COPPER-CLAD ALUMINUM group.
  - Each group has three sub-groups: 1 Electrical Duct [Fig. B.2(1), Detail 1], 3 Electrical Ducts [Detail 2] and 6 Electrical Ducts [Detail 3]. All are Types RHW, THHW, THW, THWN, XHHW, USE.
  - Each sub-group has three columns: RHO 60 / LF 50, RHO 90 / LF 100, RHO 120 / LF 100.
  - There are 21 sizes, from 8 AWG to 1000 kcmil, including 3 AWG, 300, 400, 600, 700, 800 and 900 kcmil.
- The table ends with an ambient correction block: one factor per duct sub-group, the same for all six sub-groups. It is stored separately in `tB_2_7_correction_factors.csv` because its column structure differs.
  - 6–10 °C: 1.09 (43–50 °F)
  - 11–15 °C: 1.04 (52–59 °F)
  - 16–20 °C: 1.00 (61–68 °F)
  - 21–25 °C: 0.95 (70–77 °F)
  - 26–30 °C: 0.90 (79–86 °F)
- There are no table notes below this table.

## 8. Figure B.2(1): page 70-770 (source page 773)
- Title: Cable Installation Dimensions for Use with Table B.2(5) Through Table B.2(10).
- Same as Figure 315.60(D)(3) except for these points:
  - It **includes Detail 4**: a 675 mm × 675 mm (27 in. × 27 in.) electrical duct bank with nine electrical ducts in a 3×3 grid, 190 mm (7.5 in.) between centers both ways.
  - Detail 3's second layout (675 × 475 mm) is labelled only "Electrical duct bank" (no "Six electrical ducts" line).
  - Note 1 cites 300.5 rather than 300.50.
- CSV: 12 rows (Details 1, 2a, 2b, 3a, 3b, 4, 5–10).
- Note 1 (paraphrased): minimum burial depth per 300.5. The maximum depth to the top of an electrical duct bank is 750 mm (30 in.), and to the top of direct-buried cables 900 mm (36 in.).
- Note 2 (paraphrased): for installations of two or four electrical ducts in a single row, see B.5.

## Unreadable cells
None. No cell needed a `?`.

## Self-checks run and what they found
1. **Row width:** every row of every CSV has the same number of cells as its header (script check).
2. **Ampacity rises with size down every column** in (C)(11), (C)(12) and B.2(7). This passes with no exceptions.
3. **105°C is above the 90°C value beside it:** passes in every row of (C)(11) and (C)(12). B.2(7) has no 90/105 pair because all of it is 75°C.
4. **(D)(4):** both factor columns strictly decrease as the temperature rises.
5. **392.22(A)(1) and (B)(1):** all columns rise with tray width. The constants in Column 2 equal Column 1, and the constants in Column 4 equal Column 3.
6. **Extra check on 3/8, 5/6 and 0/6 confusions:**
   - In (C)(11) and (C)(12), every value of 100 or more is a multiple of 5.
   - The aluminum/copper ratio cell by cell was compared against the row median. In (C)(12) vs (C)(11) this showed no 50-amp (middle-digit) misreads.
   - In B.2(7) the ratio (about 0.77 to 0.82) was checked for every cell. The only outliers are all in RHO 60 columns, and each was re-read at pixel level (nearest-neighbour 12x to 16x):
     - Al size 3, Detail 2, RHO 60 = **83** (Cu 122). This is below the Detail 3 value of **84** in the same row, so the expected order Detail 1 > Detail 2 > Detail 3 breaks here. It is still monotonic down its own column (79, 83, 108).
     - Al size 3, Detail 3, RHO 60 = **84** (Cu 113).
     - Al size 4, Detail 2, RHO 60 = 79 (Cu 105).
     - Al 400, Detail 2, RHO 60 = 321 (Cu 394).
     - Al 600, Detail 1, RHO 60 = 446 (Cu 552).
     - Al 700, Detail 1, RHO 60 = 488 (Cu 602).
     - All of these are kept exactly as printed. The pixels clearly show these digits, but the values look inconsistent with the rest of the table and may be errors in the printed source.
   - C(12) six circuits, 1000 kcmil, 5001–35,000 V 105°C = 345 was pixel-checked (its ratio was high); it is 345.
7. **Second pass:** both (C)(11) and (C)(12) were read twice, once from 400-dpi renders and once from 3x upscales of the raw image. The two readings were identical.
