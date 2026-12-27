"""Repaired version of flaky_before.py: the queue is a list, so its order is fixed."""
from bookstore.orders import Bookstore


def test_first_customer_in_the_queue_gets_the_last_copy():
    shop = Bookstore({'A': 1})
    waiting = ['ayse', 'mert']              # a list keeps the arrival order
    for customer in waiting:
        try:
            shop.place(customer, 'A', 1, 1000)
        except ValueError:
            pass                            # sold out
    assert list(shop.orders) == ['ayse']
