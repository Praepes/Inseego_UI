"""Convert a capture.py RGB888 file to a 320x240 PNG on the host."""
from pathlib import Path
import sys
from PIL import Image

source = Path(sys.argv[1])
data = source.read_bytes()
if len(data) != 320 * 240 * 3:
    raise SystemExit('Expected exactly 230400 RGB888 bytes')
destination = source.with_suffix('.png')
Image.frombytes('RGB', (320, 240), data).save(destination)
print(destination)
