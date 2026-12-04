"""Stock Gate (Right Product).

Runs BEFORE ranking. Any offer that needs something with 0 units left is
removed, so the ranker can promote the next-best offer instead.
"""

from ports.interfaces import InventoryProvider


def is_in_stock(offer: dict, flight_id: str, inventory: InventoryProvider, override: dict) -> bool:
    for key in offer["inventory_keys"]:
        # The demo toggle (stock_override) wins over the inventory provider.
        units = override[key] if key in override else inventory.get_stock(flight_id, key)
        if units <= 0:
            return False
    return True


def apply_stock_gate(offers: list[dict], flight_id: str, inventory: InventoryProvider,
                     override: dict) -> tuple[list[dict], list[dict]]:
    """Return (in_stock_offers, sold_out_offers)."""
    kept, sold_out = [], []
    for offer in offers:
        if is_in_stock(offer, flight_id, inventory, override):
            kept.append(offer)
        else:
            sold_out.append(offer)
    return kept, sold_out
