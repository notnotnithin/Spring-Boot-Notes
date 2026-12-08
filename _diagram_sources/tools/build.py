"""Build every diagram spec into _diagram_sources/html/<name>.html, check it, and render it.

usage: python build.py [filter ...] [--preview DIR] [--export]

  filter     only names containing one of these substrings
  --preview  render 1x PNGs into DIR for review (not the deliverable)
  --export   render 2x PNGs over Notes/diagrams/<name>.png

Checks are the diagram-design skill's own scripts/self_check.py and scripts/verify_geometry.py.
"""
from __future__ import annotations

import importlib.util
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "_diagram_sources"
HTML = SRC / "html"
PNG = ROOT / "Notes" / "diagrams"
SKILL = pathlib.Path(os.environ.get("DIAGRAM_DESIGN_SKILL", pathlib.Path.home() / ".claude/skills/diagram-design"))
PY = os.environ.get("DIAGRAM_PY", sys.executable)

sys.path.insert(0, str(SRC / "tools"))
import dd  # noqa: E402


def load_specs():
    out = []
    for f in sorted((SRC / "specs").glob("*.py")):
        spec = importlib.util.spec_from_file_location(f.stem, f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out += mod.DIAGRAMS
    return out


def main(argv):
    preview = export = None
    filters = []
    i = 0
    while i < len(argv):
        if argv[i] == "--preview":
            preview = pathlib.Path(argv[i + 1]); i += 2
        elif argv[i] == "--export":
            export = True; i += 1
        else:
            filters.append(argv[i]); i += 1
    HTML.mkdir(parents=True, exist_ok=True)
    failed = []
    for d in load_specs():
        name = d["name"]
        if filters and not any(f in name for f in filters):
            continue
        d.setdefault("slug", "d" + name.split("_")[0] + "-" + name.rsplit("-", 1)[-1])
        doc = dd.seq(d) if d["type"] == "seq" else dd.flow(d)
        path = HTML / f"{name}.html"
        path.write_text(doc)
        problems = []
        for script in ("self_check.py", "verify_geometry.py"):
            r = subprocess.run([PY, str(SKILL / "scripts" / script), str(path)], capture_output=True, text=True)
            if r.returncode != 0:
                problems.append(f"  [{script}]\n" + (r.stdout + r.stderr).strip())
        print(("FAIL " if problems else "ok   ") + name)
        for p in problems:
            print(p)
        if problems:
            failed.append(name)
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            subprocess.run([PY, str(SKILL / "scripts" / "export_png.py"), str(path), str(preview / f"{name}.png"), "1"],
                           check=True)
        if export and not problems:
            subprocess.run([PY, str(SKILL / "scripts" / "export_png.py"), str(path), str(PNG / f"{name}.png"), "2"],
                           check=True)
    print(f"\n{len(failed)} failing: {' '.join(failed)}" if failed else "\nall checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
