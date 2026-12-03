# Pages and plates

The plate before this chapter comes from the book file (`plates`): images
stay out of the Markdown.

## Page breaks

A line with `{{< pagebreak >}}` or `\newpage` starts a new page.

{{< pagebreak >}}

## Kept blocks

::: {.keep}
### A block kept on one page

Wrap content in `::: {.keep}` and `:::` to keep it on one page. Use it for
short blocks such as a recipe or a stat block, never around content longer
than a page.

- one
- two
- three
:::

## Back matter

After the last chapter come a notes page (a Typst file, compiled with the
theme fonts) and an "Also available" page, made by a theme component from
a YAML file.
