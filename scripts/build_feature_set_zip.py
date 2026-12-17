"""Build the installable GameRig feature-set zip.

Rigify's "Add External Feature Set" operator requires the archive to
contain exactly one base directory (a valid Python identifier) holding
__init__.py and a rigs/**/__init__.py. It extracts to
<user scripts>/rigify/<base directory>/.

Usage:
    python3 scripts/build_feature_set_zip.py [output.zip]

Default output: dist/gamerig.zip
"""

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_NAME = "gamerig"

EXCLUDED_TOP_LEVEL = {".git", "dist", "images", "scripts", "tests"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".zip"}


def build_zip(out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT)
            if rel.parts[0] in EXCLUDED_TOP_LEVEL:
                continue
            if any(part == "__pycache__" or part.startswith(".") for part in rel.parts):
                continue
            if path.suffix in EXCLUDED_SUFFIXES:
                continue
            zf.write(path, f"{BASE_NAME}/{rel.as_posix()}")

    verify_zip(out_path)
    return out_path


def verify_zip(out_path):
    """Mirror Rigify's verify_feature_set_archive() checks."""
    with zipfile.ZipFile(out_path) as zf:
        names = zf.namelist()

    top_levels = {n.split("/")[0] for n in names if n.strip("/")}
    if top_levels != {BASE_NAME}:
        raise ValueError(f"zip must contain only '{BASE_NAME}/', found: {sorted(top_levels)}")
    if f"{BASE_NAME}/__init__.py" not in names:
        raise ValueError(f"zip is missing {BASE_NAME}/__init__.py")
    if not any(
        n.startswith(f"{BASE_NAME}/rigs/") and n.endswith("/__init__.py") for n in names
    ):
        raise ValueError("zip has no rigs/**/__init__.py")


def main(argv):
    out_path = Path(argv[1]) if len(argv) > 1 else ROOT / "dist" / "gamerig.zip"
    built = build_zip(out_path)
    print(f"Built {built} ({built.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
