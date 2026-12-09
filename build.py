"""Dependency-free production build and local checks."""
from pathlib import Path
from shutil import copy2, copytree, rmtree
import re

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
html = (ROOT / "index.html").read_text()

for name in ("styles.css", "refinement.css", "print.css", "script.js"):
    if not (ROOT / name).is_file():
        raise SystemExit(f"Missing required file: {name}")

ids = re.findall(r'\bid="([^"]+)"', html)
if len(ids) != len(set(ids)):
    raise SystemExit("Duplicate HTML IDs found")
for target in re.findall(r'href="#([^"]+)"', html):
    if target not in ids:
        raise SystemExit(f"Broken anchor: #{target}")

if OUT.exists():
    rmtree(OUT)
OUT.mkdir()
for name in ("index.html", "styles.css", "refinement.css", "print.css", "script.js"):
    copy2(ROOT / name, OUT / name)
if (ROOT / "assets").exists():
    copytree(ROOT / "assets", OUT / "assets")
print(f"Build complete: {OUT}")
