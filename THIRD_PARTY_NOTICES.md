# Third-party resources

## Noto Sans SC

`assets/fonts.json.gz` is a raster glyph atlas generated from Noto Sans SC.
The font source and atlas are distributed under the SIL Open Font License 1.1.

Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.

- License and copyright notice: [assets/FONT_LICENSE.txt](assets/FONT_LICENSE.txt)
- Pinned upstream revision and SHA-256: [assets/font-source.json](assets/font-source.json)
- Font source: [Google Fonts / Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc)
- Fetch the pinned font with `python tools/fetch_font.py`.

The original TTF is cached locally in `.cache/fonts/`. Public example images
are generated with the same font using simulated UI data.

## Runtime dependencies

The device program uses Python's standard library. Pillow is a host-side build
dependency installed separately through `requirements-dev.txt`.
