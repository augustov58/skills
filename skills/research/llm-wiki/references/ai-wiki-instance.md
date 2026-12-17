# AI Wiki Instance

**Location:** `~/Obsidian Notes/AI Wiki/`
**Created:** 2026-04-20

## User Workflow
- YouTube Scrolls (`~/Obsidian Notes/YouTube Scrolls/`) are **immutable sources** — wiki references but never modifies
- AI reading notes (`~/Obsidian Notes/Reads & Notes/AI/`) are **immutable sources** — wiki references via `../Reads & Notes/AI/...` (formerly the standalone `AI Reads & Notes/` folder, merged under `Reads & Notes/` on 2026-06-19)
- Deep Research (`~/Obsidian Notes/Deep Research/`), when AI-relevant, is also an immutable source
- External papers/articles go to `raw/papers/` or `raw/articles/` (local copy, so the wiki stays useful if the original moves)
- No scoring rubric (unlike Crypto Wiki) — AI is exploratory, not investment-evaluated

## Schema Notes
- External vault sources use relative paths: `../YouTube Scrolls/`, `../Reads & Notes/AI/`, `../Deep Research/`
- Tag taxonomy has 6 groups (~30 tags): Artifacts, People & Orgs, Techniques, Infrastructure, Meta
- Frontmatter supports optional `supersedes` / `supersededBy` / `contradictions` fields for lifecycle management
- `sources.md` is a flat index of every ingested source, grouped by type — update on every ingest

## Wiki-Specific Lint Extensions
Beyond the skill's 9 default checks, also verify:
- **Sources-index drift** — `sources.md` matches what's actually cited across pages
- **Supersession back-references** are bidirectional
- **Source files on disk** — `raw/` and `../` paths exist (skip `https://`)

## Relationship to CLAUDE.md (L1/L2)
Vault-root `CLAUDE.md` is L1 (always loaded). This wiki is L2 (on-demand). The skill consults `index.md` and `sources.md` at orientation rather than loading all pages upfront.

## Current State (as of 2026-10-04)
- 61 wiki pages, 38 sources. Two ingest waves: RAG cluster (April) + Harness Engineering cluster (Sept, DAIR.AI 21-paper collection) + independent harness ingests (Oct: Barbaste arXiv 2609.00006 anatomy paper).
- Dominant clusters: RAG and harness-engineering (hub: `concepts/harness-engineering.md`).

## Environment Pitfalls (learned 2026-10-04)
- **Vault tree may be read-only**: `AI Wiki/` (and several sibling vault folders) had been chmod'd `r-xr-xr-x` — writes fail with Permission denied even though ownership is correct. Fix: `chmod -R u+w ~/Obsidian\ Notes/AI\ Wiki`. Safe: the Syncthing folder is `sendreceive` with `ignorePerms=true`, so Syncthing will not fight or replicate the chmod.
- **/tmp tooling does not survive**: the `/tmp/arxiv_to_md.py` + `/tmp/rag-ingest-venv/` below were gone by Oct 2026. Recreate inline when needed.

## Ingest Tooling Note
For arXiv papers, capture with curl + markdownify rather than web_extract/WebFetch (small-model summarization truncates). Working recipe (2026-10-04): `curl -sL arxiv.org/html/<id>v1 -o /tmp/paper.html` (fall back to `ar5iv.labs.arxiv.org/html/<id>`, pick larger), then a `uv run` script with inline deps (`# /// script\ndependencies = ["beautifulsoup4","markdownify"]`) converting the `<article>` to markdown. Verify capture size (full papers are typically 200-400K chars of markdown) before writing pages.
