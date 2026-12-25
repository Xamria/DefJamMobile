#!/usr/bin/env python3
"""Bound candidate motion payloads by known relocation-backed offsets.
Bounds are not decoded clip lengths or bone channels.
"""
import argparse
import hashlib
import json
from pathlib import Path
try:
    from .ea_motion_probe import _decode_optional_refpack
    from .ea_model_inspect import parse_elf_object
    from .ea_motion_directory import bank_directory
except ImportError:
    from ea_motion_probe import _decode_optional_refpack
    from ea_model_inspect import parse_elf_object
    from ea_motion_directory import bank_directory

def ranges(data, directories, relocations):
    entries = [e for d in directories if d.get('status') == 'relocation_backed_directory'
               for e in d['entries']]
    boundaries = {len(data)}
    for e in entries:
        boundaries.update((e['data_offset'], e['name_offset']))
        boundaries.update(r['target_offset'] for r in e['descriptor_references'])
    boundaries.update(r['offset'] for r in relocations if r['section'] == '.rel.data')
    ordered = sorted(x for x in boundaries if 0 <= x <= len(data))
    out = []
    for e in entries:
        refs = []
        for r in e['descriptor_references']:
            start = r['target_offset']
            end = next((v for v in ordered if v > start), len(data))
            if not 0 <= start < end <= len(data):
                continue
            chunk = data[start:end]
            refs.append({'word_index': r['word_index'], 'start': start, 'upper_bound': end,
                         'size_upper_bound': len(chunk), 'sha256': hashlib.sha256(chunk).hexdigest(),
                         'prefix_hex': chunk[:32].hex()})
        out.append({'name': e['name'], 'descriptor_offset': e['data_offset'], 'references': refs})
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('ord', type=Path)
    p.add_argument('orl', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    raw = b''.join(_decode_optional_refpack(x.read_bytes())[0] for x in (args.ord, args.orl))
    obj = parse_elf_object(raw)
    dirs = bank_directory(obj['data_section'], obj['symbols'], obj['relocations'])
    result = {'schema': 1, 'interpretation': 'Candidate ranges only; not decoded motion.',
              'banks': [{'symbol': d['symbol'], 'status': d['status'],
                         'entries': ranges(obj['data_section'], [d], obj['relocations'])}
                        for d in dirs]}
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        f.write('\n')

if __name__ == '__main__':
    main()
