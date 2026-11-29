"""Build report.md, tables/, figures/, mapping.csv and index.md from a results folder.

  python scripts/analyze_matrix.py results/<run>            (folder with summary.csv)
  python scripts/analyze_matrix.py results/<run>/summary.csv
"""
import argparse
from pathlib import Path

from src.evaluation.analysis import build_report
from src.evaluation.results import RunDir


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", help="results folder or its summary.csv")
    args = p.parse_args()
    path = Path(args.path)
    folder = path.parent if path.suffix == ".csv" else path
    run = RunDir(folder)
    report = build_report(run.summary_csv, run.path)
    run.write_manifest()
    run.write_mapping()
    index = run.write_index()
    print("wrote", report)
    print("wrote", index, "and", run.path / "mapping.csv")


if __name__ == "__main__":
    main()
