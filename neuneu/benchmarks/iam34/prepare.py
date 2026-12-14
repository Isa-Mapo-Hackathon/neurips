"""Fetch only the DCLM checkpoint and, if necessary, the shared shard and tokenizer."""
from pathlib import Path
import json
import sys
import time
from fetch import download, model_files, PIN

work, data = map(Path, sys.argv[1:])
start = time.monotonic()
files = model_files("allenai/DataDecide-dclm-baseline-90M",
                    "09d5cebfc8ca2b66af1e4099dcfecdd87d36fb9f",
                    ["config.json", "model.safetensors"], work)
print(json.dumps(dict(files=files, seconds=time.monotonic()-start), indent=2))
pins = json.loads(Path(__file__).with_name('inputs.json').read_text())
model_files("EleutherAI/gpt-neox-20b", "c292233c833e336628618a88a648727eb3dff0a7",
            [Path(k).name for k in pins if k.startswith('neox/')], data/'neox')
for name, size in [('tokens', 71664800), ('boundaries', 103712)]:
    filename = 'val_00000141_' + name + '.npy'
    url = (f'https://media.githubusercontent.com/media/michahu/neuneu/{PIN}/'
           f'data/train/datadecide_subset/val/{filename}')
    download(url, data/'shard'/filename, pins['shard/'+filename], size)
