"""Pin default checkpoint branches before selecting the unique anchor per model."""

import json
import sys
from pathlib import Path

from alignment import main as align
from fetch import get_json


def main(root, repo):
    for size in ("90M", "150M", "530M", "750M", "1B"):
        work = root / size
        work.mkdir()
        (work / "score_rows.json.gz").symlink_to(root / "score_rows.json.gz")
        align(work, repo, size)
        alignment = json.loads((work / "alignment.json").read_text())
        tasks = alignment["tasks"]
        assert len(tasks) == 66
        anchors = {row["steps"][row["context_end_idx"]] for row in tasks.values()}
        assert len(anchors) == 1
        step = anchors.pop()
        rev = alignment["default_revisions"][str(step)]
        repo_id = f"allenai/DataDecide-c4-{size}"
        info = get_json(
            f"https://huggingface.co/api/models/{repo_id}/revision/{rev}?blobs=true"
        )
        files = {f["rfilename"]: f for f in info["siblings"]}
        weights = [k for k in files if k.endswith(".safetensors")]
        assert weights
        config_url = f"https://huggingface.co/{repo_id}/resolve/{rev}/config.json"
        config = get_json(config_url)
        out = {
            "repo": repo_id,
            "default_steps": alignment["default_revisions"],
            "anchor": step,
            "revision": rev,
            "weight_files": weights,
            "files": {k: files[k] for k in ["config.json", *weights]},
            "config": config,
        }
        (work / "inventory.json").write_text(json.dumps(out, indent=2) + "\n")
        row = tasks["arc_easy"]
        print(
            size,
            len(out["default_steps"]),
            len(row["steps"]),
            row["context_end_idx"] + 1,
            step,
            row["missing_scores"],
            rev,
            sum(files[k]["size"] for k in weights),
            config.get("layer_norm_eps"),
            config.get("layer_norm_type"),
            flush=True,
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
