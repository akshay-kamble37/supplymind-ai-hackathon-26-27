"""Synchronize static business labels from the canonical Next.js catalog."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'frontend/app/locales.ts'
TARGET = ROOT / 'app/static/app.js'

def catalog():
    source = SOURCE.read_text(encoding='utf-8')
    marker = 'export const businessLabels:Record<string,Record<string,string>>='
    decoder = json.JSONDecoder()
    tail = source.split(marker, 1)[1].lstrip()
    result, end = decoder.raw_decode(tail)
    for match in re.finditer(r'Object\.assign\(businessLabels,\s*', tail[end:]):
        extra, _ = decoder.raw_decode(tail[end:][match.end():])
        result.update(extra)
    for locale, labels in result.items():
        if not isinstance(labels, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in labels.items()):
            raise ValueError('Invalid catalog: ' + locale)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    original = TARGET.read_text(encoding='utf-8')
    line = 'const businessLabels=' + json.dumps(catalog(), ensure_ascii=False, separators=(',', ':')) + ';'
    updated, count = re.subn(r'^const businessLabels=.*;$', lambda _: line, original, flags=re.M)
    if count != 1:
        raise SystemExit('Expected exactly one static catalog declaration')
    if args.check:
        if original != updated:
            raise SystemExit('Static catalog differs; run scripts/sync_locales.py')
    elif original != updated:
        TARGET.write_text(updated, encoding='utf-8')
    print('Catalog synchronization check complete')

if __name__ == '__main__':
    main()
