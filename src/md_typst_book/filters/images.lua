-- images.lua: local images in the source. Runs after pagebreak.lua and
-- before the theme filters.
--
-- The source refers to an image by a path relative to the Markdown file
-- (`![](diagrams/flow.png)`), but Typst compiles in the build folder and
-- cannot read files outside it. This filter rewrites each local image to
-- `/images/<file name>` and lists the original paths, one per line, in the
-- file named by the metadata variable `image-manifest`; the build copies
-- them into the build folder. Paths are relative to the folder of the
-- first source file. URLs are left as they are (Typst cannot fetch them:
-- download the image instead).
-- Other output formats are left unchanged.

function Pandoc(doc)
  if not FORMAT:match 'typst' then return nil end
  local manifest = doc.meta['image-manifest'] and pandoc.utils.stringify(doc.meta['image-manifest'])
  local srcdir = pandoc.path.directory(PANDOC_STATE.input_files[1] or '.')
  local seen, paths = {}, {}
  doc = doc:walk {
    Image = function(img)
      if img.src:match('^%a[%w+.-]*:') then return nil end   -- URL: left as is
      local path = pandoc.path.normalize(pandoc.path.join { srcdir, img.src })
      local name = pandoc.path.filename(path)
      if seen[name] and seen[name] ~= path then
        error('images.lua: two different images named ' .. name)
      end
      if not seen[name] then
        seen[name] = path
        table.insert(paths, path)
      end
      img.src = '/images/' .. name
      return img
    end,
  }
  if manifest then
    local f = assert(io.open(manifest, 'w'))
    for _, p in ipairs(paths) do f:write(p, '\n') end
    f:close()
  end
  return doc
end
