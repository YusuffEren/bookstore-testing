"""Decision tables copied from section 4 of the brief, NOT from the code.

They are kept as plain text so that the table in the report and the table the
tests execute are the same thing.  T/F = condition holds or not, '-' = don't care.
"""

DISCOUNT_COMPLETE = """
rule  >=10000  premium  coupon  percent
D1    T        T        T       15
D2    T        T        F       15
D3    T        F        T       5
D4    T        F        F       0
D5    F        T        T       10
D6    F        T        F       10
D7    F        F        T       5
D8    F        F        F       0
"""

DISCOUNT_REDUCED = """
rule  >=10000  premium  coupon  percent
RD1   T        T        -       15
RD2   F        T        -       10
RD3   -        F        T       5
RD4   -        F        F       0
"""

SHIPPING_COMPLETE = """
rule  >=15000  premium  express  cents
S1    T        T        T        0
S2    T        T        F        0
S3    T        F        T        0
S4    T        F        F        0
S5    F        T        T        500
S6    F        T        F        500
S7    F        F        T        1500
S8    F        F        F        1000
"""

SHIPPING_REDUCED = """
rule  >=15000  premium  express  cents
RS1   T        -        -        0
RS2   F        T        -        500
RS3   F        F        T        1500
RS4   F        F        F        1000
"""


def rows(table):
    """Return [(rule, (cond1, cond2, cond3), action), ...]."""
    cell = {'T': True, 'F': False, '-': None}
    result = []
    for line in table.strip().splitlines()[1:]:
        rule, c1, c2, c3, action = line.split()
        result.append((rule, (cell[c1], cell[c2], cell[c3]), int(action)))
    return result


def matches(pattern, conditions):
    """A don't-care cell (None) matches both True and False."""
    return all(p is None or p == c for p, c in zip(pattern, conditions))
