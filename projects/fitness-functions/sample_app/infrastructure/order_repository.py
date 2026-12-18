"""In-memory adapter for the OrderRepository port."""

from sample_app.application.place_order import OrderRepository
from sample_app.domain.order import Order


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def save(self, order: Order) -> None:
        self._orders[order.order_id] = order

    def get(self, order_id: str) -> Order | None:
        return self._orders.get(order_id)
