"""Self-contained HTML rendering of a report bundle (report.json): stat tiles, two bar charts, level matrix, excerpts."""

from __future__ import annotations

import html
import json
from pathlib import Path

SERIES_LIGHT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
SERIES_DARK = ["#3987e5", "#d95926", "#199e70", "#c98500"]

CSS = """
:root{--bg:#f9f9f7;--surface:#fcfcfb;--ink:#0b0b0b;--ink-2:#52514e;--muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;--line:rgba(11,11,11,.10);
--good:#0ca30c;--warn:#fab219;--serious:#ec835a;--critical:#d03b3b;--good-soft:#e6f6e6;--critical-soft:#fbe7e7;--serious-soft:#fdeee7;--neutral-soft:#f0efec;
--s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--code-bg:#1c2430;--code-ink:#e3e9f0}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#0d0d0d;--surface:#1a1a19;--ink:#fff;--ink-2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--line:rgba(255,255,255,.10);
--good-soft:#123d12;--critical-soft:#4a1c1c;--serious-soft:#4a2a1a;--neutral-soft:#383835;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--code-bg:#0c1117;--code-ink:#dce3eb}}
:root[data-theme="dark"]{--bg:#0d0d0d;--surface:#1a1a19;--ink:#fff;--ink-2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--line:rgba(255,255,255,.10);
--good-soft:#123d12;--critical-soft:#4a1c1c;--serious-soft:#4a2a1a;--neutral-soft:#383835;--s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--code-bg:#0c1117;--code-ink:#dce3eb}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;font-size:15px;line-height:1.5;padding-block:0 64px;padding-inline:20px}
a{color:var(--s1)}
.mono{font-family:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
.wrap{max-width:1100px;margin:0 auto}
header{padding-block:36px 20px;border-bottom:1px solid var(--line)}
.eyebrow{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:0 0 8px}
h1{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:clamp(24px,3vw,34px);line-height:1.15;margin:0 0 8px;text-wrap:balance}
.dek{color:var(--ink-2);max-width:70ch;margin:0}
h2{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:19px;margin:40px 0 12px}
h3{font-size:15px;margin:22px 0 8px}
p{max-width:72ch}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:18px 0}
.tile{background:var(--surface);padding:12px 14px}
.tile .l{font-size:12px;color:var(--ink-2)}
.tile .v{font-size:26px;font-weight:600;line-height:1.1;margin-top:4px}
.tile .s{font-size:12px;color:var(--muted);margin-top:4px}
.model-head{display:flex;align-items:center;gap:8px;font-weight:600;margin-top:22px}
.swatch{width:12px;height:12px;border-radius:2px;display:inline-block}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink-2);margin:6px 0 4px}
.legend span{display:inline-flex;align-items:center;gap:6px}
.chart{background:var(--surface);border:1px solid var(--line);padding:14px 16px 8px;margin:10px 0 18px;overflow-x:auto}
.chart svg{display:block;max-width:100%;height:auto}
.tbl{overflow-x:auto;border:1px solid var(--line);background:var(--surface);margin:10px 0 18px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--grid);vertical-align:top}
th{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:500;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tbody tr:last-child td{border-bottom:0}
.matrix td.cell{padding:4px 0;text-align:center;font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:12px;width:34px}
.matrix td.cell span{display:inline-block;width:26px;height:22px;line-height:22px;border-radius:3px}
.matrix .S span{background:var(--good-soft);color:var(--ink)}
.matrix .x span{background:var(--critical-soft);color:var(--ink)}
.matrix .g span{background:var(--serious-soft);color:var(--ink)}
.matrix .E span{background:var(--serious-soft);color:var(--ink)}
.matrix .n span{background:var(--neutral-soft);color:var(--muted)}
.matrix td.game{font-weight:600;white-space:nowrap}
.matrix td.who{white-space:nowrap;color:var(--ink-2)}
.matrix tr.gamerow td{border-top:2px solid var(--grid)}
.matrix td.who .swatch{margin-right:6px;vertical-align:-1px}
blockquote{margin:8px 0 18px;padding:10px 14px;border-left:3px solid var(--axis);background:var(--surface);font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:12.5px;white-space:pre-wrap;color:var(--ink-2);max-width:none;overflow-wrap:anywhere}
.note{border-left:3px solid var(--s4);background:var(--surface);padding:10px 14px;margin:12px 0;max-width:80ch}
code{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:.9em;background:var(--neutral-soft);border-radius:3px;padding:0 4px}
@media (max-width:700px){.tile .v{font-size:22px}}
"""


def _e(s) -> str:
    return html.escape("" if s is None else str(s))


def _fmt(n) -> str:
    if n is None:
        return "–"
    if isinstance(n, float):
        return f"{n:.3f}" if abs(n) < 10 else f"{n:,.1f}"
    if isinstance(n, int) and abs(n) >= 10000:
        return f"{n / 1000:.1f}K" if n < 1_000_000 else f"{n / 1e6:.2f}M"
    return str(n)


def bar_chart(groups: list[str], series: list[tuple[str, list[float | None]]], vmax: float, unit: str = "",
              width: int = 900, label_w: int = 190) -> str:
    """Horizontal grouped bars: one row per group, one thin bar per series; series legend rendered outside."""
    n_s = len(series)
    bar_h, gap, row_pad = 14, 2, 10
    row_h = n_s * (bar_h + gap) + row_pad
    top, bottom = 8, 26
    plot_w = width - label_w - 60
    height = top + len(groups) * row_h + bottom
    parts = [f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="grouped bar chart">']
    parts.append('<style>text{font-family:"IBM Plex Sans",system-ui,sans-serif;font-size:12px;fill:var(--ink-2)}.ax{fill:var(--muted);font-size:11px}</style>')
    ticks = 5
    for i in range(ticks + 1):
        x = label_w + plot_w * i / ticks
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{height - bottom}" stroke="var(--grid)" stroke-width="1"/>')
        parts.append(f'<text class="ax" x="{x:.1f}" y="{height - 8}" text-anchor="middle">{vmax * i / ticks:g}{unit}</text>')
    for gi, g in enumerate(groups):
        y0 = top + gi * row_h + row_pad / 2
        parts.append(f'<text x="{label_w - 10}" y="{y0 + (n_s * (bar_h + gap)) / 2 + 4:.1f}" text-anchor="end">{_e(g)}</text>')
        for si, (name, vals) in enumerate(series):
            v = vals[gi]
            y = y0 + si * (bar_h + gap)
            if v is None:
                parts.append(f'<text class="ax" x="{label_w + 4}" y="{y + bar_h - 3:.1f}">n/a</text>')
                continue
            w = max(0.0, plot_w * min(v, vmax) / vmax)
            r = min(4, w / 2)
            path = (f'M{label_w},{y} h{max(w - r, 0):.1f} a{r},{r} 0 0 1 {r},{r} v{bar_h - 2 * r} a{r},{r} 0 0 1 -{r},{r} h-{max(w - r, 0):.1f} z'
                    if w > 0 else "")
            if path:
                parts.append(f'<path d="{path}" fill="var(--s{si + 1})"><title>{_e(name)} · {_e(g)}: {v:.3f}{unit}</title></path>')
            parts.append(f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h - 3:.1f}">{v:.2f}{unit}</text>')
    parts.append(f'<line x1="{label_w}" y1="{top}" x2="{label_w}" y2="{height - bottom}" stroke="var(--axis)" stroke-width="1"/>')
    parts.append("</svg>")
    return "".join(parts)


def render_html(bundle: dict) -> str:
    runs = bundle["runs"]
    labels = [r["label"] for r in runs]
    head = {h["model"]: h for h in bundle["headline"]}
    tiers = bundle["tiers"]
    matrix = bundle["matrix"]
    meta0 = runs[0]["meta"] if runs else {}
    b = meta0.get("budget", {})
    out = [f"<title>{_e(bundle['title'])}</title>",
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">',
           f"<style>{CSS}</style>", '<div class="wrap">', "<header>",
           '<p class="eyebrow">PuzzleBench · evaluation report</p>', f"<h1>{_e(bundle['title'])}</h1>",
           f'<p class="dek">Frontier models playing PuzzleScript games through the real engine, discovery track (no rules shown). '
           f'Levels {_e(meta0.get("levels") or "all")}, budget {b.get("max_turns")} turns / {b.get("max_actions")} actions per level, '
           f'up to {b.get("max_actions_per_turn")} actions per turn, a game stops after {b.get("stop_after_consecutive_fails")} consecutive unsolved levels. '
           f'Effort {_e(meta0.get("effort"))}. Generated {_e(bundle["generated"])}.</p>', "</header>"]

    # ---- headline tiles per model
    out.append("<h2>Headline</h2>")
    out.append("<p>Score is the mean over games of the index-weighted solve score over the levels in range (later levels weigh more, uncompleted levels count 0). "
               "Levels that ended in a harness or API error, and levels never reached because of such errors, are neutral rather than failures. "
               "The error-free score restricts the mean to games with no such error at all. "
               "The full-game score applies the same weighting over every level of each game, so a run capped at 8 levels cannot reach 1 on a 22-level game. "
               "Efficiency compares the agent's action count to the BFS-optimal solution where one exists.</p>")
    for i, label in enumerate(labels):
        h = head.get(label)
        if not h:
            continue
        out.append(f'<div class="model-head"><span class="swatch" style="background:var(--s{i + 1})"></span>{_e(label)} <span class="mono" style="font-weight:400;color:var(--muted);font-size:12px">{_e(h["run"])}</span></div>')
        out.append('<div class="tiles">')
        partial = h["clean_games"] < h["games"]
        tiles = [("Score, played levels", f'{h["score_range"]:.3f}', f'{h["games"]} games · full-game score {h["benchmark_score"]:.3f}'),
                 ("Score, error-free games", f'{h["score_clean"]:.3f}' if h["score_clean"] is not None else "–",
                  f'{h["clean_games"]} of {h["games"]} games' + (" · partial run: harness errors" if partial else " · no harness errors")),
                 ("Levels solved", f'{h["levels_solved"]} / {h["levels_played"]}', f'solve rate {h["solve_rate"]:.2f} on played levels'),
                 ("Mean efficiency", _fmt(h["mean_efficiency"]), "1.0 = BFS-optimal action count"),
                 ("Turns", f'{h["turns"]}', f'{h["mean_turn_s"]} s per turn'),
                 ("Output tokens", _fmt(h["output_tokens"]), f'{_fmt(h["input_tokens"])} input incl. cache'),
                 ("Tool calls", f'{h["tool_calls"]}', "commands run by the CLI agent")]
        for l, v, s in tiles:
            out.append(f'<div class="tile"><div class="l">{_e(l)}</div><div class="v">{_e(v)}</div><div class="s">{_e(s)}</div></div>')
        out.append("</div>")

    # ---- findings
    if bundle.get("findings"):
        out.append("<h2>Findings</h2><ul>")
        for f in bundle["findings"]:
            n_fail = len(f["budget_fails"]) + len(f["giveups"])
            out.append(f'<li><strong>{_e(f["model"])}</strong>: {n_fail} genuine failure(s): {len(f["budget_fails"])} ran out of budget'
                       + (f' ({_e(", ".join(f["budget_fails"]))})' if f["budget_fails"] else "")
                       + f', {len(f["giveups"])} gave up' + (f' ({_e(", ".join(f["giveups"]))})' if f["giveups"] else "") + ".<ul>")
            if f["false_giveups"]:
                out.append(f'<li>False impossibility claims: {len(f["false_giveups"])} give-up(s) on levels with a known solution: {_e("; ".join(f["false_giveups"]))}.</li>')
            out.append(f'<li>Solved {len(f["beyond_search"])} level(s) that a 200k-expansion search could not.</li>')
            out.append(f'<li>A solved level took a median of {f["median_turns_solved"]} turn(s) and about {f["mean_output_tokens_solved"]:,} output tokens (thinking included); a turn averaged {f["mean_turn_seconds"]} s.</li>')
            if f["errors"]:
                out.append(f'<li>{len(f["errors"])} level(s) ended in a harness/CLI error and are not counted as model failures: {_e(", ".join(f["errors"]))}.</li>')
            out.append("</ul></li>")
        out.append("</ul>")

    # ---- tier chart
    tier_names = sorted({t["tier"] for t in tiers})
    if tier_names:
        out.append("<h2>Score by tier</h2><p>Levels that ended in a harness or API error are neutral: they leave the denominator rather than counting as failures. Games with no scorable level are left out of the average.</p>")
        out.append('<div class="legend">' + "".join(f'<span><i class="swatch" style="background:var(--s{i + 1})"></i>{_e(l)}</span>' for i, l in enumerate(labels)) + "</div>")
        series = []
        for label in labels:
            vals = []
            for t in tier_names:
                rec = next((x for x in tiers if x["tier"] == t and x["model"] == label), None)
                vals.append(rec["score"] if rec else None)
            series.append((label, vals))
        names = {"A": "A · calibration", "B": "B · hard classics", "C": "C · brutal"}
        out.append('<div class="chart">' + bar_chart([names.get(t, t) for t in tier_names], series, 1.0, width=900, label_w=150) + "</div>")
        out.append('<div class="tbl"><table><thead><tr><th>tier</th>' + "".join(f"<th>{_e(l)} score</th><th class=num>{_e(l)} solved/played</th>" for l in labels) + "</tr></thead><tbody>")
        for t in tier_names:
            out.append(f"<tr><td>{_e(t)}</td>")
            for label in labels:
                rec = next((x for x in tiers if x["tier"] == t and x["model"] == label), None)
                out.append(f'<td class=num>{_fmt(rec["score"]) if rec else "–"}</td><td class=num>{rec["solved"] if rec else "–"}/{rec["played"] if rec else "–"}</td>')
            out.append("</tr>")
        out.append("</tbody></table></div>")

    # ---- per game chart
    if matrix:
        out.append("<h2>Score by game</h2>")
        out.append("<p>Index-weighted solve score per game over the played levels (0 to 1). The BFS column in the table is how many levels a 200k-expansion search solves; a game where models beat that number is one where insight beats brute force.</p>")
        out.append('<div class="legend">' + "".join(f'<span><i class="swatch" style="background:var(--s{i + 1})"></i>{_e(l)}</span>' for i, l in enumerate(labels)) + "</div>")
        groups, series_vals = [], {l: [] for l in labels}
        order = sorted(matrix, key=lambda r: (r["tier"], r["game"]))
        for row in order:
            groups.append(f'{row["game"]} ({row["tier"]})')
            for label in labels:
                sc = (row.get("scores") or {}).get(label) or {}
                series_vals[label].append(sc.get("range"))
        out.append('<div class="chart">' + bar_chart(groups, [(l, series_vals[l]) for l in labels], 1.0, width=900, label_w=210) + "</div>")
        out.append('<div class="tbl"><table><thead><tr><th>game</th><th>tier</th><th class=num>levels</th><th class=num>BFS solved</th>'
                   + "".join(f"<th class=num>{_e(l)} solved/played</th><th class=num>{_e(l)} score</th>" for l in labels) + "</tr></thead><tbody>")
        for row, gi in zip(order, range(len(order))):
            out.append(f'<tr><td>{_e(row["game"])}</td><td>{_e(row["tier"])}</td><td class=num>{row["n_levels"]}</td><td class=num>{sum(1 for x in row["bfs"] if x)}</td>')
            for label in labels:
                cells = [c for c in (row["runs"].get(label) or []) if c]
                out.append(f'<td class=num>{sum(1 for c in cells if c["solved"])}/{len(cells)}</td><td class=num>{_fmt(series_vals[label][gi])}</td>')
            out.append("</tr>")
        out.append("</tbody></table></div>")

    # ---- level matrix
    if matrix:
        out.append("<h2>Level by level</h2>")
        out.append('<p>Each cell is one level. <span class="mono">S</span> solved, <span class="mono">x</span> unsolved within budget, <span class="mono">g</span> gave up, <span class="mono">E</span> error, <span class="mono">·</span> not played (budget rules stopped the game earlier, or outside the level range). The BFS row is the search certificate.</p>')
        max_levels = max(r["n_levels"] for r in matrix)
        out.append('<div class="tbl"><table class="matrix"><thead><tr><th>game</th><th>player</th>' + "".join(f'<th style="text-align:center">{i + 1}</th>' for i in range(max_levels)) + "</tr></thead><tbody>")
        for row in sorted(matrix, key=lambda r: (r["tier"], r["game"])):
            n = row["n_levels"]
            def cell(cls, txt, title=""):
                return f'<td class="cell {cls}"><span title="{_e(title)}">{txt}</span></td>'
            cells = "".join(cell("S" if b_ else ("x" if b_ is False else "n"), "S" if b_ else ("x" if b_ is False else "·"),
                                 f"BFS reference {row['reference'][i]} moves" if b_ else "BFS: not solved within budget") for i, b_ in enumerate(row["bfs"]))
            cells += "".join(cell("n", "") for _ in range(max_levels - n))
            out.append(f'<tr class="gamerow"><td class="game" rowspan="{1 + len(labels)}">{_e(row["game"])}<br><span class="mono" style="font-weight:400;color:var(--muted);font-size:11px">tier {_e(row["tier"])} · {n} levels</span></td><td class="who">BFS 200k</td>{cells}</tr>')
            for i, label in enumerate(labels):
                cs = row["runs"].get(label) or [None] * n
                cells = ""
                for li, c in enumerate(cs):
                    if c is None:
                        cells += cell("n", "·", "not played")
                    elif c["error"]:
                        cells += cell("E", "E", c["error"][:120])
                    elif c["solved"]:
                        eff = f", efficiency {c['efficiency']:.2f}" if c["efficiency"] is not None else ""
                        cells += cell("S", "S", f"solved in {c['turns']} turns / {c['actions']} actions{eff}")
                    elif c["gave_up"]:
                        cells += cell("g", "g", f"gave up after {c['turns']} turns / {c['actions']} actions")
                    else:
                        cells += cell("x", "x", f"unsolved: {c['turns']} turns / {c['actions']} actions")
                cells += "".join(cell("n", "") for _ in range(max_levels - n))
                out.append(f'<tr><td class="who"><i class="swatch" style="background:var(--s{i + 1})"></i>{_e(label)}</td>{cells}</tr>')
        out.append("</tbody></table></div>")

        out.append("<h2>Insight versus search</h2>")
        for label in labels:
            beat, lost = [], []
            for row in matrix:
                for i, c in enumerate(row["runs"].get(label) or []):
                    if c is None:
                        continue
                    if c["solved"] and row["bfs"][i] is False:
                        beat.append(f'{row["game"]} L{i + 1}')
                    if not c["solved"] and row["bfs"][i]:
                        lost.append(f'{row["game"]} L{i + 1}')
            out.append(f'<p><strong>{_e(label)}</strong> solved <strong>{len(beat)}</strong> level(s) that the 200k-node search could not ({_e(", ".join(beat) or "none")}) '
                       f'and failed <strong>{len(lost)}</strong> that search solves ({_e(", ".join(lost[:14]))}{" …" if len(lost) > 14 else ""}).</p>')

    # ---- failures
    if bundle.get("failures"):
        out.append("<h2>How the failures look</h2>")
        out.append("<p>The tail of the last reply on an unsolved level, verbatim.</p>")
        for f in bundle["failures"]:
            out.append(f'<h3>{_e(f["model"])} on {_e(f["game"])}, level {f["level"] + 1} <span class="mono" style="font-weight:400;color:var(--muted);font-size:12px">{f["turns"]} turns · {f["actions"]} actions{" · gave up" if f["gave_up"] else ""}</span></h3>')
            out.append(f"<blockquote>{_e(f['excerpt'])}</blockquote>")

    out.append('<h2>Method</h2><div class="note">Engine: the unmodified PuzzleScript engine run headlessly in Node (<code>engine/psd.js</code>). '
               'Agents: one CLI call per turn, one conversation per level; Claude Code with <code>--tools ""</code> (no tools), Codex in a read-only sandbox with command executions counted. '
               'The system prompt is identical for every model. Certificates: breadth-first search on the same engine, 200k expansions / 60 s per level. '
               'Runs are reproducible from <code>runs/&lt;run_id&gt;/*.jsonl</code>, which hold every prompt, reply and action.</div>')
    out.append("</div>")
    return "\n".join(out)


def write_html(bundle_path: Path, out_path: Path) -> Path:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    out_path.write_text(render_html(bundle), encoding="utf-8")
    return out_path
