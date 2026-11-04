#!/usr/bin/env python3
"""Create portable direct comparisons from saved source and agent tables only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.paper_agent_comparison import save

if __name__ == '__main__':
    save()
