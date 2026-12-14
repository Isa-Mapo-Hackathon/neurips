"""Offline integrity and scoring checks. Run with Python 3.12 from any directory."""
import csv
import hashlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SPACE = ROOT / "submission/space"
DATASET = ROOT / "submission/open-artifact"
EVIDENCE = ROOT / "c4-series/evidence"
MANIFESTS = [
    ROOT / "c4-300m/evidence/SHA256SUMS", ROOT / "c4-300m/PACKAGE_SHA256SUMS",
    ROOT / "c4-90m/SHA256SUMS", ROOT / "c4-series/SHA256SUMS",
    SPACE / "SHA256SUMS", DATASET / "SHA256SUMS", ROOT / "submission/review/SHA256SUMS",
]


def import_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(path):
    return json.loads(path.read_text())


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if "href" in attrs:
            self.targets.append(attrs["href"])


class ReproductionTests(unittest.TestCase):
    def test_manifests(self):
        for manifest in MANIFESTS:
            seen = set()
            for line in manifest.read_text().splitlines():
                digest, name = line.split("  ", 1)
                path = (manifest.parent / name).resolve()
                self.assertTrue(path.is_relative_to(manifest.parent))
                self.assertNotIn(path, seen)
                seen.add(path)
                with path.open("rb") as f:
                    self.assertEqual(hashlib.file_digest(f, "sha256").hexdigest(), digest, name)

    def test_all_original_forecasts(self):
        paired = import_file("paired", SPACE / "scripts/paired.py")
        buf = io.StringIO(newline="")
        writer = csv.writer(buf)
        writer.writerow(paired.FIELDS)
        for size in paired.SIZES:
            older = size in ("90M", "300M")
            directory = EVIDENCE / ("prior" if older else size)
            prefix = size if older else "full"
            writer.writerows(paired.join(size, directory / f"{prefix}-neural.json.gz",
                                         directory / f"{prefix}-lc.csv.gz"))
        self.assertEqual(buf.getvalue().encode(), (DATASET / "data/paired.csv").read_bytes())

    def test_logistic_study(self):
        reference = load(ROOT / "logistic/evidence/summary.json")
        study = load(SPACE / "results.json")["logistic_sensitivity"]
        self.assertEqual({k: study[k] for k in reference}, reference)
        self.assertEqual(load(SPACE / "logs/logistic-score.log"), reference)
        self.assertEqual(reference["targets"], 8910 - 2 * 66)
        self.assertEqual(reference["neuneu_wins"]["pile"], 218)
        self.assertEqual(study["excluded_steps"], {"300M": [11250, 22500]})
        for name in ["sources.json", "retries.json"]:
            self.assertEqual(load(SPACE / "logistic" / name), load(ROOT / "logistic/evidence" / name))

    def test_scores(self):
        scorer = import_file("artifact_score", DATASET / "score.py")
        scores = scorer.score(DATASET / "data/paired.csv", load(DATASET / "schedule.json"))
        self.assertEqual(scores, load(DATASET / "expected.json"))
        self.assertEqual(scores, load(SPACE / "results.json")["measured"])
        self.assertEqual(scores["total_targets"], 8910)
        self.assertEqual(scores["task_size_pairs"], 396)
        self.assertEqual((scores["wins"], scores["ties"]), (337, 0))
        self.assertAlmostEqual(scores["equal_size"]["neuneu_pp"], 1.9284709087300551, places=12)
        self.assertAlmostEqual(scores["equal_size"]["lcpfn_pp"], 3.1964792394483967, places=12)
        archived = load(EVIDENCE / "six-size-summary.json")
        for row, previous in zip(scores["sizes"], archived["sizes"], strict=True):
            self.assertEqual(row["size"], previous["size"])
            for key in ("tasks", "targets", "wins", "ties", "neuneu_pp", "lcpfn_pp"):
                self.assertAlmostEqual(row[key], previous[key], places=12)

    def test_invalid_observations(self):
        scorer = import_file("artifact_negative", DATASET / "score.py")
        with (DATASET / "data/paired.csv").open() as f:
            rows = list(csv.DictReader(f))
        schedule = load(DATASET / "schedule.json")
        cases = {"duplicate": rows + [rows[-1]], "missing": rows[:-1],
                 "observed step": [dict(rows[0], step=rows[0]["anchor_step"])] + rows[1:],
                 "nonfinite": [dict(rows[0], lcpfn_median="nan")] + rows[1:]}
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in cases.items():
                with self.subTest(case=name):
                    path = Path(tmp) / "invalid.csv"
                    with path.open("w", newline="") as f:
                        writer = csv.DictWriter(f, fieldnames=scorer.FIELDS)
                        writer.writeheader()
                        writer.writerows(data)
                    with self.assertRaises(ValueError):
                        scorer.score(path, schedule)

    def test_published_run_logs(self):
        logs = SPACE / "logs"
        page = Links()
        page.feed((logs / "index.html").read_text())
        linked = {url for url in page.targets if url.endswith(".log")}
        staged = {p.relative_to(logs).as_posix() for p in logs.rglob("*.log")}
        manifest = (SPACE / "SHA256SUMS").read_text().splitlines()
        allowed = {line.split("  logs/", 1)[1] for line in manifest
                   if "  logs/" in line and line.endswith(".log")}
        self.assertEqual(linked, staged)
        self.assertEqual(staged, allowed)
        self.assertIn("Operation not permitted", (logs / "recovered/timing-permission-failure.log").read_text())
        self.assertIn("AssertionError", (logs / "recovered/logistic/iteration-limit.log").read_text())
        for name in linked:
            text = (logs / name).read_text()
            self.assertNotRegex(text, r"/Users/|/home/|/(?:private/)?var/folders/|X-Amz-Signature=|\bhf_[A-Za-z0-9]{16,}")

    def test_links_and_entrypoint(self):
        for p in ROOT.rglob("*.md"):
            for href in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", p.read_text()):
                dest = urlsplit(href)
                if not dest.scheme and dest.path:
                    self.assertTrue((p.parent / unquote(dest.path)).exists(), f"{p.name}: {href}")
        for p in SPACE.rglob("*.html"):
            page = Links()
            page.feed(p.read_text())
            for href in page.targets:
                dest = urlsplit(href)
                if dest.scheme:
                    continue
                if dest.path:
                    self.assertTrue((p.parent / unquote(dest.path)).is_file(), href)
                elif dest.fragment:
                    self.assertIn(dest.fragment, page.ids)
        self.assertTrue((SPACE / load(SPACE / "results.json")["entrypoint"]).is_file())
        self.assertIn("sdk: static", (SPACE / "README.md").read_text())


if __name__ == "__main__":
    unittest.main()
