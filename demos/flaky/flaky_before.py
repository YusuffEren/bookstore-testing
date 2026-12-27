"""UNSTABLE ON PURPOSE - not collected by the normal test run.

One copy is left and two customers are waiting; the first one should get it.
"""
from bookstore.orders import Bookstore


def test_first_customer_in_the_queue_gets_the_last_copy():
    shop = Bookstore({'A': 1})
    waiting = {'ayse', 'mert'}              # a set does not remember who was first
    for customer in waiting:
        try:
            shop.place(customer, 'A', 1, 1000)
        except ValueError:
            pass                            # sold out
    assert list(shop.orders) == ['ayse']
