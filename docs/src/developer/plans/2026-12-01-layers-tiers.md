# Layers of a Scene: Tiers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land row 1 of layers spec §9: the built-in tiers, `tier=`, `above=` and `below=`, `add_tier`, `alias_tier`, `GeoPlotter(tiers=...)`, `GeoPlotter.tiers` and `GeoPlotter.tier_aliases`, the defaults of each method, the refusals, and the bias by rank on a map, which verifies layers spec §2 decisions 3, 4 and 8.

**Architecture:** `GeoPlotterBase` keeps an ordered list of tiers, a mapping of aliases, and for each tier the layers in it, a layer being every actor that one call of a public method draws in one tier. A layer's rank is its place in the flattened order, counted from the base layer. An observer on the render window, at the start of each render, writes each layer's bias into its mappers and switches VTK's polygon-offset mode on, but only on a map, and restores the mode at the end of the render.

**Tech Stack:** Python, `pyvista`, VTK's coincident-topology offsets, pytest.

**Spec:** `docs/src/developer/specs/2026-11-12-layers-design.md` (`layers spec §…`): §2 decisions 3, 4 and 8, §4.1, §4.5, §6 (the tiers bullet) and §9 row 1.

## Global Constraints

- **The built-in tiers, bottom to top** (layers spec §2 decision 3): `"subsurface"`, `"base"`, `"data"`, `"lines"`, `"labels"`.
- **A layer's bias is its rank times 256 units**, and a layer of `"lines"` takes 4 more (layers spec §4.1). Above the base it pulls the layer nearer, below it pushes it away.
- **Row 1 brings the bias to the map alone** (layers spec §9): on the globe a layer's tier and rank are kept, and nothing is offset, until row 2 brings the clip.
- **A name that is neither a tier nor an alias is refused with a `ValueError` naming the tiers**, and a tier is always reported by its own name (layers spec §4.1).
- New public API carries `.. versionadded:: 0.6.0` under `Notes`. Warnings are errors. A test that draws is marked `image`. Every pixi run is `pixi run --frozen -e geovista …`; tests that render run under `CI=true GALLIUM_DRIVER=llvmpipe xvfb-run -a`. The fragment credits ``(:user:`claude`)`` (workflow rule 4.9); the pull request carries `type: enhancement` and `agentic`.

## Calls Made in This Plan

{user}`bjlittle` confirmed on 2026-12-01 that row 1 is bounded once layers spec §2 decision 8 settled the graticule, which {pull}`3048` added (workflow rule 2.7). These calls are mine, measured where they could be (workflow rule 2.9) by a spike kept at `~/spikes/layers-row1`, at `86a1c6e7`, VTK 9.7.2 on llvmpipe (LLVM 20.1.2) under `xvfb-run`.

1. **VTK's polygon-offset mode is switched on for a map's render alone.** The mode is a process-wide static, off by default. Switched on for the whole process, 5 of the 102 image tests fail, all of them globe scenes (`banded_contour`, `uber_h3`, `plotter_manifold`, `reykjanes`, `reykjanes_contour`), against none with it off. An observer on the plotter's render window turns it on at `StartEvent` when `planar(self.crs)`, and restores the mode it found at `EndEvent`: two coincident planes seen at 60° z-fight at any bias without it (2,553 pixels of 9,303), and show whole at a bias of 256 with it, the mode reading off again afterwards. Exporting a scene for the web is row 4's.
2. **The "4 more" of `"lines"` is VTK's own.** With the mode on, VTK offsets every line by its static −4 units, and every point by −8. Row 1 writes `rank × 256` alone into each mapper's relative polygon and line offsets, `(0, −rank × 256)`, and its relative point offset, `−rank × 256`, so a line is not offset twice.
3. **A layer is everything one call of a public method draws in one tier**, so a graticule of 36 meridians and parallels is one layer of `"lines"` and one of `"labels"`, not 72. The outermost call opens the layer and nested calls, such as `add_graticule` calling `add_meridians` calling `add_mesh`, join it. A call that draws nothing, as `add_mesh` of an empty mesh, adds no layer.
4. **Ranks count from the base layer.** Flatten the tiers bottom to top and each tier's layers in order; the first layer of `"base"` has rank 0, those before it −1, −2, …, and those after it 1, 2, …. A scene with no layer in `"base"` counts as if one sat there, so the first layer above it has rank 1.
5. **The defaults, in this order:** a `depth=` given, or heights all below sea level (given, or carried by the mesh as `GV_POINT_HEIGHT`, ignoring NaN, with at least one finite), gives `"subsurface"`; a `PolyData` whose cells are all lines gives `"lines"`; anything else `"data"`. `add_base_layer` gives `"base"` and takes no `tier=`; `add_coastlines`, `add_graticule`, `add_meridian(s)` and `add_parallel(s)` give `"lines"`; the graticule's labels go to `"labels"` (layers spec §2 decision 8). `add_points` passes `depth=` through as its default, since its points are built at their heights before `add_mesh` sees them.
6. **On a map, the built-in offsets the bias replaces are set to 0**: the coastlines' lift (`ZTRANSFORM_FACTOR`), the base layer's lowering (`zlevel=-1`) and the meridians' and parallels' lift (`ZTRANSFORM_FACTOR`). Layers spec §9 names only the coastlines, but §4.5 says nothing is lowered on a map and §9 that no layer is offset twice, so the row's last commit corrects §9's sentence in place, as an edit that keeps its meaning (workflow rule 7.3). The graticule labels' anchors keep their lift: labels are `vtkActor2D` overlays, which take no bias, and their visibility test reads the anchor's depth. A `zlevel` a user gives keeps its meaning.
7. **The refusals**, each a `ValueError` naming the tiers by their own names: an unknown name in `tier=`, `add_tier`'s `above=`/`below=` or `alias_tier`; a default tier a custom order lacks, as `"lines"` in `GeoPlotter(tiers=["base", "data"])`, whose message adds that `alias_tier` maps a name onto a tier; `tiers=` without `"base"` or with a name twice; `add_tier` of a name that is a tier or an alias; `alias_tier` of an alias that is a tier's name; both `above=` and `below=`, or neither for `add_tier`; and `above=`/`below=` given an actor that is not in the scene or is in another tier. Each is raised before anything is drawn.
8. **A replaced or removed actor leaves the order.** `pyvista` replaces an actor of the same `name=`; at the next render, and before any placement, a layer drops actors no renderer of the plotter holds, and a layer with none left is dropped, so it holds no rank.
9. **Row 1 verifies layers spec §2 decisions 3, 4 and 8.** One fragment, `3050.feature.rst`; the branch is `feat/layers-tiers-row1`, and this plan is the first commit of draft pull request {pull}`3050`, which marks the row in progress (workflow rules 2.3, 2.4).

## Review Focus

1. **A layer replaced through the same `name=`**: the old actor holds no rank, and the new one takes the end of its tier. `test_a_replaced_layer_leaves_the_order` (Task 2).
2. **An empty mesh**: no layer, and no rank consumed. `test_an_empty_mesh_adds_no_layer` (Task 2).
3. **A custom order without a default tier**: `add_coastlines` on `GeoPlotter(tiers=["base", "data"])` is refused before anything is drawn, and works once `alias_tier("lines", "data")`. `test_a_missing_default_tier_is_refused` (Task 2).
4. **A plotter of several renderers**: a layer in the second subplot keeps its rank, and `above=` finds its actor. `test_layers_in_a_subplot` (Task 2).
5. **A `zlevel` given on a map**: `add_coastlines(zlevel=2)` on a map is still lifted, and still biased. `test_a_given_zlevel_keeps_its_lift` (Task 3).

---

### Task 1: The Tiers

**Files:**
- Modify: `src/geovista/geoplotter.py` (`GeoPlotterBase.__init__`, `tiers`, `tier_aliases`, `add_tier`, `alias_tier`, `_tier`)
- Test: `tests/geoplotter/test_GeoPlotterBase.py`, `tests/geoplotter/test_add_tier.py`, `tests/geoplotter/test_alias_tier.py`

**Interfaces:**
- Produces: `GeoPlotterBase(..., tiers: Iterable[str] | None = None, ...)`; `tiers -> tuple[str, ...]`; `tier_aliases -> Mapping[str, str]` (a `types.MappingProxyType`); `add_tier(name: str, /, *, above: str | None = None, below: str | None = None) -> None`; `alias_tier(alias: str, tier: str, /) -> None`; `_tier(name: str, /) -> str`, the tier a name or alias names, or the refusal of Call 7. Module constant `_TIERS: tuple[str, ...]`.

- [ ] **Step 1: Write the failing tests.**
  - `test_GeoPlotterBase.py`: `test_tiers_default` (`GeoPlotter().tiers == ("subsurface", "base", "data", "lines", "labels")`, `tier_aliases == {}`); `test_tiers_given` (`GeoPlotter(tiers=["base", "data"]).tiers == ("base", "data")`); `test_tiers_refused` (parametrized: no `"base"`; a name twice); `test_tier_aliases_read_only` (assignment raises `TypeError`).
  - `test_add_tier.py`: `test_above` and `test_below` (`add_tier("ice", above="base")` gives `(..., "base", "ice", "data", ...)`); `test_names_an_alias` (`above=` an alias inserts next to its tier); `test_refused` (parametrized: an existing tier or alias as `name`, both `above=` and `below=`, neither, an unknown neighbour, each matching `r"'subsurface', 'base', 'data', 'lines', 'labels'"`).
  - `test_alias_tier.py`: `test_alias` (`_tier("sea")` is `"base"` after `alias_tier("sea", "base")`); `test_alias_of_an_alias` names the same tier, and `tier_aliases` maps it to the tier, never to the alias; `test_refused` (an alias that is a tier's name; an unknown tier).

  Run: `pixi run --frozen -e geovista pytest -q tests/geoplotter/test_GeoPlotterBase.py tests/geoplotter/test_add_tier.py tests/geoplotter/test_alias_tier.py`
  Expected: FAIL.

- [ ] **Step 2: Implement the interfaces above.** The order is a `list[str]` and the aliases a `dict[str, str]` holding the resolved tier, so an alias of an alias stores its tier. `tiers=` is read before `super().__init__`, so a refusal leaves no window behind.

- [ ] **Step 3: Run the tests, and the geoplotter suite.** Run: `pixi run --frozen -e geovista pytest -q tests/geoplotter -m "not image"`. Expected: PASS.

- [ ] **Step 4: Commit** `feat: the tiers of a scene (layers spec row 1)`.

### Task 2: Layers and Their Order

**Files:**
- Modify: `src/geovista/geoplotter.py` (`tier=`, `above=`, `below=` on `add_mesh`, `add_points`, `add_coastlines`, `add_graticule`, `add_meridian`, `add_meridians`, `add_parallel`, `add_parallels`; `add_base_layer` puts its layer in `"base"`; `_layer`, `_ranks`)
- Test: `tests/geoplotter/test__ranks.py`, and a default test in each method's file

**Interfaces:**
- Consumes: `_tier` (Task 1).
- Produces: `_ranks() -> dict[pv.Actor | vtkActor2D, int]`, every actor in the scene that a tiered call drew, mapped to its layer's rank, after dropping replaced actors (Call 8); `_tier_of(actor) -> str`, for tests and refusals.

- [ ] **Step 1: Write the failing tests.**
  - `test__ranks.py`: `test_ranks_count_from_the_base` (base 0, two data layers 1 and 2, a coastline 3, a subsurface −1, Call 4); `test_no_base_layer` (the first data layer is 1); `test_the_order_added` (within a tier); `test_above_and_below` (`add_mesh(m, above=a)` lands right after `a`'s layer, `below=` right before); `test_above_another_tier_is_refused` and `test_above_an_actor_not_in_the_scene_is_refused`, each with nothing drawn (`len(p.actors)` unchanged); `test_the_graticule_is_one_layer` (all its line actors share one rank, its labels another, in `"labels"`; decision 8); `test_the_graticule_takes_above` (`add_graticule(tier="data", below=a)`); `test_add_tier_shifts_the_ranks` (a layer in a tier added below `"data"` comes before it); Review Focus 1, 2, 3 and 4.
  - In `test_add_mesh.py`: `test_tier_default` (parametrized: a polygon mesh → `"data"`; a mesh of lines → `"lines"`; `depth=` 500 → `"subsurface"`; `height=` −500 → `"subsurface"`; `height=` [−5, 5] → `"data"`); `test_tier_alias` (`tier=` an alias puts it in the tier). In `test_add_points.py`, `test_add_coastlines.py`, `test_add_graticule.py`, `test_add_meridian(s).py`, `test_add_parallel(s).py` and `test_add_base_layer.py`: `test_tier_default` per Call 5; in `test_add_base_layer.py`, `test_no_tier` (`tier=` raises `TypeError`). The graticule methods still return `None` (decision 8).

  Run: `pixi run --frozen -e geovista pytest -q tests/geoplotter -m "not image" -k "tier or rank or graticule"`
  Expected: FAIL.

- [ ] **Step 2: Implement.** `tier: str | None = None, above: pv.Actor | None = None, below: pv.Actor | None = None` are keyword-only on each method named above; each resolves `tier=` (its default by Call 5) and checks `above=`/`below=` (Call 7) before drawing. A private context manager opens the layer of the outermost call, keyed by tier, so nested calls and `_add_graticule_labels` (whose `add_point_labels` actor joins `"labels"`) add their actors to it; `add_mesh` appends the actor `super().add_mesh` returned, if any.

- [ ] **Step 3: Run the tests, and the geoplotter and plotting suites.** Run: `pixi run --frozen -e geovista pytest -q tests/geoplotter tests/core -m "not image"`, then `CI=true GALLIUM_DRIVER=llvmpipe xvfb-run -a pixi run --frozen -e geovista pytest -q -n 8 -m image tests`. Expected: PASS, every baseline unchanged, since nothing is offset yet.

- [ ] **Step 4: Commit** `feat: layers, their tiers and their order (layers spec row 1)`.

### Task 3: The Bias on a Map

**Files:**
- Modify: `src/geovista/geoplotter.py` (`_apply_bias`, the render-window observers in `__init__`; the map defaults of `add_base_layer`, `add_coastlines`, `add_meridians`, `add_parallels`)
- Test: `tests/geoplotter/test__apply_bias.py`; `tests/plotting/test_tiers_map.py` (`image`)

**Interfaces:**
- Consumes: `_ranks` (Task 2).
- Produces: `_apply_bias() -> None`, writing `(0, −rank × 256)` into each mapper's relative polygon and line offsets and `−rank × 256` into its point offset on a map, and 0 into each on the globe; actors without a `vtkMapper` (labels) are skipped. Module constant `_RANK_BIAS: int = 256`.

- [ ] **Step 1: Write the failing tests.**
  - `test__apply_bias.py`, reading each mapper's `GetRelativeCoincidentTopologyPolygonOffsetParameters` and line and point equivalents: `test_on_a_map` (Robinson: base 0, a data layer −256, a coastline −512, a subsurface +256); `test_on_the_globe` (every offset 0); `test_the_lines_tier_takes_no_extra` (Call 2: a coastline's line offset is `−rank × 256` exactly); `test_the_map_lifts_are_zero` (base layer, coastlines, meridians and parallels drawn at z = 0 on a map; the labels' anchors keep `ZTRANSFORM_FACTOR`); Review Focus 5.
  - `tests/plotting/test_tiers_map.py`, marked `image`: `test_the_mode_is_scoped` (after a map renders, then a globe, `vtkMapper.GetResolveCoincidentTopology()` reads 0 after each, and reads 1 inside the map's render, checked from an `EndEvent` observer added first); `test_no_bleed` (layers spec §6: a 5° grid in `"data"` over C48 in `"base"` on Robinson, flat unlit colours, anti-aliasing off, 800 × 800, top down and tilted 60°, with `reset_camera_clipping_range`: no base-layer pixel inside the 5° grid's footprint), and the same scene with the base layer's offsets forced to the data layer's, to show the test sees bleed.

  Run: `pixi run --frozen -e geovista pytest -q tests/geoplotter/test__apply_bias.py`, and the image test under `xvfb-run`.
  Expected: FAIL.

- [ ] **Step 2: Implement.** In `__init__`, after `super().__init__`, add `StartEvent` and `EndEvent` observers to `self.ren_win` through a `weakref` to the plotter, so they hold no cycle: at start, `_apply_bias()`, and on a map save `vtkMapper.GetResolveCoincidentTopology()` and switch it to polygon offset; at end, restore it. Zero the map defaults of Call 6.

- [ ] **Step 3: Run the tests, and the image suite.** Run the image suite as in Task 2. Expected: PASS. A map baseline that moves past its tolerance is drawn again through `bjlittle/geovista-data`, as `tests/AGENTS.md` describes, and named in the pull request.

- [ ] **Step 4: Commit** `feat: the bias by rank on a map (layers spec row 1)`.

### Task 4: Landing the Row

**Files:**
- Modify: `docs/src/developer/specs/2026-11-12-layers-design.md` (§9 row 1 `✅ landed`, §9's sentence of Call 6, §11 decisions 3, 4 and 8 `✅ verified` with their evidence)
- Create: `changelog/3050.feature.rst`

- [ ] **Step 1: Break each decision and watch its test fail** (workflow rule 2.6), clause by clause: decision 3, the built-in order, the order added, `above=`/`below=`, another tier refused; decision 4, `add_tier`, `tiers=`, `alias_tier`, an unknown name refused, a tier reported by its own name; decision 8, the graticule's lines in `tier=`, its labels in `"labels"`, its `None`. Record each mutation and the test that failed in the pull request.

- [ ] **Step 2: Mark the row and the decisions**, dated the day it lands, citing {pull}`3050`, with `tests/geoplotter/test__ranks.py`, `tests/geoplotter/test_add_tier.py`, `tests/geoplotter/test_alias_tier.py` and `tests/geoplotter/test_GeoPlotterBase.py` as evidence. Write the fragment, humanized (workflow rule 3.1).

- [ ] **Step 3: Verify.** Run: `pixi run --frozen -e geovista pytest -q tests/test_spec_conventions.py tests/test_status_references.py`, `GH_TOKEN="$(gh auth token)" pixi run --frozen -e test check-spec-status 3050`, and the strict docs build, `pixi run --frozen -e docs make`. Expected: PASS, all hold, build succeeded.

- [ ] **Step 4: Commit** `docs: land the tiers (layers spec row 1)`.

## Follow-ups

None raised yet. A deferred finding gets an issue and an open item of the layers spec in the same pull request (workflow rules 2.8, 4.5).
