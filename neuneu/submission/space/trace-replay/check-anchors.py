"""Read the local runner's progress. No execution of GPU jobs from here."""
import time, subprocess, sys
from pathlib import Path
driver = Path('logs/metal-driver.log')
seen = set()
for _ in range(240):
    text = driver.read_text()
    for size in ('150M','530M','750M','1B'):
        if size not in seen and ('fresh/'+size+'/anchor.npy') in text:
            print(size, 'external Metal reconstruction complete', flush=True)
            seen.add(size)
    if 'Six anchor hashes matched' in text:
        subprocess.run([sys.executable,'verify.py','anchors'],check=True)
        break
    time.sleep(5)
else:
    raise TimeoutError('External runner did not finish in time')
