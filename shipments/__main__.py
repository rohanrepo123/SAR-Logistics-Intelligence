import argparse
from pathlib import Path

from .pipeline import prepare


def main():
    parser = argparse.ArgumentParser(
        description="Clean a shipment workbook into a new local folder."
    )
    parser.add_argument("workbook", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        count = prepare(args.workbook, args.destination)
    except (ValueError, OSError, OverflowError) as error:
        parser.error(str(error))
    print(f"Verified {count} shipments in {args.destination}")


if __name__ == "__main__":
    main()
