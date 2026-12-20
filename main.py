"""CLI entrypoint for the Supply Chain Inventory Optimizer."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.optimizer import export_policies_csv, load_skus, optimize_inventory


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compute ABC classification, EOQ, Safety Stock, and ROP from SKU data."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sample_inventory.csv"),
        help="Path to input CSV with SKU operational metrics.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output/inventory_policy.csv"),
        help="Path where the optimized inventory policy CSV will be saved.",
    )
    parser.add_argument(
        "--service-level",
        type=float,
        default=0.95,
        help="Target cycle service level between 0.5 and 1.0 (default: 0.95).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    skus = load_skus(args.input)
    policies = optimize_inventory(skus, service_level=args.service_level)
    export_policies_csv(policies, args.output)

    reorder_count = sum(1 for p in policies if p.action_status == "REORDER_NOW")
    total_cost = sum(p.estimated_annual_inventory_cost for p in policies)

    print(f"Processed SKUs: {len(policies)} | Service Level: {args.service_level:.1%}")
    print(f"SKUs requiring immediate reorder: {reorder_count}")
    print(f"Total estimated annual inventory cost: ${total_cost:,.2f}")
    print("-" * 78)
    print(f"{'SKU':<10} {'ABC':<4} {'EOQ':>8} {'SS':>8} {'ROP':>9} {'Stock':>9} {'Status':<12}")
    print("-" * 78)
    for p in policies:
        print(
            f"{p.sku:<10} {p.abc_class:<4} {p.eoq:>8.1f} {p.safety_stock:>8.1f} "
            f"{p.reorder_point:>9.1f} {p.current_stock:>9.1f} {p.action_status:<12}"
        )
    print(f"\nExported full policy table to: {args.output}")


if __name__ == "__main__":
    main()
