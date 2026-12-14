"""Illustrative sequential workload. Input preparation is shared across predictor seeds."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
m = json.loads((root / 'metrics.json').read_text())
grid = [line.split() for line in (root / 'grid.txt').read_text().splitlines()]
n = 24 * sum(int(row[1]) for row in grid)
volume = 24 * sum(int(row[1]) * int(row[-1]) for row in grid)
seconds = m['load_and_forward_s']
ratio = m['shard_capped_tokens'] / m['tokens']
print(f'{n} assumed checkpoints, {volume / 1e12:.2f} TB of weights')
print(f'90M rate for every size, serial prefix only: {n * seconds / 3600:.1f} hours')
print(f'Linear token scaling, 90M full shard: {ratio * seconds / 60:.1f} minutes')
print(f'At that same rate for all sizes: {ratio * n * seconds / 86400:.1f} days')
print(f'Raw float32 token losses: {4 * m["shard_capped_tokens"] * n / 1e9:.1f} GB')
