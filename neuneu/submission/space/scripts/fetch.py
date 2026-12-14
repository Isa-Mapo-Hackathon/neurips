"""Fetch only the named control or anchor and hash every downloaded input."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.request import urlopen

PIN = "e57a940682c4f8bccf0137ac41bde39a82dbb6d8"
TOKENIZER = "344d48f1ef038097ed9471da33ddf2721e59f474"


def get_json(url):
    with urlopen(url) as f:
        return json.load(f)


def download(url, dest, expected, size, git_blob=False):
    dest.parent.mkdir(parents=True, exist_ok=True)
    candidate = dest
    if not dest.exists():
        part = dest.with_suffix(dest.suffix + ".part")
        subprocess.run(
            ["curl", "-fLsS", "--retry", "3", url, "-o", str(part)], check=True
        )
        candidate = part
    h = hashlib.sha1() if git_blob else hashlib.sha256()
    sha = hashlib.sha256()
    if git_blob:
        h.update(f"blob {size}\0".encode())
    with candidate.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
            sha.update(block)
    assert candidate.stat().st_size == size and h.hexdigest() == expected, candidate
    if candidate != dest:
        candidate.replace(dest)
    return {"uri": url, "bytes": size, "sha256": sha.hexdigest()}


def model_files(repo, rev, names, folder):
    info = get_json(
        f"https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true"
    )
    assert info["sha"] == rev
    by_name = {v["rfilename"]: v for v in info["siblings"]}
    out = {}
    for name in names:
        obj = by_name[name]
        url = f"https://huggingface.co/{repo}/resolve/{rev}/{name}"
        lfs = obj.get("lfs")
        out[name] = download(
            url,
            folder / name,
            lfs["sha256"] if lfs else obj["blobId"],
            obj["size"],
            not lfs,
        )
    return out


def default_revisions(size):
    # After packaging, replay the exact branch target SHAs captured during the original inventory.
    saved = Path(__file__).resolve().parent / "evidence" / size / "manifest.json"
    if saved.exists():
        return {
            int(k): v for k, v in json.loads(saved.read_text())["default_steps"].items()
        }
    refs = get_json(
        f"https://huggingface.co/api/models/allenai/DataDecide-c4-{size}/refs"
    )["branches"]
    return {
        int(m.group(1)): r["targetCommit"]
        for r in refs
        if (m := re.fullmatch(r"step(\d+)-seed-default", r["name"]))
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("checkout", type=Path)
    ap.add_argument("size", choices=["90M", "150M", "530M", "750M", "1B", "300M"])
    ap.add_argument("step", type=int)
    args = ap.parse_args()
    assert (
        subprocess.check_output(
            ["git", "-C", args.checkout, "rev-parse", "HEAD"], text=True
        ).strip()
        == PIN
    )
    repo = f"allenai/DataDecide-c4-{args.size}"
    steps = default_revisions(args.size)
    manifest = {
        "repo": repo,
        "default_steps": dict(sorted(steps.items())),
        "anchor": args.step,
    }
    folder = args.root / args.size
    manifest["files"] = model_files(
        repo, steps[args.step], ["config.json", "model.safetensors"], folder
    )
    if args.size == "300M":
        manifest["tokenizer"] = model_files(
            "allenai/OLMo-1B",
            TOKENIZER,
            ["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"],
            args.root / "tokenizer",
        )
        for path in [
            "data/train/datadecide_subset/val/val_00000141_tokens.npy",
            "data/train/datadecide_subset/val/val_00000141_boundaries.npy",
            "data/DataDecide-c4-300M/step10000-seed-default/eval_losses_shard_00000141.npy",
        ]:
            ptr = subprocess.check_output(
                ["git", "-C", args.checkout, "show", f"HEAD:{path}"], text=True
            )
            sha = re.search(r"oid sha256:(\w+)", ptr)[1]
            size = int(re.search(r"size (\d+)", ptr)[1])
            url = (
                f"https://media.githubusercontent.com/media/michahu/neuneu/{PIN}/{path}"
            )
            manifest["files"][path] = download(
                url, args.root / "shard" / Path(path).name, sha, size
            )
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
