import copy
import csv

import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    """A fresh shop for every test: five of A, one of B, none of C."""
    return Bookstore({'A': 5, 'B': 1, 'C': 0})


@pytest.fixture
def frozen():
    """Return a function giving an independent copy of the whole shop state."""
    return lambda shop: copy.deepcopy((shop.stock, shop.orders))


# --- traceability -----------------------------------------------------------
# `pytest --trace-csv FILE` writes requirement -> test -> result, taken from the
# @pytest.mark.req markers, so the matrix in the report cannot go out of date.

def pytest_addoption(parser):
    parser.addoption('--trace-csv', metavar='FILE',
                     help='write the requirement traceability matrix to FILE')


def pytest_configure(config):
    config.trace_rows = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when == 'call':
        for marker in item.iter_markers('req'):
            for req in marker.args:
                item.config.trace_rows.append((req, item.nodeid, report.outcome))


def pytest_sessionfinish(session):
    target = session.config.getoption('--trace-csv')
    if target:
        with open(target, 'w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(['requirement', 'test', 'outcome'])
            writer.writerows(sorted(session.config.trace_rows))
