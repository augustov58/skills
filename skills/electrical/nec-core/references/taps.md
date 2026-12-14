# Feeder taps and transformer secondary conductors: 240.21(B) and 240.21(C) (NEC 2023)

`scripts/neccore/taps.py`, function `check_tap`, CLI `tap`.

## What it does

Evaluates one rule, or every applicable rule (`--rule auto`), of 240.21(B)(1) to (B)(5) and
240.21(C)(1) to (C)(6). For each rule it returns:

- `checks`: every condition of that subsection. Numeric ones (lengths, heights, ampacity floors,
  the 6 AWG Cu / 4 AWG Al floor) are computed; physical ones (raceway, location, single device,
  qualified persons, ...) are echoed from yes/no inputs. Each check carries its subsection citation
  and a `rule` key (`b1` .. `c6`).
- `status`: `pass` (every check passes), `fail` (a stated input or computed value fails) or
  `incomplete` (nothing failed, but at least one condition or number was not stated). An unstated
  condition is never taken as met.
- `required_ampacity_a` (largest ampacity floor of the rule), `min_size` (smallest conductor whose
  ampacity meets it, from Table 310.16 through `conductor_ampacity`), `size_evaluated` and
  `ampacity_evaluated` (the proposed `--size`, or the minimum when no size is proposed). 240.21(B)(3)
  also returns `primary_*` keys for the primary conductors.

`result.satisfied / incomplete / failed` list the rules by status. `auto` evaluates:

- feeder case (`--feeder-ocpd`, no transformer voltages): (B)(1), (B)(2), (B)(4), (B)(5);
- transformer case (`--primary-v` and `--secondary-v`): (C)(1), (C)(2), (C)(3), (C)(4), (C)(6), plus
  (B)(3) and (C)(5) when `--feeder-ocpd` is also given (the primary is then a feeder tap).
  `--size` is the secondary conductor; `--primary-size` the (B)(3) primary conductor.

### How the text is applied

- **No next size up.** 240.21(B) and 240.21(C) both exclude 240.4(B). Wherever a rule says the
  terminating breaker or fuses must limit the load to the conductor ampacity, the check is device
  rating <= ampacity with no rounding to the next standard rating. Example: 4/0 Cu (230 A) ending in
  a 250 A breaker fails, although 240.4(B) would allow 250 A for a plain feeder.
- **Voltage ratio.** (B)(3)(2), (C)(2)(4), (C)(6)(1) multiply the primary-side device rating by the
  primary-to-secondary ratio Vp/Vs (with 1/3 or 1/10). (C)(1) multiplies the secondary ampacity by
  the secondary-to-primary ratio Vs/Vp and requires the primary device not to exceed the product;
  the script states it as ampacity >= primary OCPD x Vp/Vs. Ratio = `--primary-v / --secondary-v`
  (nominal, line-to-line for three-phase: an assumption, flagged in the output).
- **One-tenth rule** of (B)(1)(4) and (C)(2)(4) applies only to a field installation whose
  conductors leave the enclosure or vault of the tap. If either input is `no` it is reported not
  applicable; if either is unstated the floor is applied (conservative) and the rule is `incomplete`.
- **Exception to (B)(1)(1)b / (C)(2)(1) Exception** (listed equipment such as an SPD with
  manufacturer's sizing instructions): `--mfr-instructions yes` drops the equipment/terminating
  rating floor and echoes the exception; the script cannot check the instructions.
- **(C)(5)** is reported as the (B)(3) evaluation (`same_as: "b3"`).
- **(C)(3)** secondary current rating is computed from `--kva` and `--secondary-v` (and `--phases`):
  engineering practice, flagged; use the nameplate current if it differs.
- **Ampacity** = lower of the Table 310.16 value at the insulation temperature after ambient
  correction and CCC adjustment and the value at the termination temperature (same function as the
  feeder engine). Flagged as an assumption. 75C terminations on 1 AWG and smaller are flagged against
  110.14(C)(1)(a).

## What it does not do

- 240.21(A) branch-circuit taps (210.19/210.20) and 240.21(D) to (H) (services, busways, motor
  taps, generators, batteries): those point to other articles.
- 240.92(B) and Table 240.92(B) (supervised industrial installations, Part VIII, tap sizing by
  short-circuit current) and 240.92(C) secondary conductors: not implemented; the table is not in
  the data.
- 450.3 transformer protection (separate feature); (C)(1) takes compliance as a yes/no input.
- EGC for taps (250.122), barriers (215.15), panelboard protection (408.36), voltage drop, raceway.
- 240.4(D) small-conductor limits are not enforced; a warning is raised when a 14 to 10 AWG
  conductor ends in a device above its 240.4(D) value, because 240.4(E)(3) lets tap conductors be
  protected under 240.21 and the interaction is judgment.
- The lead-in rule that conductors supplied under 240.21 may feed other conductors only through an
  OCPD meeting 240.4 is listed as not checked.

## CLI

```
python3 scripts/nec.py tap --rule b2 --feeder-ocpd 600 --length 20 --term-rating 200 --single-ocpd yes --protected yes
python3 scripts/nec.py tap --rule b3 --feeder-ocpd 150 --primary-v 480 --secondary-v 208 --length 20 --term-rating 110 --protected yes --single-ocpd yes
python3 scripts/nec.py tap --rule c3 --primary-v 480 --secondary-v 208 --kva 112.5 --sum-ocpd 300 --length 20 \
    --industrial-swgr yes --qualified-only yes --ocpds-grouped yes --protected yes
python3 scripts/nec.py tap --primary-v 480 --secondary-v 208 --primary-ocpd 125 --length 8 --load 150 --term-rating 200 \
    --secondary-config other --ends-at-supplied-equipment yes --raceway-to-enclosure yes --field-installation yes --leaves-enclosure yes \
    --single-ocpd yes --protected yes --industrial-swgr no --outside no          # auto, transformer case
```

Numbers: `--feeder-ocpd`, `--primary-ocpd`, `--primary-v`, `--secondary-v`, `--length` ((B)(3): one
primary plus one secondary, excluding primary protected at its ampacity; (B)(4): total),
`--horizontal`, `--load`, `--term-rating` (terminating breaker/fuses; for (B)(1)/(C)(2) the
equipment or terminating OCPD rating), `--sum-ocpd` ((C)(3)), `--kva`, `--phases`,
`--wall-height`, `--tap-height`, `--secondary-config 1ph-2w|3ph-dd-3w|other`. Conductor:
`--material`, `--insulation`, `--term-temp`, `--ambient`, `--ccc`, `--sets`, `--size`,
`--primary-size`. Yes/no: `--ends-at-supplied-equipment`, `--raceway-to-enclosure`, `--field-installation`,
`--leaves-enclosure`, `--mfr-instructions`, `--single-ocpd`, `--protected`, `--high-bay-mfg`,
`--qualified-only`, `--no-splices`, `--no-penetrations`, `--outside`, `--ocpd-at-disconnect`,
`--disconnect-location`, `--industrial-swgr`, `--ocpds-grouped`, `--primary-ocpd-450-3`.

## Sources

Transcript: `NEC 2023 (Corrected).md`. 240.21 lead-in is on source page 128 (printed 70-125);
240.21(A) to (B)(5)(3) on page 129 (70-126); (B)(5)(4) to (C)(6) on page 130 (70-127).

| Code text used | Value in code | Transcript line |
|---|---|---|
| 240.21 lead-in: OCPD at point of supply unless (A)-(H); such conductors feed others only through an OCPD meeting 240.4 | not checked, listed | 10045 |
| 240.21(B) lead-in: tap anywhere on load side of feeder OCPD; 240.4(B) not permitted for tap conductors | no next size up | 10051 |
| 240.21(B)(1) length | <= 10 ft (3 m) | 10053 |
| 240.21(B)(1)(1)a combined calculated loads | ampacity >= load | 10057 |
| 240.21(B)(1)(1)b equipment containing OCPD, or OCPD at termination | ampacity >= rating | 10059 |
| 240.21(B)(1)(1) Exception to b, listed equipment (SPD) sizing instructions | input | 10061 |
| 240.21(B)(1)(2) not beyond the equipment supplied | input | 10063 |
| 240.21(B)(1)(3) raceway from tap to enclosure / back of open switchboard | input | 10065 |
| 240.21(B)(1)(4) field installation leaving enclosure or vault | ampacity >= 1/10 feeder OCPD | 10067 |
| 240.21(B)(2) length | <= 25 ft (7.5 m) | 10071 |
| 240.21(B)(2)(1) | ampacity >= 1/3 feeder OCPD | 10073 |
| 240.21(B)(2)(2) single CB or single set of fuses limiting load to tap ampacity | input; rating <= ampacity | 10075 |
| 240.21(B)(2)(3) approved raceway or other approved means | input | 10077 |
| 240.21(B)(3) lead-in, tap supplying a transformer | | 10079 |
| 240.21(B)(3)(1) primary conductors | ampacity >= 1/3 feeder OCPD | 10081 |
| 240.21(B)(3)(2) secondary conductors | ampacity >= (Vp/Vs) x 1/3 feeder OCPD | 10083 |
| 240.21(B)(3)(3) one primary plus one secondary, excluding primary protected at its ampacity | <= 25 ft (7.5 m) | 10085 |
| 240.21(B)(3)(4) primary and secondary protected from physical damage | input | 10087 |
| 240.21(B)(3)(5) single CB or set of fuses, load <= ampacity permitted by 310.14 | input; rating <= ampacity | 10089 |
| 240.21(B)(4) lead-in, high-bay manufacturing building | walls > 35 ft (11 m); input | 10091 |
| 240.21(B)(4)(1) qualified persons | input | 10093 |
| 240.21(B)(4)(2) horizontal / total length | <= 25 ft (7.5 m) / <= 100 ft (30 m) | 10095 |
| 240.21(B)(4)(3) | ampacity >= 1/3 feeder OCPD | 10097 |
| 240.21(B)(4)(4) single CB or single set of fuses limiting load | input; rating <= ampacity | 10099 |
| 240.21(B)(4)(5) physical protection | input | 10101 |
| 240.21(B)(4)(6) continuous, no splices | input | 10103 |
| 240.21(B)(4)(7) minimum size | 6 AWG Cu, 4 AWG Al | 10105 |
| 240.21(B)(4)(8) no wall, floor, ceiling penetration | input | 10107 |
| 240.21(B)(4)(9) tap height above floor | >= 30 ft (9 m) | 10109 |
| 240.21(B)(5) lead-in, outside except at load termination; no length limit | input | 10111 |
| 240.21(B)(5)(1) physical protection | input | 10113 |
| 240.21(B)(5)(2) single CB or single set of fuses limiting load | input; rating <= ampacity | 10115 |
| 240.21(B)(5)(3) OCPD integral with or adjacent to disconnect | input | 10117 |
| 240.21(B)(5)(4) a-c readily accessible disconnect location | input | 10121-10127 |
| 240.21(C) lead-in; 240.4(B) not permitted for secondary conductors | no next size up | 10129 |
| 240.21(C)(1) 1-ph 2-wire or 3-ph delta-delta 3-wire; primary OCPD per 450.3; <= ampacity x Vs/Vp | input; computed | 10133 |
| 240.21(C)(1) other secondaries not protected by primary OCPD | config check | 10135 |
| 240.21(C)(2) length | <= 10 ft (3 m) | 10137 |
| 240.21(C)(2)(1)a / b | ampacity >= load / >= rating | 10141 / 10143 |
| 240.21(C)(2)(1) Exception (listed equipment sizing instructions) | input | 10145 |
| 240.21(C)(2)(2) not beyond the equipment supplied | input | 10147 |
| 240.21(C)(2)(3) raceway from transformer to enclosure | input | 10149 |
| 240.21(C)(2)(4) field installation leaving enclosure or vault | ampacity >= (Vp/Vs) x 1/10 primary OCPD | 10151 |
| 240.21(C)(3) industrial only, switchgear or switchboards; length | input; <= 25 ft (7.5 m) | 10155 |
| 240.21(C)(3)(1) qualified persons | input | 10157 |
| 240.21(C)(3)(2) secondary current rating; sum of OCPD ratings | ampacity >= both | 10159 |
| 240.21(C)(3)(3) OCPDs grouped | input | 10161 |
| 240.21(C)(3)(4) physical protection | input | 10163 |
| 240.21(C)(4) outside secondary conductors, (1) to (4) a-c | as (B)(5) | 10165-10179 |
| 240.21(C)(5) secondary conductors installed per (B)(3) | = (B)(3) | 10181 |
| 240.21(C)(6) length | <= 25 ft (7.5 m) | 10183 |
| 240.21(C)(6)(1) | ampacity >= (Vp/Vs) x 1/3 primary OCPD | 10185 |
| 240.21(C)(6)(2) single CB or set of fuses, load <= ampacity permitted by 310.14 | input; rating <= ampacity | 10187 |
| 240.21(C)(6)(3) physical protection | input | 10189 |
| 240.4(B) next higher standard rating, 800 A or less (the permission excluded above) | | 9833 |
| 240.4(D)(4)-(8) small-conductor limits (warning only) | 15/20/30 A Cu, 15/25 A Al | 9881-9889 |
| 240.4(E)(3) tap conductors protected per 240.21 | warning text | 9897 |
| 240.4(F) same configurations as 240.21(C)(1) | cited with (C)(1) | 9905 |
| 110.14(C), (C)(1)(a) termination temperature, 100 A / 14-1 AWG default | assumption | 6359, 6363 |
| 310.14 ampacity by tables of 310.15 | ampacity source | 13331-13335 |
| 240.92(B) Table 240.92(B) for (B)(2)-(B)(4) taps in supervised industrial installations | not implemented | 10487 |
