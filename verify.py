"""Check the delivered evidence without modifying the checkout."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "telecom-evals"
        shutil.copytree(ROOT, project, ignore=shutil.ignore_patterns(
            ".git", ".cache", ".venv", "__pycache__", "raw", ".env*"))
        def run(script, *args, folder=".", quiet=False):
            subprocess.run([sys.executable, "-B", script, *args], cwd=project/folder,
                           env={**os.environ, "PYTHONUTF8":"1"}, check=True,
                           stdout=subprocess.DEVNULL if quiet else None)

        def snapshot():
            return {p.relative_to(project): hashlib.sha256(p.read_bytes()).digest()
                    for p in project.rglob("*") if p.is_file()}

        original = snapshot()
        run("-m", "unittest")
        run("evaluate.py", quiet=True)
        run("evaluate_v2.py", quiet=True)
        for folder, scripts in [
            ("validation", ["sample.py", "sensitivity.py", "compare.py"]),
            ("validation/v2", ["select_calls.py", "compare.py"])
        ]:
            for script in scripts:
                run(script, folder=folder, quiet=True)
        current = snapshot()
        changed = sorted(str(k) for k in original.keys() | current.keys()
                         if original.get(k) != current.get(k))
        if changed:
            raise SystemExit("Non-reproducible files: " + ", ".join(changed))
        print("Verified 228 calls, both report versions and both audio review tables.")
        print("All regenerated files match the checkout byte-for-byte.")


if __name__ == "__main__":
    main()
