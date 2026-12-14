# Rule cards (NEC 2023)

Tables and arithmetic come from `lookup` and the calculation commands. Rule cards cover the other
half: which rule applies, under what conditions, with which exceptions and numbers. Each card in
`rules/2023/<section>.md` is a paraphrase of one section or lettered subsection, written from the
corrected transcript (`NEC 2023 (Corrected).md`), with the transcript lines it was written from in
`source_lines`. Every card is `status: provisional` until the engineer of record checks it against
the printed code.

## How the assistant uses cards

1. **Read the card before you state what a section requires.** Run `rule <section>` first. Do not
   restate a section from memory when a card exists.
2. **Quote the card's section numbers** (the deepest subsection the card cites, e.g. 240.21(B)(2)(1)),
   with the edition: "NEC 2023 240.21(B)(2)(1)".
3. **Tag card statements separately from judgment.**
   - `[RULE-PROVISIONAL]`: the statement comes from a card whose status is `provisional` (all cards
     today). `[RULE]`: from a card the engineer has marked `verified`. The command returns the right
     tag in `tag`.
   - `[JUDGMENT]`: anything not on the card, including applicability to the user's facts,
     interpretation, and any section with no card.
   - Table values keep their own tags (`[DATA]` / `[DATA-PROVISIONAL]`), and calculation results
     keep theirs (`[CALC]` / `[CALC-PROVISIONAL]`). A card never carries table values; it names the
     table and you look the value up.
4. **If a card is missing, say so.** `rule` returns `found: false` with a plain message and the
   nearest cards. Tell the user that no card exists, and tag what you say about that section
   `[JUDGMENT]`. When the requested subsection sits inside a card (for example, 240.6(C) is inside
   the 240.6 card), that card comes back as `containing_card`. Cite the subsection from it.
5. **Do not extend a card from memory.** If the card is silent on a point, the code text it was
   written from is silent too, or the point lives in the section named under "Does not cover". If
   a card and your recollection disagree, the card (that is, the transcript) wins. Mention the
   disagreement.
6. **Relay "Source notes".** They mark places where the transcript is ambiguous, has a gap, or needs
   a check against the printed page. 230.90 is a gap card: its heading and lead-in are on a page
   missing from the scan, so only 230.90(A) and (B) are covered.

## Commands

```
python3 scripts/nec.py rule 240.4(B)            # one card: summary, body, tag (`--json` after nec.py for the structure)
python3 scripts/nec.py rule --search "tap"      # cards containing every word given (title/summary hits first)
python3 scripts/nec.py rule --list              # every card: section, title, summary, status
python3 tools/check_rules.py                    # check every card against the transcript
```

Section spellings `240.4(b)`, `240.4 (B)` and `240.4B` all resolve to `240.4(B)`. The output
`numbers` list gives each number the card states, with the subsection that states it.

## Card format

Front matter keys: `section`, `title` (exactly as the transcript heading), `edition`, `status`,
`source_lines` (one or more `a-b` ranges), `related`, `summary`, and `source_gap` when the
heading is missing from the source. Body sections, in order: `## Requires`, `## Applies when`,
`## Exceptions`, `## Numbers` (lines of the form ``- `value` — <cite>: meaning``),
`## Does not cover`, `## Informational notes`, and optionally `## In this skill` (only facts about
nec-core commands) and `## Source notes` (transcript anomalies). A lettered-subsection card may add
the parent's lead-in as a separate range. A card may also add a table's title-and-notes block
where the transcript prints it away from its subsection.

## What tools/check_rules.py proves and what it does not

For each card the checker confirms the following:
- the card's own heading opens one of its ranges, sits under the right parent headings, and has
  the card's title;
- each range runs to the end of its subsection (looking past any table block printed there);
- every value in `## Numbers` appears in those lines. Numbers are matched as numbers; a value
  written in words, such as `one-third`, is matched as a phrase;
- every citation stays inside the card's section, or its lead-in, and names subsections,
  exceptions, informational notes and table notes that exist in those lines.

The checker does not prove that the prose is a correct paraphrase. That is the engineer's review.
It also has these limits:
- a citation's deeper components are found anywhere in the range, not under the exact parent;
- table footnotes marked with superscripts (¹ ²) are not checked when cited as "footnote";
- a gap card (230.90) gets no title or heading check, and is reported as `GAP`, not as passing.

Current result: 90 cards, 89 pass, 1 gap (230.90), 0 fail.

## Cards (sources: transcript lines)

| Card | Title (as the transcript heads it) | Transcript lines | |
|---|---|---|---|
| 110.3(B) | Installation and Use | 6285-6287 | |
| 110.9 | Interrupting Rating | 6305-6308 | |
| 110.10 | Circuit Impedance, Short-Circuit Current Ratings, and Other Characteristics | 6309-6309 | |
| 110.14(C) | Temperature Limitations | 6359-6382 | |
| 110.24 | Available Fault Current | 6491-6501 | |
| 110.26(A) | Working Space | 6509-6510, 6511-6559 | |
| 110.40 | Temperature Limitations at Terminations | 6793-6793 | |
| 210.19(A) | General | 7503-7506, 7507-7518 | |
| 210.20 | Overcurrent Protection | 7543-7553 | |
| 215.2 | Minimum Rating and Size | 7863-7887 | |
| 215.3 | Overcurrent Protection | 7889-7891 | |
| 220.61 | Feeder or Service Neutral Load | 8273-8293 | |
| 230.42 | Minimum Size and Ampacity | 9079-9095 | |
| 230.71 | Maximum Number of Disconnects | 9291-9325 | |
| 230.79 | Rating of Service Disconnecting Means | 9353-9361 | |
| 230.90 | Heading missing from source scan (subject is service overload protection) | 9377-9394 | GAP |
| 230.95 | Ground-Fault Protection of Equipment | 9415-9435 | |
| 240.4(A) | Power Loss Hazard | 9823-9826, 9827-9830 | |
| 240.4(B) | Overcurrent Devices Rated 800 Amperes or Less | 9823-9826, 9833-9842 | |
| 240.4(C) | Overcurrent Devices Rated over 800 Amperes | 9823-9826, 9843-9844 | |
| 240.4(D) | Small Conductors | 9823-9826, 9845-9890 | |
| 240.4(E) | Tap Conductors | 9823-9826, 9891-9904 | |
| 240.4(F) | Transformer Secondary Conductors | 9823-9826, 9905-9906 | |
| 240.4(G) | Overcurrent Protection for Specific Conductor Applications | 9823-9826, 9907-9908 | |
| 240.4(H) | Dwelling Unit Service and Feeder Conductors | 9823-9826, 9909-9909 | |
| 240.6 | Standard Ampere Ratings | 9945-9990 | |
| 240.21(B) | Feeder Taps | 10045-10046, 10051-10128 | |
| 240.21(C) | Transformer Secondary Conductors | 10045-10046, 10129-10192 | |
| 240.21(G) | Conductors from Generator Terminals | 10045-10046, 10199-10200 | |
| 240.87 | Arc Energy Reduction | 10427-10460 | |
| 250.4(A) | Grounded Systems | 10843-10844, 10845-10860 | |
| 250.24(A) | System Grounding Connections | 10979-10994 | |
| 250.24(B) | Load-Side Grounding Connections | 10995-10998 | |
| 250.24(C) | Main Bonding Jumper | 10999-11004 | |
| 250.24(D) | Grounded Conductor Brought to Service Equipment | 11005-11022 | |
| 250.24(E) | Grounding Electrode Conductor | 11023-11026 | |
| 250.24(F) | Ungrounded System Grounding Connections | 11027-11028 | |
| 250.28 | Main Bonding Jumper and System Bonding Jumper | 11049-11064 | |
| 250.30(A) | Grounded Systems | 11065-11070, 11071-11164 | |
| 250.30(C) | Outdoor Source | 11173-11176 | |
| 250.32 | Buildings or Structures Supplied by a Feeder(s) or Branch Circuit(s) | 11177-11230 | |
| 250.36 | Impedance Grounded Systems — 480 Volts to 1000 Volts | 11259-11292 | |
| 250.64 | Grounding Electrode Conductor Installation | 11413-11496 | |
| 250.66 | Size of Alternating-Current Grounding Electrode Conductor | 11497-11518 | |
| 250.102 | Grounded Conductor, Bonding Conductors, and Jumpers | 11679-11726 | |
| 250.118 | Types of Equipment Grounding Conductors | 11921-11998 | |
| 250.122(A) | General | 12055-12058 | |
| 250.122(B) | Increased in Size | 12059-12062 | |
| 250.122(C) | Multiple Circuits | 12063-12064 | |
| 250.122(D) | Motor Circuits | 12065-12070 | |
| 250.122(E) | Flexible Cord and Fixture Wire | 12071-12072 | |
| 250.122(F) | Conductors in Parallel | 12073-12096 | |
| 250.122(G) | Feeder Taps | 12097-12098 | |
| 300.5(A) | Minimum Cover Requirements | 12657-12658, 12695-12715 | |
| 310.10(G) | Conductors in Parallel | 13269-13306 | |
| 310.14 | Ampacities for Conductors Rated 0 Volts – 2000 Volts | 13331-13379 | |
| 310.15(A) | General | 13383-13401 | |
| 310.15(B) | Ambient Temperature Correction Factors | 13403-13427, 13457-13467 | |
| 310.15(C) | Adjustment Factors | 13429-13473, 13487-13491 | |
| 310.15(E) | Neutral Conductor | 13477-13483 | |
| 310.15(F) | Grounding or Bonding Conductor | 13485-13486 | |
| 310.16 | Ampacities of Insulated Conductors in Raceway, Cable, or Earth (Directly Buried) | 13493-13501 | |
| 315.60(A) | General | 14471-14481 | |
| 315.60(B) | Engineering Supervision | 14483-14503 | |
| 315.60(C) | Tables | 14507-14511 | |
| 315.60(D) | Ampacity Adjustment | 14513-14565, 14715-14717 | |
| 315.60(E) | Ampacity in Air | 14573-14579 | |
| 315.60(F) | Ampacity in Underground Electrical Ducts and Direct Buried in Earth | 14581-14717 | |
| 392.10(B) | In Industrial Establishments | 18249-18249, 18253-18267 | |
| 392.22(A) | Number of Multiconductor Cables, Rated 2000 Volts or Less, in Cable Trays | 18321-18369 | |
| 392.22(B) | Number of Single-Conductor Cables, Rated 2000 Volts or Less, in Cable Trays | 18371-18383, 18417-18423 | |
| 392.80(A) | Ampacity of Cables, Rated 2000 Volts or Less, in Cable Trays | 18449-18491 | |
| 408.30 | General | 20087-20088 | |
| 408.36 | Overcurrent Protection | 20089-20104 | |
| 430.6 | Conductor Ampacity and Motor Rating Determination | 22345-22407 | |
| 430.22 | Single Motor | 22599-22665 | |
| 430.24 | Several Motors or a Motor(s) and Other Load(s) | 22675-22695 | |
| 430.32 | Continuous-Duty Motors | 22755-22815 | |
| 430.52 | Rating or Setting for Individual Motor Circuit | 22885-22969 | |
| 430.62 | Rating or Setting — Motor Load | 23077-23089 | |
| 430.63 | Rating or Setting — Motor Load and Other Load(s) | 23091-23099 | |
| 430.110 | Current Rating and Interrupting Capacity | 23391-23437 | |
| 445.12 | Overcurrent Protection | 24001-24014 | |
| 445.13 | Ampacity of Conductors | 24015-24026 | |
| 450.3 | Overcurrent Protection | 24101-24144 | |
| 695.4 | Continuity of Power | 38873-38944 | |
| 700.4 | Capacity and Rating | 39205-39230 | |
| 701.4 | Capacity and Rating | 39639-39656 | |
| 702.4 | Capacity and Rating | 39845-39858 | |

The 230.90 title is a placeholder, because the code's title is on the missing page 70-114.
Sections listed by the brief but carded under their lettered subsections: 240.4 → (A) to (H),
250.24 → (A) to (F), 250.122 → (A) to (G), 300.5 → 300.5(A). A request for the bare number lists
those cards.

## Judged important, not carded yet

These sections are referenced by the cards above, or are routine in commercial, industrial and
data-center distribution. A request for any of them returns `found: false`.

- Article 110: 110.16(B) (arc-flash label on equipment rated 1000 A or more), 110.26(C) (entrance
  to and egress from working space), 110.26(E) (dedicated equipment space).
- Article 210: 210.19(B), (C), (D).
- Articles 215 and 230: 215.10 and 240.13 (feeder ground-fault protection), 230.72, 230.80.
- Article 240: 240.21(A), (D), (E), (F), (H); 240.86 (series ratings); 240.92(B), (C)
  (supervised industrial installations).
- Article 250: 250.4(B), 250.6, 250.30(B), 250.50, 250.52, 250.53, 250.68, 250.92, 250.104,
  250.119, 250.142, 250.187.
- Articles 300 and 310: 300.5(D), 300.5(I), 310.12, 310.15(D).
- Articles 392 and 408: 392.60 (cable tray as the EGC).
- Articles 430, 440 and 450: 430.25, 430.26, 430.53, 430.54, 430.94, 440.22, 450.4.
- Articles 695 and 700: 695.3, 695.5, 695.6, 695.7, 700.10.

Tables named by cards and not loaded for `lookup`: 240.4(G), 300.5(A), 430.22(E).

## Open points for the engineer (from writing the cards)

- 230.90: the heading and lead-in are on printed page 70-114, which is missing from the scan.
- 110.26(A): Exceptions No. 1 to 3 carry no subsection label. The card assigns them to (A)(3).
- 240.21(C)(2): the scope of the bare "Exception:".
- 240.87: the card reads the section as not addressing fuses.
- 250.24(D): the text cites "250.24(C)(1)", but 250.24(C) has no item (1).
- Table 250.102(C)(1) Note 1: the 12½ percent rule is worded for supply conductors in parallel.
- 250.118(A)(10)a: the text cites "250.118(1)".
- 430.52: confirm that the multispeed exception belongs to (C)(4).
- 430.62(A): confirm whether a next-higher allowance exists.
- 430.63: "not less than" wording.
- 695.4(B)(3): the text says "(a) through (c)" but continues to (e), and a "(f)" item appears
  under (e).
- 702.4(A)(2): the text cites "(B)(2)(b)".
- Table 450.3(B) Note 2: it lacks Table 450.3(A) Note 2's sentence on mixing breakers and fuses.

Each point is described in the "Source notes" of the card involved.
