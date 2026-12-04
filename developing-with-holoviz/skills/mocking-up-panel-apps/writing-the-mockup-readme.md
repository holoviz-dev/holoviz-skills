# Writing the Mockup README

The README is what a stakeholder reads first and what you build from later.
It says what the app is for, maps every screen to the components and data it
needs, records the decisions the screens follow, and lists what is still open.

## Contents

- [Template](#template)
- [Section notes](#section-notes)
- [Checklist before sharing](#checklist-before-sharing)

## Template

```markdown
# <App>: mockups

Static mockups of <the app, who it is for and what they use it to answer>.
Open `index.html` for all screens, or `contact-sheet.png` for all of them on
one page. Every page has a light/dark toggle and a "Primitives" toggle that
labels the panel.ui component or hvPlot/HoloViews plot each element would be
built with. `shots/` has a light, a dark and an annotated PNG of each screen,
at 1440 × 900 for desktop and 390 × 844 (2x) for phone. `ref/` has today's app.

Regenerate with `python render.py && python capture.py && python sheet.py`
from `src/`.

**Data.** <Each dataset: where it comes from, rows and columns, and which
numbers on the screens are counted from it.>

## Screens

**01 <Name>.** <The state shown and what to look at, in a few sentences.>
Components: <Page slots and pn.ui classes>. Plots: <hvPlot calls>. Data:
<columns and filters it reads>. Custom: <anything labelled custom, or none>.

**02 <Name>.** ...

## Decisions

- **<Decision>.** <What and why, and who agreed it if anyone did.>

## Compared with today

| Today (`ref/`) | Proposed |
|---|---|
| <what is wrong in the ref shot> | <what the mockups do instead> |

## Open questions

- **<Topic>.** <The question, and the option these mockups took.>
```

Drop "Compared with today" for a new app. Add a "Layout options" section
when screens compare alternatives (`02a`, `02b`): what each trades off, and
which you recommend.

## Section notes

- **Data.** Say where each number comes from precisely enough that someone
  can recount it. If you used a sample, say how it was drawn.
- **Screens.** One paragraph each, in screen order, starting with the bold
  number and name from the file name, then the Components, Plots, Data and
  Custom lines. Those lines are the build plan: anyone implementing the screen
  should not need the annotated shot to know what to use.
- **Decisions.** The choices a reader might question: why filters sit in the
  sidebar, why the table is paged, why the phone layout drops a chart. Keep
  proposals that still need a yes separate from what is agreed.
- **Open questions.** Only questions that need an answer before building, each
  with the default the mockups took.
- **Voice.** Plain and specific. Name the column, the component and the number;
  skip "seamless", "intuitive" and "modern".

## Checklist before sharing

- [ ] Every number on a screen is counted from the app's data, and the Data
  paragraph says where it comes from.
- [ ] Every drawn component exists in `panel.ui` (or Panel) with the drawn
  state, or is labelled `custom`.
- [ ] Every meaningful element has a Primitives label, and labels don't cover
  each other in the annotated shots.
- [ ] No hex colours in `pages.py`; the primary comes from the app's
  `theme_config`.
- [ ] Light, dark and annotated shots exist for every screen, at 1440 × 900 for
  desktop and 390 × 844 for phone, and you have looked at each one.
- [ ] Nothing overflows or clips at either width, in either theme.
- [ ] Empty, no-match and error states have their own screens if the app can
  reach them.
- [ ] `index.html` lists every screen with its Primitives link, and
  `contact-sheet.png` is current.
- [ ] Each screen's paragraph lists its components, plots, data and custom
  pieces.
- [ ] The app's own code is unchanged.
