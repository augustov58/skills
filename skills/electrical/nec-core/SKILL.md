---
name: nec-core
description: NEC 2023 table data, rule cards and deterministic calculators for electrical design. Use for ANY question that needs an NEC table value, what a code section requires, or a sizing calculation, such as ampacity and derating (310.16, 310.17), standard breaker and fuse ratings, feeders and branch circuits (conductor, breaker, EGC, parallel sets, raceway, voltage drop), feeder schedules from a CSV, conduit fill, motor circuits and motor feeders (Article 430), transformer protection (450.3), tap rules (240.21), grounding and bonding (250.66, 250.102, 250.122), available fault current, working space (110.26), cable tray (392), duct bank ampacity (315.60, Annex B). Trigger for quick asks like "ampacity of 500 kcmil", "what EGC for 400A", "size a 225A feeder 300 ft", "conduit for four 3/0", "breaker for a 50 hp motor", "max primary breaker for a 75 kVA transformer", "can I tap this feeder", "GEC for a 2000A service", "what does 240.4(B) say". Never answer these from memory or with mental arithmetic; run the scripts.
---

# nec-core

NEC 2023 tables, rule cards and calculators. Purpose: no table value, section number or multiplier
from recall, and no arithmetic in prose. Recalled values are sometimes from an older edition or one
row off, and they look as confident as correct ones.

## How to answer

1. Pick the command from the table and run it once: `python3 scripts/nec.py <command> ...` from the
   skill folder. `<command> --help` lists the options.
2. Answer from that output. It already holds the values, the code section for every step
   (`[...]` on each CHECKS line), the assumptions and the tag to use. Do not look the same values
   up again, do not run `rule` to confirm a section the output cites, and do not open the
   reference files or the scripts for a question the output answers. If a value looks wrong to
   you, give the output's value and state your doubt tagged `[JUDGMENT]`; do not replace it with
   a number you recalled or reworked by hand.
3. Report every FAIL, every WARNINGS line, and each ASSUMPTIONS line the question did not settle:
   they mark where the result depends on something the engineer did not say. If a missing input
   would change the result (continuous or not, copper or aluminum, termination rating, ambient,
   conductors per raceway, motor and device type), ask, or run with the default and say so.
4. Put the tag from the output's first line on what you take from it (`[CALC-PROVISIONAL]`,
   `[DATA-PROVISIONAL]`, `[RULE-PROVISIONAL]`; "provisional" means the engineer has not yet signed
   the table or card off). Tag anything that is not from an output `[JUDGMENT]`: which rule fits
   the facts, interpretation, any recalled code text.
5. Cite NEC 2023. Only 2023 is loaded; say so if another edition applies. If a table or section is
   not loaded, say that and tag what you add `[JUDGMENT]`.

## Commands

| Question | Command (runnable example) |
|---|---|
| Feeder or branch circuit: device, conductor, EGC, raceway, voltage drop | `feeder --voltage 480 --continuous 200 --noncontinuous 40 --length 200` |
| Many feeders from a CSV, with drafting callouts | `schedule examples/schedule_in.csv --out sched.md` |
| Usable ampacity of one conductor size | `ampacity --size 500 --ambient 40 --ccc 6` |
| Standard rating at or above, and not exceeding, a current | `rating --amps 162.5` |
| EGC for a device rating (and its increase when conductors are upsized) | `egc --ocpd 225 --ampacity-size 4/0 --installed-size 350` |
| Raceway size for any bundle | `fill --conduit EMT --wire 4,3/0,THHN --wire 1,6,THHN` |
| Voltage drop of a given conductor | `vdrop --size 1/0 --amps 76 --length 300 --voltage 208 --phases 3` |
| Motor branch circuit: FLC, conductors, device, overload, disconnect, EGC | `motor --hp 50 --voltage 460 --type design_b_energy_efficient_premium --device inverse_time_breaker` |
| Feeder for several motors | `motor-feeder --voltage 480 --feeder-device nontime_delay_fuse --motor hp=25 type=squirrel_cage_other_than_design_b --motor hp=30 type=wound_rotor` |
| Transformer overcurrent protection (450.3) | `xfmr --kva 75 --primary-v 480 --secondary-v 208 --scheme primary_secondary` |
| Feeder taps, transformer secondary conductors (240.21) | `tap --rule auto --feeder-ocpd 400 --length 20 --term-rating 150` |
| GEC, bonding jumpers | `grounding --system service --size 500 --sets 6` |
| Available fault current | `fault --infinite-bus --kva 1000 --pri-v 12470 --sec-v 480 --pct-z 5.75 --run 500,cu,RMC,3,100` |
| Underground duct bank ampacity: 2001 to 35,000 V (315.60), 0 to 2000 V (Annex B) | `ductbank --class 15kv --material cu --size 750 --temp 105 --circuits 6 --ambient 25 --depth-in 42 --kv 13.8` |
| Cable tray ampacity, 2000 V or less (392.80) | `tray ampacity --kind single --size 750 --temp 75 --required 3000` |
| Cable tray fill, 2000 V or less (392.22) | `tray fill-single --conductor 16,500,XHHW-2`, `tray fill-multi --width 24 --cable 4,500,2.05 --cable 6,2,1.10` |
| Working-space depth (110.26) | `workspace --volts-to-ground 277 --condition 2` |
| One table value | `lookup 310.16 size=500` (`columns <table>` lists the filter columns) |
| What a section requires | `rule "240.21(B)"`, `rule --search "tap"` |
| Which tables are loaded and signed off | `status` |

Notes that prevent the common mistakes:

- `feeder` defaults: three-phase, copper THHN, 75C terminations, 30C ambient, neutral present, EMT,
  pf 0.85, 3% drop limit. No neutral: `--no-neutral`. Two-wire circuit: `--phases 1 --no-neutral`.
  Parallel: `--sets N`. Fixed device: `--ocpd A`. Aluminum: `--material al`. Other options: `--help`.
- `feeder` cites the feeder sections. For a branch circuit cite 210.19(A)(1), 210.19(A)(2) and
  210.20(A) in place of 215.2(A)(1), 215.2(A)(2) and 215.3.
- `schedule`: one feeder per CSV row. Header (any subset, `voltage` required): `tag,from,to,voltage,
  phases,continuous_a,noncontinuous_a,length_ft,material,insulation,term_temp,ambient_c,ccc,sets,
  neutral,neutral_is_ccc,conduit,pf,vd_limit_pct,ocpd,ocpd_100pct_rated`; yes/no cells are `yes` or
  `no`; a blank cell takes the `feeder` default. It prints one line per row. With `--out file.md`
  or `file.csv` it writes the finished schedule: give the engineer that file and the summary; do
  not retype the rows.
- `motor --type` is the Table 430.52(C)(1) row: `design_b_energy_efficient_premium` (Design B
  energy-efficient or premium efficiency), `squirrel_cage_other_than_design_b` (every other
  squirrel cage, a standard Design B included; the two rows differ only for instantaneous trip),
  `wound_rotor`, `synchronous`, `single_phase`, `dc_constant_voltage`. `--device`:
  `inverse_time_breaker`, `dual_element_fuse`, `nontime_delay_fuse`, `instantaneous_trip_breaker`.
- `fill`: rigid PVC is `PVC40` or `PVC80`; insulated conductors only (THHN and XHHW families).
- `lookup` returns one row; when the filters match none or several, the error lists the
  filters that pick one, so take the value from `lookup`, not from the data files. Tables: 110.26(A)(1), 240.6(A), 250.66, 250.102(C)(1), 250.122,
  310.15(B)(1)(1), 310.15(B)(1)(2), 310.15(C)(1), 310.16, 310.17, 430.32(A)(1), 430.32(C),
  315.60(C)(11), 315.60(C)(12), 315.60(D)(4), 392.22(A)(1), 392.22(B)(1), 430.52(C)(1),
  430.72(B)(2), 430.247 to 430.250, 430.251(A), 430.251(B), 450.3(A), 450.3(B), B.2(7),
  Ch9-T1, Ch9-T4, Ch9-T4b, Ch9-T5, Ch9-T5b, Ch9-T5A, Ch9-T8, Ch9-T8b, Ch9-T9. For range tables
  (250.122, 250.66, correction factors) use `egc`, `grounding`, `ampacity`, which pick the row.
- `tap`: answer a yes/no condition only from what the question states (`tap --help` words each
  one); leave the others out and report them as not stated.
- `ductbank`: `--class` is the cable class (`5kv`, `15kv`, or `lv` for 0 to 2000 V), `--circuits` the
  loaded ducts (1, 3 or 6). `REFUSED:` means the case is outside the tables (Rho, load factor,
  arrangement, more than six circuits): say it needs a Neher-McGrath calculation under 315.60(B)
  (CYMCAP, ELEK) and do not extrapolate. `--class lv` is Annex B, informative: relay its warning.
- `tray`: `--cable COUNT,SIZE,DIAMETER` takes the cable diameter from the datasheet (the NEC has
  none); `--conductor COUNT,SIZE,TYPE` is for single conductors. Omit `--width` to get the
  narrowest tray that complies. Single conductors in tray depend on 392.10(B): relay that line.
- `rule` is for questions about the code text itself. If it reports no card, say so and tag what
  you state `[JUDGMENT]`. Cards hold no table values.
- Several numbers to combine: chain commands or use a script run, never arithmetic in prose.
- `--json` after `nec.py` prints the full structure, for scripts.

Not covered (say so, tag `[JUDGMENT]`): load calculations (220), neutral sizing from neutral load,
services and dwelling 83% sizing, channel cable tray, over 2000 V conductors other than duct bank
ampacity, duct bank cases outside the tables, mixed sizes in one raceway.
Each command's limits are in `references/` (motor.md, xfmr.md, taps.md, grounding.md, shortcircuit.md,
schedule.md, ductbank.md, tray.md); read one only when the output's
assumptions do not tell you whether the command fits the case.

## Maintenance

Results are design aids until the engineer signs the tables off (`references/verification.md`).
After a data or code change run `python3 -m unittest discover -s tests`,
`python3 tools/scan_crosscheck.py verification/scan_blind_2023` and `python3 tools/check_rules.py`,
then repackage. `AGENTS.md` is the contract for adding a table, a command or a card.
