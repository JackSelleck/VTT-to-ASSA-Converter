#!/usr/bin/env python3
"""
fix_ass_overlaps.py

Post-process .ass subtitle files so that lines which are on screen at the
same time are stacked vertically instead of drawn on top of each other.

Multi-line texts, or text long enough to wrap, are measured and adjusted
so they don't flow into the lines above or below them.

Usage
  python fix_ass_overlaps.py            - fix every *.ass in the current dir
  python fix_ass_overlaps.py a.ass b.ass - fix specific files
"""

import math
import re
import sys
from pathlib import Path


# helpers

def _cs(t: str) -> int:
    """ASS timestamp (H:MM:SS.cc) _ centiseconds."""
    h, m, rest = t.split(":", 2)
    s, c = rest.split(".")
    return int(h) * 360_000 + int(m) * 6_000 + int(s) * 100 + int(c)


def _read_script_info(raw: str) -> dict:
    """Return a dict of key_value from the [Script Info] section."""
    info = {}
    for line in raw.splitlines():
        m = re.match(r"^(\w[\w\s]*):\s*(.+)", line)
        if m:
            info[m.group(1).strip().lower()] = m.group(2).strip()
    return info


def _default_style(raw: str) -> dict:
    """
    Parse the first Style line and return a dict with at least:
      fontsize (int), marginv (int)
    """
    for line in raw.splitlines():
        if re.match(r"Style\s*:", line, re.I):
            parts = line.split(",")
            try:
                return {
                    "fontsize": max(1, int(float(parts[2]))),
                    "marginv":  max(0, int(parts[21])),
                }
            except (IndexError, ValueError):
                pass
    return {"fontsize": 20, "marginv": 10}


def _strip_tags(text: str) -> str:
    """Remove ASS override tags like {\\an8\\pos(_)} from a text field."""
    return re.sub(r"\{[^}]*\}", "", text)


def _count_rows(text: str, chars_per_line: float) -> int:
    """
    Estimate how many rows a single dialog field has.
    """
    clean = _strip_tags(text).rstrip()
    if not clean:
        return 1
    # Split on ASS hard-breaks and soft-breaks
    segments = re.split(r"\\[Nn]", clean)
    total = 0
    for seg in segments:
        seg = seg.strip()
        if not seg:
            total += 1          # blank line still occupies a row
            continue
        total += max(1, math.ceil(len(seg) / chars_per_line))
    return max(1, total)

def fix_file(path: Path) -> None:
    raw = path.read_text(encoding="utf-8-sig")
    file_lines = raw.splitlines(keepends=True)

    info  = _read_script_info(raw)
    style = _default_style(raw)

    res_y = int(info.get("playresy", 288))
    res_x = int(info.get("playresx", 512))

    base_mv  = style["marginv"]
    fontsize = style["fontsize"]

    row_h = max(18, round(fontsize * 1.2))

    # Estimate how many characters fit on one line.
    usable_x     = max(res_x - fontsize * 2, res_x * 0.8)
    chars_per_line = max(20.0, usable_x / (fontsize * 0.55))

    # collect every dialog line
    #   [0]  "Dialogue: <layer>"
    #   [1]  start timestamp
    #   [2]  end timestamp
    #   [3]  style
    #   [4]  name
    #   [5]  MarginL
    #   [6]  MarginR
    #   [7]  MarginV   - modify this
    #   [8]  effect
    #   [9]  text 
    dial: list[tuple[int, list[str]]] = []
    for idx, text in enumerate(file_lines):
        if not text.startswith("Dialogue:"):
            continue
        parts = text.split(",", 9)
        if len(parts) == 10:
            dial.append((idx, parts))

    if not dial:
        return

    # measure each line
    times      = [(_cs(p[1]), _cs(p[2])) for _, p in dial]
    row_counts = [_count_rows(p[9], chars_per_line) for _, p in dial]

    # slot assignment 
    # Slot 0 = bottom, slot 1 = above slot 0, etc.
    order = sorted(range(len(dial)), key=lambda i: times[i][0])
    slots: list[int] = [0] * len(dial)
    slot_end: dict[int, int] = {}   # slot - centisecond it becomes free

    for i in order:
        start, end = times[i]
        free = [sl for sl, e in slot_end.items() if e <= start]
        slot = min(free) if free else len(slot_end)
        slot_end[slot] = end
        slots[i] = slot

    max_slot = max(slots, default=0)
    if max_slot == 0:
        print(f"  {path.name}: no overlapping lines, skipped")
        return

    # rewrite MarginV
    for j, (line_idx, parts) in enumerate(dial):
        slot = slots[j]
        if slot == 0:
            parts[7] = "0"
        else:
            jstart, jend = times[j]
            margin = base_mv
            for lower_slot in range(slot):
                # Find the line occupying this lower slot that overlaps with j
                for k in range(len(dial)):
                    if slots[k] == lower_slot:
                        ks, ke = times[k]
                        if ks < jend and ke > jstart:   # temporal overlap
                            margin += row_counts[k] * row_h
                            break
                else:
                    # No line in this lower slot overlaps, fall back to one row
                    margin += row_h
            parts[7] = str(margin)

        file_lines[line_idx] = ",".join(parts)

    path.write_text("".join(file_lines), encoding="utf-8-sig")
    print(f"  fixed : {path.name}  ({max_slot + 1} concurrent slot(s))")


def main() -> None:
    targets = (
        [Path(a) for a in sys.argv[1:]]
        if sys.argv[1:]
        else sorted(Path(".").glob("*.ass"))
    )
    if not targets:
        print("[INFO] No .ass files found.")
        return
    for p in targets:
        try:
            fix_file(p)
        except Exception as exc:
            print(f"  ERROR {p.name}: {exc}")


if __name__ == "__main__":
    main()
