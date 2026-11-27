"""Inventory domain entities and business rules."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class MovementType(StrEnum):
    """Supported inventory movement types."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"


class InventoryError(ValueError):
    """Base exception for inventory domain violations."""


class InsufficientStockError(InventoryError):
    """Raised when an outbound movement exceeds available stock."""


@dataclass(frozen=True, slots=True)
class StockMovement:
    """Represents an immutable inventory movement."""

    sku: str
    quantity: Decimal
    movement_type: MovementType
    reference_id: str

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise InventoryError("SKU cannot be empty.")

        if not self.reference_id.strip():
            raise InventoryError("Reference ID cannot be empty.")

        if not self.quantity.is_finite() or self.quantity <= Decimal("0"):
            raise InventoryError("Movement quantity must be a positive finite value.")


@dataclass(frozen=True, slots=True)
class InventoryBalance:
    """Represents the current balance of a material."""

    sku: str
    quantity: Decimal
    minimum_quantity: Decimal

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise InventoryError("SKU cannot be empty.")

        if not self.quantity.is_finite() or self.quantity < Decimal("0"):
            raise InventoryError("Stock quantity cannot be negative or non-finite.")

        if not self.minimum_quantity.is_finite() or self.minimum_quantity < Decimal("0"):
            raise InventoryError("Minimum quantity cannot be negative or non-finite.")

    @property
    def needs_replenishment(self) -> bool:
        """Return whether stock is below its minimum threshold."""
        return self.quantity < self.minimum_quantity

    def apply(self, movement: StockMovement) -> InventoryBalance:
        """Apply a movement and return a new inventory balance."""
        if movement.sku != self.sku:
            raise InventoryError("Movement SKU does not match inventory SKU.")

        if movement.movement_type is MovementType.INBOUND:
            new_quantity = self.quantity + movement.quantity
        else:
            if movement.quantity > self.quantity:
                raise InsufficientStockError(f"Insufficient stock for SKU {self.sku}.")
            new_quantity = self.quantity - movement.quantity

        return InventoryBalance(
            sku=self.sku,
            quantity=new_quantity,
            minimum_quantity=self.minimum_quantity,
        )
