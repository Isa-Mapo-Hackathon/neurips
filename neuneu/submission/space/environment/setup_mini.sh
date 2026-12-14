#!/bin/bash
# Build a fresh pinned checkout outside brainstorm. All project files remain upstream originals.
set -eu
target=${1:?Supply a fresh checkout path}
spec="${target}-envspec"
if [[ -e "$target" || -e "$spec" ]]; then
  echo "Choose a new checkout path; the checkout or companion envspec already exists." >&2
  exit 1
fi
git lfs version
GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout https://github.com/michahu/neuneu.git "$target"
mkdir "$spec"
spec=$(cd "$spec" && pwd)
cd "$target"
git lfs install --local
GIT_LFS_SKIP_SMUDGE=1 git checkout --detach e57a940682c4f8bccf0137ac41bde39a82dbb6d8
sed 's/^name = "neuneu"$/name = "simple-perplexity"/' pyproject.toml > "$spec/pyproject.toml"
cp uv.lock "$spec/"
UV_PROJECT_ENVIRONMENT="$PWD/.venv" uv sync --directory "$spec" --frozen --python 3.12.16
includes=$(git ls-files model/best_model.pt 'data/DataDecide-c4-300M/*.npy' |
  awk -F/ 'NF==2 || NF==3' | paste -sd, -)
git lfs pull -I "$includes,data/DataDecide-c4-300M/step10000-seed-default/word_losses_shard_00000141.npy" -X '' origin
uv pip check --python .venv/bin/python
