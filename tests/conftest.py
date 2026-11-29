# tests/conftest.py
# Root conftest — ensures src/ is importable from anywhere.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
