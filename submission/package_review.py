"""Rebuild both reviewed Hub archives from their curated SHA256SUMS allowlists."""
import argparse
import gzip
import hashlib
import io
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def package(folder, output):
    root = HERE / folder
    manifest = root / "SHA256SUMS"
    entries = {manifest: manifest.read_bytes()}
    for line in entries[manifest].decode().splitlines():
        expected, name = line.split("  ", 1)
        path = root / name
        if path.resolve() != path or not path.is_relative_to(root) or path in entries:
            raise ValueError(f"Invalid manifest entry {name}")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Content differs from the review manifest for {name}")
        entries[path] = data
    archive = output / f"{folder}-review.tar.gz"
    with archive.open("xb") as raw, gzip.GzipFile(
        filename="", fileobj=raw, mode="wb", mtime=0
    ) as zipped, tarfile.open(fileobj=zipped, mode="w") as tar:
        for path, data in sorted(entries.items()):
            info = tarfile.TarInfo(path.relative_to(HERE).as_posix())
            info.size = len(data)
            info.mode = 0o755 if path.suffix == ".sh" else 0o644
            tar.addfile(info, io.BytesIO(data))
    print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_directory", type=Path)
    out = parser.parse_args().new_output_directory
    out.mkdir()
    for folder in ("space", "open-artifact"):
        package(folder, out)
