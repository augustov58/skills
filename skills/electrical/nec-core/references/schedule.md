# schedule: batch feeder sizing from a CSV

`scripts/neccore/schedule.py`. Runs `size_feeder` once per row of an equipment-schedule CSV and
writes the results as JSON, CSV or Markdown. It adds no arithmetic and no code rule: every number in
the output is a field of that row's `size_feeder` result, and every citation is the engine's.

## Does / does not

Does: parse and type-check the cells, pass them to `size_feeder`, report each row's OCPD, conductor
and sets, EGC, raceway, voltage drop, what governed, pass/fail of every engine check, the engine's
assumptions and warnings, and a one-line callout. A row that cannot be read or makes the engine raise
is reported in place as `ERROR` with the message; the other rows still run. Table provenance is merged
across rows and stated once.

Does not: anything `size_feeder` does not do (see SKILL.md: neutral sizing, taps, motors,
transformers, services, load calculations). It does not group feeders, choose sets for you, or
reconcile a row against its neighbours (for example a feeder larger than the device that feeds it).
No xlsx (standard library only).

## Usage

```
python3 scripts/nec.py schedule examples/schedule_in.csv                         # one line per row; add --json after nec.py for every row with the full engine output in rows[].out
python3 scripts/nec.py schedule examples/schedule_in.csv --out sched.md           # readable table + notes keyed by tag
python3 scripts/nec.py schedule examples/schedule_in.csv --out sched.csv          # one row per feeder, stable column order
```

With `--out` the printout (and the `--json` structure) holds only the summary, the provenance and the rows that did not
pass. From Python: `run_schedule(read_csv(path), edition=2023)`, then `to_csv(res)` or
`to_markdown(res, title)`.

## Input columns

Header names are case-insensitive and may carry spaces; any other header is an error naming it.
Duplicate headers are an error. Rows whose cells are all blank are skipped.

| Column | Meaning | Blank means |
|---|---|---|
| `tag`, `from`, `to` | labels, copied through | empty label (notes then use `row N`) |
| `voltage` | system line-to-line volts, a number (`480`, not `480Y/277`) | required: the row errors |
| `phases` | 1 or 3 | 3 |
| `continuous_a`, `noncontinuous_a` | load amperes | 0 (their sum must be > 0) |
| `length_ft` | one-way length | voltage drop not computed |
| `material` | `cu` or `al` | cu |
| `insulation` | THHN, THWN, THWN-2, XHHW, XHHW-2, XHH | THHN |
| `term_temp` | 60, 75 or 90 | 75 |
| `ambient_c` | ambient, deg C | 30 |
| `ccc` | current-carrying conductors per raceway | engine counts them |
| `sets` | parallel sets | 1 |
| `neutral`, `neutral_is_ccc`, `ocpd_100pct_rated` | yes/no (also y/n, true/false, 1/0) | yes, no, no |
| `conduit` | EMT, RMC, PVC40 | EMT |
| `pf` | power factor | 0.85 |
| `vd_limit_pct` | voltage-drop design limit | 3.0 |
| `ocpd` | OCPD override, amperes | engine picks the next standard rating |

The column names are `size_feeder`'s parameter names; `tests/test_schedule.py` fails if they drift
apart. The "blank means" column restates the engine's current defaults; the values actually used are
read from the engine at run time and listed per row under `defaults` (computed ones, such as `ccc`,
show the value the engine used; inputs left out show `not given`). `edition` is per run (`--edition`),
not per row.

## Output columns (CSV order; JSON rows carry the same keys plus `out`, the full engine result)

`row` (1-based position among feeder rows), `tag`, `from`, `to`, `status` (`PASS` every engine
check passed, `FAIL` at least one failed, `ERROR` no result), `design_a`, `ocpd_a`, `sets`,
`conductor` (size per phase per set, as in Table 310.16: `4/0`, `500`), `material`, `insulation`,
`egc`, `conduit`, `trade_size` (per set), `vd_pct` (blank if not computed), `governing`,
`min_size_for_ampacity`, `failed_checks` (`name: value vs limit [citation]`), `callout`, `defaults`,
`assumptions`, `warnings`, `error`. List cells are joined with ` | `.

The engine's "tables are PROVISIONAL" warning is identical on every row, so it is removed from the
rows and carried once in the top-level `warnings`, the Markdown header and the summary
(`tables_used`, `tables_provisional`). The CSV carries rows only; the summary and provenance are in
the JSON and the Markdown. `with_warnings` counts rows with any other warning.

## Callout format

```
[<S> PARALLEL SETS, EACH: ]<H>#<size> PH[ + 1#<size> N] + 1#<egc> EGC, <MAT> <INSULATION>, IN <trade size>" <conduit>
```

- `<H>`: ungrounded (phase) conductors per set: 3 for 3-phase, 2 for 1-phase (the engine's count).
  A 1-phase row with `neutral` no at 120, 277 or 347 V is a two-wire line-to-neutral circuit and is written
  `1#<size> PH + 1#<size> N`.
- `#<size>`: `#4/0`, `#12` are AWG; kcmil sizes are written `#500 kcmil`.
- `N`: present only when `neutral` is yes; it is the phase size because the engine assumes a full-size
  neutral (it does not apply 220.61).
- `EGC`: the engine's EGC (Table 250.122, increased in proportion when voltage drop upsized the phase
  conductors), same material and insulation as the phase conductors.
- `<MAT> <INSULATION>` applies to every conductor in the callout.
- With `S` > 1, everything after `EACH:` is one set in its own raceway, so the callout means `S`
  raceways, each holding `H` phase + neutral + full-size EGC. That is how the engine sized the raceway.
- If the engine sized no raceway, the raceway part reads `RACEWAY NOT SIZED` and the row has a warning.
- With `S` > 1 and `ccc` above 3 the sets share one raceway, which the engine does not size: the callout
  reads `<S> PARALLEL SETS: ..., SHARED RACEWAY NOT SIZED`.
- `ERROR` rows have no callout. `FAIL` rows keep theirs: check `status` before copying a callout to
  a drawing.

Examples (from `examples/schedule_out.md`):

```
3#2/0 PH + 1#6 EGC, CU THHN, IN 1-1/2" EMT
3#300 kcmil PH + 1#300 kcmil N + 1#2 EGC, AL XHHW-2, IN 3" PVC40
4 PARALLEL SETS, EACH: 3#350 kcmil PH + 1#350 kcmil N + 1#3/0 EGC, CU THHN, IN 3" RMC
```

## Sources

| Section, percentage or threshold | Transcript line |
|---|---|
| none | This module contains no section number, percentage or threshold. Every citation in its output comes from `size_feeder` (`scripts/neccore/engine.py`, listed in `references/verification.md`). |

The code references in this file (220.61, Table 250.122, Table 310.16) describe what the engine does;
this module does not use them.
