"""Inventory and order lifecycle: requirements OR-1 .. OR-7."""
from itertools import product

import pytest

from bookstore.orders import Bookstore


# OR-1: quantity / stock boundaries that must be accepted

@pytest.mark.req('OR-1')
@pytest.mark.parametrize('stock, quantity', [
    (5, 1),    # smallest valid quantity
    (5, 4),    # one below the available stock
    (5, 5),    # exactly the available stock
    (1, 1),    # both boundaries at the same time
])
def test_quantity_up_to_the_stock_is_accepted(stock, quantity):
    shop = Bookstore({'A': stock})
    shop.place('O1', 'A', quantity, 1000)
    assert shop.stock == {'A': stock - quantity}


@pytest.mark.req('OR-1')
def test_smallest_valid_unit_price_is_accepted(shop):
    assert shop.place('O1', 'A', 1, 1, False, False, False) == 1001


# OR-2: each invalid class alone, so one fault cannot hide another

@pytest.mark.req('OR-2')
@pytest.mark.parametrize('order_id, sku, quantity, unit_price', [
    pytest.param('OLD', 'A', 1, 1000, id='duplicate-id'),
    pytest.param('NEW', 'Z', 1, 1000, id='unknown-sku'),
    pytest.param('NEW', 'A', 0, 1000, id='quantity-zero'),
    pytest.param('NEW', 'A', -1, 1000, id='quantity-negative'),
    pytest.param('NEW', 'A', 1, 0, id='price-zero'),
    pytest.param('NEW', 'A', 1, -1, id='price-negative'),
    pytest.param('NEW', 'A', 5, 1000, id='one-more-than-stock'),
    pytest.param('NEW', 'C', 1, 1000, id='empty-stock'),
])
def test_invalid_order_is_rejected_without_side_effects(
        shop, frozen, order_id, sku, quantity, unit_price):
    shop.place('OLD', 'A', 1, 1000)          # leaves four of A
    before = frozen(shop)
    with pytest.raises(ValueError):
        shop.place(order_id, sku, quantity, unit_price)
    assert frozen(shop) == before


# OR-3: effects of a successful order

@pytest.mark.req('OR-3', 'PR-6')
def test_successful_order_updates_stock_total_and_status(shop):
    # 3 * 4000 = 12000; premium 15% = 1800; premium shipping 500
    returned = shop.place('O1', 'A', 3, 4000, premium=True)
    assert returned == 10700
    assert shop.orders['O1']['total'] == 10700
    assert shop.orders['O1']['status'] == 'PLACED'
    assert shop.stock == {'A': 2, 'B': 1, 'C': 0}


# Added after mutation round 1: mutants M45, M46 and M47 changed a default flag
# to True and survived, because no test checked the total of an order placed
# without flags.  Such an order is a plain one: no discount, standard shipping.

@pytest.mark.req('OR-3', 'PR-3', 'PR-5')
def test_order_without_flags_is_priced_as_a_plain_order(shop):
    # 2 * 2000 = 4000; no discount; standard shipping 1000
    assert shop.place('O1', 'A', 2, 2000) == 5000


# OR-4 / OR-5: valid transitions

@pytest.mark.req('OR-4')
def test_shipping_changes_status_but_not_stock(shop):
    shop.place('O1', 'A', 2, 1000)
    shop.ship('O1')
    assert shop.orders['O1']['status'] == 'SHIPPED'
    assert shop.stock['A'] == 3


@pytest.mark.req('OR-5')
def test_cancelling_restores_only_that_orders_stock(shop):
    shop.place('O1', 'A', 2, 1000)
    shop.place('O2', 'A', 1, 1000)
    shop.cancel('O1')
    assert shop.orders['O1']['status'] == 'CANCELLED'
    assert shop.orders['O2']['status'] == 'PLACED'
    assert shop.stock['A'] == 4


# OR-6: the four invalid cells of the state-transition table

@pytest.mark.req('OR-6')
@pytest.mark.parametrize('first, second', [
    ('ship', 'ship'), ('ship', 'cancel'), ('cancel', 'ship'), ('cancel', 'cancel'),
])
def test_terminal_states_reject_every_transition(shop, frozen, first, second):
    shop.place('O1', 'A', 2, 1000)
    getattr(shop, first)('O1')
    before = frozen(shop)
    with pytest.raises(ValueError):
        getattr(shop, second)('O1')
    assert frozen(shop) == before


# OR-4..OR-6 again, for every possible history of up to four actions (30 in all).
# The first action decides the final state; all later ones must be refused.

HISTORIES = [h for n in range(1, 5) for h in product(['ship', 'cancel'], repeat=n)]


@pytest.mark.req('OR-4', 'OR-5', 'OR-6')
@pytest.mark.parametrize('history', HISTORIES, ids='-'.join)
def test_only_the_first_action_counts(shop, history):
    shop.place('O1', 'A', 2, 1000)
    refused = 0
    for action in history:
        try:
            getattr(shop, action)('O1')
        except ValueError:
            refused += 1
    final = {'ship': ('SHIPPED', 3), 'cancel': ('CANCELLED', 5)}[history[0]]
    assert (shop.orders['O1']['status'], shop.stock['A']) == final
    assert refused == len(history) - 1


# OR-7: unknown order IDs

@pytest.mark.req('OR-7')
@pytest.mark.parametrize('action', ['ship', 'cancel'])
def test_unknown_order_id_raises_key_error(shop, frozen, action):
    shop.place('O1', 'A', 1, 1000)
    before = frozen(shop)
    with pytest.raises(KeyError):
        getattr(shop, action)('NOPE')
    assert frozen(shop) == before
