"""Acquire only the pinned configuration and anchor weights listed by the inventory."""

import json
import shutil
import sys
from pathlib import Path

from fetch import model_files

work = Path(sys.argv[1])
inventory = json.loads((work / "inventory.json").read_text())
size = inventory["repo"].split("-")[-1]
dest = work / size
names = ["config.json", *inventory["weight_files"]]
if len(inventory["weight_files"]) > 1:
    names.append("model.safetensors.index.json")
space = shutil.disk_usage(work).free
required = sum(f["size"] for f in inventory["files"].values())
assert space > required + 2**30, "Insufficient local space for checkpoint"
files = model_files(inventory["repo"], inventory["revision"], names, dest)
for k in inventory["weight_files"]:
    assert files[k]["sha256"] == inventory["files"][k]["lfs"]["sha256"]
assert json.loads((dest / "config.json").read_text()) == inventory["config"]
(dest / "manifest.json").write_text(
    json.dumps({**inventory, "files": files, "free_disk_before": space}, indent=2)
    + "\n"
)
