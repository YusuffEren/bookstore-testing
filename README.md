# Online Bookstore testing project

The application (`bookstore/`) was supplied with defects. The tests in `tests/` are derived from the
requirements in the project brief, not from the code. Run everything from this directory with Python 3.12.

## Run the final tests

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Expected result: 113 passed.

## What is where

| Path | Content |
|---|---|
| `bookstore/` | corrected application |
| `tests/test_starter.py` | supplied tests, unchanged |
| `tests/spec_tables.py` | decision tables as plain text; the tests execute them directly |
| `tests/test_pricing.py`, `tests/test_orders.py` | tests for PR-1..PR-6 and OR-1..OR-7 |
| `tools/mutate.py` | mutation experiment (every operator on every matching token) |
| `tools/coverage_split.py` | statement and branch coverage as separate percentages |
| `demos/flaky/` | flaky test before and after repair, not part of the test suite |
| `evidence/` | recorded outputs of every experiment |

## Repeat the experiments

    python -m pytest --trace-csv traceability.csv         # requirement -> test -> result
    python tools/coverage_split.py coverage.xml           # after a coverage run
    python tools/mutate.py mutation.csv                   # about one minute
    python demos/flaky/repeat.py                          # 20 runs before / after
    python demos/flaky/repeat.py 1094374924               # repeat one recorded failure

## Older states (Git tags)

| Tag | State |
|---|---|
| `baseline` | original code, untouched |
| `mutation-round1` | suite before the mutation experiment (three mutants survive) |
| `mutation-round2` | suite after it (no mutant survives) |

To see the original failures: `git checkout tests-on-original` and run `python -m pytest`.
