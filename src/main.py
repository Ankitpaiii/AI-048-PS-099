"""
main.py — CLI entry point for the Freight Exchange system.
Owned by Ankit (main application integration).

Usage:
    python -m src.main --master data/input/master.json \
                        --loads  data/input/loads.json \
                        --events data/input/events.json

Team AI-048 | PS-099
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.engine import Engine


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="AI-048 PS-099 — Freight Exchange Matching Engine"
    )
    p.add_argument(
        "--master",
        required=True,
        help="Path to master data JSON (shippers, carriers, trucks, distances).",
    )
    p.add_argument(
        "--loads",
        required=True,
        help="Path to loads JSON file.",
    )
    p.add_argument(
        "--events",
        required=True,
        help="Path to events JSON file (chronological).",
    )
    p.add_argument(
        "--output",
        default="output",
        help="Output directory for logs and statements (default: output/).",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    for path_str, label in [
        (args.master, "--master"),
        (args.loads, "--loads"),
        (args.events, "--events"),
    ]:
        if not Path(path_str).exists():
            print(f"[ERROR] {label} file not found: {path_str}", file=sys.stderr)
            return 1

    engine = Engine()
    engine._output_dir = args.output

    print("[main] Loading master data …")
    engine.load_master_data(args.master)

    print("[main] Posting loads …")
    engine.load_loads(args.loads)

    print("[main] Replaying events …")
    engine.replay_events(args.events)

    print("[main] Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
