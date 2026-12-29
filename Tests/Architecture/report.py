"""Audit saved Excel previews and summarize changes by source, including misses."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import json
import math
from random import Random
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "PublicFilings")]
from paired import GROUPS, analysis_files, check_data, digest
import association
import compare

PAPER = ("scans-test", "banks-test", "history-test")
PAIRS = (("baseline", "candidate"), ("reverse-a", "reverse-b"))


def audit(ref, record, stats):
    """Match the original scores and report risks even when insertion is blocked."""
    context, risks = association.assess(ref, record)
    if stats['typed']+stats['wrongAtPosition']+stats['missing']+stats['text'] != context['amounts']:
        raise ValueError("Inconsistent target counts")
    result = record['result']
    tables = result.get('tables', [])
    writes = {mode: bool(record.get(mode, {}).get('writes')) for mode in ('automatic', 'us')}
    rebuilt = any(t.get('recovered') or t.get('layoutWarning') for t in tables)
    if rebuilt and any(writes.values()):
        raise ValueError("Reconstructed table wrote to simulated Excel")
    counts = dict(amounts=context['amounts'], placed=stats['typed'], covered=context['covered'],
                  linked=context['correct'], hidden=context['unmarked'], markedCorrect=stats['typedOrange'],
                  grid=stats['grid'], complete=int(stats['complete'] and not stats['extra']),
                  whole=stats['fullTables'], auto=stats['attempts'], badAuto=stats['attemptsWithTableErrors'],
                  usAuto=int(writes['us']), rebuilt=int(rebuilt), failed=stats['readFailures'],
                  fallback=stats['fallback'], timeout=int(result.get('error') == "TimeoutExpired"),
                  checked=int(bool(tables) and all(t.get("checkStatus") == "complete" for t in tables)),
                  readerWarning=int(bool(result.get("thirdReaderWarning"))))
    return counts, risks


def collect(work, versions, *, groups=GROUPS):
    frozen = json.loads((work / 'freeze.json').read_bytes())
    # The first pilot recorded the scorer hashes separately.
    if 'scoring' in frozen and frozen['scoring'] != analysis_files():
        raise ValueError("Scoring code changed")
    lock = frozen['datasets']
    items = []
    units = {}
    seen = set()
    for group, n in groups.items():
        src = work / 'datasets' / group
        if digest(src / 'LOCK.sha256') != lock[group]:
            raise ValueError("Input lock changed")
        images = check_data(src, n)
        refs = compare.read(src / 'references.json')
        data = [compare.load(work / v / group) for v in versions]
        if (any((ref, hashes) != (refs, images) for ref, hashes, _ in data)
                or len(set(images.values())) != n or seen.intersection(images.values())):
            raise ValueError("Repeated or unmatched inputs")
        seen.update(images.values())
        for key, ref in sorted(refs.items()):
            unit = units.setdefault(ref['source'], len(units)+1)
            first = None
            for name, (_, _, scores) in zip(versions, data):
                record = compare.read(work / name / group / 'outputs' / (key+'.json'))
                counts, risks = audit(ref, record, scores[key])
                if first is None:
                    first = risks
                for kind in ('sign', 'scale', 'period'):
                    counts['new'+kind.title()] = len(risks[kind] - first[kind])
                items.append(dict(group=group, case=key, source=unit, build=name, **counts,
                                  seconds=record['readSeconds']))
    return items


def total(rows):
    counts = Counter()
    for row in rows:
        counts.update({k: v for k, v in row.items() if type(v) is int and k != 'source'})
    return counts


def changes(rows):
    """Bootstrap whole documents. Preserve the number of cases per source."""
    a, b = rows[::2], rows[1::2]
    pooled = defaultdict(Counter)
    for old, new in zip(a, b, strict=True):
        if (old['case'], old['amounts']) != (new['case'], new['amounts']):
            raise ValueError('Unpaired observations')
        block = pooled[old['source']]
        block.update(count=1, n=old['amounts'])
        for key in ('placed', 'linked', 'hidden', 'complete'):
            block[key] += new[key] - old[key]
    blocks = [tuple(x[k] for k in ('placed','linked','hidden','complete','n','count')) for x in pooled.values()]

    def metrics(pairs):
        placed, linked, hidden, complete, n, count = map(sum, zip(*pairs))
        return 100*placed/n, 100*linked/n, 1000*hidden/n, 100*complete/count

    rng = Random(compare.SEED)
    values = [metrics(rng.choices(blocks, k=len(blocks))) for _ in range(compare.DRAWS)]
    return [compare.interval(v, list(draws)) for v, draws in zip(metrics(blocks), zip(*values))]


def summary(rows):
    for name in dict.fromkeys(r['build'] for r in rows):
        batch = [r for r in rows if r['build'] == name]
        times = sorted(r['seconds'] for r in batch)
        print(name, dict(total(batch)))
        print('warm median, p95, max', statistics.median(times), times[math.ceil(.95*len(times))-1], times[-1])
        for group in [*GROUPS, 'paper']:
            scope = PAPER if group == 'paper' else (group,)
            stats = total(r for r in batch if r['group'] in scope)
            print(group, *(stats[k] for k in ('placed','amounts','linked','hidden','complete','markedCorrect')))
    for old, new in zip(rows[::2], rows[1::2], strict=True):
        diff = {k: new[k]-v for k, v in old.items() if type(v) is int and new[k] != v}
        if diff:
            print("Changed", old['case'], diff)
    for label, scope in [('all', GROUPS), ('paper', PAPER)]:
        print(label, 'placed pp, linked pp, hidden per 1000, complete pp',
              *changes([r for r in rows if r['group'] in scope]))


def published(path):
    """Check the same 39 paired cases and document groups on both runs."""
    with path.open(newline="") as stream:
        records = [{k: v if k in ('group','case','build') else float(v) if k == 'seconds' else int(v)
                    for k, v in row.items()} for row in csv.DictReader(stream)]
    identities = None
    if len(records) != 4*sum(GROUPS.values()):
        raise ValueError('Wrong number of readings')
    for pair in PAIRS:
        rows = [r for r in records if r['build'] in pair]
        keys = [(r['group'], r['case'], r['source'], r['amounts']) for r in rows]
        sources = {group: {r['source'] for r in rows if r['group'] == group} for group in GROUPS}
        # Collections 40 and 41 used three Canadian documents. Collection
        # 42 used four. Do not silently pool a report across two groups.
        counts = {group: len(keys) for group, keys in sources.items()}
        if (Counter(r['group'] for r in rows[::2]) != GROUPS
                or len({k[1] for k in keys}) != sum(GROUPS.values())
                or counts['scans-test'] not in (3, 4)
                or counts != {**GROUPS, 'banks-test': 4, 'scans-test': counts['scans-test']}
                or len({k[2] for k in keys}) != sum(counts.values()) or keys[::2] != keys[1::2]
                or identities is not None and keys != identities
                or any(r['build'] != pair[i%2] for i,r in enumerate(rows))):
            raise ValueError('Unmatched pilot runs')
        identities = keys
        yield rows


if __name__ == '__main__':
    work = Path(sys.argv[1])
    if work.is_file():
        for batch in published(work):
            summary(batch)
    else:
        rows = []
        for versions in PAIRS:
            batch = collect(work, versions)
            summary(batch)
            rows.extend(batch)
        if len(sys.argv) > 2:
            with Path(sys.argv[2]).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
