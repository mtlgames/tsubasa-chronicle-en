"""check.py: the one-command check (pre-commit hook runs it): every test, then batches.py lint once script/ exists."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd):
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main():
    rc = 0
    if (ROOT / "tests").is_dir():
        r = run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"])
        rc |= r if r != 5 else 0  # 5 = no tests collected
    if (ROOT / "script").is_dir():
        rc |= run([sys.executable, "-X", "utf8", "tools/batches.py", "lint"])
        rc |= run([sys.executable, "-X", "utf8", "tools/export_boxes.py"])  # release.py's boxes step reads it
    sys.exit(1 if rc else 0)


if __name__ == "__main__":
    sys.exit(main())
