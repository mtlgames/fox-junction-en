"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 1 if any job fails.

    python -X utf8 tools/check.py

The jobs don't depend on each other, so they run at the same time; each one's output prints when it ends.
Add a job to JOBS as phases bring new checks (batches.py check, romdiff...)."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
JOBS = {
    "tests": PY + ["-m", "pytest", "-q", "tests"],
    "text": PY + ["tools/batches.py", "lint"],
    "graphics": PY + ["tools/gfx.py", "--check"],
    "disc": PY + ["tools/verify_build.py"],  # builds build/ once; no other job writes or reads it
}


def run(item):
    name, cmd = item
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return name, p.returncode, (p.stdout + p.stderr).strip()


def main():
    failed = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, code, out in pool.map(run, JOBS.items()):
            print(f"== {name}: {'ok' if code == 0 else f'FAILED (exit {code})'}\n{out}")
            if code:
                failed.append(name)
    if failed:
        sys.exit("check failed: " + ", ".join(failed))
    print("check ok")


if __name__ == "__main__":
    main()
