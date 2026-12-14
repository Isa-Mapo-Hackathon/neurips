"""Validate the paired test set and embed it into an offline static Space."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parent
evidence = root.parent / 'c4-series/evidence'
artifact = root / 'open-artifact'
with (artifact / 'data/paired.csv').open() as f:
    rows = list(csv.DictReader(f))
pairs = {(r['size'], r['task'], int(r['step'])): r for r in rows}
assert len(pairs) == len(rows) == 8910
with (root.parent / 'logistic/evidence/predictions.csv').open() as f:
    logistic_rows = list(csv.DictReader(f))
logistic = {(r['size'], r['task'], int(r['step'])): (float(r['pile_pred']), float(r['mean10_pred'])) for r in logistic_rows}
assert len(logistic) == len(logistic_rows) == 8778
assert pairs.keys() - logistic.keys() == {k for k in pairs if k[0]=='300M' and k[2] in (11250,22500)}
data = {}
scores = []
study = json.loads((root.parent / "logistic/evidence/summary.json").read_text())
wins = 0
for size, steps in json.loads((artifact / 'schedule.json').read_text())['sizes'].items():
    path = evidence / size / 'full-neural.json.gz'
    if size in ('90M', '300M'):
        path = evidence / 'prior' / (size + '-neural.json.gz')
    with gzip.open(path) as f:
        source = json.load(f)
    assert source['model_name'] == 'DataDecide-c4-' + size
    cut = int(len(steps) * .2) + 1
    tasks = {}
    errors = []
    matched = []
    for task, series in sorted(source['tasks'].items()):
        assert series['context_end_idx'] == cut-1
        truth = series['accuracies']
        assert series['steps'] == steps and len(truth) == len(steps)
        assert all(0 <= a <= 1 for a in truth)
        future = [pairs.pop((size, task, t)) for t in steps[cut:]]
        assert all(int(r['anchor_step']) == steps[cut-1] for r in future)
        assert [float(r['acc_raw']) for r in future] == truth[cut:]
        forecasts = [[float(r[k]) for r in future] for k in ('neuneu_median', 'lcpfn_median')]
        a, b = [100 * mean(abs(x-y) for x,y in zip(pred, truth[cut:])) for pred in forecasts]
        errors.append((a,b))
        wins += a < b
        baselines = list(zip(*(logistic.pop((size, task, step), (None, None)) for step in steps[cut:])))
        keep = [i for i, pred in enumerate(baselines[0]) if pred is not None]
        preds = [*forecasts, *baselines]
        matched.append([100 * mean(abs(pred[i] - truth[cut+i]) for i in keep) for pred in preds])
        tasks[task] = [truth, *preds]
    assert len(tasks) == 66
    for method, task_errors in zip(('neuneu', 'lcpfn', 'pile', 'mean10'), zip(*matched), strict=True):
        assert abs(study['by_size'][size][method] - mean(task_errors)) < 1e-10
    scores.append(list(map(mean, zip(*errors))))
    data[size] = dict(steps=steps, cut=cut, tasks=tasks)
assert not logistic and not pairs and wins == 337 and len(data) == 6
assert [round(mean(x), 6) for x in zip(*scores)] == [1.928471, 3.196479]
example = data['300M']
assert example['steps'][example['cut'] - 1] == 10_000
assert example['cut'] == 8 and example['steps'] == list(range(1250, 45_001, 1250))
for key, value in [('hellaswag', 34.47), ('mmlu_formal_logic', 28.46)]:
    truth = example['tasks'][key][0]
    assert min(truth) >= .22 and max(truth) <= .38
    assert round(100 * truth[example['cut'] - 1], 2) == 31.75
    assert round(100 * mean(truth[example['cut']:]), 2) == value

# Keep the offline edition self-contained, with just the report link differing.
template = (root / 'forecast.template.html').read_text()
for marker, name in [('__CSS__', 'forecast.css'), ('__JS__', 'forecast.js')]:
    assert template.count(marker) == 1
    template = template.replace(marker, (root / name).read_text().rstrip())
assert template.count('__DATA__') == template.count('__REPORT__') == 1
payload = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
page = template.replace('__DATA__', payload)
for filename, report in [('explainer/index.html', '../space/index.html'),
                         ('space/challenge.html', 'index.html')]:
    (root / filename).write_text(page.replace('__REPORT__', report))
# Refresh only the generated page's manifest entry.
manifest = root / 'space/SHA256SUMS'
entries = manifest.read_text().splitlines()
entry, = [i for i, line in enumerate(entries) if line.endswith('  challenge.html')]
entries[entry] = hashlib.sha256((root / 'space/challenge.html').read_bytes()).hexdigest() + '  challenge.html'
manifest.write_text('\n'.join(entries) + '\n')
print('396 curves, 8910 targets, 8778 shared with Logistic, 337 wins. Both pages built.')
