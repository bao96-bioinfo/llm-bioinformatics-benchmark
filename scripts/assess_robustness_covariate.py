#!/usr/bin/env python3
"""Assess the combined robustness experiment after all 396 outcomes exist."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', type=Path, default=ROOT/'data/robustness/covariate-release-001')
    parser.add_argument('--schedule', type=Path, default=ROOT/'data/robustness/schedules/covariate-repeat-01.json')
    parser.add_argument('--runs', type=Path, default=ROOT/'runs/robustness/covariate-001')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    from robustness_covariate.assessment import export_assessment
    result = export_assessment(args.release, args.schedule, args.runs, args.output)
    print(json.dumps(result['counts'], indent=2))


if __name__ == '__main__':
    main()
