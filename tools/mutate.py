"""Small mutation tester written for this project (standard library + pytest).

    python tools/mutate.py OUTPUT.csv

Instead of choosing mutants by hand, it applies EVERY replacement in the RULES
table to EVERY matching token in bookstore/*.py.  Each mutant changes exactly one
token.  The mutated file is written to a temporary copy of the project, so the
real source code is never modified; the copy is restored after each mutant.
Both the starter suite and the complete suite are run on every mutant.  Several
mutants run in parallel, each worker with its own private copy.
"""
import csv
import io
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ['bookstore/pricing.py', 'bookstore/orders.py']
SUITES = {'starter': ['tests/test_starter.py'], 'expanded': ['tests']}
TIMEOUT = 30    # seconds
WORKERS = max(1, min(8, (os.cpu_count() or 2) // 2))

RULES = {
    # relational: move the boundary / negate the comparison
    '<': ['<=', '>='], '<=': ['<', '>'], '>': ['>=', '<='], '>=': ['>', '<'],
    '==': ['!='], '!=': ['=='],
    # arithmetic
    '+': ['-'], '-': ['+'], '*': ['+'], '//': ['/', '*'],
    '+=': ['-='], '-=': ['+='],
    # Boolean
    'and': ['or'], 'or': ['and'], 'True': ['False'], 'False': ['True'],
}


def replacements(tokens, i):
    """All replacement texts for token i (empty list = not mutated)."""
    tok = tokens[i]
    if tok.type == tokenize.NUMBER:                       # constants: n+1, n-1
        return [str(int(tok.string) + 1), str(int(tok.string) - 1)]
    if tok.string == 'in':
        return [] if tokens[i - 1].string == 'not' else ['not in']
    if tok.string == 'not' and tokens[i + 1].string == 'in':
        return ['']                                       # not in -> in
    if tok.string == 'if' and tokens[i + 2].string == ':':
        return ['if not']                                 # if flag: -> if not flag:
    return RULES.get(tok.string, [])


def all_mutants():
    number = 0
    for name in FILES:
        source = (ROOT / name).read_text(encoding='utf-8')
        lines = source.splitlines(keepends=True)
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        for i, tok in enumerate(tokens):
            for new in replacements(tokens, i):
                number += 1
                row, col = tok.start
                old_line = lines[row - 1]
                new_line = old_line[:col] + new + old_line[tok.end[1]:]
                mutated = ''.join(lines[:row - 1] + [new_line] + lines[row:])
                yield {'id': f'M{number:02}', 'file': name, 'line': row,
                       'original': ' '.join(old_line.split()),
                       'modified': ' '.join(new_line.split())}, mutated


def run(project, suite):
    """Return (outcome, list of failing tests)."""
    command = [sys.executable, '-m', 'pytest', '-q', '--tb=no', '-rf',
               '-p', 'no:cacheprovider', *SUITES[suite]]
    try:
        done = subprocess.run(command, cwd=project, timeout=TIMEOUT,
                              capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        return 'timeout', []
    killers = re.findall(r'^FAILED \S*?/(\S+?::\S+)', done.stdout, re.M)
    if done.returncode == 0:
        return 'survived', []
    if done.returncode == 1 and killers:
        return 'killed', killers
    raise SystemExit(f'pytest did not run normally:\n{done.stdout}{done.stderr}')


def make_copy(project):
    skip = shutil.ignore_patterns('__pycache__', '.pytest_cache')
    for folder in ('bookstore', 'tests'):
        shutil.copytree(ROOT / folder, project / folder, ignore=skip)
    shutil.copy(ROOT / 'pytest.ini', project)
    return project


def test_mutant(mutant, code, copies):
    try:
        compile(code, mutant['file'], 'exec')
    except SyntaxError:
        mutant.update(starter='invalid', expanded='invalid')
        return mutant
    project = copies.get()                    # private copy, one mutant at a time
    target = project / mutant['file']
    clean = target.read_text(encoding='utf-8')
    try:
        target.write_text(code, encoding='utf-8')
        for suite in SUITES:
            mutant[suite], killers = run(project, suite)
            mutant[f'{suite}_killers'] = ' | '.join(killers)
    finally:
        target.write_text(clean, encoding='utf-8')
        copies.put(project)
    return mutant


def main(output):
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(WORKERS) as pool:
        copies = queue.Queue()
        for n in range(WORKERS):
            copies.put(make_copy(Path(tmp) / f'copy{n}'))

        project = copies.get()
        for suite in SUITES:                  # both suites must be green first
            outcome, killers = run(project, suite)
            if outcome != 'survived':
                raise SystemExit(f'{suite} suite fails without mutation: {killers}')
        copies.put(project)

        results = []
        for mutant in pool.map(lambda pair: test_mutant(*pair, copies), all_mutants()):
            results.append(mutant)
            print(f"{mutant['id']} {mutant['file']}:{mutant['line']:<3} "
                  f"{mutant['starter']:9} {mutant['expanded']:9} "
                  f"{mutant['original']}  =>  {mutant['modified']}", flush=True)

    fields = ['id', 'file', 'line', 'original', 'modified', 'starter', 'expanded',
              'starter_killers', 'expanded_killers']
    with open(output, 'w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fields)
        writer.writeheader()
        writer.writerows(results)

    print()
    for suite in SUITES:
        outcomes = [m[suite] for m in results]
        killed, survived = outcomes.count('killed'), outcomes.count('survived')
        print(f'{suite}: {len(results)} mutants, {killed} killed, {survived} survived, '
              f"{outcomes.count('invalid')} invalid, {outcomes.count('timeout')} timeout, "
              f'score before equivalence review = '
              f'{100 * killed / (killed + survived):.1f}%')


if __name__ == '__main__':
    main(sys.argv[1])
