"""Finds the nec-core skill and returns its Tables object, with the Article 220 tables added.
Each table has one home: nec-core, except the four Article 220 tables nec-core does not carry, which are in
data/<edition>/ here in nec-core's own format. If nec-core gains one of them, its copy is used."""
import glob, json, os, sys
NEED = ("430.248", "430.250", "240.6(A)")
HERE = os.path.dirname(os.path.abspath(__file__))
def candidates():
    home = os.path.expanduser("~")
    yield from filter(None, [os.environ.get("NEC_CORE")])
    yield os.path.join(HERE, "..", "..", "nec-core")
    for pat in (home + "/.claude/skills/nec-core", home + "/.claude/skills/*/nec-core", home + "/.claude/skills/*/*/nec-core", "/mnt/skills/*/nec-core"):
        yield from sorted(glob.glob(pat))
def add_local(t, edition):
    d = os.path.join(HERE, "..", "data", str(edition))
    with open(os.path.join(d, "manifest.json"), encoding="utf-8") as f: own = json.load(f)["tables"]
    for k, m in own.items(): t.manifest["tables"].setdefault(k, {**m, "file": os.path.abspath(os.path.join(d, m["file"]))})
    return t
def load(edition=2023):
    old = []
    for c in candidates():
        scripts = os.path.join(c, "scripts")
        if not os.path.isfile(os.path.join(scripts, "neccore", "data.py")): continue
        for m in [m for m in sys.modules if m == "neccore" or m.startswith("neccore.")]: del sys.modules[m]
        sys.path.insert(0, scripts)
        try:
            from neccore.data import Tables, hp_value
            t = Tables(edition)
        except ImportError as e: old.append(f"{os.path.realpath(c)}: {e}"); continue
        finally: sys.path.remove(scripts)
        missing = [n for n in NEED if n not in t.manifest["tables"]]
        if not missing: return add_local(t, edition), hp_value, os.path.realpath(c)
        old.append(f"{os.path.realpath(c)} lacks {', '.join(missing)}")
    raise SystemExit("ERROR: this skill reads its NEC tables from the nec-core skill and will not use recalled values.\n" +
                     ("An installed nec-core is too old:\n  " + "\n  ".join(old) + "\nUpdate nec-core." if old else "nec-core was not found. Install it, or set NEC_CORE to its folder."))
