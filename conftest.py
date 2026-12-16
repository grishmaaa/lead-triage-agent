"""Make the repo root importable for tests (pytest adds conftest dirs to sys.path)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))