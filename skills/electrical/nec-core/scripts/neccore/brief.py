"""Compact text rendering of a command result (the CLI default; `--json` prints the full structure).
It carries everything an answer needs: result values, every check with its citation, every assumption
and warning, and the tag to put on the values. It drops JSON punctuation, the echo of inputs the caller
typed, and per-row provenance detail (`status` and `--json` have that)."""
import re

def _c(v):
    if isinstance(v, dict): return "{" + ", ".join(f"{k}: {_c(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)): return "[" + ", ".join(_c(x) for x in v) + "]"
    if v is None: return "none"
    if isinstance(v, bool): return "yes" if v else "no"
    return str(v)

def _block(d, pad="  "):
    L = []
    for k, v in d.items():
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            L.append(f"{pad}{k}:"); L += [f"{pad}  - {_c(x)[1:-1]}" for x in v]
        elif isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):
            L.append(f"{pad}{k}:"); L += [f"{pad}  {kk}: {_c(x)[1:-1]}" for kk, x in v.items()]
        else: L.append(f"{pad}{k}: {_c(v)}")
    return L

def _tables(prov):
    if not prov: return None, []
    bad = [t for t, p in prov.items() if p.get("status") != "verified"]
    line = "TABLES USED  " + ", ".join(prov) + ("  (all signed off)" if not bad else "  (not yet signed off by the engineer: " + ("all" if len(bad) == len(prov) else ", ".join(bad)) + ")")
    return ("" if not bad else "-PROVISIONAL"), [line]

def _check(c):
    s = f"  {'PASS' if c['pass'] else 'FAIL'}  {c['check']}: {_c(c['value'])}" + ("" if c.get("limit") is None else f" vs {_c(c['limit'])}")
    return s + f"  [{c['citation']}]" + (f"  ({c['note']})" if c.get("note") else "")

def _calc(cmd, out, edition):
    sfx, tl = _tables(out.get("data_provenance"))
    tag = "[CALC]" if sfx is None else f"[CALC{sfx}]"
    L = [f"nec-core {cmd} | NEC {edition} | tag values from this output {tag}"]
    dflt = {k: v for k, v in (out.get("inputs") or {}).items() if v is not None and k != "edition" and not isinstance(v, (list, dict))}
    if dflt: L.append("INPUTS  " + ", ".join(f"{k}={_c(v)}" for k, v in dflt.items()))
    L.append("RESULT"); L += _block(out["result"]) if isinstance(out["result"], dict) else [f"  {_c(out['result'])}"]
    if out.get("checks"): L.append("CHECKS (a FAIL is a finding to report)"); L += [_check(c) for c in out["checks"]]
    if out.get("assumptions"): L.append("ASSUMPTIONS (state each one that the question did not settle)"); L += [f"  - {a}" for a in out["assumptions"]]
    w = [x for x in out.get("warnings", []) if "PROVISIONAL" not in x]
    if w: L.append("WARNINGS"); L += [f"  - {x}" for x in w]
    return L + tl

def _schedule(out, edition):
    r = out["result"]; sm = r["summary"]; sfx, tl = _tables(out.get("data_provenance"))
    L = [f"nec-core schedule | NEC {edition} | tag values from this output [CALC{sfx or ''}]",
         f"SUMMARY  {sm['rows']} rows: {sm['passed']} pass, {sm['failed']} fail a check, {sm['errored']} error"]
    if r.get("written"):
        L.append(f"WRITTEN  {r['written']}  (the full schedule, callouts and per-row notes: hand over this file, do not retype it)")
        bad = [c for c in out.get("checks", []) if not c["pass"]]
        if bad: L.append("ROWS TO REPORT"); L += [f"  {c['check'].split(':')[0]}: {c['value']}: {c.get('note', '')}" for c in bad]
        return L + tl
    L.append("ROWS  tag | status | design A | OCPD A | VD % | callout")
    for x in r["rows"]:
        tag = x["tag"] or f"row {x['row']}"
        if x["status"] == "ERROR": L.append(f"  {tag} | ERROR | {x['error']}"); continue
        L.append(f"  {tag} | {x['status']} | {_c(x['design_a'])} | {x['ocpd_a']} | {'-' if x['vd_pct'] is None else x['vd_pct']} | {x['callout']}")
        L += [f"      FAIL {c}" for c in x["failed_checks"]] + [f"      WARNING {w}" for w in x["warnings"]]
    n = sum(1 for x in r["rows"] if x["status"] != "ERROR"); name = lambda x: x["tag"] or f"row {x['row']}"
    who = lambda t: "all rows" if len(t) == n else ", ".join(t)
    seen = {}                                            # same sentence with different numbers (e.g. the next-size-up note) is listed once
    for x in r["rows"]:
        for a in x["assumptions"]: seen.setdefault(re.sub(r"\d+(?:\.\d+)? A\b", "# A", a), []).append((a, name(x)))
    if seen: L.append("ASSUMPTIONS (rows they apply to)")
    for k, v in seen.items():
        L.append(f"  - {v[0][0] if len({a for a, _ in v}) == 1 else k + '  [# = values that differ by row]'}  ({who([t for _, t in v])})")
    dfl = {}
    for x in r["rows"]:
        for d in x["defaults"]: dfl.setdefault(d, []).append(name(x))
    by = {}
    for d, t in dfl.items(): by.setdefault(who(t), []).append(d)
    if by: L.append("BLANK CELLS FILLED WITH ENGINE DEFAULTS"); L += [f"  - {t}: {', '.join(d)}" for t, d in by.items()]
    return L + tl

def _rule(out):
    def card(c):
        return [f"{c['section']} {c['title']} | NEC {c['edition']} | tag statements from this card {c['tag']} | transcript lines {c['source_lines']} | related: {', '.join(c['related'])}",
                f"SUMMARY  {c['summary']}"] + ([f"SOURCE GAP  {c['source_gap']}"] if c.get("source_gap") else []) + [c["body"]]
    if "cards" in out:
        return [f"{out['count']} rule cards" + (f" matching {out['query']!r}" if out.get("query") else "") + f" | NEC {out['edition']}"] + [f"  {c['section']}  {c['title']}: {c['summary']}" for c in out["cards"]]
    if out.get("found"): return card(out)
    L = [out["message"], "NEAREST CARDS"] + [f"  {n['section']}  {n['title']} ({n['relation']}): {n['summary']}" for n in out.get("nearest", [])]
    return L + (["CONTAINING CARD"] + card(out["containing_card"]) if out.get("containing_card") else [])

def render(cmd, out, edition=2023):
    """Text for a command result; anything without the common shape is printed as compact key: value lines."""
    if cmd == "rule": L = _rule(out)
    elif cmd == "lookup":
        p = out["provenance"]
        L = [f"Table {p['table']} | NEC {p['edition']} | printed page {p['nec_page']} | tag these values [DATA{'' if p['status'] == 'verified' else '-PROVISIONAL'}]",
             *(lambda kv: ["  " + ", ".join(kv)] if len(kv) <= 8 else ["  " + x for x in kv])([f"{k}={v if v != '' else '(dash in the table)'}" for k, v in out["row"].items()]),
             *([f"  note: {out['note']}"] if out.get("note") else [])]
    elif cmd == "schedule": L = _schedule(out, edition)
    elif isinstance(out, dict) and "result" in out and "checks" in out: L = _calc(cmd, out, edition)
    else: L = _block(out, "") if isinstance(out, dict) else [_c(out)]
    return "\n".join(L)
