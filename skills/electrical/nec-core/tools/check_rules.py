"""Check every rule card in rules/<edition>/ against the corrected NEC transcript.
Usage: python3 tools/check_rules.py [--edition 2023] [--transcript PATH]    (env NEC_TRANSCRIPT also works)

Per card:
  1. front matter complete; edition matches; status provisional or verified.
  2. the card's own heading (e.g. **240.4 ...** or **(B) ...** under **240.4**) opens one of its
     source_lines ranges, sits under the right parent headings, and carries the card's title.
     A range may instead open with the parent heading (the parent's lead-in text; it must then
     stop before the first lettered child), or with a **Table <id>** title the card names (a table's
     title, image line and notes, which the transcript often prints after later subsections).
     Numbers stated in a lead-in may be cited to the parent section.
  3. every range ends where that subsection ends: the next content line (looking past any table
     block printed there) is a heading of the same or higher level, so the card cannot silently
     cover only part of its subsection.
  4. every number in the card's ## Numbers list appears, as a number, within those lines; a value
     with no digits ("two to six", "one-third") must appear as that phrase.
  5. every citation in the ## Numbers list starts with the card's section, and each deeper
     component, exception number or informational note it names is present in those lines.
A card whose own heading is missing from the transcript (a page absent from the source scan) must
say so in `source_gap`; it is reported as GAP, not as passing. Exit 1 if any card FAILS."""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from neccore.rules import load
DEFAULT_T = os.path.expanduser("~/Obsidian Notes/Electrical Engineering/NEC 2023/NEC 2023 (Corrected).md")
TOP = re.compile(r"^\*\*(\d{1,3}\.\d+) (.+?)\.?\*\*")
SUB = [re.compile(r"^\*\*\(([A-Z])\) (.+?)\.?\*\*"), re.compile(r"^\*\*\((\d+)\) (.+?)\.?\*\*"), re.compile(r"^\*\*\(([a-z])\) (.+?)\.?\*\*")]
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?(?:/\d+)?[½¼¾]?|[½¼¾]")
TABLE = re.compile(r"^\*\*Table (\S+)")

def level(line):
    """0 for an article/part/section heading, 1..3 for (A) / (1) / (a) headings, None otherwise"""
    if line.startswith("#") or TOP.match(line): return 0
    for i, rx in enumerate(SUB):
        if rx.match(line): return i + 1
    return None

def skip(line): return not line.strip() or line.startswith("<!--") or line.startswith("> [!")
def table_part(line): return line.startswith(">") or line.startswith("*[table image")

def norm_title(s): return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("—", " ").replace("–", " ")).strip()

def check(card, L):
    errs = []; sec = card["section"]
    if card["status"] not in ("provisional", "verified"): errs.append(f"status {card['status']!r}")
    base = re.match(r"\d+\.\d+", sec).group(); comps = re.findall(r"\(([A-Za-z0-9]+)\)", sec); lv = len(comps)
    ranges = card["source_lines"]
    if any(a < 1 or b > len(L) or a > b for a, b in ranges): return ["source_lines outside the transcript"], False
    text = "\n".join(L[i - 1] for a, b in ranges for i in range(a, b + 1))
    def chain_ok(i):   # the heading at line i (1-based) is sec's own heading under the right parents
        m = (TOP if lv == 0 else SUB[lv - 1]).match(L[i - 1])
        if not m or m.group(1) != (base if lv == 0 else comps[-1]): return False
        want = [base] + comps[:-1]
        for depth in range(lv - 1, -1, -1):   # walk up: nearest heading at each higher level
            j = i - 1
            while j >= 1 and not ((TOP if depth == 0 else SUB[depth - 1]).match(L[j - 1]) or (depth == 0 and L[j - 1].startswith("#"))): j -= 1
            pm = (TOP if depth == 0 else SUB[depth - 1]).match(L[j - 1]) if j >= 1 else None
            if not pm or pm.group(1) != want[depth]: return False
        return m
    own = [(a, b, chain_ok(a)) for a, b in ranges]
    prefixes = [sec] + [base + "".join(f"({c})" for c in comps[:k]) for k in range(lv) if any(not m and level(L[a - 1]) == k and (TOP if k == 0 else SUB[k - 1]).match(L[a - 1]) for a, b, m in own)]
    hits = [x for x in own if x[2]]
    gap = False
    if not hits:
        if card.get("source_gap"):
            gap = True
            near = "\n".join(L[max(0, ranges[0][0] - 6):ranges[-1][1]])
            if "missing from the source scan" not in near: errs.append("source_gap declared but no missing-page notice in or just before source_lines")
        else: errs.append(f"no source_lines range opens with the heading of {sec} under its parent headings")
    else:
        t = hits[0][2].group(2)
        if norm_title(t) != norm_title(card["title"]): errs.append(f"title {card['title']!r} != transcript heading {t!r}")
    for a, b, m in own:
        lead = not m and level(L[a - 1]) is not None and level(L[a - 1]) < lv
        tm = TABLE.match(L[a - 1]); tab = bool(tm) and f"Table {tm.group(1)}" in card["body"]
        j = b + 1
        while j <= len(L) and skip(L[j - 1]): j += 1
        if not tab and j <= len(L) and TABLE.match(L[j - 1]):   # a table block printed here is not this subsection's text: look past it
            j += 1
            while j <= len(L) and (skip(L[j - 1]) or table_part(L[j - 1])): j += 1
        nl = level(L[j - 1]) if j <= len(L) else 0
        if m and not (nl is not None and nl <= lv): errs.append(f"range {a}-{b} stops inside {sec} (line {j} is not the next heading at its level)")
        if lead and nl != lv: errs.append(f"lead-in range {a}-{b} does not stop at the first child heading (line {j})")
        if tab and j <= len(L) and table_part(L[j - 1]): errs.append(f"table range {a}-{b} stops inside the table's notes (line {j})")
        if not m and not lead and not tab and not gap: errs.append(f"range {a}-{b} opens with neither {sec}'s heading, its parent's, nor a Table the card names")
    if not card["numbers"]: errs.append("empty or missing ## Numbers list (write '- `none` — <section>: ...' only if the rule states no number)")
    for n in card["numbers"]:
        v, cite = n["value"], n["cite"]
        if v != "none":
            toks = NUM.findall(v)
            if not toks and v.lower() not in re.sub(r"\s+", " ", text.lower()): errs.append(f"phrase {v!r} not in source_lines")
            for tok in toks:
                if not re.search(r"(?<![\d.,/])" + re.escape(tok) + r"(?![\d/½¼¾])", text): errs.append(f"number {tok} ({v}) not in source_lines")
        p = next((p for p in prefixes if cite == p or cite.startswith(p + " ") or (p == sec and cite.startswith(p + "("))), None)   # a parent only for its own lead-in
        if p is None: errs.append(f"citation {cite!r} is outside {sec}" + (" and its lead-in" if len(prefixes) > 1 else "")); continue
        rest = cite[len(p):]
        for p in re.findall(r"\(([A-Za-z0-9]+)\)", rest.split(" ")[0]):
            if not re.search(r"(?m)^(\*\*)?\(" + re.escape(p) + r"\)", text): errs.append(f"citation {cite!r}: ({p}) not found in source_lines")
        e = re.search(r"Exception No\. (\d+)", rest)
        if e and f"Exception No. {e.group(1)}" not in text: errs.append(f"citation {cite!r}: exception not in source_lines")
        if "Exception" in rest and not e and "Exception" not in text: errs.append(f"citation {cite!r}: no exception in source_lines")
        tn = re.search(r"Table (\S+) Note (\d+)", rest)
        if tn and not (f"**Table {tn.group(1)}" in text and re.search(r"(?m)^> (" + tn.group(2) + r"\.|" + "⁰¹²³⁴⁵⁶⁷⁸⁹"[int(tn.group(2)) % 10] + ")", text)): errs.append(f"citation {cite!r}: table note not in source_lines")
        i = re.search(r"Informational Note(?: No\. (\d+))?", rest)
        if i and (f"Informational Note No. {i.group(1)}" if i.group(1) else "Informational Note") not in text: errs.append(f"citation {cite!r}: note not in source_lines")
    seen = set()
    for n in card["numbers"]:
        k = (n["value"], n["cite"])
        if k in seen: errs.append(f"number {n['value']} listed twice for {n['cite']}")
        seen.add(k)
    return errs, gap

def main():
    ed = int(sys.argv[sys.argv.index("--edition") + 1]) if "--edition" in sys.argv else 2023
    tp = sys.argv[sys.argv.index("--transcript") + 1] if "--transcript" in sys.argv else os.environ.get("NEC_TRANSCRIPT", DEFAULT_T)
    with open(tp, encoding="utf-8") as f: L = f.read().split("\n")
    cards = load(ed); fails, gaps = 0, []
    for sec, c in cards.items():
        errs = ([f"edition {c['edition']} != {ed}"] if c["edition"] != ed else [])
        e2, gap = check(c, L); errs += e2
        if errs:
            fails += 1; print(f"FAIL {sec}"); [print(f"    {e}") for e in errs]
        elif gap: gaps.append(sec); print(f"GAP  {sec}: {c['source_gap']}")
    print(f"cards: {len(cards)}  pass: {len(cards) - fails - len(gaps)}  gap: {len(gaps)}  fail: {fails}")
    sys.exit(1 if fails else 0)
if __name__ == "__main__": main()
