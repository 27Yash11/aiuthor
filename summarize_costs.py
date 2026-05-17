"""
Cost ledger summary script.

Reads traces/token_usage.jsonl and produces a formatted cost summary table.

Usage:
    python summarize_costs.py
    python summarize_costs.py --ledger traces/token_usage.jsonl
"""

import json
import os
import argparse
from collections import defaultdict


def summarize_costs(ledger_path: str = "traces/token_usage.jsonl"):
    if not os.path.exists(ledger_path):
        print(f"No ledger found at {ledger_path}")
        return

    records = []
    with open(ledger_path) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    if not records:
        print("No token usage records found.")
        return

    # Aggregate by model
    by_model = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0})
    total = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0}

    for r in records:
        model = r.get("model", "unknown")
        by_model[model]["calls"]         += 1
        by_model[model]["input_tokens"]  += r.get("input_tokens", 0)
        by_model[model]["output_tokens"] += r.get("output_tokens", 0)
        by_model[model]["cost"]          += r.get("estimated_cost", 0.0)
        total["calls"]         += 1
        total["input_tokens"]  += r.get("input_tokens", 0)
        total["output_tokens"] += r.get("output_tokens", 0)
        total["cost"]          += r.get("estimated_cost", 0.0)

    # Print table
    print(f"\n{'='*72}")
    print(f"  TOKEN & COST LEDGER SUMMARY")
    print(f"  Source: {ledger_path}  |  Total calls: {total['calls']}")
    print(f"{'='*72}")
    print(f"  {'Model':<30} {'Calls':>6} {'Input Tok':>10} {'Output Tok':>11} {'Cost (USD)':>12}")
    print(f"  {'-'*30} {'-'*6} {'-'*10} {'-'*11} {'-'*12}")

    for model, stats in sorted(by_model.items()):
        print(
            f"  {model:<30} {stats['calls']:>6} "
            f"{stats['input_tokens']:>10,} {stats['output_tokens']:>11,} "
            f"${stats['cost']:>11.6f}"
        )

    print(f"  {'-'*30} {'-'*6} {'-'*10} {'-'*11} {'-'*12}")
    print(
        f"  {'TOTAL':<30} {total['calls']:>6} "
        f"{total['input_tokens']:>10,} {total['output_tokens']:>11,} "
        f"${total['cost']:>11.6f}"
    )
    print(f"{'='*72}\n")

    # Save JSON summary
    summary_path = ledger_path.replace(".jsonl", "_summary.json")
    summary = {
        "total_calls":         total["calls"],
        "total_input_tokens":  total["input_tokens"],
        "total_output_tokens": total["output_tokens"],
        "total_cost_usd":      round(total["cost"], 6),
        "by_model":            {
            m: {
                "calls":         s["calls"],
                "input_tokens":  s["input_tokens"],
                "output_tokens": s["output_tokens"],
                "cost_usd":      round(s["cost"], 6)
            }
            for m, s in by_model.items()
        }
    }
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Summary saved to {summary_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", default="traces/token_usage.jsonl")
    args = parser.parse_args()
    summarize_costs(args.ledger)
