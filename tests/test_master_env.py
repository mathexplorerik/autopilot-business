"""
.env loading test (V16)
master.py must read .env on start, so a key is available in every new terminal,
but a variable already set in the terminal must win over the file.
It uses a throwaway folder and a fake variable name, never the real .env or a real key.
"""

import os
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MASTER = os.path.join(REPO_ROOT, "master.py")

PROBE = (
    "import runpy, os, sys\n"
    "sys.argv = ['master.py', 'help']\n"
    "try:\n"
    "    runpy.run_path(%r, run_name='not_main')\n"
    "except SystemExit:\n"
    "    pass\n"
    "print('RESULT=' + str(os.environ.get('AUTOPILOT_TEST_KEY')))\n"
) % MASTER


def run_in(folder, extra_env=None):
    env = {k: v for k, v in os.environ.items() if k != "AUTOPILOT_TEST_KEY"}
    if extra_env:
        env.update(extra_env)
    env["PYTHONPATH"] = REPO_ROOT
    result = subprocess.run([sys.executable, "-c", PROBE], cwd=folder, env=env,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, "probe failed: " + result.stderr[-600:]
    for line in result.stdout.splitlines():
        if line.startswith("RESULT="):
            return line[len("RESULT="):]
    raise AssertionError("no RESULT line in the output: " + result.stdout[-300:])


def test_master_reads_the_env_file():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, ".env"), "w") as f:
            f.write("AUTOPILOT_TEST_KEY=from_the_file\n")
        value = run_in(tmp)
    assert value == "from_the_file", "master.py did not read the .env file (got " + value + ")"
    print("[PASS] master.py reads a variable from .env on start")


def test_a_variable_already_set_wins_over_the_file():
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, ".env"), "w") as f:
            f.write("AUTOPILOT_TEST_KEY=from_the_file\n")
        value = run_in(tmp, {"AUTOPILOT_TEST_KEY": "from_the_terminal"})
    assert value == "from_the_terminal", "the file overwrote a variable set in the terminal (got " + value + ")"
    print("[PASS] a variable set in the terminal is not overwritten by .env")


def test_no_env_file_is_fine():
    with tempfile.TemporaryDirectory() as tmp:
        value = run_in(tmp)
    assert value == "None", "a variable appeared from nowhere (got " + value + ")"
    print("[PASS] without a .env file master.py still starts")


def run_all():
    tests = [
        test_master_reads_the_env_file,
        test_a_variable_already_set_wins_over_the_file,
        test_no_env_file_is_fine,
    ]
    failed = 0
    for test in tests:
        try:
            test()
        except AssertionError as e:
            failed += 1
            print("[FAIL] " + test.__name__ + ": " + str(e))
        except Exception as e:
            failed += 1
            print("[ERROR] " + test.__name__ + ": " + type(e).__name__ + ": " + str(e))
    print()
    if failed:
        print(str(failed) + "/" + str(len(tests)) + " .env tests FAILED")
    else:
        print("All " + str(len(tests)) + " .env tests PASSED")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run_all() else 1)
