#!/usr/bin/env python3
"""Convert EuRoC ground truth CSV to TUM without changing timestamps."""
import argparse
from pathlib import Path
from trajectory_io import euroc_to_tum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.source.open(encoding="utf-8") as source:
        # Exclusive creation protects existing results.
        with args.destination.open("x", encoding="utf-8") as destination:
            count = euroc_to_tum(source, destination)
    print(f"Converted {count} poses to {args.destination}")


if __name__ == "__main__":
    main()