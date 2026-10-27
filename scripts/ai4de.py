#!/usr/bin/env python3
"""Run the local package without installing it globally."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from ai4de.cli import main

if __name__ == '__main__':
    raise SystemExit(main())
