"""Text observations: a glyph grid with coordinates, a legend, and turn-to-turn diffs."""

from __future__ import annotations


def legend_lines(legend: list[dict], glyphs_in_use: set[str]) -> list[str]:
    lines = []
    for entry in legend:
        g = entry["glyph"]
        if g not in glyphs_in_use:
            continue
        objs = entry["objects"]
        desc = "empty" if not objs else " + ".join(objs)
        lines.append(f"  {g} = {desc}")
    return lines


def glyphs_in(rows: list[str]) -> set[str]:
    return {ch for row in rows for ch in row}


def format_grid(rows: list[str]) -> str:
    width = len(rows[0]) if rows else 0
    out = []
    if width > 10:
        out.append("      " + "".join(str((c // 10) % 10) if c >= 10 else " " for c in range(width)))
    out.append("      " + "".join(str(c % 10) for c in range(width)))
    for r, row in enumerate(rows):
        out.append(f"{r:>3}   {row}")
    return "\n".join(out)


def format_observation(obs: dict, legend_glyphs: set[str], header: str | None = None) -> str:
    rows = obs["map"]
    parts = []
    if header:
        parts.append(header)
    parts.append(f"Grid: {obs['width']} columns x {obs['height']} rows. Row 0 is the top row, column 0 is the leftmost column.")
    lines = legend_lines(obs["legend"], legend_glyphs)
    if lines:
        parts.append("Legend (glyph = objects in that cell):\n" + "\n".join(lines))
    parts.append("Map:\n" + format_grid(rows))
    return "\n".join(parts)


def diff_maps(before: list[str], after: list[str], limit: int = 40) -> tuple[list[str], int]:
    """Return human-readable cell changes and the total count."""
    changes = []
    total = 0
    if len(before) != len(after) or (before and len(before[0]) != len(after[0])):
        return ["(level dimensions changed)"], -1
    for r, (a, b) in enumerate(zip(before, after)):
        for c, (x, y) in enumerate(zip(a, b)):
            if x != y:
                total += 1
                if len(changes) < limit:
                    changes.append(f"(row {r}, col {c}): {x} -> {y}")
    return changes, total
