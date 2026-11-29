# Data Storytelling

Assemble explanatory charts into a scrollable, editorial article — masthead, narrow reading
column, prose interleaved with charts, each captioned by its takeaway. The charts themselves
follow [Distilling Explanatory Plots](../hvplot/distilling-explanatory-plots.md); this is the
Panel shell around them. Complete piece: `examples/graphic_story.py`.

## Contents

- [Reading column](#reading-column)
- [Prose-then-chart rhythm](#prose-then-chart-rhythm)
- [One visual family](#one-visual-family)
- [Assume no interaction](#assume-no-interaction)
- [Gotchas](#gotchas)

## Reading column

Clamp the body to a readable width instead of letting it stretch: wrap the article in
`pn.ui.Container(width_option="md")` inside a `pn.ui.Page`. Section/masthead name goes in
`Page.title`, the story's headline in the body as `pn.ui.Typography(variant="h3")`, the dek as a
`subtitle1` in `text.secondary`. An editorial serif (`theme_config` `typography.fontFamily`)
sells the article feel.

## Prose-then-chart rhythm

Build one `pn.ui.Column` alternating a short paragraph and the chart it sets up, so the reader
meets the point before the picture. Charts go in `pn.ui.HoloViews` (the classic pane, generating
Material widgets for any DynamicMap key dimensions) and auto-theme under the Page.

## One visual family

Route every chart through one shared `style()` helper and one small palette — consistency is
what makes a stack of charts feel authored rather than piled up.

## Assume no interaction

A story is read, not operated: keep the explanatory rule that the static view carries the
message (`toolbar=None`, direct labels, annotations in place). No widgets, no sidebar.

## Gotchas

- `pn.ui.Typography` is a Markdown pane, so body prose with inline `**bold**`/`` `code` `` can use
  it too; give it `variant="body1"` and the reading size in `sx` (rem).
- Chart titles and axes take the article's `theme_config` typeface automatically: the Page
  restyles Bokeh text in the browser, overriding `fontsize` opts, font `hooks` and any theme on
  `hv.renderer("bokeh")`. Leave fonts out of `style()`; if charts must use a different face, set
  a document theme ([Plot Fonts](theming-panel-ui.md#plot-fonts-the-page-restyles-bokeh-text)).
- `Page.main` needs a list: `main=[container]`, not `main=container`. No sidebar for an article.
- The masthead AppBar defaults to blue; set `palette.primary.main` (e.g. a dark ink) so it reads
  as a masthead rather than an app header.
