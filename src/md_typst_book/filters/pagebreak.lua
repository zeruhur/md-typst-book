-- pagebreak.lua: manual page control. Runs first, before images.lua and the
-- theme filters, so a theme filter sees the content of a keep block as
-- ordinary blocks.
--
--   {{< pagebreak >}}      on a line of its own -> page break
--   \newpage or \pagebreak on a line of its own -> page break
--   ::: {.keep}            keep the enclosed content on one page
--   ...
--   :::
--
-- `{{< pagebreak >}}` is Quarto's own shortcode, so a source shared with a
-- Quarto site keeps working there. `---` is left to the theme (pandoc
-- writes it as #horizontalrule).
-- Do not put a full-page element inside a keep block: Typst does not
-- allow page breaks inside a container.
-- Other output formats are left unchanged.

local function is_shortcode(elem)
  return pandoc.utils.stringify(elem):match('^%s*{{<%s*pagebreak%s*>}}%s*$') ~= nil
end

local PAGEBREAK = '#pagebreak(weak: true)'

function Para(elem)
  if FORMAT:match 'typst' and is_shortcode(elem) then
    return pandoc.RawBlock('typst', PAGEBREAK)
  end
end

Plain = Para

function RawBlock(elem)
  if FORMAT:match 'typst' and (elem.format == 'latex' or elem.format == 'tex')
      and elem.text:match('^%s*\\(%a+)%s*$') then
    local cmd = elem.text:match('^%s*\\(%a+)%s*$')
    if cmd == 'newpage' or cmd == 'pagebreak' or cmd == 'clearpage' then
      return pandoc.RawBlock('typst', PAGEBREAK)
    end
  end
end

function Div(elem)
  if FORMAT:match 'typst' and elem.classes:includes('keep') then
    local out = { pandoc.RawBlock('typst', '#block(breakable: false)[') }
    for _, b in ipairs(elem.content) do table.insert(out, b) end
    table.insert(out, pandoc.RawBlock('typst', ']'))
    return out
  end
end
