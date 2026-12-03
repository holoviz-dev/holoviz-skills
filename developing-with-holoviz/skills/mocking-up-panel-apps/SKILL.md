---
name: mocking-up-panel-apps
description: Mock up a Panel or panel.ui app before or while building it, as static HTML screens with light and dark captures, a Primitives overlay naming the panel.ui component or hvPlot/HoloViews plot each element would be built with, a contact sheet and a README that maps each screen to its components and data. Use when asked to mock up, wireframe or sketch a dashboard or app screen, show stakeholders what an app will look like, or compare layout options.
metadata:
  version: "2026.12.03"
  author: holoviz
---

# Mocking Up Panel Apps

A mockup shows what a Panel app will look like before you build it, and
doubles as its build plan: every element is labelled with the `panel.ui`
component or hvPlot/HoloViews plot it would be built with. Use one to agree
on a design with stakeholders, to compare two layouts side by side, or to plan
a rework of an existing app without touching its code.

## References

- [Building the Mockup Kit](building-the-mockup-kit.md): the kit in `assets/kit/` file by file, the `pn.ui.Page` shell, page conventions (`?theme`, `?png`, `?annot`), the theme, Primitives labels, captures and `ref/` shots of an existing app.
- [Writing the Mockup README](writing-the-mockup-readme.md): the README template (each screen with its components and data, decisions, open questions) and the checklist before showing the mockups to anyone.
- [From Mockup to Panel Code](from-mockup-to-panel-code.md): turning each annotated element into `panel.ui` code, mapping screens to app state, and checking the build against the shots.
- [`examples/penguin_explorer.py`](examples/penguin_explorer.py): the kit's worked example built as a `panel.ui` app.

## Contents

- [What a mockup set is](#what-a-mockup-set-is)
- [Workflow](#workflow)
- [Rules](#rules)
- [Choosing screens](#choosing-screens)
- [Comparing layouts](#comparing-layouts)
- [Common mistakes](#common-mistakes)

## What a mockup set is

```
mockups/
  index.html             # links every screen, and its Primitives view
  01-<screen>.html ...   # one static page per screen
  shots/                 # <screen>-light.png, -dark.png, -annotated.png
  ref/                   # today's app, if there is one
  contact-sheet.png      # every light shot on one image
  README.md              # each screen with the components and data it needs
  src/                   # the generator, copied from assets/kit/ and edited
```

Every page has a light/dark toggle and a **Primitives** toggle that outlines
each element and labels what it would be built with: `pn.ui.Select`,
`pn.ui.Tabulator`, `.hvplot.barh()`, or a custom component when nothing
shipped fits. Desktop screens are captured at 1440 × 900, phone screens at
390 × 844 with a device scale of 2.

The kit ships a worked example: the Panel skill's penguin dashboard, with a
sidebar of filters, KPIs, two charts and a table, an open menu, an empty
state and the phone layout. Copy it and replace the screens.

## Workflow

1. **Start from the app's purpose and data.** Who uses it, what they need to
   answer, and which data answers it. Load the data and look at it: column
   names, row counts, nulls, the longest category name. The screens show these.
2. **If the app exists, capture it into `ref/`** at both widths with
   `python capture.py --ref <url> <name>`, and note what you want to change.
3. **Pick the screens** (see [Choosing screens](#choosing-screens)) and, for
   each element, the `panel.ui` component that will build it. Check the
   component exists and has the state you plan to draw: `hasattr(pn.ui, "X")`,
   `sorted(pn.ui.X.param)`, and the [Panel UI reference](../panel/using-panel-ui.md#lookup).
4. **Copy the kit** from `assets/kit/` to `mockups/src/`. Set `APP` and `THEME`
   in `kit_base.py` from the app's `theme_config`, and replace `pages.py`. Put
   extra styles in `src/extra.css`, which the kit loads after `base.css`.
5. **Render, capture, sheet** from `src/`:
   `python render.py && python capture.py && python sheet.py`. This needs
   Playwright with Chromium, and Pillow for the sheet.
6. **Look at every shot**: light, dark and annotated, at both widths. Fix
   overlaps, clipped text, labels covering each other and anything that only
   works in one theme.
7. **Write the README** from the template, run its checklist, and share
   `index.html` or `contact-sheet.png`.
8. **Build from it** with [From Mockup to Panel Code](from-mockup-to-panel-code.md)
   once the design is agreed.

## Rules

- **Real data, never invented statistics.** Every number on a screen is
  counted from the app's data, or from a sample of it. Made-up figures get
  quoted back in reviews as if they were true, and they hide what the real
  data looks like: long names, nulls, skew, a filter that matches nothing.
- **Real component names and states.** Draw components `panel.ui` ships, the
  way they render: a `Select` is a 40 px outlined field whose menu opens below
  it, a `MultiChoice` shows its picks as chips, a `Page` header is the primary
  colour in light mode. If you draw something no component does, label it
  `custom` rather than passing it off as built in.
- **Label Primitives honestly.** Every meaningful element gets a `P(...)` label
  with the class or call that will build it. The overlay is the build plan;
  an optimistic label hides work.
- **Colours from the theme.** Set `THEME["primary"]` from the app's
  `theme_config` (`panel.ui`'s default if it sets none) and use the CSS
  variables everywhere. A hex in a screen won't follow dark mode and gets
  copied into the app.
- **Static only.** The pages run no app logic and the app's code doesn't
  change. If a question needs real interaction to answer, build that piece in
  Panel instead.
- **Number screens in story order.** `01-…`, `02a-…`, `02b-…`, phone screens
  last, so the index, shots and contact sheet read in order.

## Choosing screens

Split by moment, not by component: the first view, the main task, a menu or
dialog open, an empty or no-match state, loading, an error, and the phone
layout. Give each state its own screen rather than stacking popovers on one.
Show the whole `Page` (header, sidebar, main) on every screen so the reader
sees it in context; at phone width, show the sidebar as the drawer the `Page`
turns it into.

## Comparing layouts

To compare options, render each as its own screen with the same data and a
letter suffix (`02a-sidebar-filters`, `02b-inline-filters`), and say in the
README what each trades off. Keep everything else identical so the difference
is the only thing a reader sees.

## Common mistakes

- Drawing the whole page by hand when only one region changes. Keep the shell
  in `kit_base.py` and change the region.
- Leaving the mockup switch in captures. The `?png` flag hides it, and
  `capture.py` sets it.
- Labelling a styled `div` as a `panel.ui` component. A card you compose from
  pieces is a `pn.ui.Card` holding those pieces; label both.
- Checking only the light theme. Dark shots expose hard-coded colours and
  low-contrast text.
- Placeholder rows such as "Item 1" and "Lorem ipsum". They hide how long the
  real values are and what the table looks like with nulls.
