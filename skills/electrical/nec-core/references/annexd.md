# annexd: NEC 2023 Informative Annex D as an answer key

The engine's own golden cases (`tests/test_engine.py`) were worked by the model that wrote the engine.
Annex D's worked examples are the code's own answers, so they make an independent check.

- `tests/annexd_cases.json`: every Annex D example and sub-part, with its inputs, every intermediate and
  final result as printed (transcript line or scan page), the sections the Annex cites for each step,
  every table value it quotes, and flags where its arithmetic or method looks inconsistent. Values are
  recorded as printed, not recomputed.
- `tests/test_annexd.py`: drives the existing engine (`size_feeder`, `Tables`) with the Annex inputs and
  asserts the Annex results. Where the engine disagrees the test is an `expectedFailure` that states both
  values and a reading of why. The engine is not changed to match.

No module and no CLI command. Run with `python3 -m unittest discover -s tests -v`.

Does: feeder OCPD and conductor (D3, D3(a)), termination against conditions of use, more than 3 CCC,
ambient correction, 240.4(B), the 100%-rated option, EGC (D3(a)), branch-circuit conductors
(D4(a), D4(b), D5(a), D5(b)), 310.12 dwelling conductors (D7), and 44 quoted table values checked against
`data/2023`.
Does not: Article 220/550/552 load calculations, Article 620 elevator demand, cable tray (392), motor
circuits (430; only the table values are checked), neutral sizing (220.61; one table-level check only).

## Examples

19 example headings (transcript lines 45529 to 46799), encoded as 25 entries because D6, D7 and D13 have
printed parts. "Engine" = asserted through `size_feeder` today. "Tables" = only the quoted table values
are asserted.

| Id | Exercises | Capability needed | Inputs in case file | Tested today |
|---|---|---|---|---|
| D1(a) | dwelling standard calc, branch-circuit count, neutral | not planned (220) | complete | no |
| D1(b) | D1(a) plus motors, 440.33, service rating | not planned (220) | complete | Tables (240.6(A)) |
| D2(a) | optional calc 220.82, heat over A/C, neutral | not planned (220) | complete | no |
| D2(b) | optional calc 220.82, A/C over heat, neutral | not planned (220) | complete | no |
| D2(c) | optional calc 220.82, heat pump, service rating | not planned (220) | complete | Tables (240.6(A)) |
| D3 | store load calc; feeder OCPD and conductor | load calc not planned; feeder = existing engine | complete | Engine |
| D3(a) | industrial feeders in a common raceway: OCPD, termination vs derating, 240.4(B), 100% option, neutral, EGC | load calc not planned; feeder = existing engine; neutral sizing not in engine | complete | Engine + Tables |
| D4(a) | multifamily standard calc; range branch circuit; neutral 220.61(B) | load calc not planned; range circuit = existing engine | complete | Engine (range circuit) |
| D4(b) | multifamily optional calc 220.84; range branch circuit | as D4(a) | complete | Engine (range circuit) |
| D5(a) | D4(a) at 208Y/120; range balancing over 3 phases | as D4(a) | complete with D4(a) | Engine (range circuit) |
| D5(b) | D4(b) at 208Y/120; range and heating circuits | as D4(a) | complete with D4(b) | Engine (2 circuits) |
| D6(A), D6(B) | range demand over 12 kW, Table 220.55 Notes 1 and 2 | not planned (220) | complete | no |
| D7(a) | 310.12 at 83%, 75C column | existing Tables; engine has no 310.12 option | complete | Engine + Tables |
| D7(b) | 310.12 with 38C correction, XHHW-2 | existing engine | complete | Engine (expected failure) |
| D7(c) | 310.12 table, 100-400 A (same as Table 310.12(A)) | existing Tables; engine has no 310.12 option | complete | Engine (10 cells expected failure) + Tables |
| D8 | motor conductors, overload, branch and feeder SC/GF | motor (parallel feature) | complete | Tables (FLC, 430.52(C)(1), 240.6(A)) |
| D9 | elevator feeder, generator field control | not planned (620; Table 430.22(E) would be motor) | complete | no |
| D10 | elevator feeder, adjustable-speed drive | not planned (620) | complete | no |
| D11 | mobile home load per leg | not planned (550) | complete | no |
| D12 | park trailer load per leg | not planned (552) | complete | no |
| D13(a)-(d) | cable tray width | not planned (392) | complete | Tables (Ch9-T5, (c) and (d)) |

No Annex D example uses transformer protection (450.3), tap rules (240.21), short-circuit current, or
grounding-electrode/bonding sizing, so the xfmr, taps, short-circuit and grounding features get no
Annex D case. D3(a)'s EGC uses Table 250.122, which the existing engine covers.

## Where the engine and the Annex differ (expected failures)

| Example | Quantity | Annex | Engine | Reading |
|---|---|---|---|---|
| D7(c) with the rating as `ocpd` (10 of 22 cells) | conductor | Cu 100 A: 4, 110: 3, 175: 1/0, 200: 2/0, 225: 3/0, 400: 400; Al 100: 2, 110: 1, 300: 350, 400: 600 | one size larger in each: 3, 2, 2/0, 3/0, 4/0, 500; 1, 1/0, 400, 700 | Annex uses the 310.12 option (83%-ampacity conductor on the full rating). The engine has no such option and applies 240.4(B) against the rating. Given the 83% ampacity as a plain load, the engine matches all 22 cells |
| D7(b) | conductor at 38C, XHHW-2, 145.25 A | 2/0 Cu, 4/0 Al | 1/0 Cu, 3/0 Al | Annex divides by the 90C factor 0.91 and then picks from the 75C column. 310.12's last paragraph (line 13325) and 110.14(C) (line 6359) let the factor apply to the 90C ampacity, which the engine does. The Annex answer is one size conservative. Engineer to confirm the intended reading |

## Annex inconsistencies (recorded as printed, flagged in the case file)

- D3(a), scan p.841: `[99,000 VA / (480 V x sqrt3) = 119 A]` sits under the 95,500 VA subtotal (114.9 A). No
  sum on the page gives 99,000 VA. The 132 A, 150 A and 125 A results do not depend on it.
- D13(b), scan p.850: 1.1350 in2 x 9 = 10.215 in2, printed 12.15 in2 (= 1.350 x 9). With 10.215 in2 a 9 in.
  tray (10.5 in2) would do, not 12 in.
- D5(a): 8000/208 = 38.46 A printed 38 A (line 46345) and 39 A (line 46355); 64,740 VA printed 64,700 VA
  (line 46387); 276.47 A printed 277 A (line 46419), which changes the further-demand result by 1 A.
- D5(b): 233.42 A printed 234 A (line 46491); the 20-unit neutral (line 46489) adds the range load at 100%,
  where D5(a) and the 40-unit case take 70% per 220.61(B).
- D10: 132.48 A printed 133 A (line 46715; sqrt3 taken as 1.73). D9 and D10 state 13 A controller current
  and then use 12.5 A in the totals.
- D3(a): air compressor 6,318.5 VA printed 6,310 VA (sqrt3 taken as 1.73). The neutral "might seem to be
  8 AWG" (line 45989) checks only the 75C column, but 8 AWG XHHW-2 derated in that raceway is
  55 x 0.96 x 0.70 = 37.0 A < 42 A. The final 6 AWG is adequate.
- Stale citations: D8 cites 430.52(C)(1) "Exception No. 1/No. 2"; 2023 numbers them (C)(1)(a) and (C)(1)(b)
  (lines 22895-22903). D3(a) cites "215.2(B), second paragraph"; 2023 215.2(B) has one (line 7883).
- Minor: D2(a) uses 230 V for the A/C kVA, D2(b) 240 V; D3 prints 36.458 A as 36.45.

## Quoted table values not checkable (table not in data/2023)

Table 220.42(A), 220.45, 220.47, 220.54, 220.55 (Columns B and C, Notes 1 and 2), 220.84(B), 630.11(A) and (B),
430.22(E), 620.14, 392.22(A) Col. 1, 392.22(B)(1) Col. 1, 310.12(A): 23 entries in the case file
(`kind: not_in_data`). The D7 table was compared by eye with Table 310.12(A) on scan page 186. They are
identical.

## Sources

Transcript: `NEC 2023 (Corrected).md`. Scan: `NEC 2023 Searchable (Marked up).pdf`, page images.

| Item used in the tests or the readings above | Transcript line / scan page |
|---|---|
| Annex D (all examples) | 45513-46869; scan pp. 838, 841, 847, 849, 850 |
| 310.12(A) 83% of service rating, 100-400 A | 13311 |
| 310.12 corrections applied at the conductor's temperature rating | 13325 |
| Table 310.12(A) (compared with the D7 table) | 13319; scan p. 186 |
| 110.14(C) higher-rated conductors used for adjustment and correction | 6359 |
| 110.14(C)(1)(a) 60C default at 100 A or less (why range circuits run at 60C and 75C) | 6363 |
| 215.2(A)(1) Exception No. 3 (neutral at 100%), 215.2(B) neutral not smaller than EGC | 7873, 7883 |
| 215.3 and its 100%-rated exception | 7889, 7891 |
| 210.19(C) 40 A minimum branch circuit, ranges 8-3/4 kW or more | 7521 |
| 220.5(B) fractions of an ampere (rounding used in the flags) | 8009 |
| 240.4(B) next higher standard size | 9833 |
| 240.4(D) small conductors | 9845 |
| 310.15(E)(3) neutral counted on nonlinear 4-wire wye | 13483 |
| 430.52(C)(1)(a) next higher standard size; (b)(1)-(3) 400%, 225%, 400% limits | 22895, 22899-22903 |
