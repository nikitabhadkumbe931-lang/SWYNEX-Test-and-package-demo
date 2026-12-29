"""Runs the original Task 03 tests against the current booking_state.py (checks that the fixes broke nothing).
Usage: python tools/run_task03_regression.py"""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with tempfile.TemporaryDirectory() as tmp:
    shutil.copytree(os.path.join(ROOT, "baseline", "task03_regression"), tmp, dirs_exist_ok=True)
    shutil.copy(os.path.join(ROOT, "booking_state.py"), tmp)
    r = subprocess.run([sys.executable, os.path.join("tests", "run_tests.py")], cwd=tmp, capture_output=True, text=True, encoding="utf-8")
    out = r.stdout
    passed = out.count("RESULT: PASS"); failed = out.count("RESULT: FAIL")
    print(f"Task 03 tests against current booking_state.py: {passed} passed, {failed} failed")
    sys.exit(r.returncode)
