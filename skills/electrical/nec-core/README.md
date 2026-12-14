# nec-core

A Claude skill for National Electrical Code (NEC 2023) work. It answers from tables transcribed
out of the code book and from calculations run in scripts, so that no table value, section number
or multiplier in an answer comes from the model's memory.

**Status: provisional.** Every table and rule card is machine-checked but not yet signed off by an
engineer. Each output says so on its last line. See [Verification](#verification).

## Why

A large model recalls most of the NEC correctly. The errors that remain are rare, look like correct
answers, and feed into arithmetic that is then done properly. Example from the tests: Table
315.60(C)(11) gives 465 A for one circuit of 500 kcmil copper, 15 kV, in a duct bank. Without the
skill, models answered 360 A to 555 A in 11 of 16 runs.

## Test results

Full write-up with charts: **[NEC core skill results](https://claude.ai/artifact/BBPMn1iw7uDhoHpdpHQvNj)**
(a Claude artifact; it opens only for people it has been shared with).

90 problems, 550 graded values, 2,679 graded runs. An answer counts as fully right only when every
value in it is right.

| Setup | Answers fully right | API cost per fully right answer |
|---|---|---|
| Opus 5.5, no skill | 304 of 338 (89.9%) | $0.141 |
| Haiku 5.5 with nec-core | 287 of 290 (99.0%) | $0.0073 |
| Sonnet 5.5 with nec-core | 180 of 182 (98.9%) | $0.063 |
| Opus 5.5 with nec-core | 114 of 114 (100%) | $0.239 |

Without the skill, Haiku got 44.4% and Sonnet 64.1%. On the same model the skill makes each answer
1.5 to 2 times more expensive; the saving comes from a smaller model becoming reliable. Engineer
time was not measured.

## What is in it

| | |
|---|---|
| 38 tables | NEC 2023 tables as CSV, each with its source page and verification status |
| 90 rule cards | one per code section the scripts rely on: requirements, conditions, exceptions |
| 20 commands | one command line tool, `scripts/nec.py` |
| 236 unit tests | on the scripts |

Python 3, standard library only. Nothing to install.

## Install

This skill lives in [augustov58/skills](https://github.com/augustov58/skills) at
`skills/electrical/nec-core`. The repository README covers the installer. To install by hand, copy
the folder into your skills path:

```bash
git clone https://github.com/augustov58/skills.git
cp -r skills/skills/electrical/nec-core ~/.claude/skills/
```

For claude.ai, zip the `nec-core` folder, name the file `nec-core.skill`, and upload it where you
manage skills.

## Use

Claude runs the commands itself once the skill is installed. They also work by hand:

```console
$ python3 scripts/nec.py lookup 310.16 size=500
Table 310.16 | NEC 2023 | printed page 70-187 | tag these values [DATA-PROVISIONAL]
  size=500, cu60=320, cu75=380, cu90=430, al60=260, al75=310, al90=350

$ python3 scripts/nec.py tray ampacity --kind single --size 750 --temp 75
RESULT
  section: 392.80(A)(2)(a)
  table: 310.17
  table_a: 785.0
  percent: 75
  ampacity_a: 588.75
  ...

$ python3 scripts/nec.py ductbank --class 15kv --material cu --size 500 --temp 90 --circuits 3 --rho 120
ERROR: REFUSED: thermal resistivity Rho 120: the tables are based on Rho 90 [315.60(F)(4)]. No table
value is extrapolated or interpolated. Route: ampacity calculated under engineering supervision ...
```

A case outside the code tables is refused, with the section and the tool that handles it.

### Commands

| Command | What it does |
|---|---|
| `lookup`, `columns`, `status` | one row from a table, a table's columns, verification status of every table |
| `rule` | rule card for a section |
| `rating` | standard ampere rating at or above, and not exceeding, a current |
| `ampacity` | usable ampacity after correction, adjustment and termination limit |
| `feeder` | full feeder chain: conductor, breaker, EGC, parallel sets, raceway, voltage drop |
| `schedule` | a batch of feeders from a CSV, one per row |
| `vdrop` | voltage drop by Chapter 9 Table 9 effective Z |
| `fill` | smallest raceway for a bundle of conductors |
| `egc` | equipment grounding conductor, with proportional increase |
| `grounding` | GEC, bonding jumpers, grounded conductor minimum (Article 250) |
| `motor`, `motor-feeder` | motor branch circuit, several motors on one feeder (Article 430) |
| `xfmr` | transformer overcurrent protection, 450.3(A) and (B) |
| `tap` | feeder taps 240.21(B) and transformer secondary conductors 240.21(C) |
| `fault` | available short-circuit current by the impedance method |
| `workspace` | working space depth, width and height, 110.26(A) |
| `tray` | cable tray fill 392.22 and tray ampacity 392.80(A), 2000 V or less |
| `ductbank` | underground duct bank ampacity: Tables 315.60(C)(11) and (C)(12), Annex B Table B.2(7) |

`python3 scripts/nec.py <command> --help` lists the inputs of each.

## Layout

```
SKILL.md            what Claude reads first: when to use the skill and which command to run
scripts/nec.py      the command line tool; code in scripts/neccore/
data/2023/          tables as CSV, with a manifest of sources and status
rules/2023/         rule cards, one file per section
references/         longer notes per topic, read on demand
examples/           a feeder schedule input and its output
tests/              unit tests
tools/              the table and rule-card checks
verification/       the two independent readings of each table
AGENTS.md           contract for agents that extend the skill
```

## Verification

Each table was read from the scanned code book twice, by two AI readers that did not see each
other's work. A script compares the readings cell by cell. Rule cards are checked against the
transcript. Run the three checks from the repo root:

```console
$ python3 -m unittest discover -s tests
Ran 236 tests ... OK (expected failures=2)

$ python3 tools/scan_crosscheck.py verification/scan_blind_2023
problems: 0

$ python3 tools/check_rules.py
cards: 90  pass: 89  gap: 1  fail: 0
```

The one gap is 230.90, whose heading is on a page missing from the source scan. `check_rules.py`
needs the NEC transcript, which is not in this repo; its default path points at the author's copy.

Two readers agreeing is not an engineer's review. Tables and rule cards stay `provisional` until an
engineer signs each one.

## Limits

- NEC 2023 only. No local amendments.
- Duct bank cases outside the code tables (other soil resistivity, load factor or geometry) are
  refused and routed to a Neher-McGrath program such as CYMCAP or ELEK.
- Two readings in the duct bank command are judgment calls and are printed as assumptions: ambient
  correction by Equation 315.60(D)(4), and the 6% per foot depth rule applied in proportion.
- Single conductors in cable tray rest on 392.10(B)(1), which applies to industrial establishments.
  Whether an installation qualifies is the engineer's call.
- Not covered: channel cable tray, conductors over 2000 V other than duct bank ampacity, generator
  conductor sizing (445.13).

## Notice

NEC and National Electrical Code are trademarks of the National Fire Protection Association (NFPA).
The NEC is copyrighted by NFPA. This project is independent and is not affiliated with or endorsed
by NFPA. Table values here are for use with a licensed copy of the code; check the adopted edition
before relying on any value. This tool supports an engineer's work and does not replace the
engineer's judgment or review.
