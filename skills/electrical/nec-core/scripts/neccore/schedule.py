"""Batch layer over size_feeder: one feeder per CSV row, results as JSON, CSV or Markdown.
Adds no arithmetic and no code rule: every number in the output is a field of a size_feeder result.
Callout format and column meanings: references/schedule.md."""
import csv, inspect, io, os
from .data import SIZES
from .engine import _chk, size_feeder

PARAMS = {k: p.default for k, p in inspect.signature(size_feeder).parameters.items() if k != "edition"}   # edition is per run, not per row

def _int(v):
    f = float(v)
    if not f.is_integer(): raise ValueError("not a whole number")
    return int(f)

def _bool(v):
    s = v.lower()
    if s in ("yes", "y", "true", "1"): return True
    if s in ("no", "n", "false", "0"): return False
    raise ValueError("not yes/no")

TYPES = {"voltage": float, "phases": _int, "continuous_a": float, "noncontinuous_a": float, "material": str, "insulation": str,
         "term_temp": _int, "ambient_c": float, "ccc": _int, "sets": _int, "neutral": _bool, "neutral_is_ccc": _bool, "conduit": str,
         "length_ft": float, "pf": float, "vd_limit_pct": float, "ocpd": _int, "ocpd_100pct_rated": _bool}
LABELS = ["tag", "from", "to"]
IN_COLUMNS = LABELS + list(TYPES)
OUT_COLUMNS = ["row", "tag", "from", "to", "status", "design_a", "ocpd_a", "sets", "conductor", "material", "insulation", "egc", "conduit",
               "trade_size", "vd_pct", "governing", "min_size_for_ampacity", "failed_checks", "callout", "defaults", "assumptions", "warnings", "error"]

def _parse(r):
    if r.get(None): raise ValueError(f"row has more cells than the header: {r[None]}")
    kw, blank = {}, []
    for k, conv in TYPES.items():
        v = (r.get(k) or "").strip()
        if not v:
            if PARAMS[k] is inspect.Parameter.empty: raise ValueError(f"{k} is required (size_feeder has no default for it)")
            blank.append(k); continue
        try: kw[k] = conv(v)
        except ValueError: raise ValueError(f"{k}: cannot read {v!r} as {'yes/no' if conv is _bool else 'a whole number' if conv is _int else 'a number'}") from None
    return kw, blank

def _wire(s): return f"#{s} kcmil" if SIZES.index(s) > SIZES.index("4/0") else f"#{s}"

def callout(out):
    """One-line drafting callout from a size_feeder result, e.g. '3#4/0 PH + 1#4/0 N + 1#4 EGC, CU THHN, IN 2-1/2" EMT'."""
    r, i = out["result"], out["inputs"]
    hots = 3 if i["phases"] == 3 else 2            # size_feeder's own conductor count: 3 ungrounded for 3-phase, 2 for 1-phase
    n = 1 if i["neutral"] else 0
    if i["phases"] == 1 and not i["neutral"] and i["voltage"] in (120, 277, 347): hots, n = 1, 1   # 2-wire at a line-to-neutral voltage: one of the two is the grounded conductor
    parts = [f"{hots}{_wire(r['conductor'])} PH"] + ([f"1{_wire(r['conductor'])} N"] if n else []) + [f"1{_wire(r['egc'])} EGC"]
    rw = r["raceway"]; shared = r["sets"] > 1 and i["ccc"] > 3      # sets share a raceway: size_feeder sized one set's raceway only (it warns)
    where = "SHARED RACEWAY NOT SIZED" if shared else f'IN {rw["trade_size"]}" {rw["type"]}' if rw and rw["trade_size"] else "RACEWAY NOT SIZED"
    s = f"{' + '.join(parts)}, {r['material'].upper()} {r['insulation']}, {where}"
    return f"{r['sets']} PARALLEL SETS: {s}" if shared else f"{r['sets']} PARALLEL SETS, EACH: {s}" if r["sets"] > 1 else s

def run_schedule(rows, edition=2023):
    rows = [{(k.strip().lower() if k is not None else None): v for k, v in r.items()} for r in rows]
    bad = sorted({k for r in rows for k in r if k is not None} - set(IN_COLUMNS))
    if bad: raise ValueError(f"unknown column(s) {bad}; accepted columns: {IN_COLUMNS}")
    out_rows, prov, prov_warn, checks = [], {}, [], []
    for n, r in enumerate(rows, 1):
        row = {"row": n, **{k: (r.get(k) or "").strip() for k in LABELS}, **{k: None for k in OUT_COLUMNS[4:]}}
        row.update(failed_checks=[], defaults=[], assumptions=[], warnings=[], out=None)
        try:
            kw, blank = _parse(r)
            out = size_feeder(edition=edition, **kw)
        except Exception as e:                          # a bad row is reported in place; the batch goes on
            row.update(status="ERROR", error=f"{type(e).__name__}: {e}")
        else:
            res, rw, vd = out["result"], out["result"]["raceway"], out["result"]["voltage_drop"]
            failed = [f"{c['check']}: {c['value']} vs {c['limit']} [{c['citation']}]" for c in out["checks"] if not c["pass"]]
            row.update(status="FAIL" if failed else "PASS", failed_checks=failed, callout=callout(out), out=out,
                       defaults=[f"{k}={'not given' if v is None else v}" for k in blank for v in [out["inputs"].get(k, PARAMS[k])]], assumptions=list(out["assumptions"]),
                       warnings=[w for w in out["warnings"] if "PROVISIONAL" not in w], conduit=out["inputs"]["conduit"],
                       trade_size=rw["trade_size"] if rw else None, vd_pct=vd["vd_pct"] if vd else None,
                       **{k: res[k] for k in ("design_a", "ocpd_a", "sets", "conductor", "material", "insulation", "egc", "governing", "min_size_for_ampacity")})
            prov_warn += [w for w in out["warnings"] if "PROVISIONAL" in w and w not in prov_warn]    # same for every row: carried up once
            for t, p in out["data_provenance"].items():
                prov.setdefault(t, {"status": p["status"], "row_xchecks": set()})["row_xchecks"].update(p["row_xchecks"])
        label = row["tag"] or f"row {n}"
        checks.append(_chk(f"{label}: every size_feeder check passes", row["status"], "PASS", row["status"] == "PASS",
                           "per row, in result.rows[].out.checks", row["error"] or "; ".join(row["failed_checks"])))
        out_rows.append(row)
    prov = {t: {"status": p["status"], "row_xchecks": sorted(p["row_xchecks"])} for t, p in sorted(prov.items())}
    st = [r["status"] for r in out_rows]
    summary = {"rows": len(out_rows), "passed": st.count("PASS"), "failed": st.count("FAIL"), "errored": st.count("ERROR"),
               "with_warnings": sum(1 for r in out_rows if r["warnings"]), "tables_used": len(prov),
               "tables_provisional": sum(1 for p in prov.values() if p["status"] != "verified")}
    return {"inputs": {"edition": edition, "rows": len(out_rows)}, "result": {"summary": summary, "rows": out_rows}, "checks": checks,
            "assumptions": ["Each row is one independent size_feeder call. Blank cells take size_feeder's defaults; each row lists them under defaults."],
            "warnings": prov_warn, "data_provenance": prov}

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel's 'CSV UTF-8' starts with a byte-order mark
        rd = csv.DictReader(f)
        heads = [h.strip().lower() for h in rd.fieldnames or []]
        dup = sorted({h for h in heads if heads.count(h) > 1})
        if dup: raise ValueError(f"duplicate column(s) {dup}")
        return [r for r in rd if any((v or "").strip() for k, v in r.items() if k is not None) or r.get(None)]   # skip all-blank rows

def _cell(v): return " | ".join(v) if isinstance(v, list) else "" if v is None else str(v)

def to_csv(res):
    s = io.StringIO(); w = csv.writer(s, lineterminator="\n"); w.writerow(OUT_COLUMNS)
    for r in res["result"]["rows"]: w.writerow([_cell(r[k]) for k in OUT_COLUMNS])
    return s.getvalue()

def _size(s): return "" if s is None else f"{s} kcmil" if SIZES.index(s) > SIZES.index("4/0") else f"{s} AWG"

def to_markdown(res, title="feeder schedule"):
    md = lambda v: _cell(v).replace("|", "\\|").replace("\n", " ")
    sm, rows = res["result"]["summary"], res["result"]["rows"]
    L = [f"# Feeder schedule: {title}", "", f"NEC {res['inputs']['edition']}. Generated by nec-core `schedule`; every value is a `size_feeder` result.", "",
         f"**Summary:** {sm['rows']} rows: {sm['passed']} passed every check, {sm['failed']} failed a check, {sm['errored']} errored. "
         f"Rows with warnings: {sm['with_warnings']} (see Notes).", "",
         f"**Data:** {sm['tables_used']} tables used, {sm['tables_provisional']} provisional. " + " ".join(res["warnings"]), "",
         "| Row | Tag | From | To | Status | Design A | OCPD A | Sets | Conductor | Mat/Ins | EGC | Raceway | VD % | Governed by |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "ERROR": cells = [r["row"], r["tag"], r["from"], r["to"], "ERROR"] + [""] * 9
        else: cells = [r["row"], r["tag"], r["from"], r["to"], r["status"], r["design_a"], r["ocpd_a"], r["sets"], _size(r["conductor"]),
                       f"{r['material'].upper()} {r['insulation']}", _size(r["egc"]), f'{r["trade_size"]}" {r["conduit"]}' if r["trade_size"] else "not sized",
                       r["vd_pct"], r["governing"]]
        L.append("| " + " | ".join(md(c) for c in cells) + " |")
    L += ["", "## One-line callouts", "", "| Tag | Callout |", "|---|---|"]
    L += [f"| {md(r['tag'])} | {md(r['callout'])} |" for r in rows if r["callout"]]
    L += ["", "## Notes", ""]
    for r in rows:
        L.append(f"### {r['tag'] or 'row ' + str(r['row'])} (row {r['row']})")
        L += [f"- ERROR: {r['error']}"] if r["error"] else []
        L += [f"- FAILED CHECK: {c}" for c in r["failed_checks"]] + [f"- Warning: {w}" for w in r["warnings"]] + [f"- Assumption: {a}" for a in r["assumptions"]]
        L += [f"- Blank cells, engine values used: {', '.join(r['defaults'])}"] if r["defaults"] else []
        L.append("")
    L += ["## Tables used", "", "| Table | Status | Row xchecks |", "|---|---|---|"]
    L += [f"| {t} | {p['status']} | {', '.join(p['row_xchecks'])} |" for t, p in res["data_provenance"].items()]
    return "\n".join(L) + "\n"

def _add_args(p):
    p.add_argument("input", help="schedule CSV, one feeder per row (columns: references/schedule.md)")
    p.add_argument("--out", default=None, help="write file.csv or file.md instead of printing every row as JSON")
    p.add_argument("--edition", type=int, default=2023)

def _run(a):
    ext = os.path.splitext(a.out)[1].lower() if a.out else None
    if a.out and ext not in (".csv", ".md"): raise ValueError("--out must end in .csv or .md")
    try: rows = read_csv(a.input)
    except OSError as e: raise ValueError(f"cannot read {a.input}: {e.strerror}") from None
    res = run_schedule(rows, a.edition)
    if not a.out: return res
    with open(a.out, "w", newline="") as f: f.write(to_csv(res) if ext == ".csv" else to_markdown(res, os.path.basename(a.input)))
    return {**res, "result": {"summary": res["result"]["summary"], "written": a.out}, "checks": [c for c in res["checks"] if not c["pass"]]}

CLI = {"name": "schedule", "help": "size a batch of feeders from a CSV (one feeder per row)", "add_args": _add_args, "run": _run}
