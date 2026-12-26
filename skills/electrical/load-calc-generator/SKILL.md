---
name: load-calc-generator
description: "Calculate the electrical load of a commercial, institutional or industrial building under NEC 2023 Article 220 and produce an Excel workbook with live formulas. Use when the user wants a service or feeder load calculation, a load calc template or workbook, the size of an electrical service, building demand load, or lighting, receptacle, kitchen, motor, HVAC or EV charger demand under NEC 220. Trigger on partial asks like 'load calc for a 30,000 sq ft office' or 'what service size do I need for this building'. Non-dwelling only. Needs the nec-core skill, which holds the motor and overcurrent device tables."
---

# Load calculation, NEC 2023 Article 220 (non-dwelling)

This skill holds the procedure and the four Article 220 tables it needs. **Motor currents and standard
device ratings come from the nec-core skill**; the script stops if nec-core is missing or too old. If it
stops, tell the user to install or update nec-core. Never fill in a table value from memory.

## 1. Intake

Take what the user already gave (drawings, panel schedules, equipment schedules). Ask once, in one
group, only for what changes the result:

- System voltage and phase.
- Floor area by occupancy, outside dimensions. Table 220.42(A) goes by occupancy, so an office
  building's corridors, restrooms and electrical rooms are entered as Office. Actual connected
  lighting VA if known: the larger of the table load and 125% of the actual load is used.
- Receptacle yokes, and whether the building is an office building (220.43 sets a 1 VA/ft² minimum).
- Motors in HP; air conditioning in nameplate amperes; heat in kW. Which loads cannot run together.
- Commercial kitchen equipment, one entry per piece. EV chargers with nameplate VA.
- Signs, show windows, track lighting, elevators, IT and process loads, and which are continuous.

Building data the user did not give is never invented. Leave it out and list it as missing.
For a dwelling, say this skill does not cover it. For an edition other than 2023, say the tables are
not loaded.

## 2. Run

Write the loads to a JSON file (copy the shape of `examples/office.json`) and run:

```bash
python3 scripts/generate_load_calc.py --input loads.json --output "Project load calc.xlsx"
```

A blank template: `--project "Name" --voltage 480 --phases 3` with no `--input`.

| List | Keys |
|---|---|
| `lighting` | `area`, `occupancy` (exact Table 220.42(A) name, first column of `data/2023/t220_42_a.csv`), `sqft`, `actual_va`, `demand` (false for hotel ballrooms and similar) |
| `receptacles` | `desc`, `outlets`, `office`, `assembly_ft`, `simultaneous` |
| `mechanical` | `tag`, `desc`, `size`, `unit` (`HP`, `A`, `kW`), `qty`, `voltage`, `phases`, `pf`, `continuous`, `counted` (false = omitted under 220.60) |
| `kitchen` | `desc`, `va`, `qty` |
| `evse` | `desc`, `va`, `qty` |
| `other` | `desc`, `kind` (`Sign`, `Show window`, `Track`, `Other`), `qty` (feet for windows and track), `va`, `demand`, `continuous`, `ref` |

The script prints the result as JSON. A nonzero `check_rows` means a row has missing input or a value
the table does not have (a 12 hp motor, a misspelled occupancy): fix it before reporting a size.

## 3. Report

Give the calculated load (VA and A), the sizing load with 125% of continuous loads, the next standard
rating, and the workbook. Then state:

- the tag `[CALC-PROVISIONAL]` (the tables are not yet signed off by the engineer);
- every assumption you made for an input, and what is missing;
- that single-phase loads are summed as if balanced.

Take numbers from the script output, never from arithmetic in prose. For the feeder conductor, EGC and
raceway, pass the result to nec-core `feeder`; for a transformer, to transformer-sizing-design. The
sizing load already contains the 125%, so pass it as `--noncontinuous`, not `--continuous`.

`references/method.md` has the rule, source and limits for each step. After any change run
`python3 -m unittest discover -s tests` (needs LibreOffice).
