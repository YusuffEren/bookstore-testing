"""Run the unstable and the repaired test 20 times each and compare them.

    python demos/flaky/repeat.py [SEED ...]

Python normally picks a new random hash seed for every process.  Here the script
picks the random seeds itself and prints them, so any failure can be repeated by
passing its seed on the command line.  Both versions get the same seeds.
"""
import os
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def passes(job):
    filename, seed = job
    env = {**os.environ, 'PYTHONHASHSEED': str(seed)}
    command = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
               str(HERE / filename)]
    code = subprocess.run(command, cwd=ROOT, env=env, capture_output=True).returncode
    if code not in (0, 1):
        raise SystemExit(f'pytest did not run normally (exit code {code})')
    return code == 0


seeds = [int(s) for s in sys.argv[1:]] or [random.randrange(2**32) for _ in range(20)]
with ThreadPoolExecutor(4) as pool:
    before = list(pool.map(passes, [('flaky_before.py', s) for s in seeds]))
    after = list(pool.map(passes, [('flaky_after.py', s) for s in seeds]))

print('run  hash seed   before  after')
for n, (seed, b, a) in enumerate(zip(seeds, before, after), 1):
    print(f"{n:>3}  {seed:<10}  {'pass' if b else 'FAIL':6}  {'pass' if a else 'FAIL'}")
print(f'passed: before {sum(before)}/{len(seeds)}, after {sum(after)}/{len(seeds)}')
