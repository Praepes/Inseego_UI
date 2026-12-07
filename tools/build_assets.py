"""Build the local font atlas and five simulated UI previews; never uses ADB."""
import argparse
import base64
import gzip
import json
import math
from pathlib import Path
import string
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.host-libs'))
from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', default=str(ROOT / '.cache' / 'fonts' / 'NotoSansSC.ttf'))
    args = parser.parse_args()
    if not Path(args.font).is_file():
        raise SystemExit('Font not found. Run: python tools/fetch_font.py')
    source = (ROOT / 'src' / 'demo.py').read_text(encoding='utf-8')
    chars = set(string.printable[:95] + ''.join(c for c in source if ord(c) > 127))
    extra = ROOT / 'assets' / 'extra_chars.txt'
    if extra.exists():
        chars.update(c for c in extra.read_text(encoding='utf-8') if c.isprintable())
    result = {}
    for size in (11, 12, 14, 16, 20, 48):
        font = ImageFont.truetype(args.font, size)
        try:
            axes = font.get_variation_axes()
            font.set_variation_by_axes([
                400 if axis['name'] == b'Weight' else axis['default'] for axis in axes
            ])
        except OSError:
            pass  # User-supplied static fonts have no variation axes.
        glyphs = {}
        for char in sorted(chars):
            advance = math.ceil(font.getlength(char))
            width, height = advance + 2, size + 9
            image = Image.new('L', (width, height))
            ImageDraw.Draw(image).text((0, 0), char, font=font, fill=255)
            glyphs[char] = [width, height, advance, base64.b64encode(image.tobytes()).decode()]
        result[str(size)] = glyphs
    (ROOT / 'assets' / 'fonts.json.gz').write_bytes(
        gzip.compress(json.dumps(result, ensure_ascii=False).encode(), mtime=0))
    sys.path.insert(0, str(ROOT / 'src'))
    import demo
    sys.argv = ['demo.py', '--preview']
    demo.main()
    print('Font atlas: assets/fonts.json.gz')
    print('Five simulated previews: artifacts/previews/preview-0.png .. preview-4.png')


if __name__ == '__main__':
    main()
