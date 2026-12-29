import argparse
from pathlib import Path
from .pipeline import prepare

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(prepare(args.workbook, args.output), "unique jobs in", args.output)
