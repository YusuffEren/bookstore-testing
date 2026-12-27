"""Print statement and branch coverage separately from coverage.xml files.

    python tools/coverage_split.py coverage.xml [more.xml ...]

The 'Cover' column of the terminal report mixes both numbers, so it is not used.
"""
import sys
import xml.etree.ElementTree as ET

for path in sys.argv[1:]:
    root = ET.parse(path).getroot()
    print(path)
    for label, kind in (('statement', 'lines'), ('branch', 'branches')):
        covered, valid = int(root.get(f'{kind}-covered')), int(root.get(f'{kind}-valid'))
        print(f'  {label:9} {covered}/{valid} = {100 * covered / valid:.2f}%')
