import json, hashlib, sys
from pathlib import Path
def check(p,h):
    with p.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h,p
def load(p):return json.loads(Path(p).read_text())
pins=load('space/scripts/fingerprints.json')
if sys.argv[1]=='inputs':
    check(Path("inputs/author/model/best_model.pt"),"05be3a844f056d14a10d3ce05778e8aec512e3b618c45367392d0efc09c5ea4f")
    for s in pins:
        for k,v in load(f'space/scripts/evidence/{s}/manifest.json')['files'].items():
            p=Path('inputs/small/shard')/Path(k).name if '/' in k else Path('inputs/small' if s in ['300M','90M'] else f'inputs/large/{s}')/s/k
            check(p,v['sha256'])
    for k,v in load('inputs/small/neox/manifest.json').items():check(Path('inputs/small/neox')/k,v['sha256'])
    for v in load('space/logistic/sources.json'):
        check(Path('inputs/parquet')/('ppl.parquet' if 'ppl-results' in v['uri'] else Path(v['uri']).name),v['sha256'])
    check(Path('inputs/lc/model.pt'),Path('space/environment/lcpfn-model.sha256').read_text().split()[0])
    print('Verified six LM checkpoints, shard, tokenizer, LC-PFN and five parquet hashes')
elif sys.argv[1]=='anchors':
    for s,v in pins.items():check(Path('fresh')/s/'anchor.npy',v['anchor_sha256'])
    print('Six anchor hashes matched including five fresh reconstructions')
else:
    ref=load('space/results.json')
    check(Path('output/paired.csv'),ref['paired_csv_sha256'])
    print('Verified new CPU forecasts', ref['paired_csv_sha256'], load('output/measured.json')['total_targets'])
    measured=load('refit/summary.json')
    assert all(v==ref['logistic_sensitivity'][k] for k,v in measured.items())
    print('Logistic refit verified',measured['targets'],measured['equal_size'])
