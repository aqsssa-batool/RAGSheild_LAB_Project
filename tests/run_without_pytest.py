"""Fallback runner if pytest is not installed:  python tests/run_without_pytest.py"""
import importlib, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import conftest  # noqa: F401  (sets env + sys.path)
fails = 0
for f in sorted(Path(__file__).parent.glob("test_*.py")):
    mod = importlib.import_module(f.stem)
    for n in sorted(x for x in dir(mod) if x.startswith("test_")):
        try:
            getattr(mod, n)(); print("PASS", f.stem, n)
        except Exception:
            fails += 1; print("FAIL", f.stem, n); traceback.print_exc()
sys.exit(1 if fails else 0)
