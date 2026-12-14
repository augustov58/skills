# xfmr: transformer overcurrent protection, 450.3(A) and 450.3(B) (NEC 2023)

`transformer_protection(...)` in `scripts/neccore/xfmr.py`, CLI `xfmr`. Tables `450.3(A)` and `450.3(B)` are
`provisional`: one blind scan reading (r1), no second reader yet, not signed off by the engineer.

## What it does

- Rated primary and secondary current from kVA, line-to-line voltages and phases (I = kVA x 1000 / (sqrt(3) x V), or
  / V single-phase). That formula is method, not code text, and is listed under `assumptions`.
- Picks the table by the higher winding voltage: over 1000 V -> 450.3(A), otherwise 450.3(B). The text does not say
  which winding sets the class; this is flagged `[JUDGMENT]` in `assumptions`.
- Selects the printed row and column by the table's own conditions, returns the percentage, where it came from
  (table, row, column, note marks), the limit in amperes, and the maximum device rating:
  - cell marked Note 1 at 1000 V or less: the next higher standard rating is permitted (Table 240.6(A), plus the
    1, 3, 6 and 601 A fuse ratings of the 240.6(A) text when the device is a fuse);
  - cell without Note 1 at 1000 V or less: the largest standard rating not above the limit;
  - device over 1000 V: the limit itself; with Note 1 the next higher *commercially available* rating is permitted,
    which is not in the data, so `max_device_a` is `null` and `max_device_basis` says why.
- Reports what Notes 2, 3, 4 and 5 permit, and applies Note 3 (450.3(B)) and Note 5 (450.3(A)) when asserted.

## What it does not do

- Conductor protection (240.4, 240.21(C) secondary conductors, 245.26/245.27). Another feature owns 240.21.
- 450.3(C) voltage (potential) transformers; 450.4 autotransformers; 450.5 grounding autotransformers; 450.6 ties.
- Motor control circuit transformers under 430.72(C)(1) to (C)(5) (excluded from 450.3(B)); assumed not one.
- Commercially available ratings over 1000 V (Table 450.3(A) Note 1(2)).
- A step-up transformer with a primary of 1000 V or less and a secondary over 1000 V: the 450.3(A) primary columns are
  headed "over 1000 Volts", so the script raises an error instead of guessing.
- Checking a proposed multi-device secondary (Note 2) against the total; it only states the rule and the fuse limit.

## CLI

```
python3 scripts/nec.py xfmr --kva 75 --primary-v 480 --secondary-v 208 --scheme primary_secondary
python3 scripts/nec.py xfmr --kva 75 --primary-v 480 --secondary-v 208 --scheme primary_secondary --thermal-overload --impedance 4.5
python3 scripts/nec.py xfmr --kva 1 --phases 1 --primary-v 480 --secondary-v 120 --scheme primary --device fuse
python3 scripts/nec.py xfmr --kva 1500 --primary-v 13800 --secondary-v 480 --scheme primary_secondary --impedance 5.75 --supervised
python3 scripts/nec.py lookup "450.3(A)" location=any impedance="Not more than 6%"
```

Options: `--phases 1|3`, `--scheme primary|primary_secondary` (required), `--device` and `--sec-device`
`breaker|adjustable_breaker|fuse|electronic_fuse` (default breaker, recorded as an assumption; `--sec-device` defaults to
`--device`), `--impedance` percent (required for 450.3(A) except the supervised primary-only row; used by 450.3(B)
Note 3), `--supervised` (450.3(A) Note 3 location), `--thermal-overload` (manufacturer-coordinated thermal overload
protection; for 450.3(B) Note 3 it must also be arranged to interrupt the primary current), `--edition`.

## Data shape

`data/2023/t450_3_a.csv`: one row per printed row (5). `location` any|supervised, `impedance` as printed, `z_over_pct`
/ `z_max_pct` from the printed impedance label (empty for "Any"), then one value column and one `_note` column per
printed column: `pri_cb`, `pri_fuse` (primary over 1000 V), `sec_hv_cb`, `sec_hv_fuse` (secondary over 1000 V),
`sec_lv` (secondary 1000 V or less, breaker or fuse). Values are percent or `not_required`; `_note` holds the printed
superscript. The column-header marks (Note 4 on both breaker columns, Note 2 on Secondary Protection, Note 3 on the
supervised label) are in the raw transcription headers.

`data/2023/t450_3_b.csv`: one row per printed row (2). `method` primary_only|primary_and_secondary, `printed`, then
`pri_ge9`, `pri_lt9`, `pri_lt2`, `sec_ge9`, `sec_lt9` with `_note` columns. Raw readings:
`verification/scan_blind_2023/xfmr_r1/x_450_3_{a,b}.csv`; `tests/test_xfmr.py` asserts the data equals them cell for cell.

## Table notes (paraphrase)

Table 450.3(A), scan page 376 (printed 70-373):

| Note | Says (paraphrase) | Marked on | How the script uses it |
|---|---|---|---|
| 1 | If the required rating or setting is not standard, a higher one is allowed up to (1) the next higher standard rating or setting for devices 1000 V and below, or (2) the next higher commercially available rating or setting above 1000 V | every cell of the two "Any location" rows and the primary cells of the supervised "Any" row | 1000 V or less: next higher in 240.6(A). Over 1000 V: reported, not computed |
| 2 | Secondary device may be up to six breakers or six sets of fuses grouped in one location; their total may not exceed one device's allowed value; if breakers and fuses are mixed, the total may not exceed the fuse value | "Secondary Protection" header | stated in `permits`, with the fuse-column limit in amperes |
| 3 | Supervised location: maintenance and supervision ensure only qualified persons monitor and service the installation | "Supervised locations only" label | user asserts with `supervised` |
| 4 | Electronically actuated fuses that can be set to open at a specific current are set per the breaker settings | both "Circuit Breaker" column headers | `electronic_fuse` uses the breaker column |
| 5 | A transformer with manufacturer-coordinated thermal overload protection may omit separate secondary protection | secondary cells of the two supervised impedance rows | `omission_permitted` = `thermal_overload` |

Table 450.3(B), scan page 377 (printed 70-374):

| Note | Says (paraphrase) | Marked on | How the script uses it |
|---|---|---|---|
| 1 | If 125% of the current is not a standard rating of a fuse or nonadjustable breaker, a higher rating up to the next higher standard rating is allowed | primary-only 9 A or more (125%); secondary 9 A or more (125%) | next higher in 240.6(A); not applied to `adjustable_breaker` |
| 2 | Secondary device may be up to six breakers or six sets of fuses grouped in one location; total not above one device's allowed value | "Secondary Protection" header | stated in `permits` |
| 3 | With manufacturer-coordinated thermal overload protection arranged to interrupt the primary current, primary protection may be up to 6 x rated current (impedance not more than 6%) or 4 x (more than 6% but not more than 10%) | all three primary cells of the primary-and-secondary row | applied when `thermal_overload` and `impedance_pct` <= 10 are given |

Unmarked cells get no round-up: the script takes the largest standard rating not above the limit. That follows the
printed marks; whether Note 1 reaches unmarked cells is a question for the engineer (supervised impedance rows of
450.3(A), the 167%, 300% and 250% cells of 450.3(B)).

## Sources (transcript `NEC 2023 (Corrected).md` line numbers; table values from the scan pages)

| Item in code | Where |
|---|---|
| 450.3 applies via 450.3(A), (B) or (C); "transformer" includes a polyphase bank operating as a unit | 24101 |
| 450.3 Informational Note No. 1: conductor protection in 240.4, 240.21, 245.26, 245.27 | 24103 |
| 450.3(A): over 1000 V nominal -> Table 450.3(A) | 24107 |
| 450.3(B): 1000 V nominal or less -> Table 450.3(B), except motor control circuit transformers per 430.72(C)(1)-(C)(5) | 24109 |
| 450.3(C): voltage (potential) transformers, primary fuses (not implemented) | 24111 |
| Table 450.3(A) marker, scan page 376; all percentages and note marks read from the scan | 24117 |
| Table 450.3(A) Note 1, (1) and (2) | 24119, 24121, 24123 |
| Table 450.3(A) Note 2 (six devices; total; mixed breakers and fuses -> fuse value) | 24125 |
| Table 450.3(A) Note 3 (supervised location) | 24127 |
| Table 450.3(A) Note 4 (electronically actuated fuses -> breaker settings) | 24129 |
| Table 450.3(A) Note 5 (thermal overload -> secondary may be omitted) | 24131 |
| Table 450.3(B) marker, scan page 377; all percentages and note marks read from the scan | 24137 |
| Table 450.3(B) Note 1 (125%, fuse or nonadjustable breaker, next higher standard) | 24139 |
| Table 450.3(B) Note 2 (six devices; total) | 24141 |
| Table 450.3(B) Note 3 (6 x at Z <= 6%; 4 x at 6% < Z <= 10%; arranged to interrupt primary current) | 24143 |
| 240.6(A): standard ratings per Table 240.6(A); additional fuse ratings 1, 3, 6, 601 A | 9947 |
| 240.6(B): adjustable-trip breaker rating is the maximum possible setting | 9953 |
| 240.6(C): restricted-access adjustable breakers rated at the adjusted setting | 9955 |
| Column thresholds 9 A and 2 A; impedance thresholds 6% and 10%; "Not required" cells | scan pages 376, 377 (table headers and row labels) |

Readings to look at when signing off: the `^5` marks on the six secondary cells of the two supervised impedance rows of
Table 450.3(A) are small glyphs (5 and 3 are confusable at 150 dpi); at 1200 dpi they have the flat top of the Note 5
mark, and Note 5's subject fits those cells.
