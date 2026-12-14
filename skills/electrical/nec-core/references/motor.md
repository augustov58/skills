# Motor circuits (NEC 2023 Article 430)

`scripts/neccore/motor.py`: `size_motor_circuit` (one motor, own branch circuit) and
`size_motor_feeder` (several motors and optional other load on one feeder). Output shape is the
same as `size_feeder`: `inputs`, `result`, `checks` (each with citation), `assumptions`,
`warnings`, `data_provenance`. Results are `[CALC-PROVISIONAL]` while any table is provisional.

## What it does

Branch circuit (`motor`):

1. Full-load current from Tables 430.247 to 430.250, not the nameplate [430.6(A)(1)]. A system
   voltage inside a range named in the table title maps to the rated-voltage column (480 V uses
   the 460 V column). Synchronous motors use the unity-PF columns times 1.1 or 1.25 for 0.9 or
   0.8 PF. `nameplate_governs` switches to nameplate current for low-speed, high-torque,
   canned-pump or multispeed motors [430.6(A)(2)(2)]; a motor larger than the tables needs `fla`.
2. Conductors: ampacity at least 125% of FLC [430.22], checked against both the corrected and
   adjusted ampacity and the termination-temperature ampacity; not smaller than 14 AWG
   [430.22(G)]. Wound-rotor secondary at 125% of secondary FLC [430.23(A)].
3. Short-circuit and ground-fault device [430.52]: the Table 430.52(C)(1) percentage, the value
   it gives, the next higher standard rating [(C)(1)(a)], and the largest rating the
   starting-current increases allow [(C)(1)(b)(1) to (4)]. Instantaneous-trip breakers: table
   setting, the 1300% / 1700% increase, the 8 A provision and the 115% continuous rating
   [430.52(C)(3), 430.58]. Motor short-circuit protectors: the 1300% / 1700% trip limit
   [430.52(C)(7)]. Fuse standard ratings include 1, 3, 6 and 601 A [240.6(A)].
4. The device may exceed the conductor ampacity: Table 240.4(G) sends motor circuit conductors
   to Article 430 Parts II to VII, so 240.4(B) and 240.4(D) are not applied.
5. Overload from the nameplate current only [430.6(A)(2)(1)], 430.32(A)(1) row by service factor
   or temperature rise, and the 430.32(C) ceiling. No nameplate current: no overload result.
6. Disconnecting means at least 115% of table FLC [430.110(A)], horsepower-rated switch note and
   the 430.110(A) Exception; 430.109(C) options for 2 hp or less at 300 V or less.
7. EGC from Table 250.122 at the device rating [250.122(D)(1)], or for an instantaneous-trip
   breaker or motor short-circuit protector at the maximum dual-element fuse rating
   [250.122(D)(2)]; proportional increase when upsized for voltage drop [250.122(B)]; capped at
   the circuit conductor size [250.122(A)].
8. Raceway fill and voltage drop with the engine's methods (3-phase and single-phase AC only).

Feeder (`motor-feeder`):

1. Conductor ampacity: 125% of the highest-rated motor FLC + other motor FLCs + 100%
   noncontinuous + 125% continuous other load [430.24, 430.17].
2. Feeder device: largest branch device (its maximum permitted value, after the
   next-higher-standard step) + FLCs of the other motors [430.62(A)], plus other load at
   noncontinuous + 125% continuous [430.63, 215.3], rounded down to a standard rating. Branch
   instantaneous-trip breakers and MSCPs are taken at the feeder device type's percentage, not
   rounded [430.62(A) Exception No. 1]. A motor with no branch device given is taken at the
   feeder device type (Annex D8 method; listed in `assumptions`).

## What it does not do

Short-time / intermittent duty [430.22(E), 430.33], multispeed per-winding rules [430.22(B),
430.52(C)(4)], wye-delta and part-winding conductors [430.22(C), (D)], DC rectifier-supplied
[430.22(A)], torque motors [430.6(B), 430.52(D)], AC adjustable-voltage motors [430.6(C)], valve
actuators [430.6(D)], 18 / 16 AWG motor conductors [430.22(G)(1), (G)(2)], thermal or impedance
protection [430.32(A)(2) to (A)(4)], several motors on one branch circuit [430.53], feeder taps
[430.28], self-protected combination controllers [430.52(C)(6)], hermetic motor-compressors
(Article 440), adjustable-speed drives (Part X), over 1000 V (Part XI), interlocked or demand
feeders [430.24 Exceptions, 430.26], locked-rotor disconnect sizing [430.110(C); Tables 430.251(A) and (B)
are loaded for `lookup` only], controller rating, parallel conductors, and feeder EGC, raceway and voltage drop.

## CLI

```
python3 scripts/nec.py motor --hp 25 --voltage 480 --type squirrel_cage_other_than_design_b \
    --device nontime_delay_fuse --fla 32 --sf 1.15 --length 150
python3 scripts/nec.py motor --hp 2 --voltage 230 --kind 1ph --type single_phase \
    --device inverse_time_breaker --term-temp 60
python3 scripts/nec.py motor-feeder --voltage 480 --feeder-device nontime_delay_fuse \
    --motor hp=25 type=squirrel_cage_other_than_design_b --motor hp=30 type=wound_rotor \
    --motor hp=30 type=wound_rotor device=instantaneous_trip_breaker
```

`--type`: the Table 430.52(C)(1) row keys. `--device`: `nontime_delay_fuse`,
`time_delay_class_cc` (uses the nontime-delay column, table note 1), `dual_element_fuse`,
`inverse_time_breaker`, `instantaneous_trip_breaker`, `motor_short_circuit_protector`. Other
options: `--kind 3ph|1ph|2ph|dc`, `--fla`, `--sf`, `--temp-rise`, `--nameplate-governs`,
`--secondary-fla`, `--sync-pf 1.0|0.9|0.8`, and the feeder engine's conductor options
(`--material`, `--insulation`, `--term-temp`, `--ambient`, `--ccc`, `--conduit`, `--length`,
`--pf`, `--vd-limit`). `motor-feeder` adds `--feeder-device`, repeated `--motor key=value ...`
(`hp`, `type`, `device`, `fla`, `nameplate_governs`, `sync_pf`), `--continuous`,
`--noncontinuous`. `motor-feeder` is registered by `scripts/neccore/motor_feeder.py` because
`nec.py` takes one `CLI` per module.

## Tables added by this feature

| Id | File | Printed page | Scan page | Rows |
|---|---|---|---|---|
| 430.32(A)(1) | t430_32_a1.csv | 70-346 | 349 | 3 |
| 430.32(C) | t430_32_c.csv | 70-347 | 350 | 3 |

Both are untitled inline tables. Read once from the scan at 450 dpi (raw reading in
`verification/scan_blind_2023/motor_r1/`), flag `from_scan_r1`, status `provisional`. No second
reader yet and `tools/scan_crosscheck.py` does not cover them.

## Annex D Example D8 (transcript lines 46611 to 46661)

Reproduced in `tests/test_motor.py` (`AnnexD8`). Every device rating and the feeder devices
(175 A fuse, 150 A breaker) match. The Annex rounds three intermediate values: it prints 43 A for
34 x 1.25 = 42.5, 81 A for 65 x 1.25 = 81.25, and 48 A for 38 x 1.25 = 47.5; the engine keeps the
unrounded values. The Annex does not print the 430.24 feeder ampacity (the engine gives 124 A).

## Text points to note

- 2023 numbers the next-higher-standard and starting-current permissions as 430.52(C)(1)(a) and
  (C)(1)(b) (line 22895, 22897). 250.122(D)(2) (line 12069) and Annex D8 (lines 46647 to 46657)
  still cite "430.52(C)(1), Exception No. 1 / No. 2". The engine reads 250.122(D)(2)'s reference
  as (C)(1)(a).
- 430.63 (line 23091) says the feeder device shall have a rating "not less than" the sum. The
  engine treats the sum as a maximum, as 430.62(A) and Annex D8 do; flagged `[JUDGMENT]`.
- 430.62(A) has no next-higher-standard permission; Annex D8 rounds the feeder device down
  ("does not exceed"), and so does the engine.

## Sources (2023 corrected transcript, `NEC 2023 (Corrected).md`)

| Code item | Value or rule used | Line |
|---|---|---|
| Ampacity (Article 100) | under conditions of use, so 430.22 applies after correction and adjustment | 4075 |
| 110.14(C), (C)(1)(a), (a)(4), (b) | termination temperature; 100 A / 14-1 AWG at 60C; design B, C, D motors at 75C | 6359, 6363, 6371, 6373 |
| 210.19 Informational Note | 3% branch, 5% total voltage drop (recommendation) | 7505 |
| 215.3 | other load at noncontinuous + 125% continuous | 7889 |
| 240.4(B), 240.4(D) | not applied to motor circuits | 9833, 9845 |
| 240.4(G), Table 240.4(G) | motor and motor-control circuit conductors: Article 430 Parts II, III, IV, V, VI, VII (scan p. 127) | 9907, 9921 |
| 240.6(A) | additional standard fuse ratings 1, 3, 6, 601 A | 9947 |
| 250.122(A) | EGC not required larger than circuit conductors | 12055 |
| 250.122(B) | proportional increase when upsized (not for 310.15(B)/(C)) | 12059 |
| 250.122(D), (D)(1) | motor EGC from the SCGF device rating | 12065, 12067 |
| 250.122(D)(2) | instantaneous-trip / MSCP: from the maximum dual-element fuse rating | 12069 |
| 430.6(A)(1) | table FLC for conductors, switches, SCGF devices | 22355 to 22361 |
| 430.6(A)(2)(1) | nameplate current for separate overload | 22387, 22389 |
| 430.6(A)(2)(2) | nameplate for low-speed (<1200 RPM), high-torque, canned-pump, multispeed | 22391 to 22397 |
| 430.6(A)(2)(3) | motors larger than Part XIV tables: nameplate for conductors | 22399 |
| 430.9(B) | controller terminals copper unless identified | 22503 |
| 430.17 | highest rated motor by table FLC | 22581 |
| 430.21, 430.31(B), 430.51 | Parts II, III, IV not over 1000 V | 22593, 22751, 22881 |
| 430.22 | 125% of FLC per 430.6(A)(1) | 22599 |
| 430.22(E), Table note | other-than-continuous duty; continuous unless apparatus cannot run continuously | 22617, 22623 |
| 430.22(G) | not smaller than 14 AWG; (G)(1)/(G)(2) 18 and 16 AWG exceptions | 22627, 22629, 22649 |
| 430.23(A) | wound-rotor secondary 125% | 22669 |
| 430.24 (1) to (4) | 125% largest + other motors + 100% noncontinuous + 125% continuous | 22675 to 22687 |
| 430.24 Ex. 1, Ex. 3; 430.26 | not applied | 22691, 22695, 22699 |
| 430.32(A), (A)(1) | more than 1 hp; separate overload percent of nameplate (table scan p. 349) | 22757, 22759, 22761 |
| 430.32(B), (B)(1), (D) | 1 hp or less, automatically / nonautomatically started | 22781, 22783, 22803 |
| 430.32(C) | higher trip ceiling (table scan p. 350) | 22795, 22797 |
| 430.33 | intermittent duty, not applied | 22817 |
| 430.52(B) | must carry starting current | 22889 |
| 430.52(C)(1) | not exceeding Table 430.52(C)(1) value | 22893 |
| 430.52(C)(1)(a) | next higher standard rating permitted | 22895 |
| 430.52(C)(1)(b)(1) | nontime-delay fuse not over 600 A or time-delay Class CC: 400% | 22899 |
| 430.52(C)(1)(b)(2) | time-delay (dual-element) fuse: 225% | 22901 |
| 430.52(C)(1)(b)(3) | inverse time breaker: 400% for FLC 100 A or less, 300% above | 22903 |
| 430.52(C)(1)(b)(4) | fuse 601 to 6000 A class: 300% | 22905 |
| 430.52(C)(2) | manufacturer's overload relay table maximum governs | 22909 |
| 430.52(C)(3)(a) | instantaneous-trip: adjustable, listed combination controller | 22913 |
| 430.52(C)(3)(b)(1), (b)(2)a, b, c | table setting; 1300%; 1700% Design B EE / premium; engineering analysis | 22921, 22925, 22927, 22929 |
| 430.52(C)(3)(b)(3) | FLC 8 A or less, 15 A or less breaker: setting marked on controller | 22933 |
| Table 430.52(C)(1) note 1 | nontime-delay column applies to time-delay Class CC | 22945 |
| Table 430.52(C)(1) note 3 | low-torque low-speed synchronous (450 rpm): 200% | 22949 |
| 430.52(C)(7) | MSCP opens above 1300% / 1700% | 22965 |
| 430.58 | breaker current rating per 430.52 and 430.110 | 23069 |
| 430.62(A) | largest branch device (max permitted) + other motor FLCs | 23079 |
| 430.62(A) second paragraph | equal ratings: one is the largest | 23081 |
| 430.62(A) Exception No. 1 | instantaneous-trip / MSCP at feeder device type's percentage | 23083 |
| 430.62(B) | feeder device on conductor ampacity if larger than 430.24 | 23089 |
| 430.63 | motor and other load | 23091 to 23097 |
| 430.109(A)(1) | horsepower-rated motor-circuit switch | 23353 |
| 430.109(C) | 2 hp or less, 300 V or less: 2 x FLC general-use switch, 80% snap switch | 23369 to 23375 |
| 430.110(A), Exception | 115% of FLC; unfused hp-rated switch | 23393, 23395 |
| Table 430.248 title | 1ph currents for 110-120 and 220-240 V systems | 23683 |
| Table 430.249 / 430.250 titles | 110-120, 220-240, 440-480, 550-600, 2300-2400 V systems | 23687, 23693 |
| Table 430.250 footnote | synchronous 0.9 / 0.8 PF: x 1.1 / x 1.25 | 23697 |
| Annex D, Example D8 | reproduced in tests | 46611 to 46661 |
