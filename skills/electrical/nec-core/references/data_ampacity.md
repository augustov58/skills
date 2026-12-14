# data_ampacity: six 2023 tables and the `workspace` command

## Tables added (all `provisional`, row flag `from_scan_r1`)

| Id | File | Printed page | Scan page | Rows | Columns |
|---|---|---|---|---|---|
| 110.26(A)(1) | t110_26_a1.csv | 70-68 | 71 | 3 | `volts_lo`, `volts_hi` (nominal V to ground), `cond1_in`..`cond3_in` (minimum clear depth, inches) |
| 310.15(B)(1)(2) | t310_15_b1_2.csv | 70-185 | 188 | 25 | `amb_lo_c`, `amb_hi_c`, `f60`, `f75`, `f90`, `f150`, `f200`, `f250`, `amb_lo_f`, `amb_hi_f` |
| 310.17 | t310_17.csv | 70-188 | 191 | 30 | `size`, `cu60`, `cu75`, `cu90`, `al60`, `al75`, `al90` (same shape as 310.16) |
| 430.72(B)(2) | t430_72_b2.csv | 70-353 | 356 | 6 | `size_awg`, `a_separate_cu/al`, `b_within_enclosure_cu/al`, `c_beyond_enclosure_cu/al` |
| 430.251(A) | t430_251_a.csv | 70-364 | 367 | 9 | `hp`, `v115`, `v208`, `v230` (single-phase locked-rotor A) |
| 430.251(B) | t430_251_b.csv | 70-365 | 368 | 27 | `hp`, `v115`, `v200`, `v208`, `v230`, `v460`, `v575` (Design B, C, D locked-rotor A) |

Encoding: printed dashes are empty; footnote asterisks dropped (310.17 sizes 14*, 12*, 10*); "10 or less" /
"50 or less" is `-999` to 10 / 50 like t310_15_b1_1.csv; 110.26(A)(1) keeps the U.S. customary value only
(3 ft = 36, 3 ft 6 in. = 42, 4 ft = 48, 5 ft = 60); 430.72(B)(2) cells printed "(Note N)" are `noteN` and
the row "Larger than 10" is `larger_than_10`. Raw transcription, as read with the metric values and the
repeated size column: `verification/scan_blind_2023/data_ampacity_r1/`.

Look-ups go through the generic command, e.g. `python3 scripts/nec.py lookup 310.17 size=500`,
`lookup "430.251(B)" hp=7-1/2`, `lookup "430.72(B)(2)" size_awg=12`, `lookup "310.15(B)(1)(2)" amb_lo_c=41`.

## How it was read and checked

Pass 1: row bands at 300 to 450 dpi. Pass 2: fresh column strips at 600 dpi (900 dpi for one cell), typed
column by column and diffed against pass 1: 719 cells in 100 rows, 0 differences. Same reader both times,
so this is not an independent blind read. Printed row counts equal written row counts for every table.

Redundancy (tests/test_data_ampacity.py):

| Relation | Result |
|---|---|
| 310.15(B)(1)(2): Equation 310.15(B)(1) at the top of each range, sqrt((Tc - Ta)/(Tc - 40)), within half a printed unit | 107/107 |
| 310.15(B)(1)(2): a dash exactly where the range top reaches the conductor rating | 43/43 dashes |
| 310.15(B)(1)(2): F column top = C top x 9/5 + 32; F bottom = previous F top + 1 | 25/25; 23/23 (the 24th bottom is the `?` below) |
| 310.17 > 310.16 for the same size and column, dashes in the same places | 167/167 |
| 430.72(B)(2) Column B = 400 % of 310.17 60C, Column C = 300 % of 310.16 60C (14 to 10 AWG) | 10/10 |
| 430.251(A): 115 V = 2 x 230 V, 208 V = 230 V x 230/208 | 17/18; 10 hp 115 V prints 1000 (2 x 300 = 600) |
| 430.251(B): 115 = 2 x 230, 200 = 1.15 x 230, 208 = 230 x 230/208, 460 = 230/2, 575 = 0.8 x 460 | 95/95 |
| 110.26(A)(1): printed metric within 7 % of printed feet; depth non-decreasing by voltage and Condition | 9/9 |

The ratios are how the tables were built, not code rules: an outlier is a cell to look at, not an error.

Cells to look at when signing off:
- 310.15(B)(1)(2), 91-100 C row, F column: the lower bound's third digit is a broken glyph ("19?-212").
  Stored `?`. 194 + 1 and 91 C = 195.8 F both point to 195. The C columns, which lookups use, are unaffected.
- 430.251(A), 10 hp, 115 V: printed 1000, clear at 450 and 600 dpi; the 2 x 230 V pattern gives 600.
- 310.15(B)(1)(2), 21-25 C, 75C: printed "1.2" (one decimal; every other cell has two). Stored as printed.

## `workspace` command

```
python3 scripts/nec.py workspace --volts-to-ground 277 --condition 2
```

Does: minimum clear depth from Table 110.26(A)(1) for a nominal voltage to ground of 0 to 1000 V and
Condition 1, 2 or 3; states the width and height minimums, how depth is measured and what the chosen
Condition means, each with its subsection. A voltage between printed ranges (150 < V < 151) takes the
higher range and warns. Over 1000 V it stops with an error.

Does not: decide which Condition applies; apply 110.26(A)(1)(a) to (c) or the 110.26(A)(3) exceptions
(listed in `assumptions`); limited access 110.26(A)(4); entrance and egress 110.26(C); dedicated space
110.26(E); anything over 1000 V (110.32, 110.34, Table 110.34(A)); check a measured space.

## Sources (transcript line numbers, `NEC 2023 (Corrected).md`)

| Used for | Section | Line |
|---|---|---|
| Voltage to ground (input definition, assumption text) | Article 100, Voltage to Ground | 6207 |
| Scope 1000 V or less to ground; (A)(1) to (A)(4) | 110.26(A) | 6511 |
| Depth per table; measured from exposed live parts or the enclosure front/opening | 110.26(A)(1) | 6517 |
| Dead-front, no back/side space; 30 in. for rear access to nonelectrical parts | 110.26(A)(1)(a) | 6519 |
| Special permission at 30 V rms, 42 V peak, 60 V dc | 110.26(A)(1)(b) | 6521 |
| Condition 2 across an aisle in existing buildings | 110.26(A)(1)(c) | 6523 |
| Width: equipment width or 30 in., greater; 90-degree door opening | 110.26(A)(2) | 6525 |
| Height: 6-1/2 ft (78 in.) or equipment height, greater; 6 in. projection | 110.26(A)(3) | 6527 |
| Table 110.26(A)(1) title and image marker (scan page 71) | Table 110.26(A)(1) | 6529, 6531 |
| Condition 1, 2, 3 meanings | Table 110.26(A)(1) note | 6535, 6537, 6539 |
| Height exceptions (480.10(D) batteries; existing dwelling 200 A; meters) | 110.26(A)(3) Exc. No. 1 to 3 | 6541, 6543, 6545 |
| Over 1000 V is Part III | Part III heading; 110.32; 110.34(A) | 6677, 6727, 6751 |
| Equation 310.15(B)(1) (redundancy test) | 310.15(B)(1) | 13405 to 13421 |
| Table 310.15(B)(1)(2) title, marker (scan page 188), use note | Table 310.15(B)(1)(2) | 13463, 13465, 13467 |
| Table 310.17 title, marker (scan page 191) | Table 310.17 | 13565, 13567 |
| Column A = separate protection; B = within enclosure; C = extends beyond | 430.72(B)(1), (B)(2) | 23117, 23119 |
| Table 430.72(B)(2) title, marker (scan page 356); Notes 1 to 3 (310.15; 400 % of 310.17 60C; 300 % of 310.16 60C) | Table 430.72(B)(2) | 23143, 23145, 23149 to 23153 |
| Table 430.251(A) title, marker (scan page 367) | Table 430.251(A) | 23699, 23701 |
| Table 430.251(B) title, marker (scan page 368); Design A footnote | Table 430.251(B) | 23705, 23707, 23709 |

The transcript prints Exceptions No. 1 to 3 after the table note; on scan page 71 they open the right-hand
column directly after (A)(3) and the table, before (A)(4). They are cited here as 110.26(A)(3) exceptions.
