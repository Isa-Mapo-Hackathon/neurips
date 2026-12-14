"""Validate the paired test set and embed it into an offline static Space."""
import csv
import gzip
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
logistic = {(r['size'], r['task'], int(r['step'])): float(r['pile_pred']) for r in logistic_rows}
assert len(logistic) == len(logistic_rows) == 8778
assert pairs.keys() - logistic.keys() == {k for k in pairs if k[0]=='300M' and k[2] in (11250,22500)}
data = {}
scores = []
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
    for task, series in sorted(source['tasks'].items()):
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
        baseline = [logistic.pop((size, task, step), None) for step in steps[cut:]]
        tasks[task] = [truth, *forecasts, baseline]
    assert len(tasks) == 66
    scores.append(list(map(mean, zip(*errors))))
    data[size] = dict(steps=steps, cut=cut, tasks=tasks)
assert not logistic and not pairs and wins == 337 and len(data) == 6
assert [round(mean(x), 6) for x in zip(*scores)] == [1.928471, 3.196479]
template = (root / 'forecast.template.html').read_text()
assert template.count('__DATA__') == 1
payload = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
(root / 'explainer/index.html').write_text(template.replace('__DATA__', payload))
print('396 curves, 8910 targets, 8778 shared with Logistic, 337 wins. Equal-size MAEs verified.')
