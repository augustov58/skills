# fault: available short-circuit current (impedance method)

Hand-check-level available fault current along a chain: utility source, optional transformer, then
conductor runs. It is a sanity bound for a study's output and for equipment ratings. It is not a
short-circuit study and does not replace one.

**The calculation method is engineering practice, not NEC text.** The NEC requires equipment ratings
to be at least the available fault current and, for some equipment, field marking or documentation of
that value (Sources below). It does not prescribe how to calculate it. Every method choice is an
`assumptions` entry in the output that says which way it moves the result.

## What it does

- Source: infinite bus, or available fault current (`source_ka`, three-phase kA) or MVA at the source
  point, with optional X/R.
- Transformer (optional): kVA, primary and secondary voltage, %Z, optional X/R. Upstream impedance is
  referred to the secondary by (V_sec / V_pri)^2.
- Conductor runs: size, material, raceway, parallel sets, length; R and X from Chapter 9 Table 9
  (`Tables.impedance`, ohms to neutral per 1000 ft). Raceway `EMT`, `RMC`, `IMC`, `PVC40`, `PVC80` map as in the feeder
  engine (EMT, RMC and IMC to the steel column); `PVC`, `STEEL`, `ALUMINUM` pick a Table 9 column directly.
- At every node: R, X, |Z| on the node's voltage base, each element's contribution to them, X/R, and
  the symmetrical RMS bolted fault current. Optional line-to-line value. Optional motor contribution at
  any bus. Optional check of each node against an equipment interrupting or short-circuit current
  rating.
- Single-phase (`phases=1`): line-to-line fault across the full secondary winding; conductor loop is
  two conductors.

## What it does not do

Line-to-ground faults (need zero-sequence data: transformer connection and grounding, EGC return path);
line-to-neutral faults on a center-tapped 120/240 V secondary (need the half-winding impedance);
asymmetrical (peak or DC-offset) current; decrement; arcing current or incident energy; equipment
rating adjustment for test X/R; generator, inverter or battery sources; more than one transformer;
busway or cable tray impedance; conductors not in Table 9 (no row above 1000 kcmil); cables above 600 V
(warning only); series ratings (240.86).

## CLI

```
python3 scripts/nec.py fault --infinite-bus --kva 1500 --pri-v 12470 --sec-v 480 --pct-z 5.75
python3 scripts/nec.py fault --source-mva 250 --source-xr 10 --kva 2000 --pri-v 13200 --sec-v 480 --pct-z 5.75 --xfmr-xr 8 \
    --run 600,cu,PVC40,6,40 --run 4/0,al,EMT,2,120 --rating xfmr_sec=65 --rating run2=22 --line-to-line
python3 scripts/nec.py fault --source-ka 50 --source-xr 4 --voltage 480 --run 250,cu,PVC40,1,100          # utility value at a service, no transformer
python3 scripts/nec.py fault --infinite-bus --kva 1500 --pri-v 12470 --sec-v 480 --pct-z 5.75 --xfmr-xr 6 \
    --run 500,cu,EMT,5,50 --motor-fla xfmr_sec=500 --motor-mult 4
```

`--run SIZE,MATERIAL,CONDUIT,SETS,LENGTH_FT`, repeated in order from the source. Nodes are named
`source` (only when the source is finite), `xfmr_sec`, `run1`, `run2`, ... `--rating NODE=KA` and
`--motor-fla NODE=AMPS` (total connected motor FLA at that bus) take those names.
`--motor-mult` (motor initial fault current per ampere of FLA) is required with `--motor-fla` and has
no default: it is the engineer's choice.

## Method

- Three-phase: I = V_LL / (sqrt3 x |Z|), Z per phase. Single-phase: I = V / |Z_loop|.
- Utility: S_sc = sqrt3 x V x I (three-phase) or V x I (single-phase), or the MVA entered;
  |Z| = V^2 / S_sc on the source voltage. Split into R and X by the X/R entered.
- Transformer: |Z| = (%Z / 100) x V_sec^2 / S_rated.
- Run: R = R_table x loop x L / 1000 / sets, same for X; loop = 1 three-phase, 2 single-phase.
- R and X are summed separately; |Z| = sqrt(R^2 + X^2).
- Line-to-line (three-phase): I = V_LL / (2 |Z|), negative-sequence impedance taken equal to
  positive-sequence.
- Motor contribution at a bus: I_m = motor_multiplier x FLA, added arithmetically to the current at
  that bus. For downstream nodes the bus becomes its Thevenin equivalent at the system angle:
  every upstream contribution is scaled by I_sys / (I_sys + I_m). So `i_sym_a` at a node downstream
  of a motor bus already includes those upstream motors, attenuated by the runs between;
  `i_motor_a` is the motors at that node; `i_total_a` is the sum and is what the rating check uses.

### Missing X/R: which way the default goes

With no X/R the element is taken as pure reactance. Its effect depends on the rest of the path, so
the output states it per node (`pure_reactance_default_effect`). For an element of fixed |Ze| at angle
b, and the rest of the path Zo at angle t (both in 0 to 90 degrees):
|Z|^2 = |Ze|^2 + |Zo|^2 + 2 |Ze| |Zo| cos(b - t). The default b = 90 gives the smaller |Z| (more
current) exactly when the true b >= 2t - 90. So the default overstates fault current for any X/R when
t <= 45 degrees (for example downstream of small or resistive conductors), and understates for any
finite X/R when the rest of the path is pure reactance (a pure-reactance source in front of a
pure-reactance transformer: the magnitudes add). In between, the output gives the threshold X/R.
Checked by brute force over 200,000 random cases (0 mismatches) before commit.

## Sources

### Code text (NEC 2023 corrected transcript line numbers)

| Section | Line | Used for |
|---|---|---|
| Art. 100, Fault Current | 4835 | definition |
| Art. 100, Fault Current, Available | 4837, 4839 | largest current deliverable at a point during a short circuit; the informational note names faults between conductors or to ground (only the three-phase bolted and line-to-line cases are computed) |
| Art. 100, Short-Circuit Current Rating | 5895 | prospective symmetrical fault current at nominal voltage: why the check compares symmetrical RMS values |
| 110.9 | 6305 | interrupting rating at nominal voltage >= available fault current at the line terminals; citation on every rating check |
| 110.10 | 6309 | OCPDs, total impedance and equipment SCCRs selected and coordinated; citation on every rating check |
| 110.24(A) | 6493 | service equipment, other than dwelling units: field-mark the available fault current and calculation date; calculation documented |
| 110.24 Informational Note No. 2 | 6497 | utilities publish available fault current values (source input) |
| 110.24(B) | 6499 | recalculate and re-mark after modifications |
| 110.24 Exception | 6501 | marking not required in industrial installations serviced only by qualified persons |
| 408.6 | 20039 | switchboards, switchgear, panelboards: SCCR >= available fault current; other than one- and two-family dwellings, field-mark value and date at the point of supply |
| 409.22(A), (B) | 20209, 20211 | industrial control panels: not above marked SCCR; document value and date |
| 430.83(F) | 23209 | motor controllers: not where available fault current exceeds the controller SCCR |
| 430.98(A) | 23291 | MCC marked with its SCCR |
| 430.99 | 23295 | MCC: document available fault current and date |
| 440.10(A), (B) | 23755, 23757 | multimotor and combination-load equipment controllers: not above SCCR; document value and date |
| 620.16(B) | 34597 | elevator control panel: not above SCCR |
| 620.51(D)(1) | 34889, 34891 | elevator disconnect: field-mark available fault current and date; re-mark after modifications |
| 670.5(A), (B) | 36713, 36715 | industrial machinery: not above SCCR; field-mark value and date |
| 646.7(A), (B) | 36143, 36145 | modular data centers: SCCR >= available fault current |
| 225.41(A)(2) | 8801 | one- and two-family dwelling emergency disconnect (feeder): SCCR >= available fault current |
| 230.82(3) | 9373 | meter disconnect switch on the supply side of the service disconnect: permitted when its SCCR >= available fault current |
| 242.8 | 10557 | SPD: not where available fault current exceeds its marked SCCR |
| 371.40 | 17585 | flexible bus systems: SCCR sufficient for available fault current |
| 700.5(F), 701.5(D), 702.5(C), 708.24(F) | 39255, 39665, 39871, 40809 | transfer equipment: SCCR (for the specific OCPD protecting it) field-marked on the exterior |
| 701.4(A) | 39641 | legally required standby equipment suitable for the available fault current at its terminals |
| 690.13(D) | 38095 | PV system disconnect ratings include available fault current |
| 240.86 | 10407 | series ratings: a breaker on a circuit above its marked interrupting rating (not evaluated here) |
| 590.8(B) | 33637 | temporary services above 150 V to ground with available fault current over 10,000 A: current-limiting OCPDs |
| 235.352(B), 235.405(B) | 9651, 9755 | over 1000 V disconnects: fault-closing rating >= available fault current (outside Table 9's 600 V range) |
| 110.16(B) | 6399 | arc flash label, service and feeder-supplied equipment rated 1000 A or more: the 2023 text requires a label per industry practice with the date applied; it does not list available fault current as label content |

Gap: printed page 70-114 is missing from the source scan (transcript line 9377: end of 230.82 through
start of 230.95). Any service-equipment fault-current text on that page was not searched.

### Table data

| Item | Line | Used for |
|---|---|---|
| Chapter 9 Table 9 title | 44451 | 600 V cables, 3-phase, 60 Hz, 75 C, three single conductors in conduit (values via `Tables.impedance`, status provisional) |
| Chapter 9 Table 9 Note 1 | 44457 | RHH Class B stranding, cradled; resistance valid only at 75 C; capacitive reactance ignored: the 75 C and geometry assumptions |

### Engineering practice (not code text; each is an `assumptions` entry with its direction)

Infinite bus (overstates); bolted fault, no arc or other impedances (overstates); nominal pre-fault
voltage, no voltage factor (understates if the system runs higher); transformer %Z as entered
(understates if the unit tests lower); Table 9 at 75 C (understates for cooler conductors); EMT as steel
conduit (understates if EMT lies between PVC and steel; rerun as PVC for the bound); Table 9 geometry
for each parallel set and for the single-phase loop (direction not fixed); missing X/R as pure
reactance (per node, rule above); motor multiplier (user input), arithmetic addition and initial value
(overstates); motors only where listed (understates elsewhere); Z2 = Z1 for line-to-line; rating checks
at symmetrical RMS without test-X/R adjustment (a pass can overstate the margin). No constant in the
code comes from a vendor method; every number is an input, Table 9, or derived.
