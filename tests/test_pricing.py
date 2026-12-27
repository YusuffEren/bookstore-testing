"""Pricing: requirements PR-1 .. PR-6 (EP, BVA and decision tables)."""
from itertools import product

import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee
from spec_tables import (DISCOUNT_COMPLETE, DISCOUNT_REDUCED,
                         SHIPPING_COMPLETE, SHIPPING_REDUCED, matches, rows)

FLAGS = list(product([True, False], repeat=2))


# PR-1: negative subtotals are rejected, zero is the smallest valid subtotal

@pytest.mark.req('PR-1')
@pytest.mark.parametrize('subtotal', [-5000, -1])
@pytest.mark.parametrize('function', [discount_rate, shipping_fee])
@pytest.mark.parametrize('flag1, flag2', FLAGS)
def test_negative_subtotal_is_rejected(function, subtotal, flag1, flag2):
    with pytest.raises(ValueError):
        function(subtotal, flag1, flag2)


@pytest.mark.req('PR-1')
def test_order_total_rejects_negative_subtotal():
    with pytest.raises(ValueError):
        order_total(-1, False, False, False)


@pytest.mark.req('PR-1')
def test_zero_subtotal_is_valid():
    assert discount_rate(0, False, False) == 0
    assert shipping_fee(0, False, False) == 1000
    assert order_total(0, False, False, False) == 1000


# PR-2 / PR-3: discount decision table, run with one typical value and with the
# value closest to the threshold on each side

@pytest.mark.req('PR-2', 'PR-3')
@pytest.mark.parametrize('high, low', [(12000, 5000), (10000, 9999)],
                         ids=['typical', 'boundary'])
@pytest.mark.parametrize('rule, conditions, percent', rows(DISCOUNT_COMPLETE))
def test_discount_decision_table(rule, conditions, percent, high, low):
    over_threshold, premium, coupon = conditions
    subtotal = high if over_threshold else low
    assert discount_rate(subtotal, premium, coupon) == percent


# PR-4 / PR-5: shipping decision table, same idea with the 15 000 threshold

@pytest.mark.req('PR-4', 'PR-5')
@pytest.mark.parametrize('high, low', [(20000, 5000), (15000, 14999)],
                         ids=['typical', 'boundary'])
@pytest.mark.parametrize('rule, conditions, cents', rows(SHIPPING_COMPLETE))
def test_shipping_decision_table(rule, conditions, cents, high, low):
    over_threshold, premium, express = conditions
    subtotal = high if over_threshold else low
    assert shipping_fee(subtotal, premium, express) == cents


# The reduction itself is tested: every complete rule must be covered by exactly
# one reduced rule, and both must give the same action.

@pytest.mark.req('PR-2', 'PR-3', 'PR-4', 'PR-5')
@pytest.mark.parametrize('complete, reduced', [
    (DISCOUNT_COMPLETE, DISCOUNT_REDUCED),
    (SHIPPING_COMPLETE, SHIPPING_REDUCED),
], ids=['discount', 'shipping'])
def test_reduced_table_is_equivalent_to_complete_table(complete, reduced):
    for rule, conditions, action in rows(complete):
        hits = [r_action for _, pattern, r_action in rows(reduced)
                if matches(pattern, conditions)]
        assert hits == [action], rule


# PR-6: total = subtotal - floor(discount) + shipping(original subtotal)
# Expected values were calculated by hand; the working is in the comment.

@pytest.mark.req('PR-6')
@pytest.mark.parametrize('subtotal, premium, coupon, express, expected', [
    (999, False, True, False, 1950),      # 5% = 49.95 -> 49;   950 + 1000
    (9999, True, False, False, 9500),     # 10% = 999.9 -> 999; 9000 + 500
    (10001, True, False, False, 9001),    # 15% = 1500.15 -> 1500; 8501 + 500
    (4000, False, False, True, 5500),     # no discount;        4000 + 1500
    (15000, True, False, False, 12750),   # 15% = 2250; free although 12750 < 15000
    (15000, False, True, True, 14250),    # 5% = 750;   free although 14250 < 15000
])
def test_order_total(subtotal, premium, coupon, express, expected):
    assert order_total(subtotal, premium, coupon, express) == expected
