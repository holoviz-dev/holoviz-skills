# Changelog

All notable changes to this project are documented in this file.

<!--
Release notes are extracted by .github/workflows/build.yml, which greps for a
section heading of the exact form `## Version X.Y.Z` (no brackets, matching
the git tag without its leading "v"). Add a new `## Version X.Y.Z` section at
the top for each release; keep `## Unreleased` (no "Version" prefix) for
in-progress notes so it is skipped by the extraction.
-->

## Unreleased

### Added

- **Mocking up Panel apps**: a `mocking-up-panel-apps` sub-skill for designing a Panel app before building it. A small Python kit (`assets/kit/`) generates static screens of a `pn.ui.Page` with light/dark and Primitives toggles that label the `panel.ui` component or hvPlot plot behind each element, captures them with Playwright at desktop and phone size and makes a contact sheet. A README template maps each screen to its components and data, and a reference walks from the mockup to `panel.ui` code with the worked penguin example built as an app. The `developing-with-holoviz` description now names mocking up a dashboard or app's screens.
- **Security review** — a `security-review` sub-skill walks an agent through checking a Panel or Lumen app and its deployment against the advisories fixed in Panel 1.9.6, 1.10.2 and 1.11.2 and Lumen 1.4.1, reporting each as affected, not affected or needing a human check, with the fix, plus a server hardening checklist.
- **Problem, value, solution explainers** — the explanatory-video reference covers a sales
  grid (one row per product, revealed cell by cell on the narration), with rules from review:
  ground problems in customer notes, name the problem's cost, keep the value to what the
  product does, and give each solution two value props.
- **Narration lessons** — split the opening hook into its own line, avoid double negatives,
  "Lastly," for the final step, `"AI": "ay-eye"`, and a lexicon entry for multi-word product
  names (`"Enkrypt AI"`); the voice reference now mentions the shipped `casual` voice.
- **Acronym check for narration** — `make_voice.py` lists every acronym and mixed-case name
  (GPU, GPUs, PyTorch, hvPlot) that the spec's `lexicon` doesn't cover before it renders, so
  none is left to the model's guess; map a word to itself once it's been heard read right.

- **Narration for demo videos** — `outreach/scripts/make_voice.py` renders a narration spec
  with local Qwen3-TTS models through `faster-qwen3-tts`. Each speaker's voice comes from a
  written description (VoiceDesign) or a saved clip, and every other line clones it with the
  reference's transcript, so the delivery holds across lines; two speakers make a
  podcast-style dialogue. Lines without `"t"` let the narration set the scene times
  (`timeline.json`), so screens move on about a second after each line instead of waiting
  out fixed slots. `--pick N` renders N takes of every line and keeps the steadiest pace,
  `--line ID --takes N` auditions one line, and `"engine": "qwen-tts"` renders in bf16.
  A calm narrator ships in `outreach/assets/voices` (`{"voice": "measured"}`), so every
  machine gets the same voice; a description alone can't reproduce one. It
  writes an SRT, cue and phrase times for embedded or burned-in captions, and warns when a
  line runs past its screen. Narration, captions, music, sound effects and loudness live in
  the new `adding-voice-and-music.md`, with its own Loading Table row, so a silent demo
  doesn't load them.
- **Music presets** — `make_music.py --preset lofi-jazz` (ii–V–I with comping) or `cinematic`
  (ambient, drumless, a swell before the close) fits the tempo to the scene times and lowers
  any section that jumps more than 6 LU, so a score needs no hand-tuned gains. Sound effects
  can be placed from the page's `window.EVENTS`.
- **Faster recording and layout checks** — `outreach/scripts/record_video.py` records a demo
  HTML in parallel pages, reuses the last screenshot while the frame is unchanged (the DOM, or
  `window.frameKey(t)` on canvas and WebGL pages), draws the progress bar in ffmpeg, overlays
  burned-in captions on the plain cut, and muxes audio and a soft SRT track; a full rebuild of
  an 84 s video dropped from about 2.7 minutes to 70 s. `check_video.py` seeks the page and
  reports text collisions, crowding, clipped or small text and captions that differ from the
  narration before stills are reviewed. `making-a-demo-video.md` adds concept shots (SVG,
  Canvas, WebGL).
- **Trigger eval** — `scripts/eval_triggers.py` runs each prompt in `scripts/trigger_queries.yaml`
  in a fresh scratch project and checks which skills the agent loads unaided, so a `description`
  edit that stops a skill firing, or makes it fire on unrelated work, shows up before release.
- **Claude Code marketplace and `npx skills`** — `build_plugin.py` now writes
  `.claude-plugin/marketplace.json`, so `/plugin marketplace add holoviz-dev/holoviz-skills`
  installs every skill as one `holoviz` plugin, plus an opt-in `panel-live-server` plugin
  that runs locally to render and screenshot Panel apps. `npx skills add` reads the same
  file, so it offers the three routing skills instead of every nested sub-skill. The plugin's
  version is the newest skill date in the tree, so a sub-skill edit counts as an update.
- **Context cost in the docs** — every page notes its size in chars, words and, with
  tiktoken installed, estimated tokens, and each category page has a Context cost table
  sizing what an agent reads for every Loading Table row, routing skill included. Teams
  weighing whether the skills are worth the context can read the numbers instead of
  guessing.
- **Row budget** — `check_routing.py` fails a Loading Table row that loads more than
  80,000 chars, so a reference added to a busy row has to displace something.
- **Size warnings** — `check_routing.py` also warns, without failing, about a SKILL.md over
  20,000 chars or a reference over 25,000, with a hint on how to split it. The pre-commit
  hook runs verbose so the warning shows on a passing commit.
- **Install a subset of skills** — `install`, `uninstall` and `update` take skill names or
  unique prefixes (`holoviz-skills install developing`), since library users and HoloViz
  maintainers want different skills.
- **`holoviz-skills update` and `doctor`** — `update` re-installs what's installed and says
  which skills changed, and `install` and `list` show the same per-skill version changes.
  `doctor` reports stale copies, the HoloViz library versions in the project's environment
  rather than uvx's, and any `compatibility` requirement they miss. When HoloViews is
  installed, it also prints `hv.show_versions()` from that environment, ready to paste into
  an issue.
- **CLI tests** — `pixi run test-cli` covers skill selection, install, update, doctor and
  symlinked skills, which had no tests before.
- **`holoviz-skills --version`** - prints the installed package version.
- **Shared `eval-data` branch for eval history** — CI publishes run history and run
  snapshots (JSON only) to a dedicated `eval-data` git branch after each eval run.
  `pixi run eval-sync` merges that history into a local `eval_results/` without
  overwriting local runs, and `eval-deploy-dashboard` deploys the historical dashboard from
  it (`--images DIR` bundles plots from a run artifact; `--local-history DIR` uses local
  history instead).
- **Run source and routed models in eval history** — history rows record the trigger, PR
  number, and the underlying models `kilo-auto/*` routed to; the dashboard filters by run
  source, defaults to recent non-PR runs, and charts routed models per run.
- **Eval timeouts are recorded, not fatal** — a timed-out query is stored as `timed_out`,
  shown as its own status, and excluded from response-time statistics. The run only aborts
  if every call fails. Each query also saves `events.jsonl` and the `SKILL.md`/`AGENTS.md`
  files the agent read.
- **`eval_sync.py` tests** — `pixi run -e eval eval-test`.
- **`outreach` sub-skill** with the **Writing a Blog Post** reference — the reader and the
  point, structure, voice, code snippets, figures, people and sources, and the review loop —
  routed from a new "Write or review a blog post" Loading Table row.
- **Making a Demo Video** reference in `outreach` — plan a short demo video as a beat sheet
  and four keyframes before writing anything, tell a problem/fix/close story with facts from
  the source only, and build it as one self-contained HTML file whose frames are a pure
  function of `t` (`window.duration`, `async window.seek(t)`), plus a Playwright + ffmpeg
  recipe for exporting it to MP4. Routed from a new "Make a demo or promo video" Loading
  Table row.
- **`deslop_scan.py` reads comments and docstrings in `.py` files** — a `.py` file is now scanned
  for its comments and docstrings only, with doctest examples skipped, and `--comments` adds
  `.py` files to a directory walk. Before, a `.py` file was scanned as if the code were prose,
  and a directory walk skipped Python entirely. Rules that misfire on comments are off for `.py`
  files, `--explain` prints only the catalogue entries for the rules that fired, and
  `--check-catalogue`, run as a pre-commit hook, fails when a rule and its `patterns.md` entry
  drift apart.
- **`scripts/check_routing.py` pre-commit hook** — fails when a Loading Table path, a path named
  in the root `AGENTS.md`, or a relative `.md` link in a skill file doesn't resolve, or when a
  sub-skill or reference isn't named in its routing skill's Loading Table or its sub-skill's
  SKILL.md. The link check is the docs build's `build_stubs.find_broken_links`, which only warned
  before.
- **`scripts/eval_cleanup.py`** — the first eval for `cleanup`, with two fixtures: the post's
  opening snippet (`scripts/eval_fixtures/cleanup_review/`, a smoke test, since the skill quotes
  it) and a held-out package with the same six findings (`cleanup_holdout/`). Each run works in a
  temporary copy of the package, so Kilo can't read the answer key, and grades the files Kilo
  returns with `cleanup_scan.py` plus checks for the two reused helpers. `--repeat N` reports a
  pass rate per check. `pixi run -e eval eval-cleanup`.
- **`cleanup_scan.py`** — the cleanup skill's own scanner, for file order, single-use constants,
  standard-library imports inside functions, docstrings that repeat the name, blind excepts, and
  handlers that turn a failure into `None`.
- **Reproducing Browser Bugs** reference in `minimal-example`, adapted from @hoxbro's
  `mre-playwright` skill: a Playwright script that reproduces a bug only visible in the browser,
  with a screenshot per step and a programmatic check, so the same script confirms the fix.
  Routed from a new "Reproduce a browser-only bug with Playwright" Loading Table row.
- **Cost metrics and anonymous model runs** — the eval pipeline reports per-run cost in
  summaries, comparisons, and the history dashboard (KPI, heatmap, trend, and details table),
  and `--anonymous-models` runs the listed models with credentials stripped from the CLI
  subprocess so the free tier can be evaluated alongside paid models. Costs unknown for runs
  predating cost tracking are kept as unknown: they are excluded from averages and the total
  cost is marked partial rather than counting them as free.
- **`panel migrate` in `migrating-to-panel-ui.md`** — an Automated Pass section covers Panel 1.10's codemod (`panel[migrate]`, dry run by default, `--diff`, `--fix`), what it rewrites and reports for manual review, and what to check afterwards: tile/geo layouts, kept `pn.pane.*` panes, and `stylesheets`. The checklist's layout step now matches the Layouts section.

### Changed

- **Theming split out of Using Material UI** — `using-material-ui.md` was 28,000 chars and
  the only file over the new size warning, and the dashboard row, the busiest in the Loading
  Table, loaded all of its palette, typography, font, icon, brand and chart-theming sections
  for apps that rarely theme. Those sections moved, unchanged, to `theming-material-ui.md`,
  loaded by a new theming row and by the design-conversion and data-story rows, which need
  them. Links to `#chart-theming` now point at the new file.
- **Dashboard example and its docs screenshot** — the Revenue KPI reads in thousands, since
  `Trend` showed `5.698e+5` for anything over 100,000, and both charts label dates by month with
  the year once below, where "Mar 2025May 2025…" ran together. The docs build now waits for
  each `.pn-loading` overlay to clear before taking the screenshot, instead of a fixed 3 s that
  captured the KPI cards before `defer_load` filled them.
- **Explanatory videos moved into `outreach`** — `explanatory-video` was a sub-skill of its
  own that read `outreach/making-a-demo-video.md` for its HTML contract and export, so it's
  now `outreach/making-an-explanatory-video.md` beside the reference it builds on. The
  routing row loads the same files as before. Cowork installs lose the separate
  `holoviz-skills:explanatory-video` skill on their next update.
- **Installs skip `test_*.py`**, which test the skills' scripts and are no use to an agent.
- **`install` and `uninstall` handle symlinked skills** — `npx skills` installs a skill as a
  symlink to its own copy, which made both commands crash, since `shutil.rmtree` refuses
  symlinks. They now replace or remove the link and leave the copy it points to alone.
- **hvPlot basemaps** — Geographic Plots no longer tells agents to pass `geo=True` for a
  basemap, which contradicted the HoloViews tile guidance and pulled in GeoViews for nothing;
  the earthquakes example drops it too.
- **Less duplicated guidance in co-loaded files** — `pn.io.hold()` is taught once, in the
  `panel` skill, with `param` keeping a one-line pointer, and `plotting-in-panel.md`'s
  DynamicMap example no longer repeats the Panel skill's imports and data setup. Both pairs
  load together on the dashboard and plot-embedding rows.
- **`deslop` catalogue moved to `deslop/patterns.md`**, flat beside its SKILL.md like every
  other reference, instead of a `references/` subfolder.
- **`deslop` catches what the Deslopping AI prose post covers** — the catalogue adds passive
  voice that hides the actor and tables where a sentence would do, and the Report step suggests
  reading the result aloud or getting a second reviewer.
- **Data-story routing row** now loads `hvplot/SKILL.md` with its reference, and the
  `holoviews` Skill Map entry no longer names its reference.
- **`cleanup` keeps single-use constants whose name earns it** — the skill used to say
  "keep it inline" with exceptions as an afterthought, which agents read as inline
  everything. It now lists when a single-use name helps (a number's meaning, an outside limit,
  a setting meant to be changed, a long or computed value) and inlines only a name that
  restates where it's used. `cleanup_scan.py` already flagged only that case; its message now
  points tunables at `# cleanup: ignore`. The skill also suggests import-linter contracts for
  layering rules.
- **Eval backend switched from GitHub Copilot to Kilo Code** — the evaluation pipeline now
  drives the Kilo Code CLI (`@kilocode/cli`) on the free `kilo/kilo-auto/free` tier, with
  `eval-multi` comparing it against the paid `kilo/kilo-auto/frontier` tier. Configure a
  `KILO_API_KEY` repository secret for CI; runs fall back to the anonymous, rate-limited
  free tier if it's missing or the account can't access it.
- **CI eval is split into `eval` and `publish` jobs** — the job that runs generated code is
  read-only; a separate job on a fresh runner holds the write token. Kilo's deny rules are
  now passed via `KILO_CONFIG_CONTENT` so project `AGENTS.md` still loads, and the anonymous
  retry only triggers on a "model not found" error.
- **CI eval runs are sandboxed and can't leak credentials** — generated code runs in a
  separate, credential-free process, the Kilo agent's tool access is locked down (including
  against a checked-out project config overriding that policy), and `scripts/`/`pixi.toml`
  are restored from the git-committed content before any later step that holds a fresh
  secret, so generated code can't tamper with what those steps load. A crafted query ID can
  no longer write outside the eval results directory, and a job timeout plus a cap on the
  per-query timeout bound a run to the eval content defined in `eval_queries.yaml`.
- **`cleanup` reviews against the whole repo, not just the diff** — the Review section now opens
  with a five-question checklist (existing helpers, true comments, failable `try` bodies,
  single-use constants and helpers, root cause vs. symptom), deletes before it fixes, and covers
  `# noqa` as a review question and PR scope. New **Reuse and Duplication** and **Errors and
  Guards** sections cover rewritten helpers, knowledge defined in two places, inline single-use
  values, blind excepts, failures returned as `None`, and `ImportError` guards on required
  dependencies. Imports now distinguish standard-library and required imports (always at the top)
  from optional ones and circular-import breaks, and every Code Style bullet carries its reason.
  Comments moved to their own section, with checks that docstrings don't repeat the name and that
  comments are still true, plus how to point the deslop scanner at `.py` files. From "Deslop AI
  Slop Part 2: Code".
- **`testing` asks for tests written from expected behavior** — not from what the new code does —
  and rules out editing an expected value just to make a test pass.
- **The prose skills reference one copy of each rule instead of restating it** — `deslop` gains
  a Before drafting section (a voice sample, the reader, the HoloViz voice) that `pr-description`,
  `documentation` and the blog post reference link to. The blog post drops structure rules and a
  review loop that duplicated deslop's patterns and workflow, `pr-description` points at
  `cleanup` for comments, and its "Added documentation" checklist line no longer reads as "remove
  it". The Loading Table gains a "Write, change or refactor code" row and merges "Review a PR or
  refactor code" with "Full PR review", which loaded every sub-skill.
- **`deslop` pattern catalogue covers every scanner rule** — 26 rules the scanner reported but
  `references/patterns.md` never described, including `justification-tail`, `antithesis`,
  `vague-quantifier`, `hype`, `fragment-run` and the bold-label rules, now have entries.
  `ai-vocab-soft` is explained alongside `ai-vocab`.
- **`creating-custom-holoviz-skills` documents CalVer** — the Versioning section still described
  the semver patch/minor scheme that `bump_skill_version.py` replaced; it now matches the hook.
- **Ruff selects `BLE001`** (blind `except Exception`), and the repo's own scripts now catch what
  their code can raise. Two of these were hiding real failures:
  `aggregate_metrics.py` read a corrupt `runs.json` or `history_summary.json` as empty and then
  wrote it back, wiping the eval history, and `holoviz-skills install` reported a tool as "not
  detected" when checking its config directory raised. Both now surface the error.
- **`eval.py` reuses `aggregate_metrics.git_value`** instead of its own copy, and imports its
  sibling scripts at the top of the file.
- **Panel skills target `panel.ui` instead of `panel_material_ui`.** Code references components directly as `pn.ui.X` with no separate import or `ui` alias. `using-material-ui.md`, `migrating-to-material-ui.md`, and `converting-designs-to-material-ui.md` are renamed to `using-panel-ui.md`, `migrating-to-panel-ui.md`, and `converting-designs-to-panel-ui.md`. Plain layouts now use `pn.ui.Column`/`pn.ui.Row` too, except directly around tile/geo plots, reversing the earlier native `pn.Column`/`pn.Row` recommendation. `using-panel-ui.md` and `migrating-to-panel-ui.md` state the Panel 1.10 requirement up front, and the migration guide and both routers point to the `panel migrate` codemod as the first step.

### Removed

- **`scripts/migrate_to_calver.py`** — the one-off migration has run, and its docstring asked
  for it to be deleted afterwards.

### Fixed

- **Panel skill accuracy pass against Panel 1.11** — corrected claims that had drifted behind
  `panel.ui`: button groups do take `variant`, `pn.ui.Modal`/`pn.ui.HoloViews` exist, Badge,
  Tooltip, Skeleton and Transition are child wrappers, `alert_type` is silently ignored by
  `pn.ui.Alert` (migrate to `severity`), Google Fonts load through `css_files`, and a
  `pn.ui.Page` restyles Bokeh text (plot fonts now go through a document theme). Fixed snippets
  that failed: `model.on` with a space-separated string, `send_event` with a plain payload,
  the ESM lifecycle hooks, the mixed-type DynamicMap empty state, `pn.state.theme`, the eager
  init `asyncio` call and the stale `panel_material_ui` `BASE_TEMPLATE` import. The
  `super()` ordering rule now covers any `self.param` reference, and the examples follow the
  skill's own `pn.ui` layout, font and default rules.
- **`layout_lint.py` sees shadow DOM** — it only walked light DOM, so on a Panel app it
  checked a small fraction of elements and reported low-contrast text and tiny buttons as
  clean. The `.pn-loading` wait in the scripts and docs now uses a Playwright locator for the
  same reason, and translucent colours are composited before scoring contrast.
- **`preflight.py`** no longer flags `MISSING_HOLD` when every caller already holds (the shipped
  examples tripped it), catches `pn.bind` of a layout-returning function, `Selector(default=None)`
  radio defaults and more list/dict mutators, and only checks `throttled` in served modules.
  `DICT_SELECTOR_OBJECTS` is retired since its bug no longer reproduces. Both script test
  files are now real pytest suites, run by `pixi run test-panel-scripts`.
- **`zensical.toml` nav** adds the `deslop` section that `build_stubs.py` produces but the
  committed nav was missing.
- **`build_plugin.py` skips dot directories at any depth** — it only checked each entry's own
  name, so a `.kilo/` worktree, and even the files inside `.git/` or `.pixi/`, got packaged. A
  stale Kilo worktree with a copy of every skill made the plugin upload fail on duplicate skill
  names.

## Version 2026.08.13

### Added

- **Wrapping React Apps** reference (`panel/wrapping-react-apps.md`) — serving an existing
  React/JSX UI as the whole Panel app rather than rebuilding it in pmui: the shell/app class
  split, `model.useState` as the only transport, `Child` + `model.get_child` for embedding Panel
  components in JSX, request/response param pairs, the shadow-DOM CSS rules that follow from
  `use_shadow_dom=True`, the `_importmap` query-string trap that silently pulls in a second React,
  and the `--dev`-vs-production bundle asymmetry that makes a stale `_bundle` ship unnoticed.
  Cross-linked from `building-custom-components.md` and `converting-designs-to-material-ui.md`,
  which now states up front that it assumes a rebuild.
- **Scripts are published in the docs** — `build_stubs.py` now discovers `.py` files in a skill's
  `scripts/` directory the same way it already discovered `examples/`, grouping them under a
  "Scripts" nav node. `test_*.py` and `_`-prefixed files are skipped, and scripts get no
  screenshot pass since they're CLI tools rather than apps.
- **`preflight.py` and `layout_lint.py` are named in `panel/SKILL.md`** — previously they appeared
  only in `iterating-on-panel-apps.md`, which loads on demand, so the common "build me an app"
  path never learned the cheapest quality gate existed. Serving Workflow now gives both commands,
  the exit-code contract, and the skill-relative path-resolution caveat.
- **Docs-integrity warnings in `build_stubs.py`** — four checks that report `file:line` against
  the source, not the generated page: brackets Markdown would read as an unresolved shortcut
  reference (`are: [...]`, `objects[0]` outside a code span); relative `.md` link targets that
  don't exist, which `rewrite_internal_links` otherwise passes through silently; `.md` filenames
  cited from `scripts/` and `examples/` Python that no longer resolve — the class a rename misses,
  because the pointer lives in a docstring or in a printed violation message rather than in link
  syntax; and colliding page names, since references, examples and scripts all flatten into one
  docs directory. Anchors are deliberately not validated: a slug algorithm out of step with the
  renderer reports every heading containing an identifier (`from_param`, `_rename`) as broken, and
  a noisy check gets ignored.

### Changed

- **`panel/troubleshooting.md` → `panel/troubleshooting-panel-apps.md`** — the only reference in
  the skill with a bare-noun filename, while its H1 and every inbound link label already said
  "Troubleshooting Panel Apps". Now pairs visibly with its sibling `reviewing-panel-apps.md`. All
  17 inbound references updated across five references, both index files, and the doc anchors
  emitted in `scripts/preflight.py` violation messages. Docs URL changes accordingly.
- **Changelog section headings are `## Version X.Y.Z`** — matching the form this file's own
  comment documents and `build.yml` greps for. They had drifted to `## vX.Y.Z`, which matched
  neither, so release-note extraction produced an empty `RELEASE_BODY.md` and every draft release
  was published with no notes.

### Fixed

- **`twine check` rejected a valid wheel** — Hatchling emits core metadata 2.5 by default and
  twine only learned to validate it in 7.0.0, so an older twine failed with
  `InvalidDistribution: '2.5' is not a valid metadata version` on a wheel that was fine. There were
  two stale copies of twine: the `pypa/gh-action-pypi-publish` pin, which bundles its own twine in
  a container image and was on v1.14.0 (twine 6), now bumped to v1.14.2 (the first release carrying
  twine 7); and the build environment, which had no twine at all, now pinning `twine >=7` behind a
  `check-pip` task. `build.yml` runs that task right after `build-pip`, so metadata problems
  surface in the build job on every push rather than in `pip_publish`, which only runs on a tag and
  after the waiting room. Pinning the floor rather than capping hatchling, since capping only
  defers the same break — it already happened at metadata 2.3 and 2.4.
- **Unresolved link reference in `holoviews/SKILL.md`** — a `[...]` inside a plain-quoted error
  message parsed as a shortcut reference link and warned on every docs build. The quoted
  `.opts()` error strings are now code spans, consistent with the `ValueError` on the same line.
- **Category-index links for a skill with examples but no references** — `generate_index_md`
  gated on `child.references` alone while the nav and page writer gated on
  `references or examples`, so such a skill would have been linked at `{slug}.md` while its page
  was written to `{slug}/index.md`. All three conditions now agree.
- **`layout_lint.py` cited a reference that was never written** — its docstring handed the
  taste-level half of visual review off to `designing-visual-quality.md`, which exists nowhere in
  the repo. The boundary it draws is real — the tool checks thresholds, not hierarchy or
  whitespace rhythm — so the clause now points at the screenshot step in
  `iterating-on-panel-apps.md`, reinforcing the preflight → logs → layout lint → screenshot ladder
  instead of at a missing file.

## Version 2026.08.06

### Added

- **`TypeError: unexpected keyword argument` (pmui params aren't universal)** — new
  `panel/troubleshooting.md` entry, keyed on the traceback text because `param` raises from
  `_setup_params` and every frame is `parameterized.py`, naming no pmui code. Tables the params
  that actually trip this — `RadioButtonGroup`/`CheckButtonGroup` `variant`, `CheckBoxGroup`
  `orientation`/`size`, `Container`/`Switch`/`FloatSlider` `variant`, `Tabs(variant=…)` (it is on
  `TabMenu`), `Paper(color=…)`, `Column(spacing=…)`, `Grid(ncols=…)` — plus the note that a wrong
  *value* raises `ValueError` from the `Selector` instead. Every row verified against pmui 0.12.0.
- **Verifying with panel-live-server** section in `iterating-on-panel-apps.md` — the `evaluate` /
  `screenshot` / `show` MCP tools, and which job each is for: `evaluate` for facts about objects,
  `screenshot(code=…)` for private self-checks while iterating, `show` as the one-time handoff to
  the user. Scoped explicitly to **snippets, not files** — all three take a `code` string with no
  path parameter, so they do not replace `panel serve` for an app being edited on disk.

- **Tile plot renders blank inside a pmui layout** — new `panel/troubleshooting.md` entry with a
  yes/no reproducer. The first paint lands with a zero frame dimension, Bokeh's tile aspect
  enforcement writes `±Infinity`/`NaN` into both ranges and their reset values, and no later
  layout pass or resize repairs it.
- `holoviz-skills.plugin` — an all-categories Claude Desktop / Cowork plugin, built alongside
  the per-category ones by `pixi run build-plugin`. Its version comes from the latest git tag,
  since it spans every skill and so has no single `SKILL.md` to read `metadata.version` from.
- **Preflight lint** (`panel/scripts/preflight.py`) — stdlib-only AST checks for the mechanical
  anti-patterns already documented in `reviewing-panel-apps.md` and `troubleshooting.md`:
  flicker-causing `@param.depends` returns, `watch=True` methods that return a value,
  `from_param` before `super().__init__()`, ungrouped writes that want `pn.io.hold()`, in-place
  param mutation, `Radio*Group` `None` defaults, and sliders without `throttled`. Runs before
  the first `panel serve`, so most bugs are caught without a server or a screenshot.
- **Layout lint** (`panel/scripts/layout_lint.py`) — headless-browser DOM/CSSOM checks at three
  viewport widths for horizontal overflow, sub-44px touch targets, WCAG text contrast, element
  overlap, misaligned sibling left edges, and font-size sprawl. Geometry and contrast are
  numbers rather than judgment calls, so this replaces most of what a screenshot was needed for.
- Check suites for both linters (`test_preflight.py`, `test_layout_lint.py`), built from the
  docs' own WRONG/CORRECT pairs — a rule that doesn't fire on its documented WRONG example, or
  fires on its CORRECT one, is a bug in the rule.
- **URL State Sync** section in `designing-panel-architecture.md` — `pn.state.location.sync()`,
  with the `if pn.state.location:` guard, the changed-parameters-only URL behavior, the
  JSON-encoding limit on synced values, and numeric-looking `Selector` options misresolving
  on load.
- **Notifications** section in `using-material-ui.md` — `pn.state.notifications.*`, plus the
  threading gotcha where calling it from a worker thread under `nthreads` can silently abandon
  the rest of that callback with no error surfaced.
- `MockSource` latency/failure knobs in `iterating-on-panel-apps.md`, so the loading spinner and
  the error/`Alert` path can be rehearsed from the command line without touching app code.

### Changed

- **`RadioButtonGroup`/`CheckButtonGroup` no longer documented with `variant="outlined"`.** They
  are MUI `ToggleButtonGroup`s and have no `variant` param at all, so the sidebar-styling
  recommendation in `using-material-ui.md` raised `TypeError` as written. Replaced with `color` /
  `size` / `orientation` and an `sx` rule for borders. The `button_style` fallback is worse, not
  better: these two are the only pmui components carrying that legacy alias with no real `variant`
  behind it, so the value is accepted and then dropped before reaching the browser — no error, no
  effect. `migrating-to-material-ui.md` also now warns that its `button_style=` → `variant=` rename
  row is not mechanical.
- **Deduplicated the layout guidance in `using-material-ui.md`**, which had two sections both
  titled "Layouts" — an ambiguous `#layouts` anchor, and the structural reason `Grid`/`Column`
  advice was written twice. Merged into one, and the `ncols`/`spacing`/`xs` negations now live only
  in the troubleshooting table, with the positive form (`size=` breakpoints, gaps via `sx`) in the
  reference.
- **Skill versions are now CalVer (`YYYY.MM.DD`), not semver.** `metadata.version` records the
  date a skill last changed. `scripts/bump_skill_version.py` stamps today's date instead of
  patch-bumping, so a second edit on the same day is a no-op, and the release tag format moves
  to `vYYYY.MM.DD` (`.github/workflows/build.yml` tag globs updated to match). A date cannot
  express severity, so the previous convention of a manual minor bump for a reversed
  recommendation is gone — record the *why* here instead. `scripts/migrate_to_calver.py` is a
  one-off that dates each existing skill from its last commit; delete it once it has run.
- **Prefer native `pn.Column`/`pn.Row` over the `pmui` equivalents.** They add no Material
  styling beyond `sx`, and the pmui ones are ESM/React components whose children can paint
  before the layout has sized them — which corrupts tile/geo plots irrecoverably (see the new
  `troubleshooting.md` entry). `using-material-ui.md`, `migrating-to-material-ui.md`, and the
  example apps were updated to match; keep `pmui.Column`/`Row` where `sx` styling is needed,
  and keep pmui for the layouts that carry real styling (`Grid`, `Container`, `Paper`, `Card`,
  `Tabs`, `Accordion`, `Page`).
- The Panel development loop now runs preflight before the first serve and layout lint once the
  logs are clean, with screenshots reserved for what neither can reveal — hierarchy, whitespace
  rhythm, and whether the page reads as an untouched template.

### Fixed

- **`Select` is not an empty-state fix for the first-option bug — it has the same defect.**
  `troubleshooting.md` previously advised "use `Select` for an empty state" while
  `using-material-ui.md` documented `Select` coercing `value=None` to the first option. The latter
  is correct: `Select`, `RadioButtonGroup` and `RadioBoxGroup` all coerce a `default=None`
  `Selector` to its first option and display it as chosen, so the widget shows a selection the user
  never made and clicking it fires no event. The two entries are now one, renamed to cover every
  affected widget, with `pmui.AutocompleteInput` given as the only single-select that stays `None`
  and multi-selects noted as unaffected (they start `[]`). Inbound links updated in
  `reviewing-panel-apps.md` and in the user-facing URL emitted by `scripts/preflight.py`.

## Version 0.1.0

### Added

- **Decluttering Plots** reference (`holoviews/decluttering-plots.md`) — stripping Bokeh chart
  junk with `.opts()`: hiding the toolbar, disabling wheel-zoom via `default_tools`/`active_tools`,
  one-axis gridlines, sharing/hiding axes across stacked plots, legend placement, nested
  categorical axes, and why these opts belong on the top-level overlay/layout.
- **Composing Exploratory Plots** and **Distilling Explanatory Plots** references for hvPlot —
  layered marks and faceting for comparison; and one-message charts for an audience.
- **Data Storytelling** reference for Panel, plus a new `examples/graphic_story.py` and its
  screenshot — assembling explanatory charts into a scrollable editorial article.
- **Session Defaults** section in the HoloViews skill (`hv.opts.defaults`), and a **Defaults**
  section in the Panel skill (`pn.extension(sizing_mode=...)`, class param defaults, checking the
  library default first). Both are cross-linked, including why hvPlot's `responsive`/`height`
  can never be defaulted.
- **Lookup** sections in the param, hvPlot, HoloViews, and Panel skills, giving the docs-URL
  patterns and site-search entry points up front.
- **Skill Map** table in `contributing-to-holoviz/SKILL.md`, and **Contents** sections in both
  routing skills.
- Lint job in CI.
- Tabulator tip: carry `row_content` detail data in a `hidden_columns` column instead of a
  closure, with the serialization tradeoff spelled out.

### Changed

- Routing tables in both category skills now use paths relative to the category directory
  rather than repeating the full prefix on every row.
- Skill titles dropped the "Using " prefix (`Using Param` → `Param`), and the docs nav nests each
  skill's references beneath it.
- All skill `metadata.version` values normalized to `0.1.0`.
- Both routing skills marked `user-invocable: false`.
- Codex install path is now `.agents/skills/` (was `.codex/skills/`).
- `pn.io.hold()` guidance consolidated into the Panel skill's Performance section; the duplicate
  copy in `reviewing-panel-apps.md` was removed and the remaining references point at one place.
- Toolbar/tool-stripping guidance consolidated into the new Decluttering Plots reference; the
  hvPlot skill and `plotting-in-panel.md` now link to it instead of restating it.
- Serving guidance now prefers `panel serve app.py --dev --show` for iteration and explains that
  `python app.py` + `.show()` is a one-off preview only (it works for plain Panel too, not just
  panel-material-ui).
- Eval query ids namespaced by skill (`earthquake_plot` → `hvplot_earthquake_plot`).
- `scripts/README.md` and `eval_queries.yaml` now state plainly that `expected_output` and
  `category` are not read or enforced by `eval.py`, and that only the hvPlot skill has eval
  coverage so far.
- `build_stubs.py` and `toggle_skills.py` skip build-output and agent-config directories, with
  a comment explaining why `holoviz_skills/` in particular would otherwise duplicate a docs
  category.
- `AGENTS.md` points at `contributing-to-holoviz` for maintenance/PR/review work on this repo
  and at `creating-custom-holoviz-skills` for adding a skill.

### Fixed

Corrections found by executing every code block and prose claim against param 2.4.1,
hvPlot 0.12.2, HoloViews 1.22.1, GeoViews 1.15.1, and datashader 0.19.1:

- **param — `.param.update()` as a context manager does not batch.** It is a *scoped override*
  that restores the original values on exit (firing watchers a second time). The keyword form
  `obj.param.update(**kwargs)` is what batches, firing one watcher call with two events; the
  callback must therefore be written `def cb(*events)`. Added `pn.io.hold()` as the distinct
  Document-level layer for suppressing UI flicker.
- **param — `name`.** Param does not reject a `name` parameter; it is `constant`, so it is
  settable only in the constructor and later assignment raises
  `TypeError: Constant parameter 'name' cannot be modified`. Also documented the loss of the
  auto-generated unique instance name, and added a rule against `UPPERCASE_SNAKE_CASE` param names.
- **param — `default_factory` / `instantiate`.** `param.List` and `param.Dict` already default to
  `instantiate=True`, so `param.List(default=[])` is *not* shared between instances; the sharing
  hazard is specific to `param.Parameter(default=[])` and other `instantiate=False` types.
- **hvPlot — `tiles=` names depend on `geo=`.** `geo=False` resolves against HoloViews' 10 tile
  sources and `geo=True` against GeoViews' 32, and the sets are not nested: `"EsriStreet"` works
  only *without* `geo=True`. Documented the 9 names portable across both modes, the GeoViews-only
  additions, and how to enumerate the live set.
- **hvPlot — `coastline=True` requires geoviews**, which was previously stated only for
  `geo=True` even though `coastline` appears in three examples. `tiles=` alone does not.
- **hvPlot — `barh` without `set_index`** plots the numeric index (y-axis labelled `index`),
  rather than rendering NaN; and a list of hex colours passed via `color=` does not error — it
  silently applies only the first entry to every bar.
- **hvPlot — `active_tools=[...]`** replaced the non-existent `active_scroll=`; `show_frame` is a
  `.opts()` plot option, not a bare hvPlot kwarg; and the `index.hour` heatmap example moved to
  `index.year` × `index.month`, since daily data has a single hour value and collapsed the axis.
- **HoloViews — `link_selections` and DynamicMap.** The blanket "does NOT work" was wrong:
  there is an explicit `DynamicMap` branch that links when `dmap.type` is an `Element` subclass
  (plus `dynamic_mul` and `dynamic_operation` cases). The real hazard is that anything it cannot
  recurse into is returned *unlinked* with only a `param.warning` — no exception to catch.
- **HoloViews — `link_selections` runtime dependencies.** Removed the unfounded `pyarrow`
  requirement (the selection machinery never references it). Lasso needs `spatialpandas` **or**
  `shapely`; the lasso tool appears in the toolbar regardless, so the `ImportError` only surfaces
  when a lasso is drawn.
- **HoloViews — misplaced-option error text** corrected to
  `Unexpected option 'X' for Y type across all extensions.`, and the useful "Similar options…"
  tail it is followed by.
- **Panel — `pn.state.served` is always `False` inside `__panel__`**, because it inspects its
  immediate caller's module and Panel is the caller. The `if pn.state.served:` guard silently
  yielded the fallback layout with no header/sidebar; the `Page` is now built once in `__init__`
  and returned unconditionally, across the Panel skill, `using-material-ui.md`,
  `plotting-in-panel.md`, and the examples.
- **Panel — `super().__init__()` ordering** now also covers narrowing a `Selector`'s `.objects`
  (must come after `super()`, or the shared class parameter is mutated for every instance) and the
  collision when a `from_param` widget is also what an `on_init=True` watcher swaps in.
- Panel — inline `Markdown`/`HTML` labels beside an `HSpacer` collapse to near-zero width under
  `sizing_mode="stretch_width"`; pin them like the icon widgets.
- Stray double period in `AGENTS.md`, and a broken anchor in `using-material-ui.md`.
