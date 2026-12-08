# Diagram sources

The PNGs in `Notes/diagrams/` are generated from these sources. They are drawn in the dark style of the
[diagram-design](https://github.com/cathrynlavery/diagram-design) skill.

- `specs/*.py`: one entry per diagram (nodes, edges, zones, or sequence messages). The `name` matches the PNG file name.
- `tools/dd.py`: lays out each spec and writes a self-contained HTML file with inline SVG.
- `tools/build.py`: writes `html/<name>.html` and runs the skill's `self_check.py` and `verify_geometry.py`.
  With `--export`, it also renders each diagram that passes to `Notes/diagrams/<name>.png` at 2x.
- `html/`: the generated diagrams. Open one in a browser to see it at full quality.

Rebuild: you need the diagram-design skill and a Python environment with `playwright` (Chromium) and `pillow`.

```sh
DIAGRAM_PY=/path/to/venv/bin/python /path/to/venv/bin/python tools/build.py --export          # all diagrams
DIAGRAM_PY=/path/to/venv/bin/python /path/to/venv/bin/python tools/build.py 33_ --preview /tmp/p  # some, 1x preview
```

If the skill is not at `~/.claude/skills/diagram-design`, set `DIAGRAM_DESIGN_SKILL` to its folder.
