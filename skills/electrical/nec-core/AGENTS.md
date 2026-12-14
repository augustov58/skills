# nec-core: rules for anyone (human or agent) changing this repo

Purpose: NEC lookups and calculations where no table value, section number or multiplier comes
from model recall. Everything is edition-keyed (currently 2023 only) and carries provenance.

## Sources (the only ones allowed)

- Prose, section numbers, percentages, exceptions: the corrected transcript
  `~/Obsidian Notes/Electrical Engineering/NEC 2023/NEC 2023 (Corrected).md`.
  Grep it; record the line numbers you relied on. If the text and your memory disagree, the text
  wins, and you report the disagreement.
- Table values: the transcript only says "table image: see source page N". Read the pixels of
  page N (PDF page index N-1) of
  `~/Obsidian Notes/Electrical Engineering/NEC 2023/NEC 2023 Searchable (Marked up).pdf`,
  rendered with PyMuPDF (`fitz`) at 300 to 600 dpi in bands. Its text layer is OCR and wrong inside
  tables: use it only to locate a table. The scan is 150 dpi; "4" often renders as "-1" or "·1";
  3/8, 5/6, 0/9 are confusable. An illegible cell is written `?`, never guessed or recalled.
- Never type a table value from memory, even one you are sure of. A second independent reader will
  transcribe the same tables and the two are diffed; a recalled value defeats that.
- Paraphrase the code. No verbatim NEC text beyond short phrases, and no page images in the repo.

## Layout and what you may touch

Shared files, do NOT edit (list needed changes under REQUESTS in your report instead):
`scripts/nec.py`, `scripts/neccore/{__init__,data,engine}.py`, `data/2023/manifest.json`,
existing `data/2023/*.csv`, `SKILL.md`, `references/verification.md`, `tests/test_engine.py`,
`tools/*`, `AGENTS.md`.

A feature named `<f>` adds only its own files:

| File | Content |
|---|---|
| `scripts/neccore/<f>.py` | pure functions; may import `Tables`, `SIZES`, `norm_size`, `hp_value`, `FAMILY`, `INS_TEMP` from `.data` and `_chk`, `conductor_ampacity`, `voltage_drop`, `size_feeder`, `CONDUIT_CLASS` from `.engine` |
| `CLI` dict in that module | `{"name", "help", "add_args": fn(parser), "run": fn(args) -> dict}`; `nec.py` discovers it, so `python3 scripts/nec.py <name> ...` works with no other edit |
| `data/2023/<table>.csv` | new tables, one row per printed row, last column `xcheck` = `from_scan_r1` |
| `data/2023/manifest.d/<f>.json` | `{"tables": {"<id>": {"file", "title", "nec_page" (printed, e.g. "70-364"), "scan_pages": [N], "status": "provisional", "verified_by": null, "verified_on": null}}}` |
| `verification/scan_blind_2023/<f>_r1/` | your raw transcription CSVs, exactly as read |
| `tests/test_<f>.py` | unittest; expected values worked by hand with the arithmetic in comments |
| `references/<f>.md` | what it does and does not do, CLI usage, and a Sources table: every section, percentage and threshold in your code with the transcript line number that states it |
| `rules/<edition>/<section>.md` | rule cards (format in `references/rules.md`); `python3 tools/check_rules.py` must pass |

Calculation functions return `{"inputs", "result", "checks", "assumptions", "warnings",
"data_provenance"}` like `size_feeder` (read `scripts/neccore/engine.py` first). Each check is
`_chk(name, value, limit, ok, citation, note)`. Table reads go through `Tables` so provenance is
recorded (`t.provenance_summary()`); generic reads use `t.rows(id)` / `t.one(id, pred)`.
Anything that is engineering practice and not code text (an assumed multiplier, a method) goes in
`assumptions` and is labelled as such.

## Standards

- Python 3.9+, standard library only. Match the existing dense style. No abstractions, options or
  error handling beyond what the feature needs.
- `python3 -m unittest discover -s tests` passes before you commit. Also run
  `python3 tools/scan_crosscheck.py verification/scan_blind_2023` and confirm `problems: 0`.
- Only the engineer sets `status: verified`. Never set `verified_by`.
- Git: work only in your own worktree and branch, commit there as `feat: <description>`, never
  push, never touch another worktree or the main checkout.
