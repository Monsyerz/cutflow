from decimal import Decimal


class Cut:
    def __init__(self, length: float | Decimal, quantity: int):
        self.length = length
        self.quantity = quantity


class Stock:
    def __init__(self, length: float, quantity: int):
        self.length = length
        self.quantity = quantity
