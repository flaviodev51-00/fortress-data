from decimal import Decimal

import pytest

from fortress.domain.logistics.inventory import (
    InsufficientStockError,
    InventoryBalance,
    InventoryError,
    MovementType,
    StockMovement,
)


def test_inbound_movement_increases_stock() -> None:
    balance = InventoryBalance("MAT-001", Decimal("10"), Decimal("5"))
    movement = StockMovement("MAT-001", Decimal("3"), MovementType.INBOUND, "DOC-001")

    updated = balance.apply(movement)

    assert updated.quantity == Decimal("13")
    assert balance.quantity == Decimal("10")


def test_outbound_movement_decreases_stock() -> None:
    balance = InventoryBalance("MAT-001", Decimal("10"), Decimal("5"))
    movement = StockMovement("MAT-001", Decimal("4"), MovementType.OUTBOUND, "DOC-002")

    updated = balance.apply(movement)

    assert updated.quantity == Decimal("6")


def test_outbound_movement_cannot_exceed_available_stock() -> None:
    balance = InventoryBalance("MAT-001", Decimal("2"), Decimal("1"))
    movement = StockMovement("MAT-001", Decimal("3"), MovementType.OUTBOUND, "DOC-003")

    with pytest.raises(InsufficientStockError):
        balance.apply(movement)


def test_replenishment_is_required_below_minimum() -> None:
    balance = InventoryBalance("MAT-001", Decimal("4"), Decimal("5"))

    assert balance.needs_replenishment is True


def test_movement_must_reference_matching_sku() -> None:
    balance = InventoryBalance("MAT-001", Decimal("10"), Decimal("5"))
    movement = StockMovement("MAT-002", Decimal("2"), MovementType.INBOUND, "DOC-004")

    with pytest.raises(InventoryError):
        balance.apply(movement)
