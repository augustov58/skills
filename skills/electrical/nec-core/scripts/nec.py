#!/usr/bin/env python3
"""nec-core CLI.  python3 scripts/nec.py <command> ...   Prints a compact text block; add --json for the full structure."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from neccore import Tables, lookup, size_feeder
from neccore.brief import render
def main():
    as_json = "--json" in sys.argv[1:]; sys.argv = [x for i, x in enumerate(sys.argv) if i == 0 or x != "--json"]
    ap = argparse.ArgumentParser(prog="nec"); sub = ap.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("lookup", help="one row from one table");  l.add_argument("table"); l.add_argument("--edition", type=int, default=2023)
    l.add_argument("keys", nargs="*", help="column=value filters, e.g. size=500  or  ocpd=400")
    s = sub.add_parser("status", help="verification status of every table"); s.add_argument("--edition", type=int, default=2023)
    c = sub.add_parser("columns", help="columns of a table"); c.add_argument("table"); c.add_argument("--edition", type=int, default=2023)
    f = sub.add_parser("feeder", help="run the feeder chain")
    f.add_argument("--voltage", type=float, required=True); f.add_argument("--phases", type=int, default=3)
    f.add_argument("--continuous", type=float, default=0.0, dest="continuous_a"); f.add_argument("--noncontinuous", type=float, default=0.0, dest="noncontinuous_a")
    f.add_argument("--material", default="cu", choices=["cu", "al"]); f.add_argument("--insulation", default="THHN")
    f.add_argument("--term-temp", type=int, default=75, choices=[60, 75, 90]); f.add_argument("--ambient", type=float, default=30, dest="ambient_c")
    f.add_argument("--ccc", type=int, default=None); f.add_argument("--sets", type=int, default=1)
    f.add_argument("--no-neutral", action="store_false", dest="neutral"); f.add_argument("--neutral-is-ccc", action="store_true")
    f.add_argument("--conduit", default="EMT"); f.add_argument("--length", type=float, default=None, dest="length_ft")
    f.add_argument("--pf", type=float, default=0.85); f.add_argument("--vd-limit", type=float, default=3.0, dest="vd_limit_pct")
    f.add_argument("--ocpd", type=int, default=None); f.add_argument("--ocpd-100pct", action="store_true", dest="ocpd_100pct_rated")
    f.add_argument("--edition", type=int, default=2023)
    # plug-in commands: any module scripts/neccore/<x>.py that defines CLI = {"name", "help", "add_args": fn(parser), "run": fn(args) -> dict}, or a list of them
    import importlib, pkgutil, neccore
    plug = {}
    for mi in pkgutil.iter_modules(neccore.__path__):
        cli = getattr(importlib.import_module("neccore." + mi.name), "CLI", None)
        for cli in (cli if isinstance(cli, list) else [cli] if cli else []):
            plug[cli["name"]] = cli; cli["add_args"](sub.add_parser(cli["name"], help=cli.get("help", "")))
    a = ap.parse_args()
    try:
        if a.cmd in plug: out = plug[a.cmd]["run"](a)
        elif a.cmd == "lookup":
            bad = [k for k in a.keys if "=" not in k]
            if bad: raise ValueError(f"lookup filters are column=value, e.g. size=500; got {bad}. Columns: nec.py columns {a.table}")
            keys = dict(k.split("=", 1) for k in a.keys); out = lookup(a.table, a.edition, **keys)
        elif a.cmd == "status":
            t = Tables(a.edition); out = {"edition": t.edition, "source": t.manifest["source"], "tables": {}}
            for name, m in t.manifest["tables"].items():
                x = {}
                for r in t.rows(name): x[r["xcheck"]] = x.get(r["xcheck"], 0) + 1
                out["tables"][name] = {"status": m["status"], "verified_by": m["verified_by"], "verified_on": m["verified_on"], "nec_page": m["nec_page"], "rows": len(t.rows(name)), "row_xchecks": x}
        elif a.cmd == "columns":
            t = Tables(a.edition); out = {"table": a.table, "columns": [k for k in t.rows(a.table)[0] if k != "xcheck"]}
        else:
            kw = {k: v for k, v in vars(a).items() if k != "cmd"}; out = size_feeder(**kw)
    except (LookupError, ValueError, KeyError) as e:
        print(json.dumps({"error": str(e)}) if as_json else f"ERROR: {e}"); sys.exit(2)
    print(json.dumps(out, indent=1) if as_json or a.cmd in ("status", "columns") else render(a.cmd, out, getattr(a, "edition", 2023)))
if __name__ == "__main__": main()
