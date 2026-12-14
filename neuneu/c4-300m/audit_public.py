"""Record small public release indexes and paper source members without downloading weights."""
import concurrent.futures
import datetime
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

GH = "https://api.github.com/repos/michahu/neuneu/"
HF = "https://huggingface.co/api/"
urls = [GH + tail for tail in ["branches", "tags", "releases", "actions/artifacts", "issues?state=all"]]
urls += [HF + "papers/2601.19831"]
urls += [HF + kind + "?" + query for kind in ["models", "datasets", "spaces"]
         for query in ["filter=arxiv:2601.19831", "search=neuneu", "author=michahu"]]
urls += ["https://zenodo.org/api/records?q=%22Neural%20Neural%20Scaling%20Laws%22&size=5",
         "https://arxiv.org/src/2601.19831v3",
         "https://api2.openreview.net/notes?id=FmoL6zqWpY",
         "https://openreview.net/attachment?id=FmoL6zqWpY&name=supplementary_material",
         "https://anonymous.4open.science/api/repo/neuneu-144C/files/"]

def inspect_url(url):
    cap = 4_500_000 if "arxiv.org/src" in url else 1_000_000
    try:
        with urlopen(Request(url, headers={"User-Agent": "NeuNeu-public-release-audit/1"}), timeout=15) as response:
            data = response.read(cap + 1)
            result = {"url": url, "status": response.status}
            if len(data) > cap:
                return {**result, "unverified": "exceeds metadata size limit"}
            result.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            if "arxiv.org/src" in url:
                with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                    result["files"] = [m.name for m in archive if m.isfile()]
            elif url.startswith((HF, GH, "https://zenodo.org")):
                obj = json.loads(data)
                if url.endswith("/branches"):
                    result["branches"] = {v["name"]: v["commit"]["sha"] for v in obj}
                elif isinstance(obj, list):
                    result["count"] = len(obj)
                    result["ids"] = [v.get("id", v.get("name")) for v in obj]
                elif "/papers/" in url:
                    result["linked_counts"] = {k: v for k, v in obj.items() if k.startswith("numTotal")}
                elif "/artifacts" in url:
                    result["count"] = obj["total_count"]
                else:
                    result["count"] = obj["hits"]["total"]
            else:
                result["unverified"] = "inspect returned resource manually"
            return result
    except HTTPError as exc:
        return {"url": url, "status": exc.code, "unverified": "HTTP error"}
    except (ValueError, OSError) as exc:
        return {"url": url, "unverified": str(exc)}

if __name__ == "__main__":
    with Path(sys.argv[1]).open("x") as output, concurrent.futures.ThreadPoolExecutor(4) as pool:
        json.dump({"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   "public_sources": list(pool.map(inspect_url, urls))}, output, indent=2)
        output.write("\n")
