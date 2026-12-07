"""Download the pinned OFL font used to build this project's public atlas."""
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = json.loads((ROOT / 'assets' / 'font-source.json').read_text(encoding='utf-8'))
    target = ROOT / '.cache' / 'fonts' / 'NotoSansSC.ttf'
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == source['sha256']:
        print('Pinned font is already cached.')
        return
    with urllib.request.urlopen(source['url'], timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != source['sha256']:
        raise SystemExit('Font SHA256 mismatch; download discarded.')
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(data)
    temporary.replace(target)
    print('Font cached:', target)


if __name__ == '__main__':
    main()
