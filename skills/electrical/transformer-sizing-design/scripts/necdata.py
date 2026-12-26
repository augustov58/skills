"""Reads NEC 2023 table values from the nec-core skill. This skill keeps no copy of them.
Used by size_transformer.py for conductors, device ratings and grounding.
If nec-core is missing or too old the script stops; it never falls back to a stored or recalled value."""
import glob, os, sys
NEED = ("240.6(A)", "250.66", "250.102(C)(1)", "250.122", "310.16", "Ch9-T8")
HERE = os.path.dirname(os.path.abspath(__file__))


def _candidates():
    """NEC_CORE, then the folder next to this skill, then the usual install folders."""
    home = os.path.expanduser("~")
    if os.environ.get("NEC_CORE"):
        yield os.environ["NEC_CORE"]
    yield os.path.join(HERE, "..", "..", "nec-core")
    for pat in (home + "/.claude/skills/nec-core", home + "/.claude/skills/*/nec-core",
                home + "/.claude/skills/*/*/nec-core", "/mnt/skills/*/nec-core"):
        yield from sorted(glob.glob(pat))


def load(edition=2023):
    """Return (Tables object, 240.4(D) limits by material and size, nec-core folder)."""
    old = []
    for c in _candidates():
        scripts = os.path.join(c, "scripts")
        if not os.path.isfile(os.path.join(scripts, "neccore", "data.py")):
            continue
        for m in [m for m in sys.modules if m == "neccore" or m.startswith("neccore.")]:
            del sys.modules[m]
        sys.path.insert(0, scripts)
        try:
            from neccore.data import Tables
            from neccore.engine import SMALL
            t = Tables(edition)
        except ImportError as e:
            old.append("%s: %s" % (os.path.realpath(c), e))
            continue
        finally:
            sys.path.remove(scripts)
        missing = [n for n in NEED if n not in t.manifest["tables"]]
        if not missing:
            return t, SMALL, os.path.realpath(c)
        old.append("%s lacks %s" % (os.path.realpath(c), ", ".join(missing)))
    raise SystemExit(
        "ERROR: this calculation reads its NEC tables from the nec-core skill and will not use "
        "recalled values.\n"
        + ("An installed nec-core is too old:\n  " + "\n  ".join(old) + "\nUpdate nec-core."
           if old else "nec-core was not found. Install it next to this skill, or set NEC_CORE to "
                       "its folder.")
        + "\nhttps://github.com/augustov58/skills/tree/main/skills/electrical/nec-core")


def provenance(t):
    """One line for the ASSUMPTIONS block."""
    open_ = [n for n in NEED if t.manifest["tables"][n]["status"] != "verified"]
    return ("NEC %d values are read from the nec-core skill (%s)%s." % (
        t.edition, ", ".join(NEED),
        "; provisional until the engineer signs those tables off against the printed code"
        if open_ else ""))
