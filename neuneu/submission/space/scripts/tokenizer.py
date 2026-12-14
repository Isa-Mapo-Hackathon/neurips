"""Fetch the GPT-NeoX tokenizer actually selected by the author's word converter."""

import json
import sys
from pathlib import Path

from fetch import model_files

root = Path(sys.argv[1])
files = model_files(
    "EleutherAI/gpt-neox-20b",
    "c292233c833e336628618a88a648727eb3dff0a7",
    ["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"],
    root / "neox",
)
(root / "neox" / "manifest.json").write_text(json.dumps(files, indent=2) + "\n")
