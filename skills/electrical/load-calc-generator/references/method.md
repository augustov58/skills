# Method and sources

Line numbers refer to the corrected NEC 2023 transcript that nec-core is built from. Tables 220.42(A),
220.45, 220.47 and 220.56 are in `data/2023/`; Tables 430.248, 430.250 and 240.6(A) are read from
nec-core. The constants below come from section text and are listed once, in `SECTION` in
`scripts/generate_load_calc.py`.

| Step | Rule | Source |
|---|---|---|
| Lighting minimum | area x Table 220.42(A); the values already include 125% | 220.42(A), table Note (after line 8143) |
| Lighting used | larger of the table load and actual x 125% | Annex D Example D3 footnote (line 45827 on) |
| Lighting demand | Table 220.45; hotel or motel and warehouse only, all others 100% | 220.45 |
| Receptacles | 180 VA per yoke; multioutlet assembly 180 VA per 5 ft, or per 1 ft if used simultaneously | 220.14(H), (I) |
| Receptacle demand | Table 220.47 | 220.47 |
| Office buildings | larger of the demand load and 1 VA/ft² | 220.43 |
| Motors | full-load current from Table 430.248 or 430.250 x system voltage; plus 25% of the highest rated motor | 220.50, 430.24, 430.17, 440.7 |
| Space heating | 100% | 220.51 |
| Kitchen | Table 220.56 by number of units, not less than the two largest | 220.56 |
| EVSE | larger of 7200 VA and nameplate; continuous | 220.57, 625.42 |
| Signs | 1200 VA minimum per required circuit | 220.14(F) |
| Show windows, track | 200 VA/ft; 150 VA per 2 ft or fraction | 220.46 |
| Sizing load | noncontinuous + 125% of continuous | 215.2(A)(1), 215.3, 230.42(A)(1) |

## Interpretations the engineer should know about

- `Warehouse` in Table 220.42(A) is matched to `Warehouses (storage)` in Table 220.45. Set Apply 220.45
  to NO for a warehouse that is not storage.
- 220.43 in a mixed building: the office minimum is compared as 1 VA/ft² of office plus the other
  receptacles after their own Table 220.47 bands. The code does not spell out the mixed case.
- The highest rated motor is the row with the most amperes, single-phase and three-phase alike.
- Signs, show windows and track are continuous by default (Example D3 treats signs and windows so).
- Kitchen equipment is taken as noncontinuous, and every kitchen row is assumed to qualify for 220.56.

## Not done

Dwellings (Parts III and IV), existing-building demand (220.87), restaurants optional method (220.88),
schools (220.86), farms, health care receptacles (220.110), energy code lighting (220.42(B)), neutral
(220.61), motor demand under 430.26, and short-time duty motors (430.22(E)).

## Status of the Article 220 tables

Read once from the pixels of scan pages 98 and 101 (printed 70-95 and 70-98); the raw reading is in
`verification/`. nec-core's process asks for a second blind reading, which is **still owed**. Checks
done: the VA/m² and VA/ft² columns of 220.42(A) agree in all 29 rows; the OCR text agrees except five
metric values where it drops a leading 1; Example D3 confirms 1.9 for retail and the 220.47 bands.
The files use nec-core's format, so they can move into nec-core `data/2023/` unchanged if it takes them.
