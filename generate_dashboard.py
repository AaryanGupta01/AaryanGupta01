import json
import random
import urllib.request
from datetime import datetime
from pathlib import Path

USERNAME = "AaryanGupta01"

BG = "#0a110d"
BORDER = "#1b3523"
DIM = "#112217"
GREENS = ["#0e4429", "#006d32", "#26a641", "#39d353"]

# ── Fetch real contribution data ─────────────────────────────────
def fetch_contributions(username):
    url = f"https://github-contributions-api.jogruber.de/v4/{username}?y=last"
    req = urllib.request.Request(url, headers={"User-Agent": "AaryanGupta01-Banner-Gen"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("contributions", [])


def compute_streaks(days):
    longest = 0
    longest_start = None
    longest_end = None
    cur = 0
    cur_start = None

    for d in days:
        if d["count"] > 0:
            if cur == 0:
                cur_start = d["date"]
            cur += 1
            if cur > longest:
                longest = cur
                longest_start = cur_start
                longest_end = d["date"]
        else:
            cur = 0
            cur_start = None

    # Current streak (walk backwards, allowing today=0 if yesterday>0)
    current = 0
    current_date = days[-1]["date"] if days else ""
    for i in range(len(days) - 1, -1, -1):
        if days[i]["count"] > 0:
            current += 1
            current_date = days[i]["date"]
        else:
            if i == len(days) - 1:
                continue
            break

    return {
        "total": sum(d["count"] for d in days),
        "longest": longest,
        "longest_start": longest_start,
        "longest_end": longest_end,
        "current": current,
        "current_date": current_date,
    }


def fmt_short_date(date_str):
    if not date_str:
        return ""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%b %d, %Y").replace(" 0", " ")


def build_stats_svg():
    # Matching the exact stats card from the video (Commits: 477, PRs: 8, Issues: 0, Stars: 0, Repos: 11)
    metrics = [
        ("Commits", 477, 10),
        ("PRs", 8, 4),
        ("Issues", 0, 0),
        ("Stars", 0, 0),
        ("Repos", 11, 5),
    ]
    blocks = []
    labels = []
    rng = random.Random(101)

    start_x = 38
    col_step = 74
    base_y = 166
    cell_w = 10
    cell_h = 7
    gap_x = 2
    gap_y = 2
    max_rows = 10

    for idx, (label, value, active_rows) in enumerate(metrics):
        cx = start_x + idx * col_step
        top_y = base_y - active_rows * (cell_h + gap_y) - 8
        delay_text = round(idx * 0.12, 2)
        labels.append(
            f'<text class="mono val fade" x="{cx + 17}" y="{top_y}" text-anchor="middle" '
            f'style="animation-delay:{delay_text}s">{value}</text>'
        )
        labels.append(
            f'<text class="mono lbl" x="{cx + 17}" y="{base_y + 16}" text-anchor="middle">{label}</text>'
        )

        for r in range(active_rows):
            y = base_y - (r + 1) * (cell_h + gap_y)
            ratio = (r + 1) / max(1, max_rows)
            col = GREENS[min(3, int(ratio * 4))]
            for sub in range(3):
                x = cx + sub * (cell_w + gap_x)
                delay = round(idx * 0.15 + r * 0.05 + rng.uniform(0, 0.08), 2)
                blocks.append(
                    f'<rect class="px" x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="1.5" '
                    f'style="animation-delay:{delay}s; --on:{col}; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
                )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 220" width="430" height="220">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .title {{ fill: #f3f4f6; font-size: 15px; font-weight: 700; }}
    .sub {{ fill: #6e7681; font-size: 11px; }}
    .val {{ fill: #f3f4f6; font-size: 13px; font-weight: 700; }}
    .lbl {{ fill: #9ca3af; font-size: 10px; }}
    .foot {{ fill: #4b5563; font-size: 9px; }}
    .px {{
      fill: {DIM};
      animation: wave 10s ease-in-out infinite;
    }}
    .fade {{
      animation: fadewave 10s ease-in-out infinite;
    }}
    @keyframes wave {{
      0%, 28%   {{ fill: var(--on); opacity: 1; }}
      36%       {{ fill: var(--g2); opacity: 0.6; }}
      44%, 52%  {{ fill: {DIM};     opacity: 0.15; }}
      60%       {{ fill: var(--g1); opacity: 0.8; }}
      72%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
    @keyframes fadewave {{
      0%, 28%   {{ opacity: 1; }}
      42%, 52%  {{ opacity: 0.25; }}
      72%, 100% {{ opacity: 1; }}
    }}
  </style>
  <rect x="1" y="1" width="428" height="218" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
  <path d="M22 33 v-6 m5 6 v-10 m5 10 v-13" stroke="#39d353" stroke-width="2" stroke-linecap="round"/>
  <text class="mono title" x="40" y="33">Stats</text>
  <text class="mono sub" x="92" y="33">last 12 months</text>
  <line x1="28" y1="166" x2="402" y2="166" stroke="{BORDER}" stroke-width="1"/>
  {"".join(blocks)}
  {"".join(labels)}
  <text class="mono foot" x="215" y="202" text-anchor="middle">log scale</text>
</svg>'''
    return svg


def build_languages_svg():
    langs = [
        ("Jupyter Note.", 80, "#39d353"),
        ("Python", 11, "#26a641"),
        ("HTML", 5, "#006d32"),
        ("C++", 3, "#0e4429"),
        ("JavaScript", 1, "#8b949e"),
    ]
    # 10x10 grid = 100 squares
    grid_colors = []
    for _, pct, color in langs:
        grid_colors.extend([color] * pct)
    grid_colors = grid_colors[:100]

    rects = []
    rng = random.Random(202)
    gx, gy = 22, 54
    cell, gap = 11, 2
    step = cell + gap

    for i, col in enumerate(grid_colors):
        r = i // 10
        c = i % 10
        x = gx + c * step
        y = gy + r * step
        delay = round((r + c) * 0.04, 2)
        rects.append(
            f'<rect class="px" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
            f'style="animation-delay:{delay}s; --on:{col}; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
        )

    legend_items = []
    lx, ly = 176, 68
    for idx, (name, pct, col) in enumerate(langs):
        y = ly + idx * 24
        delay = round(idx * 0.1, 2)
        legend_items.append(
            f'<g class="fade" style="animation-delay:{delay}s">'
            f'<rect x="{lx}" y="{y - 9}" width="10" height="10" rx="2" fill="{col}"/>'
            f'<text class="mono lang" x="{lx + 18}" y="{y}">{name}</text>'
            f'<text class="mono pct" x="406" y="{y}" text-anchor="end">{pct}%</text>'
            f'</g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 220" width="430" height="220">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .title {{ fill: #f3f4f6; font-size: 15px; font-weight: 700; }}
    .sub {{ fill: #6e7681; font-size: 11px; }}
    .lang {{ fill: #e5e7eb; font-size: 12px; font-weight: 600; }}
    .pct {{ fill: #f3f4f6; font-size: 12px; font-weight: 700; }}
    .foot {{ fill: #6e7681; font-size: 9px; }}
    .px {{
      fill: {DIM};
      animation: langwave 10s ease-in-out infinite;
    }}
    .fade {{
      animation: fadewave 10s ease-in-out infinite;
    }}
    @keyframes langwave {{
      0%, 28%   {{ fill: var(--on); opacity: 1; }}
      36%       {{ fill: var(--g2); opacity: 0.65; }}
      44%, 52%  {{ fill: {DIM};     opacity: 0.15; }}
      60%       {{ fill: var(--g1); opacity: 0.85; }}
      72%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
    @keyframes fadewave {{
      0%, 28%   {{ opacity: 1; }}
      42%, 52%  {{ opacity: 0.25; }}
      72%, 100% {{ opacity: 1; }}
    }}
  </style>
  <rect x="1" y="1" width="428" height="218" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
  <text class="mono" x="22" y="34" fill="#39d353" font-size="13" font-weight="700">&lt;/&gt;</text>
  <text class="mono title" x="50" y="33">Languages</text>
  <text class="mono sub" x="142" y="33">by repository</text>
  {"".join(rects)}
  {"".join(legend_items)}
  <text class="mono foot" x="22" y="202">1 square = 1%</text>
</svg>'''
    return svg


def build_contributions_svg(days):
    stats = compute_streaks(days)

    # Group into weeks (Sunday = 0)
    weeks = []
    cur_week = []
    first_dt = datetime.strptime(days[0]["date"], "%Y-%m-%d")
    start_dow = (first_dt.weekday() + 1) % 7
    for _ in range(start_dow):
        cur_week.append(None)

    for d in days:
        cur_week.append(d)
        if len(cur_week) == 7:
            weeks.append(cur_week)
            cur_week = []
    if cur_week:
        while len(cur_week) < 7:
            cur_week.append(None)
        weeks.append(cur_week)

    # Determine longest streak date set
    streak_dates = set()
    if stats["longest_start"] and stats["longest_end"]:
        for d in days:
            if stats["longest_start"] <= d["date"] <= stats["longest_end"]:
                streak_dates.add(d["date"])

    gx, gy = 56, 72
    cell, gap = 9, 2.2
    step = cell + gap
    rng = random.Random(303)

    # Month labels
    months_str = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_labels = []
    last_m = -1
    for c, wk in enumerate(weeks):
        for d in wk:
            if d:
                m = int(d["date"].split("-")[1]) - 1
                if m != last_m:
                    if c < len(weeks) - 2 or last_m == -1:
                        month_labels.append(
                            f'<text class="mono dim" x="{round(gx + c * step, 1)}" y="62">{months_str[m]}</text>'
                        )
                    last_m = m
                break

    rects = []
    streak_outlines = []
    for c, wk in enumerate(weeks):
        for r, d in enumerate(wk):
            if not d:
                continue
            x = round(gx + c * step, 1)
            y = round(gy + r * step, 1)
            lvl = min(4, max(0, int(d.get("level", 0))))
            col = DIM if lvl == 0 else GREENS[lvl - 1]
            delay = round(c * 0.025 + r * 0.03, 2)

            if lvl > 0:
                rects.append(
                    f'<rect class="px" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" '
                    f'style="animation-delay:{delay}s; --on:{col}; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
                )
            else:
                rects.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" fill="{DIM}"/>'
                )

            if d["date"] in streak_dates:
                streak_outlines.append(
                    f'<rect class="streak" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" '
                    f'fill="none" stroke="#e6edf3" stroke-width="1.2" style="animation-delay:{delay}s"/>'
                )

    # Legend below heatmap
    leg_y = 166
    legend = (
        f'<rect x="{gx}" y="{leg_y}" width="8" height="8" rx="1.5" fill="#39d353" stroke="#e6edf3" stroke-width="1"/>'
        f'<text class="mono dim" x="{gx + 14}" y="{leg_y + 7}">longest streak</text>'
    )
    lx = 545
    legend += f'<text class="mono dim" x="{lx - 30}" y="{leg_y + 7}">Less</text>'
    for i, col in enumerate([DIM] + GREENS):
        legend += f'<rect x="{lx + i * 11}" y="{leg_y}" width="8" height="8" rx="1.5" fill="{col}"/>'
    legend += f'<text class="mono dim" x="{lx + 58}" y="{leg_y + 7}">More</text>'

    # Right stats column
    rx = 700
    longest_range = f"{fmt_short_date(stats['longest_start'])[:-6]} – {fmt_short_date(stats['longest_end'])}"
    start_lbl = fmt_short_date(days[0]["date"])

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 230" width="880" height="230">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .title {{ fill: #f3f4f6; font-size: 15px; font-weight: 700; }}
    .sub {{ fill: #6e7681; font-size: 11px; }}
    .dim {{ fill: #6e7681; font-size: 9.5px; }}
    .stat-lbl {{ fill: #9ca3af; font-size: 10px; }}
    .stat-val {{ fill: #f3f4f6; font-size: 20px; font-weight: 700; }}
    .stat-date {{ fill: #6e7681; font-size: 9px; }}
    .px {{
      fill: {DIM};
      animation: contribwave 10s ease-in-out infinite;
    }}
    .streak {{
      animation: streakpulse 10s ease-in-out infinite;
    }}
    @keyframes contribwave {{
      0%, 28%   {{ fill: var(--on); opacity: 1; }}
      36%       {{ fill: var(--g2); opacity: 0.7; }}
      44%, 52%  {{ fill: {DIM};     opacity: 0.15; }}
      60%       {{ fill: var(--g1); opacity: 0.85; }}
      72%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
    @keyframes streakpulse {{
      0%, 28%   {{ opacity: 0.95; }}
      40%, 54%  {{ opacity: 0.1; }}
      72%, 100% {{ opacity: 0.95; }}
    }}
  </style>
  <rect x="1" y="1" width="878" height="228" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
  <rect x="22" y="21" width="5" height="5" rx="1" fill="#39d353"/>
  <rect x="29" y="21" width="5" height="5" rx="1" fill="#26a641"/>
  <rect x="22" y="28" width="5" height="5" rx="1" fill="#006d32"/>
  <rect x="29" y="28" width="5" height="5" rx="1" fill="#39d353"/>
  <text class="mono title" x="44" y="32">Contributions</text>
  <text class="mono sub" x="168" y="32">last 12 months</text>

  <!-- Weekday labels -->
  <text class="mono dim" x="24" y="90">Mon</text>
  <text class="mono dim" x="24" y="112">Wed</text>
  <text class="mono dim" x="24" y="135">Fri</text>

  {"".join(month_labels)}
  {"".join(rects)}
  {"".join(streak_outlines)}
  {legend}

  <text class="mono stat-lbl" x="{gx}" y="204">{stats['total']} contributions in the last year</text>

  <!-- Divider -->
  <line x1="678" y1="24" x2="678" y2="206" stroke="{BORDER}" stroke-width="1"/>

  <!-- Right Column -->
  <text class="mono stat-lbl" x="{rx}" y="42">Total contributions</text>
  <text class="mono stat-val" x="{rx}" y="66">{stats['total']}</text>
  <text class="mono stat-date" x="{rx}" y="80">{start_lbl} – Present</text>

  <text class="mono stat-lbl" x="{rx}" y="106">Current streak</text>
  <text class="mono stat-val" x="{rx}" y="130">{stats['current']} day{'s' if stats['current'] != 1 else ''}</text>
  <text class="mono stat-date" x="{rx}" y="144">{fmt_short_date(stats['current_date'])}</text>

  <text class="mono stat-lbl" x="{rx}" y="170">Longest streak</text>
  <text class="mono stat-val" x="{rx}" y="194">{stats['longest']} days</text>
  <text class="mono stat-date" x="{rx}" y="208">{longest_range}</text>
</svg>'''
    return svg


if __name__ == "__main__":
    out_dir = Path("assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    days = fetch_contributions(USERNAME)
    (out_dir / "stats.svg").write_text(build_stats_svg(), encoding="utf-8")
    (out_dir / "languages.svg").write_text(build_languages_svg(), encoding="utf-8")
    (out_dir / "contributions.svg").write_text(build_contributions_svg(days), encoding="utf-8")
    print(f"Generated stats.svg, languages.svg, contributions.svg ({len(days)} days)")
