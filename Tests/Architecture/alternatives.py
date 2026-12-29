"""Measure selection headroom before crop verification on known public data.

Score only whole proposals actually returned by layout stages. No reference
text reaches the reader. These are optimistic, pre-conversion diagnostics.
"""
import argparse
import base64
from contextlib import ExitStack
import csv
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paired import digest
from proposals import matched


def stack(tables):
    out = []
    for table in tables:
        if out:
            out.append([])
        out.extend([list(row) for row in table['cells']])
    return out


def capture(reader, request):
    drafts = [('native', stack(request.get('tables', [])))]
    if not request.get('scanPNG') or not request.get('tables'):
        return drafts
    image = reader.Image.open(BytesIO(base64.b64decode(request['scanPNG']))).convert('L')

    def observe(method, name):
        def run(*args, **kwargs):
            result = method(*args, **kwargs)
            tables = args[2] if name == 'geometry.restore_headings' else result
            if tables:
                cells = stack([tables] if isinstance(tables, dict) else tables)
                if cells != drafts[-1][1]:
                    drafts.append((name, cells))
            return result
        return run

    hooks = {
        'annual_grid': 'propose', 'body_grid': 'propose',
        'geometry': 'recover restore_headings item_columns leading_rows',
        'reader': 'recover_layout',
        'statement_grid': 'single_period refine_periods align_rows restore_rows reconstruct_schedule',
        'table_structure': 'propose aligned_periods choose_grid ruled_photo financial_grid',
        'ink_grid': 'propose', 'row_alignment': 'align', 'amount_rows': 'rebuild',
    }
    with ExitStack() as context:
        for component, names in hooks.items():
            obj = reader if component == 'reader' else getattr(reader, component)
            for name in names.split():
                hook = observe(getattr(obj, name), component + '.' + name)
                context.enter_context(patch.object(obj, name, hook))
        picked, _, _ = reader._layout(image, request, time.monotonic() + reader.TIME_BUDGET)
        drafts.append(('selected', stack(picked or request['tables'])))
    return drafts


def score(ref, drafts):
    n, native = matched(ref, drafts[0][1])
    counts = [(matched(ref, cells)[1], stage) for stage, cells in drafts]
    chosen = counts[-1][0]
    best, stage = max(counts, key=lambda x: x[0])
    return [n, native, chosen, best, stage if best > chosen else '', len({json.dumps(t) for _, t in drafts})]


def diagnostic(root, suites, cache=None):
    sys.path.insert(0, str(root))
    import second_reader as reader
    import server
    import third_integrity
    os.environ[third_integrity.STAMP_ENV] = server.optional_reader(root).refresh()
    for suite in suites:
        for folder in sorted((suite / 'datasets').glob('*-test')):
            refs = json.loads((folder / 'references.json').read_bytes())
            images = json.loads((folder / 'images.json').read_bytes())
            for key, ref in refs.items():
                source = folder / 'images' / (key + '.png')
                sha = images[source.name]
                if digest(source) != sha:
                    raise ValueError('Image hash mismatch')
                if cache is None:
                    read = subprocess.run([root / 'bin/LocalTableOCR', 'read'], input=source.read_bytes(),
                                          capture_output=True, timeout=45, check=True)
                    raw = read.stdout
                else:
                    raw = (cache / sha).read_bytes()
                drafts = capture(reader, json.loads(raw))
                yield [suite.name, folder.name, key, *score(ref, drafts)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('suites', type=Path, nargs='+')
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['suite', 'group', 'case', 'targets', 'native', 'selected', 'best', 'recovery', 'distinct'])
    for row in diagnostic(args.runtime.resolve(), args.suites):
        writer.writerow(row)
        sys.stdout.flush()
