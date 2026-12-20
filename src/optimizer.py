"""Core inventory optimization calculations (ABC, EOQ, Safety Stock, ROP)."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from statistics import NormalDist

DAYS_PER_YEAR = 365
_STANDARD_NORMAL = NormalDist(mu=0.0, sigma=1.0)


@dataclass(frozen=True)
class SKUInput:
    """Input operational parameters for a single SKU."""

    sku: str
    category: str
    avg_daily_demand: float
    daily_demand_std: float
    unit_cost: float
    order_cost: float
    holding_rate: float
    lead_time_days: int
    current_stock: float


@dataclass(frozen=True)
class InventoryPolicy:
    """Calculated replenishment policy and ABC classification for a SKU."""

    sku: str
    category: str
    annual_demand: float
    annual_consumption_value: float
    abc_class: str
    eoq: float
    safety_stock: float
    reorder_point: float
    current_stock: float
    action_status: str
    estimated_annual_inventory_cost: float


def load_skus(csv_path: Path) -> list[SKUInput]:
    """Load and validate SKU records from a CSV file."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Input file not found: {csv_path}")

    records: list[SKUInput] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            item = SKUInput(
                sku=row["sku"].strip(),
                category=row["category"].strip(),
                avg_daily_demand=float(row["avg_daily_demand"]),
                daily_demand_std=float(row["daily_demand_std"]),
                unit_cost=float(row["unit_cost_usd"]),
                order_cost=float(row["order_cost_usd"]),
                holding_rate=float(row["holding_rate"]),
                lead_time_days=int(row["lead_time_days"]),
                current_stock=float(row["current_stock"]),
            )
            _validate_sku(item)
            records.append(item)

    if not records:
        raise ValueError("Input CSV contains no SKU rows.")
    return records


def _validate_sku(item: SKUInput) -> None:
    if item.avg_daily_demand < 0 or item.daily_demand_std < 0:
        raise ValueError(f"Demand parameters cannot be negative for {item.sku}.")
    if item.unit_cost <= 0 or item.order_cost <= 0 or item.holding_rate <= 0:
        raise ValueError(f"Cost and holding parameters must be positive for {item.sku}.")
    if item.lead_time_days < 0 or item.current_stock < 0:
        raise ValueError(f"Lead time and stock cannot be negative for {item.sku}.")


def calculate_eoq(annual_demand: float, order_cost: float, holding_cost_per_unit: float) -> float:
    """Compute Economic Order Quantity: sqrt((2 * D * S) / H)."""
    if annual_demand <= 0:
        return 0.0
    return math.sqrt((2.0 * annual_demand * order_cost) / holding_cost_per_unit)


def calculate_safety_stock(
    daily_demand_std: float,
    lead_time_days: int,
    service_level: float,
) -> float:
    """Compute safety stock under stochastic demand: Z * sigma_d * sqrt(L)."""
    if not 0.5 < service_level < 1.0:
        raise ValueError("service_level must be strictly between 0.5 and 1.0.")
    if lead_time_days == 0 or daily_demand_std == 0:
        return 0.0
    z_score = _STANDARD_NORMAL.inv_cdf(service_level)
    return z_score * daily_demand_std * math.sqrt(lead_time_days)


def optimize_inventory(skus: list[SKUInput], service_level: float = 0.95) -> list[InventoryPolicy]:
    """Run ABC classification and replenishment calculations for all SKUs."""
    consumption_by_sku = {
        item.sku: item.avg_daily_demand * DAYS_PER_YEAR * item.unit_cost
        for item in skus
    }
    total_consumption = sum(consumption_by_sku.values())
    sorted_items = sorted(skus, key=lambda x: consumption_by_sku[x.sku], reverse=True)

    abc_map: dict[str, str] = {}
    cumulative = 0.0
    for item in sorted_items:
        share = consumption_by_sku[item.sku] / total_consumption if total_consumption > 0 else 0.0
        prev_cum = cumulative
        cumulative += share
        if prev_cum < 0.80:
            abc_map[item.sku] = "A"
        elif prev_cum < 0.95:
            abc_map[item.sku] = "B"
        else:
            abc_map[item.sku] = "C"

    policies: list[InventoryPolicy] = []
    for item in sorted_items:
        annual_demand = item.avg_daily_demand * DAYS_PER_YEAR
        holding_cost = item.unit_cost * item.holding_rate
        eoq = calculate_eoq(annual_demand, item.order_cost, holding_cost)
        safety_stock = calculate_safety_stock(
            item.daily_demand_std, item.lead_time_days, service_level
        )
        rop = (item.avg_daily_demand * item.lead_time_days) + safety_stock
        status = "REORDER_NOW" if item.current_stock <= rop else "OK"

        annual_order_cost = (annual_demand / eoq) * item.order_cost if eoq > 0 else 0.0
        annual_holding_cost = ((eoq / 2.0) + safety_stock) * holding_cost
        total_inv_cost = annual_order_cost + annual_holding_cost

        policies.append(
            InventoryPolicy(
                sku=item.sku,
                category=item.category,
                annual_demand=round(annual_demand, 2),
                annual_consumption_value=round(consumption_by_sku[item.sku], 2),
                abc_class=abc_map[item.sku],
                eoq=round(eoq, 2),
                safety_stock=round(safety_stock, 2),
                reorder_point=round(rop, 2),
                current_stock=round(item.current_stock, 2),
                action_status=status,
                estimated_annual_inventory_cost=round(total_inv_cost, 2),
            )
        )
    return policies


def export_policies_csv(policies: list[InventoryPolicy], output_path: Path) -> None:
    """Write calculated inventory policies to a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "sku",
        "category",
        "abc_class",
        "annual_demand",
        "annual_consumption_value",
        "eoq",
        "safety_stock",
        "reorder_point",
        "current_stock",
        "action_status",
        "estimated_annual_inventory_cost",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for p in policies:
            writer.writerow(
                {
                    "sku": p.sku,
                    "category": p.category,
                    "abc_class": p.abc_class,
                    "annual_demand": p.annual_demand,
                    "annual_consumption_value": p.annual_consumption_value,
                    "eoq": p.eoq,
                    "safety_stock": p.safety_stock,
                    "reorder_point": p.reorder_point,
                    "current_stock": p.current_stock,
                    "action_status": p.action_status,
                    "estimated_annual_inventory_cost": p.estimated_annual_inventory_cost,
                }
            )
