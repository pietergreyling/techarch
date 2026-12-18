"""The "place order" use case and the port it needs from the outside world."""

from decimal import Decimal
from typing import Protocol

from sample_app.domain.order import Order, OrderLine


class OrderRepository(Protocol):
    """Port implemented by the infrastructure layer."""

    def save(self, order: Order) -> None: ...

    def get(self, order_id: str) -> Order | None: ...


class PlaceOrder:
    def __init__(self, repository: OrderRepository) -> None:
        self._repository = repository

    def execute(self, order_id: str, items: list[tuple[str, int, Decimal]]) -> Order:
        if self._repository.get(order_id) is not None:
            raise ValueError(f"order {order_id} already exists")
        order = Order(order_id)
        for sku, quantity, unit_price in items:
            order.add_line(OrderLine(sku, quantity, unit_price))
        self._repository.save(order)
        return order
