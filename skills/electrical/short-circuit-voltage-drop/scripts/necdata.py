"""Reads NEC 2023 table values from the nec-core skill. This skill keeps no copy of them.
Used by voltage_drop.py for the ampacity check. short_circuit.py does not need nec-core.
If nec-core is missing or too old the script stops; it never falls back to a stored or recalled value."""
import glob, os, sys
NEED = ("310.16", "310.15(B)(1)(1)", "310.15(C)(1)")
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


class Ampacity:
    """Ampacity, correction and adjustment for one run of voltage_drop.py."""

    def __init__(self):
        self.t, self.small, self.where = load()

    def by_temp(self, material, size):
        """Table 310.16 row: {60: A, 75: A, 90: A}."""
        return {c: self.t.ampacity(size, material, c)[0] for c in (60, 75, 90)}

    def ambient_factor(self, ambient_c, temp_rating):
        """Table 310.15(B)(1)(1). Raises where the table prints a dash or ends."""
        try:
            return self.t.ambient_factor(ambient_c, temp_rating)[0]
        except LookupError:
            raise ValueError(
                "NEC Table 310.15(B)(1)(1) has no factor for %d C insulation at %d C ambient -- "
                "that insulation cannot be used there" % (temp_rating, ambient_c)) from None

    def ccc_factor(self, count):
        """Table 310.15(C)(1); 1.0 for three or fewer."""
        return self.t.adjustment_factor(count)[0]

    def small_conductor_limit(self, material, size):
        """240.4(D) device limit, or None where the rule is silent."""
        return self.small[material].get(size)
