"""Run the pinned form's local content checks. No Hub calls or submissions."""
import hashlib
import sys
from pathlib import Path
from types import ModuleType


def check(source, root):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != 'a931c098b06f4669d8749179f8ebe8606576c37bbc73258ba389fb26fd7d6924':
        raise ValueError("Unexpected checks.py revision. Review any upstream changes first.")
    # Drop network and claim registry imports. Use only the local scoring functions.
    code = '\n'.join(line for line in raw.decode().splitlines()
                     if not line.startswith(('from huggingface_hub', 'import claims')))
    form = ModuleType('pinned_form')
    sys.modules[form.__name__] = form
    exec(compile(code, str(source), 'exec'), vars(form))
    form.dataset_status = lambda *args: (False, 'Offline', [])
    snap = form.Snapshot('local', sdk='static')
    snap.files = {p.relative_to(root).as_posix(): p.stat().st_size
                  for p in root.rglob('*') if p.is_file()}
    total = 0
    for path, size in sorted(snap.files.items(), key=lambda x: (x[0].lower() != 'readme.md', x[1])):
        if (form._ext(path) not in form.TEXT_EXT or path.startswith('.')
                or not 0 < size <= form.MAX_TEXT_FILE or len(snap.texts) >= form.MAX_TEXT_FILES
                or total + size > form.MAX_TEXT_TOTAL):
            continue
        snap.texts[path] = (root / path).read_text(errors='replace')
        total += size
    snap.readme = snap.texts['README.md']
    if '2601.19831' not in snap.readme or 'inconclusive' not in snap.readme.lower():
        raise ValueError('Missing paper ID or verdict')
    checks = [form._check_code(snap), form._check_env(snap), form._check_results(snap),
              form._check_logs(snap)[0], form._check_results_file(snap),
              form._check_exact_env(snap), *form._check_secrets(snap)]
    for item in checks:
        if item:
            print(item.key, item.status)
    if any(item and item.status in (form.FAIL, form.WARN) for item in checks):
        raise SystemExit('Review flagged files locally. No file contents printed.')


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
