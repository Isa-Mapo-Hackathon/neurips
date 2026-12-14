"""Benchmark one DCLM checkpoint using the pinned reconstruction environment."""
import hashlib
import json
import resource
import sys
from pathlib import Path
from time import perf_counter

start = perf_counter()
import numpy as np
import torch
from anchor import losses, compare, WORDS, GPTNeoXTokenizerFast
from scripts.convert_to_word_losses import precompute_word_mapping, apply_word_mapping
from src.meta.word_loss_converter import WordLossConverter

work, data = map(Path, sys.argv[1:])
device = 'mps'
pins = json.loads(Path(__file__).with_name('inputs.json').read_text())
for key, value in pins.items():
    path = (data if '/' in key else work) / key
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == value, key
tokens = np.load(data/'shard/val_00000141_tokens.npy', mmap_mode='r')
bounds = np.load(data/'shard/val_00000141_boundaries.npy')
converter = WordLossConverter.__new__(WordLossConverter)
converter.tokenizer = GPTNeoXTokenizerFast.from_pretrained(str(data/'neox'), local_files_only=True)
converter.tokenizer.clean_up_tokenization_spaces = False
setup = perf_counter()
mapping, ranges, _ = precompute_word_mapping(tokens, bounds, converter, 498)
assert sum(m[2] for m in mapping[:-1]) < WORDS <= sum(m[2] for m in mapping)
ready = perf_counter()
raw, docs, peak = losses(work, tokens, bounds, ranges[-1][1], device)
torch.mps.synchronize()
forward = perf_counter()
word, offsets, _ = apply_word_mapping(raw, mapping, ranges)
prefix = word[:WORDS].astype('float32')
assert len(prefix) == WORDS and np.isfinite(prefix).all() and prefix.min() >= 0
assert len(offsets) == len(mapping)+1
assert len(raw) == np.minimum(np.diff(bounds[:docs+1]),1024).sum()
assert np.isnan(raw).sum() == (np.diff(bounds[:docs+1]) >= 1024).sum()
np.save(work/'prefix.npy', prefix)
finished = perf_counter()
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
cpu, _, _ = losses(work, tokens, bounds, 1024, 'cpu')
control = compare(raw[:len(cpu)], cpu)
assert control['mae'] < 1e-3 and control['max'] < 0.01, control
result = dict(device=device, setup_s=setup-start, mapping_s=ready-setup,
              load_and_forward_s=forward-ready, convert_save_s=finished-forward,
              total_s=finished-start, peak_rss_bytes=rss, sampled_metal_peak_bytes=peak,
              tokens=len(raw), docs=docs, mapped_docs=len(mapping), words=len(prefix),
              mean_loss=float(prefix.mean()), prefix_bytes=(work/'prefix.npy').stat().st_size,
              shard_capped_tokens=int(np.minimum(np.diff(bounds),1024).sum()),
              cpu_first_document=control)
print(json.dumps(result, indent=2))
(work/'metrics.json').write_text(json.dumps(result, indent=2)+'\n')
