# Docs Agent Guide

## Overview

Sphinx documentation for GeoVista. Built with reStructuredText (`.rst`) and MyST-NB (`.ipynb`) sources, hosted on Read the Docs.

## Directory Structure

```
docs/
├── Makefile                 # Build targets
├── assets/                  # Non-Sphinx assets
├── _build/                  # Build output (git-ignored, do not edit)
└── src/                     # Sphinx source directory (SOURCEDIR)
    ├── conf.py index.rst    # Sphinx configuration; root document
    ├── common.txt refs.bib  # Shared RST substitutions (included); bibliography
    ├── _ext/ _inventory/    # Custom extensions; vendored .inv — do not hand-edit
    ├── _static/             # CSS, fonts, branding, and vendored js/ and icons/
    ├── _templates/ _autoapi_templates/   # Jinja2 templates
    └── developer/ explanation/ howtos/ tutorials/ reference/  # Diátaxis
```

## Build Commands

```bash
make html        # in docs/; full; also html-noplot (fastest), html-gallery/-docstring/-tutorial
make doctest     # run doctests
make clean       # build + generated sources; also clean-cache (myst-nb), clean-all
make serve-html  # local HTTP server at http://localhost:11000
```

Each has a pixi task of the same name, run from the repo root as
`pixi run -e docs <task>`; `make` builds `html-noplot`. The Makefile exports
`PYVISTA_OFF_SCREEN`/`PYDEVD_DISABLE_FILE_VALIDATION`, passing
`--fail-on-warning --keep-going --show-traceback`; ⚠️ RTD bypasses it, and parallel
gallery workers see only the env, so `conf.py` must export what they need (#2585).
⚠️ **Change a config value in `config-inited`, never `builder-inited`:** Sphinx compares the
config with the last build's between the two, so a later change is stored, read back as changed,
and re-reads every page on every run (#2904). `version` names the commit, so the first build after
a commit always re-reads everything.

## Sphinx Extensions

Key extensions configured in `src/conf.py`:

| Extension | Purpose |
|-----------|---------|
| `autoapi.extension` | Auto-generate API docs from source |
| `sphinx_gallery.gen_gallery` | Example gallery from Python scripts |
| `myst_nb` | Render Jupyter notebooks (cached execution) |
| `numpydoc` | NumPy-style docstring parsing |
| `sphinx_design` | UI components (cards, tabs, grids) |
| `sphinxcontrib.bibtex` / `.mermaid` | Bibliography from `refs.bib`; mermaid diagrams |
| `sphinx_tags` | Document tagging system |
| `pyvista.ext.plot_directive` / `.viewer_directive` | 3D plots in docstrings; interactive viewer |

⚠️ **`mermaid_config` goes before every diagram without a `:config:`, as front matter**, and
Mermaid reads only the first, so a body opening `---` draws nothing or loses its settings, which no build warns of but `tests/docs/test_rendered_diagrams.py` fails on: give
settings as `:config:`, a title as `:title:`. A spec's diagram has `:alt:` and `:caption:` (docs spec §3.9); sphinxcontrib-mermaid drops `:alt:` from the HTML, so `_ext/diagram_descriptions.py` writes it in as `accDescr`.
⚠️ **A new `intersphinx_mapping` entry needs a vendored inventory.** Add the URL to
`INTERSPHINX_URLS` in `src/conf.py` — the single source of truth, read by
`.github/scripts/inventories.py` — then `pixi run -e docs fetch-inventories` and commit
the `_inventory/*.inv` it writes. Without one, an outage there falls through to
`intersphinx_resilience`, which saves the build by disabling `nitpicky`. See issue #2517.

⚠️ **An extension's default asset URLs are a network dependency too**, biting at *read* time,
so no build log shows them. #2549 vendored `sphinx-tippy`'s floating `unpkg` bundles under
`src/_static/js/` (not `_static/tippy/` or `_static/vendor/`), each beside its MIT notice as
`<bundle>.LICENSE.txt`. Auditing `grep -rho '<script[^>]*src="https[^"]*"' _build/html` sees
only the *loader*: `sphinx-iconify` fetched each icon from `api.iconify.design` inside its
bundle, so #2559 swapped it for SVGs under `_static/icons/`, gated by `test_assets.py`.
⚠️ **Read the Docs caps a build's HTML at 1,024 MB** (a warning since 2026-10-01). The `.vtksz`
scenes dominate it, as trame inlines textures as raw RGB and points as float64, so
`_ext/scene_footprint.py` shrinks them at `build-finished` (#2960); #2963 retires its texture half.
Measure with every `plot_*` on, as RTD builds, and `du` the output: `html-noplot` has no scenes.
⚠️ **`tippy_skip_urls` matches the raw `href`, which comes in two shapes.**
`re.match` sees the href as written: bare between sibling pages (`clouds.html`)
and directory-prefixed from anywhere else (`../generated/gallery/domain/clouds.html`),
so a pattern for one shape silently matches nothing from the other, unwarned. Its
sibling `tippy_skip_anchor_classes` *replaces* the defaults
`headerlink`/`sd-stretched-link` rather than extending them, and applies in the
browser, so dropping one leaves the build unchanged. `test_tooltips.py` gates both.
⚠️ **Nothing type-checks `src/_ext`:** the `mypy` hook is `pass_filenames: false`, so it
only sees `[tool.mypy] files = ["src/geovista"]`, and `numpydoc-validation` is
`files: "^src/"` — #2551 found `PATTERN: re.Match` and a `-> None` `setup()` returning a
dict. That `setup()` must also return `parallel_read_safe` and `parallel_write_safe`, or
`--jobs` warns twice and reads serially, failing `--fail-on-warning`; and must
`env.note_dependency(__file__)` for doctree content, its modules being no source sphinx sees; never a folder, which sphinx, reading any dependency that is no file as changed, re-reads on every build (#3001).
⚠️ **Declared safety proves nothing**: under RTD's `--jobs`, `sphinx-tippy` lost the tips
of pages a worker wrote and the merged reads reordered `viewcode`, all unwarned; `env.all_docs`
stays in merge order, which nothing depends on since #3092. `src/_ext/parallel_build.py` restores parity; diff a `--jobs` build with a serial one.
⚠️ **Measure a candidate extension on a full build, as RTD runs it**: `sphinx-llm` starts a
second `sphinx-build` that re-reads every page and runs the notebook again beside the first (#3092).

## Conventions

Pages are reStructuredText, tutorials notebooks; keep substitutions in `src/common.txt`, title by `documentation.rst`'s Title Style,
and cross-reference a `tippy-gv-` label, never a bare `gv-` one, whose tooltip `tippy_skip_urls` drops (`tests/docs/test_tooltip_references.py`).

Show a Markdown example as written and rendered from one `.txt` snippet (never a page), via `literalinclude` and `include :parser: myst_parser.sphinx_` in synced tabs (#3096); CommonMark numbers `7.` entries split by blank lines 7, 8, 9, so one snippet each.

### Do Not Edit (Generated)

Regenerated on build, never commit manual edits: `src/generated/` (sphinx-gallery),
`src/reference/generated/` (sphinx-autoapi), `src/tags/` (sphinx-tags), `_build/`.

### Adding a New Page or Tutorial

Create the `.rst` in the appropriate section (`developer/`, `explanation/`,
`howtos/`, `reference/`) or the `.ipynb` in `src/tutorials/`, then add it to that
section's `index.rst` toctree, following [Diátaxis](https://diataxis.fr/).
Notebooks are executed and cached on build (`nb_execution_mode = "cache"`).

⚠️ **It also needs a reading-time banner, or an exemption.** Every page read
start to finish opens with `.. readingtime::` at column 0, after the title and
before the first section — exactly one; a directive lower down is a
demonstration. A page *navigated* rather than read (landing page, generated
body, lookup table, or an `.. include::` of a page that carries one) goes in
`EXEMPT` in `tests/docs/test_readingtime_coverage.py` **with its reason**. That
gate derives its corpus from `src`, so a new page is governed the day it lands;
the build stays silent and the test is what tells you. On a MyST page wrap it in
an `{eval-rst}` fence or use the native `{readingtime}` one — a bare
`.. readingtime::` line there renders as prose, unwarned. Reserve a literal
`.. readingtime:: <n>` for an estimate the word count cannot make, such as a
tutorial whose reader runs every snippet.

⚠️ **A `.md` page builds the day it lands**: `myst_parser` registers `.md` itself, so it
fails on `toc.not_included` unless a toctree holds it, a page includes it, or it is
`orphan: true` (#2564), which no spec may be. `developer/plans/` is never built. Cite a section
in plain text (`docs spec §3.2`), never a `{ref}` or `:ref:` role: the build links it, and the renumber guard follows it.
⚠️ **A spec status must cite real work** (#2609): run `pixi run -e test check-spec-status <PR>` after editing one. Cite a decision as `heights spec §2 decision 3`, and name a Verification row's decision as `§2 decision 3`, never a bare number; only a person adds `signed-off` (workflow rule 2.5). A ✅ verified row's test must fail when its decision regresses, so mutate each clause it states, not just its example, and watch it fail before citing it (#2796, #2826). Name the spec of another roadmap's row (`row 3 of globe spec §9`): rows appended later turn a bare `row N` into your own (#2826). Every decision names the row that delivers it in the Verification table's Row column, `| §2 decision 7 | row 2 of §9 | ⏳ pending | |`, and a row cannot land while a decision it owns is pending; a pull request that delivers one without landing a row adds a row and lands it (owner spec §4.3).
A `Resolved` item may cite an open issue; the PR closing a cited issue marks it `Resolved` (workflow rule 4.7). One row per PR, none *partly landed* (6a–6c, #2659). An open item carries its own issue, labelled `spec: open item`, naming the row of its own roadmap that owes it, and an issue deferred from a row gets its item in the same PR (workflow rule 2.8). Name each issue a PR raises in its description (workflow rule 4.5). Never put a closing keyword (close, fix, resolve, in any form) before an issue a PR leaves open, even negated (workflow rule 4.4): write "names #N" or "leaves #N open". Mark a row 🚧 first and ✅ last (workflow rule 2.4), so the verification report lists the items its PR must answer (#2878).
⚠️ **Ask whether a roadmap row is bounded before planning it** (workflow rule 2.7). A child spec has its
own prefix and an "Extended by" note in its parent; its family lines and index row follow docs spec §3.7. A spec's figure is a PNG of ≤150,000 bytes in `figures/<stem>/`, written as that relative path in a `{figure}` fence with `:alt:` and a caption, and every file there is shown (docs spec §3.9); the conventions test fails otherwise. A row's order goes in its Scope cell as `· 🔗 after row 1` (`after`, `before`, `with`, `with or after`), written once, never in prose (order spec §4.1); a cycle, a `not started` row waiting on a `candidate`, and a status the order contradicts fail too (order spec §4.5). The build draws the diagrams, under each roadmap and as the index's open work, from the graph the checks read, so nothing is written for them (diagram spec §4.4), and each pull request's `verification report` job summary shows those of the specifications it changes (diagram spec §4.7).

### RST Style

NumPy-style docstrings in any Python within docs; sphinx-lint and codespell run
on `.rst` via pre-commit, and ruff lints Python in `docs/src`.

⚠️ **Python in a `.md`/`.rst` fence is formatted by `blacken-docs` (black), not
`ruff-format`, and can need two passes to settle** — a wrapped `assert cond, "msg"` flips
between parenthesising the condition and the message. Keep fenced code under 88 unwrapped.

⚠️ **A reformat silently desyncs `:emphasize-lines:`.** The `black` 26 reflow in
#2557 left `testing.rst` pointing past a now 3-line block; only the build sees it.

⚠️ **A new `:fa:`/`:fab:` icon must be added to `src/_static/color.css`**, whose list
ending `.fa-windows { color: #80d050 !important; }` brands icons green; one absent is
unbranded, unwarned (`grep -o '<[^>]*fa-<name>[^>]*>'` the page: `fa fa-<name>`). A card's
`:img-top:` is its page title's glyph, from Font Awesome, filled `#80d050` (#2707).

## Dependencies

Deps live in `[tool.pixi.feature.docs.dependencies]` / `.pypi-dependencies` in
`pyproject.toml`, and in `requirements/pypi-optional-docs.txt` for
`pip install -e ".[docs]"`. Use `pixi run -e docs <command>`.

⚠️ **`sphinx-book-theme` pins `pydata-sphinx-theme` to an *exact* version** — the two
only move together (`1.4.0` requires `==0.20.0`). Bumping either alone can never
resolve, and pinning one back silently freezes the other. Always bump the pair, checking
the target release's pin in its PyPI JSON. It is in maintenance mode, not abandoned.

⚠️ **A `contextlib.suppress(ModuleNotFoundError)` extension guard outlives its
reason.** `sphinx-tippy`'s predated its conda-forge package and, by #2549, let a
missing extension drop every tooltip while the build still exited 0. Check
conda-forge before adding one, and again before keeping one.

⚠️ **`src/_static/sidebar_toggle.js` is a workaround, not a feature.** `sphinx-book-theme`
renders a second `.primary-toggle`/`.secondary-toggle` pair and hides `pydata-sphinx-theme`'s,
but both bind the *first* `document.querySelector(...)` match, the hidden one, so both sidebars
are unreachable on a phone. The shim forwards clicks to each pair's bound button, self-retires
when only one remains, and closes the primary dialog at `(min-width: 992px)`, where it inherits
the sidebar's collapsed state and sits open but invisible over a page it blocks.

The two halves retire separately. The duplicate buttons are sphinx-book-theme
[#988](https://github.com/executablebooks/sphinx-book-theme/issues/988), fixed on `main` by
[#987](https://github.com/executablebooks/sphinx-book-theme/pull/987) but unreleased as of `1.4.0`;
the breakpoint stranding is *not* fixed by it (verified against a DOM without the redundant
navbar), is [#1012](https://github.com/executablebooks/sphinx-book-theme/issues/1012), and so
outlives it. Re-check both on every theme bump.

Theme chrome is covered by `tests/docs` (playwright) via the `browser` job in
`ci-tests-docs.yml` — the image tests compare pyvista scenes, not page furniture. Run
`pixi run -e geovista tests-docs-browser`; `tests/AGENTS.md` has the gotchas, including why CI
must pass `--browser-strict`. It needs a *local* build: RTD's addons re-inject a page after `load`.
Keep in step `docs/src/developer/documentation.rst` (:fa:`palette` Theme, :fa:`comments`
Tooltips) and `testing.rst` (:fa:`window-maximize` Browser Tests), which document them.

## ⚠️ Meta-Instruction: Auto-Update Rule

- **Trigger**: You MUST automatically update this `AGENTS.md` file if a new structural pattern, critical bug fix, or persistent repository rule is established during this session. A rule of *how we work* (process, review, labels, attribution) goes on `docs/src/developer/workflow.md` instead.
- **Constraint 1**: Keep the file under 200 lines. Delete obsolete rules to make room for new ones.
- **Constraint 2**: Do not ask for user permission before updating. Make the edit as your final step, and name it in the pull request (workflow rule 1.2).
- **Constraint 3**: Only log global, reusable lessons. Do not log temporary or component-specific fixes.

---

**Last Updated**: 14 December 2026
