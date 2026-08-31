"""Put the prototype's source directory on sys.path so tests can import `compareApi`."""

from __future__ import annotations

import sys
from pathlib import Path

_EXPERIMENT_DIR = Path(__file__).resolve().parents[2] / "experiments" / "api-fingerprint"

sys.path.insert(0, str(_EXPERIMENT_DIR))

DATA_DIR = _EXPERIMENT_DIR / "data"
