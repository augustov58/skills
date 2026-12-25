#!/usr/bin/env python3
"""NEC 2023 Article 220 non-dwelling load calculation workbook with live formulas.
Table values are read through necdata.py (nec-core, plus data/2023 here for Article 220) and written to the 'NEC Tables'
sheet, which the formulas reference.
Section numbers and constants from code text are in SECTION, with sources in references/method.md."""
import argparse, json, os, shutil, subprocess, sys, tempfile
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necdata

SECTION = [  # key, value, meaning, section
    ("outlet", 180, "VA per receptacle yoke or per multioutlet assembly unit", "220.14(H), (I)"),
    ("office", 1, "VA per ft2, office building receptacle minimum", "220.43(2)"),
    ("sign", 1200, "VA minimum per required sign branch circuit", "220.14(F)"),
    ("window", 200, "VA per linear ft of show window", "220.46(A)"),
    ("track", 150, "VA per 2 ft of lighting track or fraction", "220.46(B)"),
    ("evse", 7200, "VA minimum per EVSE", "220.57"),
    ("cont", 1.25, "Continuous load multiplier for device and conductor sizing", "215.2(A)(1), 215.3, 230.42(A)(1)"),
    ("motor", 0.25, "Added for the highest rated motor", "430.24, 440.7")]
HOTEL, WHSE, OTHER = "Hotels and motels, including apartment houses without provision for cooking by tenants", "Warehouses (storage)", "All others"
CLASS = {"Hotel or motel, or apartment house without provisions for cooking by tenants": HOTEL, "Warehouse": WHSE}
THIN = Side(style="thin", color="BFBFBF"); BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD, TOTAL, BAND = (PatternFill("solid", fgColor=c) for c in ("1F3864", "D9E2F3", "FFF2CC"))
BLANK = 8   # spare input rows per list

def put(ws, ref, v, kind="calc", fmt=None):
    c = ws[ref]; c.value = v; c.border = BOX
    c.font = Font(name="Arial", size=10, color="0000FF" if kind == "input" else "FFFFFF" if kind == "head" else "000000", bold=kind in ("head", "total"))
    if kind == "head": c.fill = HEAD; c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    if kind == "total": c.fill = TOTAL
    if fmt: c.number_format = fmt
def title(ws, ref, text, size=14): ws[ref] = text; ws[ref].font = Font(name="Arial", bold=True, size=size)
def note(ws, ref, text): ws[ref] = text; ws[ref].font = Font(name="Arial", italic=True, size=9, color="595959")
def heads(ws, row, names, widths=None):
    for i, n in enumerate(names, 1): put(ws, f"{L(i)}{row}", n, "head")
    for i, w in enumerate(widths or [], 1): ws.column_dimensions[L(i)].width = w
def drop(ws, src, rng):
    d = DataValidation(type="list", formula1=src, allow_blank=True); ws.add_data_validation(d); d.add(rng)
yn = lambda b: "YES" if b else "NO"

def tables_sheet(wb, t, hp_value):
    """Writes the nec-core rows and returns the cell references the other sheets use."""
    ws = wb.create_sheet("NEC Tables"); R = {}
    title(ws, "A1", "NEC 2023 tables used by this workbook")
    note(ws, "A2", "Copied from the nec-core and load-calc-generator skills when the workbook was made. Provisional until the engineer signs the tables off against the printed code. Do not edit.")
    def block(col, name, header, rows):
        put(ws, f"{L(col)}4", name, "total")
        for i, h in enumerate(header): put(ws, f"{L(col+i)}5", h, "head"); ws.column_dimensions[L(col+i)].width = 11
        for r, row in enumerate(rows, 6):
            for i, v in enumerate(row): put(ws, f"{L(col+i)}{r}", v)
        return 6, 5 + len(rows)
    T = "'NEC Tables'!"; num = lambda s: float(s) if s != "" else None
    a, b = block(1, "Table 220.42(A)", ["Occupancy", "VA/ft2", "220.45 row"], [(r["occupancy"], float(r["va_ft2"]), CLASS.get(r["occupancy"], OTHER)) for r in t.rows("220.42(A)")])
    ws.column_dimensions["A"].width = 44; R["occ"] = f"{T}$A${a}:$A${b}"; R["occ3"] = f"{T}$A${a}:$C${b}"
    rows = t.rows("220.45"); a, b = block(5, "Table 220.45", ["Occupancy", "Over VA", "Up to VA", "Percent"], [(r["occupancy"], num(r["over_va"]), num(r["upto_va"]), num(r["pct"])) for r in rows]); ws.column_dimensions["E"].width = 30
    bands = lambda rs, c0: [(f"{T}${L(c0)}${i}", f"{T}${L(c0+1)}${i}" if r["upto_va"] else None, f"{T}${L(c0+2)}${i}") for i, r in rs]
    R["light"] = {k: bands([(i, r) for i, r in enumerate(rows, 6) if r["occupancy"] == k], 6) for k in (HOTEL, WHSE, OTHER)}
    rows = t.rows("220.47"); block(10, "Table 220.47", ["Over VA", "Up to VA", "Percent"], [(num(r["over_va"]), num(r["upto_va"]), num(r["pct"])) for r in rows]); R["recep"] = bands(list(enumerate(rows, 6)), 10)
    a, b = block(14, "Table 220.56", ["Units from", "Percent"], [(num(r["units_lo"]), num(r["pct"])) for r in t.rows("220.56")]); R["kitchen"] = f"{T}$N${a}:$O${b}"
    a, b = block(17, "Table 240.6(A)", ["Amperes"], [(x,) for x in t.std_ocpd()]); R["std"] = f"{T}$Q${a}:$Q${b}"
    for key, tab, col, volts in (("m1", "430.248", 19, (115, 200, 208, 230)), ("m3", "430.250", 25, (200, 208, 230, 460, 575))):
        a, b = block(col, f"Table {tab}", ["HP", *volts], [(hp_value(r["hp"]), *[num(r[f"v{v}"]) for v in volts]) for r in t.rows(tab)])
        e = L(col + len(volts)); R[key] = (f"{T}${L(col+1)}${a}:${e}${b}", f"{T}${L(col)}${a}:${L(col)}${b}", f"{T}${L(col+1)}$5:${e}$5")
    a, b = block(32, "System to rated motor voltage", ["System V", "Motor V"], [(120, 115), (208, 208), (240, 230), (480, 460), (600, 575), (115, 115), (200, 200), (230, 230), (460, 460), (575, 575)]); R["volt"] = f"{T}$AF${a}:$AG${b}"
    block(35, "Constants from section text", ["Value", "Meaning", "Section"], [(v, m, s) for _, v, m, s in SECTION]); ws.column_dimensions["AJ"].width = 58; ws.column_dimensions["AK"].width = 32
    R["k"] = {k: f"{T}$AI${i}" for i, (k, *_) in enumerate(SECTION, 6)}
    ws.freeze_panes = "A6"; return R

def banded(x, bs): return "+".join(f"MAX(0,{f'MIN({x},{hi})' if hi else x}-{lo})*{p}/100" for lo, hi, p in bs)

def lighting(wb, R, items):
    ws = wb.create_sheet("Lighting"); title(ws, "A1", "General lighting, 220.42 and 220.45")
    note(ws, "A2", "Enter the whole floor area by occupancy (outside dimensions, 220.5(C)); Table 220.42(A) has no rows for corridors or restrooms. Its values already include the 125% continuous multiplier.")
    heads(ws, 4, ["Area", "Occupancy", "Area (ft2)", "VA/ft2", "Table minimum (VA)", "Actual connected (VA)", "Actual x 125% (VA)", "Load, larger of the two (VA)", "Apply 220.45?", "220.45 row"], [30, 34, 12, 9, 14, 14, 14, 16, 11, 30])
    s, e = 5, 4 + len(items) + BLANK
    for r in range(s, e + 1):
        d = items[r-s] if r - s < len(items) else {}
        for c, k in zip("ABCF", ("area", "occupancy", "sqft", "actual_va")): put(ws, f"{c}{r}", d.get(k), "input", "#,##0")
        put(ws, f"I{r}", yn(d.get("demand", True)), "input")
        look = lambda n: f'IFERROR(VLOOKUP(B{r},{R["occ3"]},{n},FALSE),"CHECK")'
        used = f'AND(B{r}="",N(C{r})=0,N(F{r})=0)'
        put(ws, f"D{r}", f'=IF({used},"",{look(2)})', fmt="0.0"); put(ws, f"E{r}", f'=IF({used},0,IF(ISNUMBER(D{r}),C{r}*D{r},"CHECK"))', fmt="#,##0")
        put(ws, f"G{r}", f'=N(F{r})*{R["k"]["cont"]}', fmt="#,##0"); put(ws, f"H{r}", f'=IF(ISNUMBER(E{r}),MAX(E{r},G{r}),"CHECK")', fmt="#,##0")
        put(ws, f"J{r}", f'=IF({used},"",IF(I{r}="YES",{look(3)},"{OTHER}"))')
    drop(ws, "=" + R["occ"], f"B{s}:B{e}"); drop(ws, '"YES,NO"', f"I{s}:I{e}")
    r = e + 2; heads(ws, r, ["Table 220.45 row", "", "", "", "Load (VA)", "", "", "After demand (VA)"]); first = r + 1
    for k in (HOTEL, WHSE, OTHER):
        r += 1; put(ws, f"A{r}", k); ws.merge_cells(f"A{r}:D{r}"); put(ws, f"E{r}", f"=SUMIF(J{s}:J{e},A{r},H{s}:H{e})", fmt="#,##0"); put(ws, f"H{r}", "=" + banded(f"E{r}", R["light"][k]), fmt="#,##0")
    r += 1; put(ws, f"A{r}", "LIGHTING LOAD", "total"); put(ws, f"E{r}", f"=SUM(E{first}:E{r-1})", "total", "#,##0"); put(ws, f"H{r}", f"=SUM(H{first}:H{r-1})", "total", "#,##0")
    note(ws, f"A{r+1}", "Set Apply 220.45 to NO for hotel ballrooms, dining rooms and similar areas where all lighting is likely on at once (Table 220.45 footnote).")
    ws.freeze_panes = "B5"
    return {"conn": f"Lighting!E{r}", "calc": f"Lighting!H{r}", "size": f"Lighting!H{r}", "err": f'COUNTIF(Lighting!H{s}:H{e},"CHECK")', "office": f'SUMIF(Lighting!B{s}:B{e},"Office",Lighting!C{s}:C{e})'}

def receptacles(wb, R, items, office):
    ws = wb.create_sheet("Receptacles"); title(ws, "A1", "Receptacles, 220.14(H), (I), 220.43 and 220.47")
    heads(ws, 3, ["Description", "Office building?", "Outlets (yokes)", "Multioutlet assembly (ft)", "Used simultaneously?", "Connected (VA)"], [38, 12, 12, 14, 15, 16])
    s, e = 4, 3 + len(items) + BLANK
    for r in range(s, e + 1):
        d = items[r-s] if r - s < len(items) else {}
        for c, v in zip("ABCDE", (d.get("desc"), yn(d.get("office", False)), d.get("outlets"), d.get("assembly_ft"), yn(d.get("simultaneous", False)))): put(ws, f"{c}{r}", v, "input", "#,##0")
        put(ws, f"F{r}", f'=(N(C{r})+ROUNDUP(N(D{r})/IF(E{r}="YES",1,5),0))*{R["k"]["outlet"]}', fmt="#,##0")
    drop(ws, '"YES,NO"', f"B{s}:B{e}"); drop(ws, '"YES,NO"', f"E{s}:E{e}")
    r = e + 2; lines = [("Connected receptacle load", f"=SUM(F{s}:F{e})"), ("  of which not in the office building", f'=SUMIF(B{s}:B{e},"NO",F{s}:F{e})'),
        ("Office building floor area for 220.43 (ft2)", "=" + office), ("After Table 220.47, all receptacles", "=" + banded(f"F{r}", R["recep"])),
        ("Office at 1 VA/ft2 plus the rest after Table 220.47", f'=F{r+2}*{R["k"]["office"]}+' + banded(f"F{r+1}", R["recep"])), ("RECEPTACLE LOAD, larger of the two", f"=MAX(F{r+3},IF(F{r+2}>0,F{r+4},0))")]
    for i, (a, f) in enumerate(lines): k = "total" if i == 5 else "calc"; put(ws, f"A{r+i}", a, k); put(ws, f"F{r+i}", f, "input" if i == 2 else k, "#,##0"); ws.merge_cells(f"A{r+i}:E{r+i}")
    note(ws, f"A{r+6}", "The floor area is taken from the Office rows of the Lighting sheet. Set it to 0 if they are not an office building (a bank, for example).")
    return {"conn": f"Receptacles!F{r}", "calc": f"Receptacles!F{r+5}", "size": f"Receptacles!F{r+5}", "err": "0"}

def mechanical(wb, R, items, volts, phases):
    ws = wb.create_sheet("Mechanical"); title(ws, "A1", "Motors, air conditioning and heating, 220.50, 220.51, 220.60, 430.24")
    note(ws, "A2", "Unit: HP = motor, full-load current from Table 430.248 or 430.250. A = compressor or packaged unit, nameplate amperes (rated-load or branch-circuit selection current). kW = heat or other non-motor load.")
    heads(ws, 4, ["Tag", "Description", "Size", "Unit", "Qty", "Voltage", "Phase", "PF (kW rows)", "Continuous? (kW rows)", "Counted? (220.60)", "Amperes each", "VA each", "Connected (VA)", "In load (VA)", "Motor amperes"], [11, 28, 8, 7, 6, 9, 7, 9, 12, 11, 11, 11, 13, 13, 10])
    s, e = 5, 4 + len(items) + BLANK
    for r in range(s, e + 1):
        d = items[r-s] if r - s < len(items) else {}; on = bool(d)
        vals = (d.get("tag"), d.get("desc"), d.get("size"), d.get("unit"), d.get("qty", 1) if on else None, d.get("voltage", volts) if on else None, d.get("phases", phases) if on else None, d.get("pf", 1) if on else None, yn(d.get("continuous", False)), yn(d.get("counted", True)))
        for c, v in zip("ABCDEFGHIJ", vals): put(ws, f"{c}{r}", v, "input")
        mv = f'VLOOKUP(F{r},{R["volt"]},2,FALSE)'; flc = lambda m: f"INDEX({m[0]},MATCH(C{r},{m[1]},0),MATCH({mv},{m[2]},0))"
        root = f"IF(G{r}=3,SQRT(3),1)"
        hp = f'IF(IF(G{r}=3,{flc(R["m3"])},{flc(R["m1"])})>0,IF(G{r}=3,{flc(R["m3"])},{flc(R["m1"])}),"CHECK")'
        bad = f'OR(NOT(ISNUMBER(C{r})),NOT(ISNUMBER(E{r})),NOT(ISNUMBER(F{r})),AND(G{r}<>1,G{r}<>3))'
        put(ws, f"K{r}", f'=IF(AND(C{r}="",D{r}="",B{r}="",A{r}=""),0,IF({bad},"CHECK",IFERROR(IF(D{r}="HP",{hp},IF(D{r}="A",C{r},IF(D{r}="kW",C{r}*1000/H{r}/(F{r}*{root}),"CHECK"))),"CHECK")))', fmt="0.0")
        put(ws, f"L{r}", f'=IF(ISNUMBER(K{r}),K{r}*N(F{r})*{root},"CHECK")', fmt="#,##0"); put(ws, f"M{r}", f'=IF(ISNUMBER(L{r}),L{r}*N(E{r}),"CHECK")', fmt="#,##0")
        put(ws, f"N{r}", f'=IF(J{r}="YES",M{r},0)', fmt="#,##0"); put(ws, f"O{r}", f'=IF(AND(J{r}="YES",OR(D{r}="HP",D{r}="A"),ISNUMBER(K{r})),K{r},0)', fmt="0.0")
    drop(ws, '"HP,A,kW"', f"D{s}:D{e}"); drop(ws, '"YES,NO"', f"I{s}:J{e}"); drop(ws, '"1,3"', f"G{s}:G{e}")
    rng = lambda c: f"{c}{s}:{c}{e}"; r = e + 2
    lines = [("Connected load", f"=SUM({rng('M')})"), ("Load counted after 220.60", f"=SUM({rng('N')})"),
        ("25% of the highest rated motor (430.24, 430.17, 440.7)", f'=IF(MAX({rng("O")})=0,0,{R["k"]["motor"]}*INDEX({rng("L")},MATCH(MAX({rng("O")}),{rng("O")},0)))'),
        ("MECHANICAL LOAD", f"=M{r+1}+M{r+2}"), ("Added for continuous kW rows when sizing the device and conductors", f'=({R["k"]["cont"]}-1)*SUMIFS({rng("N")},{rng("D")},"kW",{rng("I")},"YES")')]
    for i, (a, f) in enumerate(lines): k = "total" if i == 3 else "calc"; put(ws, f"A{r+i}", a, k); put(ws, f"M{r+i}", f, k, "#,##0"); ws.merge_cells(f"A{r+i}:L{r+i}")
    note(ws, f"A{r+5}", "Heating and cooling that cannot run together: set the smaller one to NO in Counted. 220.60 then needs 125% of an omitted motor or air-conditioning load compared with the load kept.")
    ws.freeze_panes = "C5"
    return {"conn": f"Mechanical!M{r}", "calc": f"Mechanical!M{r+3}", "size": f"Mechanical!M{r+3}+Mechanical!M{r+4}", "err": f'COUNTIF(Mechanical!M{s}:M{e},"CHECK")'}

def special(wb, R, kit, evse, other):
    ws = wb.create_sheet("Special Loads"); out = {}; q = "'Special Loads'!"
    for i, w in enumerate([38, 15, 12, 12, 13, 13, 16, 16], 1): ws.column_dimensions[L(i)].width = w
    title(ws, "A1", "Kitchen equipment, 220.56"); note(ws, "A2", "One row per piece of equipment (the demand factor depends on the count). Not for space heating, ventilation or air conditioning.")
    heads(ws, 3, ["Equipment", "Nameplate (VA)"]); units = [k for k in kit for _ in range(int(k.get("qty", 1)))]; s, e = 4, 3 + len(units) + BLANK
    for r in range(s, e + 1):
        d = units[r-s] if r - s < len(units) else {}; put(ws, f"A{r}", d.get("desc"), "input"); put(ws, f"B{r}", d.get("va"), "input", "#,##0")
    b = f"B{s}:B{e}"; r = e + 1
    for i, (a, f, k) in enumerate([("Connected", f"=SUM({b})", "calc"), ("Units", f'=COUNTIF({b},">0")', "calc"), ("Table 220.56 percent", f'=IF(B{r+1}=0,100,VLOOKUP(B{r+1},{R["kitchen"]},2,TRUE))', "calc"),
            ("Two largest units (minimum)", f'=IF(B{r+1}=0,0,LARGE({b},1)+IF(B{r+1}>1,LARGE({b},2),0))', "calc"), ("KITCHEN LOAD", f"=MAX(B{r}*B{r+2}/100,B{r+3})", "total")]): put(ws, f"A{r+i}", a, k); put(ws, f"B{r+i}", f, k, "#,##0")
    out["Kitchen"] = {"conn": f"{q}B{r}", "calc": f"{q}B{r+4}", "size": f"{q}B{r+4}", "err": "0", "ref": "220.56"}
    r += 7; title(ws, f"A{r}", "Electric vehicle supply equipment, 220.57 and 625.42"); heads(ws, r+1, ["EVSE", "Nameplate each (VA)", "Qty", "Load (VA)"]); s, e = r + 2, r + 1 + len(evse) + BLANK
    for r in range(s, e + 1):
        d = evse[r-s] if r - s < len(evse) else {}
        for c, k in zip("ABC", ("desc", "va", "qty")): put(ws, f"{c}{r}", d.get(k, 1 if d and k == "qty" else None), "input", "#,##0")
        put(ws, f"D{r}", f'=IF(N(C{r})=0,IF(N(B{r})>0,"CHECK",0),MAX(N(B{r}),{R["k"]["evse"]})*C{r})', fmt="#,##0")
    r = e + 1; put(ws, f"A{r}", "EVSE LOAD", "total"); put(ws, f"D{r}", f"=SUM(D{s}:D{e})", "total", "#,##0")
    out["EV charging"] = {"conn": f"{q}D{r}", "calc": f"{q}D{r}", "size": f'{q}D{r}*{R["k"]["cont"]}', "err": f'COUNTIF({q}D{s}:D{e},"CHECK")', "ref": "220.57, 625.42"}
    r += 3; title(ws, f"A{r}", "Signs, show windows, track lighting and other loads")
    note(ws, f"A{r+1}", "Sign: qty = branch circuits. Show window and Track: qty = feet, VA each not used. Other: qty x VA each x demand factor; give the section that permits any factor below 100%.")
    heads(ws, r+2, ["Load", "Kind", "Qty", "VA each", "Demand factor", "Continuous?", "Load (VA)", "NEC section"]); s, e = r + 3, r + 2 + len(other) + BLANK
    for r in range(s, e + 1):
        d = other[r-s] if r - s < len(other) else {}; k = d.get("kind", "Other")
        for c, v, f in zip("ABCDEFH", (d.get("desc"), d.get("kind", "Other") if d else None, d.get("qty", 1) if d else None, d.get("va"), d.get("demand", 1) if d else None, yn(d.get("continuous", k != "Other")) if d else None, d.get("ref", {"Sign": "220.14(F)", "Show window": "220.46(A)", "Track": "220.46(B)"}.get(k) if d else None)), (None, None, "#,##0", "#,##0", "0%", None, None)): put(ws, f"{c}{r}", v, "input", f)
        put(ws, f"G{r}", f'=IF(AND(A{r}="",B{r}="",N(C{r})=0),0,IF(AND(F{r}<>"YES",F{r}<>"NO"),"CHECK",IF(B{r}="Sign",C{r}*MAX(N(D{r}),{R["k"]["sign"]}),IF(B{r}="Show window",C{r}*{R["k"]["window"]},IF(B{r}="Track",ROUNDUP(C{r}/2,0)*{R["k"]["track"]},IF(AND(B{r}="Other",ISNUMBER(D{r}),ISNUMBER(E{r})),C{r}*D{r}*E{r},"CHECK"))))))', fmt="#,##0")
    drop(ws, '"Sign,Show window,Track,Other"', f"B{s}:B{e}"); drop(ws, '"YES,NO"', f"F{s}:F{e}")
    r = e + 1; put(ws, f"A{r}", "OTHER LOADS", "total"); put(ws, f"G{r}", f"=SUM(G{s}:G{e})", "total", "#,##0"); put(ws, f"A{r+1}", "  of which continuous"); put(ws, f"G{r+1}", f'=SUMIF(F{s}:F{e},"YES",G{s}:G{e})', fmt="#,##0")
    out["Signs, windows, track, other"] = {"conn": f"{q}G{r}", "calc": f"{q}G{r}", "size": f'{q}G{r}+{q}G{r+1}*({R["k"]["cont"]}-1)', "err": f'COUNTIF({q}G{s}:G{e},"CHECK")', "ref": "220.14, 220.46"}
    return out

def summary(ws, R, parts, project, volts, phases):
    title(ws, "A1", "Load calculation summary"); ws["A2"] = project; ws["A2"].font = Font(name="Arial", size=12)
    note(ws, "A3", f"NEC 2023 Article 220, non-dwelling. {volts} V, {phases}-phase. Blue cells are inputs; black cells are formulas.")
    heads(ws, 5, ["Load", "Connected (VA)", "Calculated load, 220.40 (VA)", "Sizing load with 125% continuous (VA)", "NEC 2023"], [44, 17, 20, 24, 30])
    for r, (n, p) in enumerate(parts.items(), 6):
        put(ws, f"A{r}", n)
        for c, k in zip("BCD", ("conn", "calc", "size")): put(ws, f"{c}{r}", "=" + p[k], fmt="#,##0")
        put(ws, f"E{r}", p["ref"])
    t = 6 + len(parts); put(ws, f"A{t}", "TOTAL", "total"); put(ws, f"E{t}", None, "total")
    for c in "BCD": put(ws, f"{c}{t}", f"=SUM({c}6:{c}{t-1})", "total", "#,##0")
    div = f"({volts}*SQRT(3))" if phases == 3 else f"{volts}"; r = t + 2; title(ws, f"A{r}", "Service or feeder size", 12)
    rows = [("Calculated load (kVA)", f"=C{t}/1000", "0.0", "calc", "220.40"), ("Calculated load (A)", f"=C{t}/{div}", "0.0", "calc", "balanced phases assumed"), ("Minimum device and conductor ampacity (A)", f"=D{t}/{div}", "0.0", "calc", "215.2(A)(1), 215.3, 230.42(A)(1)"),
        ("Next standard device rating (A)", f'=IFERROR(INDEX({R["std"]},COUNTIF({R["std"]},"<"&ROUND(B{r+3},0))+1),"over 6000 A")', "#,##0", "calc", "240.6(A); 220.5(B) rounding"), ("Selected rating (A)", f"=B{r+4}", "#,##0", "input", "type over to choose a larger size"),
        ("Spare capacity at the selected rating", f'=IFERROR(1-B{r+3}/B{r+5},"")', "0%", "calc", ""), ("Rows marked CHECK", "=" + "+".join(p["err"] for p in parts.values()), "0", "calc", "input missing or value not in the table"),
        ("Status", f'=IF(B{r+7}>0,"INCOMPLETE: fix the CHECK rows",IF(D{t}=0,"NO LOADS ENTERED",IF(ROUND(B{r+3},0)>B{r+5},"UNDERSIZED","OK")))', None, "total", "")]
    for i, (a, f, fmt, k, ref) in enumerate(rows, 1): put(ws, f"A{r+i}", a, "total" if k == "total" else "calc"); put(ws, f"B{r+i}", f, k, fmt); note(ws, f"C{r+i}", ref)
    r += 10; title(ws, f"A{r}", "Basis and assumptions", 12)
    for i, x in enumerate(["Table values (sheet NEC Tables) are provisional until the engineer signs them off.", "Lighting is not increased again for continuous duty: Table 220.42(A) already includes 125%.", "Receptacle, kitchen and motor loads are taken as noncontinuous. EVSE, signs, show windows and track are taken as continuous.",
            "Single-phase loads on a three-phase system are summed as if balanced. Check the phase loading on the panel schedule.", "The 100%-rated device exceptions (215.3, 230.42) and the energy code lighting method, 220.42(B), are not applied.", "Neutral load (220.61), minimum service disconnect rating (230.79) and voltage drop are not checked here."], 1): note(ws, f"A{r+i}", f"{i}. {x}")
    return {"total": t, "size": t + 2}

def build(data, out):
    t, hp_value, where = necdata.load(); volts, phases = int(data.get("voltage", 480)), int(data.get("phases", 3))
    wb = Workbook(); sm = wb.active; sm.title = "Summary"; R = tables_sheet(wb, t, hp_value)
    li = lighting(wb, R, data.get("lighting", [])); re = receptacles(wb, R, data.get("receptacles", []), li["office"]); me = mechanical(wb, R, data.get("mechanical", []), volts, phases)
    parts = {"General lighting": {**li, "ref": "220.42(A), 220.45"}, "Receptacles": {**re, "ref": "220.14, 220.43, 220.47"}, "Mechanical": {**me, "ref": "220.50, 220.51, 430.24"}, **special(wb, R, data.get("kitchen", []), data.get("evse", []), data.get("other", []))}
    at = summary(sm, R, parts, data.get("project", ""), volts, phases); wb.move_sheet("NEC Tables", offset=4)
    for ws in wb:
        ws.sheet_view.showGridLines = False; ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(out); return at, where

def recalc(out):
    """Calculates the workbook in LibreOffice so the file opens with values. Returns False if LibreOffice is not there."""
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe: return False
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([exe, f"-env:UserInstallation=file://{d}/p", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", d, os.path.abspath(out)], check=True, capture_output=True, timeout=180)
        shutil.copyfile(os.path.join(d, os.path.basename(out)), out)
    return True

def results(out, at):
    ws = load_workbook(out, data_only=True)["Summary"]; t, s = at["total"], at["size"]
    v = lambda i: ws[f"B{s+i}"].value
    return {"loads_va": {ws[f"A{r}"].value: {"connected": round(ws[f"B{r}"].value), "calculated": round(ws[f"C{r}"].value), "sizing": round(ws[f"D{r}"].value)} for r in range(6, t + 1)},
            "calculated_a": round(v(2), 1), "sizing_a": round(v(3), 1), "next_standard_a": v(4), "check_rows": v(7), "status": v(8)}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("--input", "-i", help="JSON file with the project loads (see examples/office.json)")
    p.add_argument("--project", "-p"); p.add_argument("--voltage", "-v", type=int, choices=[208, 240, 480, 600]); p.add_argument("--phases", "-ph", type=int, choices=[1, 3]); p.add_argument("--output", "-o", default="load_calculation.xlsx")
    a = p.parse_args(); data = json.load(open(a.input, encoding="utf-8")) if a.input else {}
    known = {"project", "voltage", "phases", "lighting", "receptacles", "mechanical", "kitchen", "evse", "other"}
    if set(data) - known: raise SystemExit(f"ERROR: unknown keys {sorted(set(data) - known)}; use {sorted(known)}")
    for k in ("project", "voltage", "phases"):
        if getattr(a, k) is not None: data[k] = getattr(a, k)
    at, where = build(data, a.output); done = recalc(a.output)
    print(json.dumps({"file": a.output, "nec_tables_from": where, "tag": "[CALC-PROVISIONAL]", **(results(a.output, at) if done else {"note": "LibreOffice not found: open the file in Excel to calculate it"})}, indent=1))
