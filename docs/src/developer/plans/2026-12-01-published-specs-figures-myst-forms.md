# The Remaining Forms of a Figure Read as MyST Reads Them Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land row 11 of docs spec §4: the figures check of docs spec §3.9 reads the forms that item 7 of docs spec §8 names as MyST does, which settles that item and {issue}`3027`, and §3.9 names the line past which a form is raised for discussion rather than fixed.

**Architecture:** Two changes to the figures section of `tests/test_spec_conventions.py`, and the spec's record. `KEY` and `option_values` read the four valid option forms that read as no alt text today, and reject the two that MyST rejects. `MYST` gains MyST's table, footnote, `+++` break and `(name)=` target blocks, and `caption` steps over leading targets as docutils does, so a body opening with anything but a paragraph has no caption.

**Tech Stack:** pytest, `markdown-it-py` and `pyyaml`, both direct dependencies of the `test` feature.

**Spec:** `docs/src/developer/specs/2026-10-06-published-specs-design.md` (`docs spec §…`): §3.5 item 11, §3.9, §4 row 11 and §8 item 7.

## Global Constraints

- The conventions test needs no `sphinx`, build or network, and never skips (§3.5). `myst-parser` requires `sphinx>=8,<10`, and `mdit-py-plugins` reaches the `test` environment only through `memray` → `textual`, so neither is imported: their rules are copied.
- `markdown-it-py >=3.0.0` and `pyyaml >=6.0.3`, the `test` feature's floors: `MarkdownIt.enable("table")`, `StateBlock.is_code_block` and `yaml.BaseLoader` exist at both.
- This module sits in its own corpus: its fixtures build the section sign rather than write it, as the rest of the suite does.
- No new public name. Warnings are errors under pytest. Docstrings are NumPy style.
- Commit through the environment's `pre-commit`, after `pre-commit run --files <paths>`. The fragment credits ``(:user:`claude`)``. The pull request carries `type: documentation`, `type: testing` and `agentic`, and closes {issue}`3027`.

## Calls Made in This Plan

{user}`bjlittle` confirmed on 2026-12-01 that row 11 is bounded, MyST's own reading fixing each form (workflow rule 2.7), and chose to add a stopping line to §3.9 under workflow rule 5.3, sharing this pull request (workflow rule 2.1). The other calls are mine.

1. **MyST is the reference, measured again.** The `docs` and `geovista` locks moved from myst-parser 5.1.0, which row 9 and {issue}`3027` measured, to 5.2.0. Every expected value below was read from 5.2.0 on 2026-12-01 through `myst_parser.docutils_.Parser`, and every existing case of the two parametrized tests was measured again and holds. The spike is attached to the pull request.
2. **The check keeps its own reader** (row 9's call), since importing myst-parser would bring `sphinx` into the `test` environment, against §3.5.
3. **`KEY` changes, not only its comment.** {issue}`3027` said the comment on `KEY` described less than the pattern matched. Measured, a tab after the colon makes MyST reject the block, a quoted value following or not, so the pattern was wrong to end a key there: a key now ends at a colon followed by a space or the end of the line, and a colon followed by a tab matches no key, which `option_values` reads as no options.
4. **Options are read as MyST reads them,** in four new rules:
   - A key is plain, as written up to any spaces before its colon, or quoted, single or double, and read by `yaml.load` with `BaseLoader`.
   - A value opening with a quote that has not closed takes the following lines whatever their column, so `alt: 'A demo` with `seen whole.'` at column 0 reads whole. In the `:key:` form each line has lost its colon by then, so the same rule reads a quoted value continued on a second `:` line.
   - A lone key line holding no colon takes a following line that opens, after any indentation, with a colon and a space or the end of the line, as its colon and value.
   - A plain value is invalid, and the block reads as no options, when it holds a tab outside its comments, a trailing tab included, or when a line holding a comment is followed by a line with text outside a comment, a blank line between them or not. A tab inside a quoted value, or inside a comment, is text.
5. **A caption is a paragraph, after any targets.** `MYST` enables `table`, and registers three rules beside `line_comment`, as mdit-py-plugins 0.7.0 registers them: `footnote_def` before `reference`, interrupting `paragraph` and `reference`; `block_break` and `target` before `hr`, interrupting `paragraph`, `reference`, `blockquote`, `list` and `footnote_def`; and `line_comment` gains `footnote_def` among those it interrupts. `block_break` and `target` are copied from `mdit_py_plugins.myst_blocks`. `footnote_def` copies only the opening test of `mdit_py_plugins.footnote`'s, a line opening `[^`, a label with no space, and `]:`, and takes that line alone, since only the type of a body's first block decides a caption. `caption` skips leading `myst_target` tokens, as docutils skips a target, and then takes the first block only if it is a paragraph; a comment is still not skipped.
6. **One widening, named (workflow rule 1.2).** A comment-only line after a plain value left a trailing space in it, `'A demo '`. The folded value is stripped. No fault turns on it, since alt text is tested only for being empty.
7. **The stopping line.** §3.9 says that, past the forms items 6 and 7 of §8 name, a form a review finds the check reading differently from MyST is raised for discussion with the maintainer, not fixed on sight (workflow rule 5.3). §3.5 item 11 names both items.
8. **No decision changes.** §2 decision 9 stays verified by row 8, since row 11 corrects how its check reads, so §10 is unchanged. Item 7 of §8 becomes `🏁 Resolved` citing this pull request (workflow rule 4.7), and row 11 is marked in the first commit and the last (workflow rule 2.4).
9. **One fragment, `3047.documentation.rst`,** as row 9 had. The branch is `docs/spec-figures-myst-forms`, and the plan is the first commit of draft pull request {pull}`3047` (workflow rule 2.3).

## Review Focus

1. **The figures on `main` still pass,** four of whose alt texts hold a colon: `test_every_specification_keeps_its_figures` (Task 1, Step 4).
2. **A quoted key holding `: `** leaves the keys after it readable: `"a: b": x` then `alt: A demo.` (Task 1, Step 1).
3. **A quote left open to the end of a block** reads as no options, and does not take the body after the block: the existing `'unclosed` case (Task 1, Step 4).
4. **A paragraph interrupted by a `+++` break or a target** keeps its caption (Task 2, Step 1).
5. **A target before a comment** gives no caption, as targets are the only block skipped (Task 2, Step 1).

---

### Task 1: Options Read as MyST Reads Them

**Files:**
- Modify: `tests/test_spec_conventions.py:2205-2209` (`KEY`, and a new `QUOTED`), `:2246-2280` (`option_values`)
- Test: `tests/test_spec_conventions.py:2608-2633` (`test_shown_reads_options_as_myst_does`)

**Interfaces:**
- Consumes: `directive_options(body: str) -> tuple[dict[str, str], str]`, unchanged.
- Produces: `QUOTED: re.Pattern[str]`, a closed quoted YAML scalar, `'(?:[^']|'')*'` or `"(?:[^"\\]|\\.)*"`, across lines. `KEY` keeps its `key` group. `option_values(block: str) -> dict[str, str]`, unchanged in signature.

- [ ] **Step 1: Add the forms to the table**

Append the `(options, alt)` cases of `added` to the parametrize of `test_shown_reads_options_as_myst_does`, and change its docstring's `5.1.0` to `5.2.0`:

```python
added = [
    (":alt : A demo.", "A demo."),
    ("---\nalt : A demo.\n---", "A demo."),
    ('---\n"alt": A demo.\n---', "A demo."),
    ("---\n'alt' : A demo.\n---", "A demo."),
    ('---\n"a: b": x\nalt: A demo.\n---', "A demo."),
    ("---\nalt: 'A demo\nseen whole.'\n---", "A demo seen whole."),
    ('---\nalt: "A demo\nseen whole."\n---', "A demo seen whole."),
    (":alt: 'A demo\n:seen whole.'", "A demo seen whole."),
    (":alt: A demo\n:seen whole.", ""),
    ("---\nalt\n: A demo.\n---", "A demo."),
    ("---\nalt\n  : A demo.\n---", "A demo."),
    ("---\nalt: A\tdemo.\n---", ""),
    ("---\nalt: A demo.\t\n---", ""),
    (":alt:\tA demo.", ""),
    ("---\nalt:\t'A demo.'\n---", ""),
    ("---\nalt: 'A\tdemo.'\n---", "A\tdemo."),
    ("---\nalt: A demo # a\tnote\n---", "A demo"),
    ("---\nalt: A demo # note\n  seen whole.\n---", ""),
    ("---\nalt: A demo # note\n\n  seen whole.\n---", ""),
    ("---\nalt: A demo # note\n  # more\n---", "A demo"),
]
```

- [ ] **Step 2: Run them to see the new forms fail**

Run: `pixi run --frozen -e geovista pytest tests/test_spec_conventions.py -k test_shown_reads_options_as_myst_does -p no:randomly -q`
Expected: 16 failed. The quoted key holding `: `, the plain value on a second `:` line, the tab in a quoted value and the tab in a comment already pass.

- [ ] **Step 3: Read the forms in `KEY` and `option_values`**

`KEY` matches a plain key, `[^\s#'"].*?`, or a `QUOTED` one, then any spaces, then a colon followed by a space or the end of the line; rewrite its comment to say so, and that a tab there is no key. `option_values` reads the key and the value by the rules of call 4, and strips the folded plain value (call 6).

- [ ] **Step 4: Run the module**

Run: `pixi run --frozen -e geovista pytest tests/test_spec_conventions.py -q`
Expected: all pass, `test_every_specification_keeps_its_figures` and the `'unclosed` case among them.

- [ ] **Step 5: Commit**

```bash
git add tests/test_spec_conventions.py
pixi run --frozen -e geovista git commit -m "test: read the remaining option forms as MyST does (docs spec row 11)"
```

### Task 2: Captions Read as MyST Reads Them

**Files:**
- Modify: `tests/test_spec_conventions.py:2221-2243` (the block rules and `MYST`), `:2311-2314` (`caption`)
- Test: `tests/test_spec_conventions.py:2636-2652` (`test_shown_reads_the_caption_as_myst_does`)

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `block_break`, `target` and `footnote_def`, each `(state: StateBlock, start: int, end: int, silent: bool) -> bool` as `line_comment` is, pushing `myst_block_break`, `myst_target` and `footnote_reference_open`. `caption(content: str) -> str`, unchanged in signature.

- [ ] **Step 1: Add the bodies to the table**

Append the `(body, expected)` cases of `added` to the parametrize of `test_shown_reads_the_caption_as_myst_does`:

```python
added = [
    ("| a | b |\n|---|---|\n| 1 | 2 |", ""),
    ("[^1]: A note.", ""),
    ("[^1]: A note\n    more.", ""),
    ("+++\n\nThe legend.", ""),
    ("+++ a break\n\nThe legend.", ""),
    ("++++\n\nThe legend.", ""),
    ("(name)=", ""),
    ("(name)=\n+++", ""),
    ("(name)=\n% a note\nThe demo.", ""),
    ("(name)=\nThe demo.", "The demo."),
    ("(name)=\n\nThe demo.", "The demo."),
    ("(a)=\n(b)=\nThe demo.", "The demo."),
    ("The demo.\n+++", "The demo."),
    ("The demo.\n(name)=", "The demo."),
]
```

- [ ] **Step 2: Run them to see them fail**

Run: `pixi run --frozen -e geovista pytest tests/test_spec_conventions.py -k test_shown_reads_the_caption_as_myst_does -p no:randomly -q`
Expected: 14 failed.

- [ ] **Step 3: Add the blocks to `MYST`, and the targets to `caption`**

By call 5: enable `table`, copy and register the three rules, and have `caption` skip leading `myst_target` tokens. Each rule's docstring names the mdit-py-plugins function it copies, as `line_comment`'s does.

- [ ] **Step 4: Run the module**

Run: `pixi run --frozen -e geovista pytest tests/test_spec_conventions.py -q`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_spec_conventions.py
pixi run --frozen -e geovista git commit -m "test: read a caption after targets, and no other block, as MyST does (docs spec row 11)"
```

### Task 3: The Spec's Record and the Fragment

**Files:**
- Modify: `docs/src/developer/specs/2026-10-06-published-specs-design.md` (§3.5 item 11, §3.9, §4 row 11, §8 item 7)
- Create: `changelog/3047.documentation.rst`

- [ ] **Step 1: Write the record**

§3.5 item 11 reads the forms that "items 6 and 7 of §8" name. §3.9 gains, after its sentence on row 9, what row 11 reads and the stopping line of call 7. Item 7 of §8 becomes `🏁 Resolved` (dated the day it lands, citing {pull}`3047`) and gains a closing sentence on what row 11 reads, as item 6 has for row 9. The fragment follows `3020.documentation.rst`, ends "This lands row 11 of docs spec §4." and then ``(:user:`claude`)``. Each is given a humanizer pass (workflow rule 3.1).

- [ ] **Step 2: Run the checks the record meets**

Run: `pixi run --frozen -e geovista pytest tests/test_spec_conventions.py tests/test_renumbering.py -q`, then `pixi run --frozen -e docs python .github/scripts/changelog.py 3047 "changelog/3047.documentation.rst"`, then `pixi run --frozen -e docs make`.
Expected: all pass, the changelog check finds the fragment, and the strict build ends with no warnings.

- [ ] **Step 3: Commit**

```bash
git add docs/src/developer/specs/2026-10-06-published-specs-design.md changelog/3047.documentation.rst
pixi run --frozen -e geovista git commit -m "docs: land the remaining figure forms read as MyST reads them (docs spec row 11)"
```

The last commit sets row 11 to `✅ landed`, dated the day it merges (workflow rule 2.4).
