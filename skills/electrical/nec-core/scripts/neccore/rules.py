"""Rule cards: rules/<edition>/<section>.md, one per NEC section or lettered subsection, paraphrased
from the corrected 2023 transcript (front matter `source_lines` gives the transcript lines). A card
answers "which rule applies, under what conditions, with which exceptions"; tables and arithmetic
stay in lookup / feeder. tools/check_rules.py checks every card against the transcript.
CLI:  rule 240.4(B)  |  rule --search "tap"  |  rule --list"""
import os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "rules")
REQUIRED = ("section", "title", "edition", "status", "source_lines", "related", "summary")
NUM_LINE = re.compile(r"^- `([^`]+)` — (.+?): (.+)$")

def norm_section(s):
    """'240.4 (b)' / '240.4B' / '240.4(b)' -> '240.4(B)'; level 1 upper letter, 2 number, 3 lower letter."""
    s = str(s).strip().replace(" ", "")
    m = re.fullmatch(r"(\d{1,3}\.\d+)((?:\([A-Za-z0-9]+\))*)([A-Za-z])?", s)
    if not m: raise ValueError(f"not an NEC section number: {s!r} (expected e.g. 240.4(B))")
    parts = re.findall(r"\(([A-Za-z0-9]+)\)", m.group(2)) + ([m.group(3)] if m.group(3) else [])
    parts = [p.upper() if i == 0 else p.lower() for i, p in enumerate(parts)]
    return m.group(1) + "".join(f"({p})" for p in parts)

def sort_key(sec):
    a, _, rest = sec.partition(".")
    n = re.match(r"\d+", rest).group()
    return (int(a), int(n)) + tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.findall(r"\(([A-Za-z0-9]+)\)", rest))

def parse_lines(v):
    return [tuple(int(x) for x in r.split("-")) if "-" in r else (int(r), int(r)) for r in re.split(r"\s*,\s*", v.strip()) if r]

def parse(path):
    with open(path, encoding="utf-8") as f: txt = f.read()
    m = re.match(r"---\n(.*?)\n---\n(.*)\Z", txt, re.S)
    if not m: raise ValueError(f"{path}: no front matter")
    fm = {}
    for line in m.group(1).split("\n"):
        if not line.strip(): continue
        k, _, v = line.partition(":"); v = v.strip()
        k = k.strip(); fm[k] = [x.strip() for x in v.strip("[]").split(",") if x.strip()] if k == "related" else v
    missing = [k for k in REQUIRED if k not in fm]
    if missing: raise ValueError(f"{path}: front matter lacks {missing}")
    fm["edition"] = int(fm["edition"]); fm["source_lines"] = parse_lines(fm["source_lines"])
    body = m.group(2).strip(); parts, cur = {}, None
    for line in body.split("\n"):
        if line.startswith("## "): cur = line[3:].strip(); parts[cur] = []
        elif cur: parts[cur].append(line)
    nums = [{"value": a, "cite": b, "meaning": c} for a, b, c in (NUM_LINE.match(l).groups() for l in parts.get("Numbers", []) if NUM_LINE.match(l))]
    return {**fm, "numbers": nums, "body": body, "parts": {k: "\n".join(v).strip() for k, v in parts.items()}, "file": os.path.relpath(path, os.path.join(ROOT, ".."))}

def load(edition=2023):
    d = os.path.join(ROOT, str(int(edition)))
    if not os.path.isdir(d): raise ValueError(f"no rule cards for NEC {edition}")
    cards = {}
    for n in os.listdir(d):
        if n.endswith(".md"):
            c = parse(os.path.join(d, n))
            if c["section"] + ".md" != n: raise ValueError(f"{n}: file name does not match section {c['section']}")
            cards[c["section"]] = c
    return dict(sorted(cards.items(), key=lambda kv: sort_key(kv[0])))

def _tag(c): return "[RULE]" if c["status"] == "verified" else "[RULE-PROVISIONAL]"
def _brief(c, **extra): return {"section": c["section"], "title": c["title"], "summary": c["summary"], **extra}
def _out(c):
    return {"found": True, "section": c["section"], "title": c["title"], "edition": c["edition"], "status": c["status"], "tag": _tag(c),
            "source_lines": ", ".join(f"{a}-{b}" for a, b in c["source_lines"]), "related": c["related"], "summary": c["summary"],
            "numbers": c["numbers"], "body": c["body"], "file": c["file"],
            **({"source_gap": c["source_gap"]} if c.get("source_gap") else {})}

def nearest(cards, sec, n=6):
    """containing card first (an ancestor of sec), then cards inside sec, then same section number, then same article by distance."""
    base = re.match(r"\d+\.\d+", sec).group(); art, num = (int(x) for x in base.split("."))
    def rank(s):
        b = re.match(r"\d+\.\d+", s).group(); a2, n2 = (int(x) for x in b.split("."))
        if sec.startswith(s + "(") or (s == base and sec != base): return (0, -len(s), 0)
        if s.startswith(sec + "("): return (1, sort_key(s), 0)
        if b == base: return (2, sort_key(s), 0)
        if a2 == art: return (3, abs(n2 - num), sort_key(s))
        return None
    r = sorted((x for x in ((rank(s), s) for s in cards) if x[0] is not None), key=lambda x: x[0])
    rel = {0: "contains the requested section", 1: "part of the requested section", 2: "same section", 3: "same article"}
    return [_brief(cards[s], relation=rel[k[0]]) for k, s in r[:n]]

def rule(section=None, search=None, list_all=False, edition=2023):
    cards = load(edition)
    if list_all: return {"edition": int(edition), "count": len(cards), "cards": [_brief(c, status=c["status"]) for c in cards.values()]}
    if search:
        words = search.lower().split()
        def score(c):
            head = f"{c['section']} {c['title']} {c['summary']}".lower(); allt = head + " " + c["body"].lower()
            if not all(w in allt for w in words): return None
            return (0 if all(w in head for w in words) else 1, -sum(allt.count(w) for w in words))
        hits = sorted(((score(c), c) for c in cards.values() if score(c) is not None), key=lambda x: (x[0], sort_key(x[1]["section"])))
        return {"edition": int(edition), "query": search, "count": len(hits), "cards": [_brief(c) for _, c in hits]}
    if not section: raise ValueError("give a section (e.g. 240.4(B)), --search TEXT, or --list")
    sec = norm_section(section)
    if sec in cards: return _out(cards[sec])
    near = nearest(cards, sec)
    out = {"found": False, "requested": sec, "edition": int(edition),
           "message": f"No rule card for {sec} in NEC {edition}. Do not present its requirements as card-backed: anything stated about it is [JUDGMENT] (model recall) unless read from a card below.",
           "nearest": near}
    if near and near[0]["relation"] == "contains the requested section":
        out["containing_card"] = _out(cards[near[0]["section"]])
        out["message"] += f" The card for {near[0]['section']}, the nearest section above it, is included as containing_card. That does not confirm that {sec} exists in the code: check the card."
    return out

def _add_args(p):
    p.add_argument("section", nargs="?", help="section, e.g. 240.4(B)"); p.add_argument("--search", help="words that must all appear in a card")
    p.add_argument("--list", action="store_true", dest="list_all", help="list every card"); p.add_argument("--edition", type=int, default=2023)

CLI = {"name": "rule", "help": "rule card for an NEC section (requirements, conditions, exceptions) from the transcript",
       "add_args": _add_args, "run": lambda a: rule(a.section, a.search, a.list_all, a.edition)}
