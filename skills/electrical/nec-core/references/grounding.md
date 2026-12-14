# grounding: grounding and bonding conductors at a service or a separately derived system (NEC 2023)

`scripts/neccore/grounding.py`, function `size_grounding`, CLI `grounding`. Tables used: 250.66,
250.102(C)(1), Chapter 9 Table 8 (rounding up), 310.16 (only for Note 2 of Table 250.102(C)(1)). All
provisional until the engineer signs them off; the output says so.

## What it does

For one system, given the ungrounded conductors (size per set, material, number of parallel sets, number of
raceways they run in) and the material wanted for each conductor:

1. **Grounding electrode conductor.** Table 250.66 by the largest ungrounded conductor or the equivalent area
   of the parallel sets. Service 250.24(E); separately derived system 250.30(A)(5); generator adds 250.35(A).
   Also the size each electrode type permits (`result.gec.by_electrode_type`): rod, pipe, plate 6 Cu / 4 Al
   [250.66(A)]; concrete-encased 4 Cu [250.66(B)]; ground ring, the ring conductor [250.66(C)]; every other
   250.52(A) electrode, the table size. With `electrodes` given, the GEC is the largest required among the
   electrodes connected [250.64(F)].
2. **Main bonding jumper** (service, 250.24(C), 250.28(D)(1)) or **system bonding jumper** (SDS, 250.30(A)(1),
   250.28(D)(1)): Table 250.102(C)(1) on the equivalent area.
3. **Supply-side bonding jumper.** One raceway: 250.102(C)(1) on the equivalent area. Two or more raceways:
   both options of 250.102(C)(2), a jumper in each raceway on the largest conductor in that raceway, and one
   jumper for all raceways on the sum of the areas. SDS: only if the source and the first disconnecting means
   are in separate enclosures, wire type per 250.30(A)(2)(1), and not required larger than the derived
   ungrounded conductors [250.30(A)(2)].
4. **Grounded conductor minimum.** Service: 250.24(D)(1) one raceway; 250.24(D)(2)(a) in each of two or more
   raceways, not smaller than 1/0. SDS: only if the system bonding jumper is not at the source
   [250.30(A)(3)]; (A)(3)(a) one raceway; (A)(3)(b) in each raceway, not smaller than 1/0; not required
   larger than the derived ungrounded conductors.
5. **Past the last bracket** (over 1100 kcmil Cu / 1750 kcmil Al) of Table 250.102(C)(1): Note 1, 12.5% of the
   area (the percentage is read from the table data), arithmetic shown, rounded up to the next Chapter 9
   Table 8 size. If the jumper's material differs from the ungrounded conductors', Note 2 first replaces each
   set by the smallest conductor of the jumper's material whose Table 310.16 ampacity is not less than the
   installed conductor's, then applies the table or Note 1 to that area. Table 250.66 has no percentage rule:
   its last row is a fixed 3/0 Cu / 250 Al.

Different materials inside the brackets need no note: the table is entered in the ungrounded conductor's
material column and read from the jumper's material column. `al` means aluminum or copper-clad aluminum
(the column heading).

Service and SDS differ in the text, and the code keeps them apart: the SDS supply-side bonding jumper and
grounded conductor are capped at the derived ungrounded conductor size and the service ones are not (a 10 AWG
Cu supply gives 8 AWG at a service, 10 AWG at an SDS); the SDS grounded-conductor minimum exists only when
the system bonding jumper is away from the source.

## What it does not do

- Systems over 1000 V (Part X, 250.186), impedance grounded systems (250.36), ungrounded systems
  (250.24(F), 250.30(B)), 3-phase 3-wire delta grounded conductors (ampacity rule, 250.24(D)(3),
  250.30(A)(3)(c)).
- Services of more than one enclosure (250.28(D)(2)); SDS supplying several enclosures (250.28(D)(3));
  multiple disconnecting means in separate enclosures (250.64(D)); common GEC and taps for multiple SDS
  (250.30(A)(6)); Class 1/2/3 transformers of 1000 VA or less (250.30(A)(1) Exc. No. 3, (A)(5) Exc. No. 3).
- Table 250.66 Note 2 and Table 250.102(C)(1) Note 3 (no service-entrance conductors): give the equivalent
  conductor for the load as `size`.
- Installation and protection of the GEC (250.64, Table 250.66 Note 3), except a warning for aluminum.
- Bonding of water piping and structural metal (250.104), equipment bonding jumpers on the load side (250.122).
- Neutral sizing for load (220.61). Sizing of the ungrounded conductors themselves: they are an input.
- Note 2 when no single conductor of the jumper's material matches the installed conductor's ampacity
  (for example one 1250 kcmil Cu with an aluminum jumper: 590 A, largest Al is 560 A): the call fails with a
  ValueError instead of guessing.

## CLI

```
python3 scripts/nec.py grounding --size 3/0                                   # 200 A service, 3/0 Cu
python3 scripts/nec.py grounding --size 500 --sets 6 --electrodes water_pipe,rod   # 2000 A service
python3 scripts/nec.py grounding --size 250 --material al --mbj-material cu
python3 scripts/nec.py grounding --system transformer --size 600 --sets 4      # 1000 kVA secondary
python3 scripts/nec.py grounding --system generator --size 500 --sbj-at-source
```

Options: `--system service|transformer|generator`, `--size`, `--material cu|al`, `--sets N`,
`--raceways N` (default one per set), `--gec-material`, `--mbj-material`, `--ssbj-material`,
`--grounded-material` (default: ungrounded material), `--electrodes` (comma list of `water_pipe`,
`in_ground_support`, `concrete_encased`, `ground_ring`, `rod`, `pipe`, `plate`, `other_listed`,
`other_underground`), `--ring-size`, `--sbj-at-source`, `--one-enclosure`, `--ampacity-temp 60|75|90`
(Note 2 only), `--edition`.

## Judgment calls the output flags

- Note 2 names no temperature column; `--ampacity-temp` (default 75) is used, with the same number of sets.
- Notes 1 and 2 of Table 250.102(C)(1) are worded "connected in parallel"; a single conductor over 1100 kcmil
  Cu reaches the table's last row, which sends it to the notes, so Note 1 is applied with a warning.
- 250.102(C)(2)(1) bases a per-raceway jumper on the largest conductor in the raceway. With two or more sets
  in one raceway, the table heading's "equivalent area" reading gives a larger jumper; the output shows both.
- 250.24(D)(2) offers (a) largest conductor in each raceway or (b) the sum for the sets in the raceway; (a)
  is reported as the minimum and (b) is shown in the note when it differs.
- 250.66(B) states a copper size only, so an aluminum GEC to a concrete-encased electrode keeps the table size.
- 250.66(C) caps the GEC at the ring conductor; for an aluminum GEC the cap is applied by size designation.

## Sources

Transcript: `NEC 2023 (Corrected).md`. Line numbers as of 2026-12-12.

| Rule in the code | Section (2023) | Transcript line |
|---|---|---|
| MBJ required at service, per 250.28 | 250.24(C) | 10999 |
| Grounded conductor, single raceway: Table 250.102(C)(1) | 250.24(D)(1) | 11009 |
| Grounded conductor in parallel raceways: in each raceway, not smaller than 1/0, by (a) or (b) | 250.24(D)(2), (a), (b) | 11011, 11013, 11015 |
| Delta service: grounded conductor ampacity (not implemented, assumption) | 250.24(D)(3) | 11019 |
| Service GEC sized per 250.66 | 250.24(E) | 11023 |
| MBJ and SBJ not smaller than Table 250.102(C)(1) | 250.28(D)(1) | 11059 |
| Service of more than one enclosure (not implemented) | 250.28(D)(2) | 11061 |
| SDS of more than one enclosure (not implemented) | 250.28(D)(3) | 11063 |
| SBJ per 250.28(A) to (D) | 250.30(A)(1) | 11077 |
| SSBJ only when source and first disconnect are in separate enclosures; not larger than derived ungrounded conductors | 250.30(A)(2) | 11093 |
| SSBJ wire type per 250.102(C) on derived ungrounded conductors; bus type same area | 250.30(A)(2)(1), (2)(2) | 11095, 11097 |
| Grounded conductor rules apply only if SBJ is not at the source; not larger than derived ungrounded conductors | 250.30(A)(3) | 11101 |
| SDS grounded conductor, single raceway: Table 250.102(C)(1) | 250.30(A)(3)(a) | 11103 |
| SDS grounded conductor in parallel raceways, not smaller than 1/0 | 250.30(A)(3)(b) | 11105 |
| SDS delta (not implemented) | 250.30(A)(3)(c) | 11109 |
| SDS GEC per 250.66 for the derived ungrounded conductors | 250.30(A)(5) | 11121 |
| Common GEC for multiple SDS (not implemented) | 250.30(A)(6) | 11129 to 11149 |
| Generator as SDS follows 250.30 | 250.35(A) | 11255 |
| Electrode types | 250.52(A)(1) to (A)(8) | 11303, 11305, 11311, 11321, 11323, 11329, 11331, 11333 |
| Ground ring: bare copper not smaller than 2 AWG | 250.52(A)(4) | 11321 |
| Jumpers between electrodes sized per 250.66 | 250.53(C) | 11375 |
| Sole jumper to a supplemental rod, pipe or plate: not larger than 6 Cu / 4 Al | 250.53(E) | 11397 |
| Aluminum GEC installation limits (warning only) | 250.64(A)(1), (A)(3) | 11417, 11421 |
| GEC sized for the largest required among electrodes connected | 250.64(F) | 11487 |
| GEC not smaller than Table 250.66 except 250.66(A) to (C) | 250.66 | 11497 |
| Table 250.66 Notes 1 (sum of parallel sets at a service), 2, 3 | Table 250.66 Notes | 11507, 11509, 11511 |
| Rod, pipe, plate: not larger than 6 Cu / 4 Al | 250.66(A) | 11513 |
| Concrete-encased: not larger than 4 Cu | 250.66(B) | 11515 |
| Ground ring: not larger than the ring conductor | 250.66(C) | 11517 |
| SSBJ single raceway: Table 250.102(C)(1) | 250.102(C)(1) | 11687 |
| SSBJ in two or more raceways: per raceway on the largest conductor, or one jumper on the sum | 250.102(C)(2), (1), (2) | 11689, 11691, 11693 |
| Chapter 9 Table 8 for conductor areas | 250.102(C) Informational Note No. 2 | 11697 |
| Over 1100 kcmil Cu / 1750 kcmil Al: 12.5% of the area (its cap, "not required larger than the ungrounded conductors", cannot bind at 12.5% and is not computed) | Table 250.102(C)(1) Note 1 | 11707 |
| Over the last bracket with different materials: equivalent-ampacity conductors of the jumper's material | Table 250.102(C)(1) Note 2 | 11709 |
| No service-entrance conductors: equivalent size for the load (input) | Table 250.102(C)(1) Note 3 | 11711 |
| Parallel conductors 1/0 and larger | 310.10(G)(1) | 13271 |
| Parallel SSBJs in raceways sized per 250.102 | 310.10(G)(6) | 13305 |

Table headings and the last-row text ("Over 1100 / Over 1750: See Notes 1 and 2" in Table 250.102(C)(1);
"3/0 / 250" in Table 250.66) were read from scan pages 152 and 155; no table values were entered by this
feature.
