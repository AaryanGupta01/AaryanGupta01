import json
import math
import os
import random
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

USERNAME = "AaryanGupta01"

BG = "#0a110d"
BORDER = "#1b3523"
DIM = "#112217"
GREENS = ["#0e4429", "#006d32", "#26a641", "#39d353"]


def github_get(url):
    headers = {"User-Agent": "AaryanGupta01-Banner-Gen", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ── Fetch real contribution data ─────────────────────────────────
def fetch_contributions(username):
    url = f"https://github-contributions-api.jogruber.de/v4/{username}?y=last"
    req = urllib.request.Request(url, headers={"User-Agent": "AaryanGupta01-Banner-Gen"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("contributions", [])


def fetch_github_stats(username, days):
    commits = sum(d["count"] for d in days)
    stats = {"commits": commits, "prs": 8, "issues": 0, "stars": 0, "repos": 11}
    langs = [
        ("Jupyter Note.", 80, "#39d353"),
        ("Python", 11, "#26a641"),
        ("HTML", 5, "#006d32"),
        ("C++", 3, "#0e4429"),
        ("JavaScript", 1, "#8b949e"),
    ]
    repo_stars = {}

    try:
        user_data = github_get(f"https://api.github.com/users/{username}")
        stats["repos"] = int(user_data.get("public_repos", stats["repos"]))

        repos = github_get(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner")
        stats["stars"] = sum(int(r.get("stargazers_count", 0)) for r in repos)
        for r in repos:
            repo_stars[r.get("name", "").lower()] = int(r.get("stargazers_count", 0))

        # Count languages by repository count / size across non-fork repos
        lang_counts = {}
        for r in repos:
            if r.get("fork"):
                continue
            lang = r.get("language")
            if lang:
                lang_counts[lang] = lang_counts.get(lang, 0) + max(1, int(r.get("size", 1)))

        total_weight = sum(lang_counts.values())
        if total_weight > 0:
            sorted_langs = sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
            palette = ["#39d353", "#26a641", "#006d32", "#0e4429", "#8b949e"]
            computed = []
            used_pct = 0
            for idx, (name, weight) in enumerate(sorted_langs):
                short_name = "Jupyter Note." if name == "Jupyter Notebook" else name
                if idx == len(sorted_langs) - 1:
                    pct = max(1, 100 - used_pct)
                else:
                    pct = max(1, round((weight / total_weight) * 100))
                    used_pct += pct
                computed.append((short_name, pct, palette[idx]))
            if sum(x[1] for x in computed) == 100:
                langs = computed

        since = (datetime.utcnow() - timedelta(days=365)).strftime("%Y-%m-%d")
        prs_res = github_get(f"https://api.github.com/search/issues?q=author:{username}+type:pr+created:>={since}")
        issues_res = github_get(f"https://api.github.com/search/issues?q=author:{username}+type:issue+created:>={since}")
        stats["prs"] = int(prs_res.get("total_count", stats["prs"]))
        stats["issues"] = int(issues_res.get("total_count", stats["issues"]))
    except Exception as exc:
        print(f"Warning: GitHub REST API partial fallback ({exc})")

    return stats, langs, repo_stars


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


def build_stats_svg(stats):
    def log_rows(val, max_val):
        if val <= 0:
            return 0
        return max(2, min(10, round((math.log10(val + 1) / math.log10(max(10, max_val) + 1)) * 10)))

    max_v = max(stats["commits"], 500)
    metrics = [
        ("Commits", stats["commits"], log_rows(stats["commits"], max_v)),
        ("PRs", stats["prs"], log_rows(stats["prs"], max_v)),
        ("Issues", stats["issues"], log_rows(stats["issues"], max_v)),
        ("Stars", stats["stars"], log_rows(stats["stars"], max_v)),
        ("Repos", stats["repos"], log_rows(stats["repos"], max_v)),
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


def build_languages_svg(langs):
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


def build_projects_svgs(repo_stars=None):
    # Header bar (880x44) with sweeping 24-square green bar
    rng = random.Random(606)
    bar_rects = []
    for i in range(24):
        x = 604 + i * 11
        col = GREENS[min(3, int((i / 24) * 4))]
        delay = round(i * 0.04, 2)
        bar_rects.append(
            f'<rect class="px" x="{x}" y="17" width="8" height="8" rx="1.5" '
            f'style="animation-delay:{delay}s; --on:{col}; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
        )

    header_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 42" width="880" height="42">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .title {{ fill: #f3f4f6; font-size: 16px; font-weight: 700; }}
    .sub {{ fill: #6e7681; font-size: 11px; }}
    .px {{
      fill: {DIM};
      animation: wave 10s ease-in-out infinite;
    }}
    @keyframes wave {{
      0%, 28%   {{ fill: var(--on); opacity: 1; }}
      36%       {{ fill: var(--g2); opacity: 0.6; }}
      44%, 52%  {{ fill: {DIM};     opacity: 0.15; }}
      60%       {{ fill: var(--g1); opacity: 0.85; }}
      72%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
  </style>
  <rect x="4" y="13" width="6" height="6" rx="1.2" fill="#39d353"/>
  <rect x="12" y="13" width="6" height="6" rx="1.2" fill="#26a641"/>
  <rect x="4" y="21" width="6" height="6" rx="1.2" fill="#006d32"/>
  <rect x="12" y="21" width="6" height="6" rx="1.2" fill="#39d353"/>
  <text class="mono title" x="28" y="26">Projects</text>
  <text class="mono sub" x="118" y="26">click a card to open it</text>
  {"".join(bar_rects)}
</svg>'''

    repo_stars = repo_stars or {}
    repos = [
        ("Dream_Trip_Planner", "github.com/aaryangupta01/Dream_Trip_Planner", "HTML", "#e34c26", repo_stars.get("dream_trip_planner", 0)),
        ("Lost-and-Found", "github.com/aaryangupta01/Lost-and-Found", "HTML", "#e34c26", repo_stars.get("lost-and-found", 0)),
        ("Pothole-Detector-AI", "github.com/aaryangupta01/Pothole-detector-AI", "Python", "#3572A5", repo_stars.get("pothole-detector-ai", 0)),
        ("Agentic-AI", "github.com/aaryangupta01/Agentic-AI", "Jupyter Notebook", "#DA5B0B", repo_stars.get("agentic-ai", 0)),
    ]

    card_svgs = []
    for idx, (name, url, lang, lang_col, stars) in enumerate(repos):
        mini_grid = []
        base_delay = idx * 0.25
        for r in range(3):
            for c in range(3):
                mx = 372 + c * 11
                my = 20 + r * 11
                col = rng.choice([DIM] + GREENS[1:])
                d = round(base_delay + (r + c) * 0.08, 2)
                mini_grid.append(
                    f'<rect class="px" x="{mx}" y="{my}" width="8" height="8" rx="1.5" '
                    f'style="animation-delay:{d}s; --on:{col}; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
                )

        card_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 132" width="430" height="132">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .name {{ fill: #f3f4f6; font-size: 16px; font-weight: 700; }}
    .url {{ fill: #6e7681; font-size: 10.5px; }}
    .lang {{ fill: #9ca3af; font-size: 10.5px; font-weight: 600; }}
    .star {{ fill: #9ca3af; font-size: 11px; font-weight: 600; }}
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
      60%       {{ fill: var(--g1); opacity: 0.85; }}
      72%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
    @keyframes fadewave {{
      0%, 28%   {{ opacity: 1; }}
      42%, 52%  {{ opacity: 0.18; }}
      72%, 100% {{ opacity: 1; }}
    }}
  </style>
  <rect x="1" y="1" width="428" height="130" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
  <g class="fade" style="animation-delay:{round(base_delay, 2)}s">
    <text class="mono name" x="22" y="38">{name}</text>
    <text class="mono url" x="22" y="58">{url}</text>
  </g>
  {"".join(mini_grid)}
  <rect x="22" y="101" width="8" height="8" rx="1.5" fill="{lang_col}"/>
  <text class="mono lang" x="36" y="109">{lang}</text>
  <text class="mono star" x="406" y="109" text-anchor="end">★ {stars}</text>
</svg>'''
        card_svgs.append(card_svg)

    return header_svg, card_svgs


def build_stack_svg():
    # Unified dark-green terminal mindmap matching the rest of the README animations
    branches = [
        # (cx, cy, label, stroke_col, [(nx, ny, text), ...])
        (440, 92, "Infra", "#26a641", [
            (440, 38, "MySQL"),
            (296, 56, "Git / GitHub"),
            (584, 56, "MongoDB"),
            (320, 108, "AWS"),
        ]),
        (248, 188, "Data &amp; AI", "#39d353", [
            (108, 146, "Google Earth Engine"),
            (108, 188, "Jupyter"),
            (108, 230, "LLMs / RAG"),
        ]),
        (632, 188, "Languages", "#26a641", [
            (772, 134, "Python"),
            (772, 166, "C / C++"),
            (772, 198, "Java"),
            (772, 230, "JavaScript"),
            (632, 250, "SQL"),
        ]),
        (338, 286, "Web", "#006d32", [
            (210, 290, "Flask"),
            (258, 332, "HTML5 / CSS3"),
            (402, 332, "React"),
        ]),
        (542, 286, "Hardware", "#39d353", [
            (598, 332, "ESP32 IoT"),
        ]),
    ]

    lines = []
    nodes = []
    rng = random.Random(505)

    for bx, by, blabel, bcol, children in branches:
        # Hub -> Branch line
        lines.append(
            f'<line class="conn" x1="440" y1="188" x2="{bx}" y2="{by}" stroke="{bcol}" stroke-width="2.5"/>'
        )
        for nx, ny, nlabel in children:
            lines.append(
                f'<line class="conn" x1="{bx}" y1="{by}" x2="{nx}" y2="{ny}" stroke="#1b3523" stroke-width="1.8"/>'
            )
            w = max(72, len(nlabel) * 7.8 + 20)
            h = 26
            delay = round(rng.uniform(0, 2.0), 2)
            nodes.append(
                f'<g class="node" style="animation-delay:{delay}s">'
                f'<rect x="{round(nx - w/2, 1)}" y="{round(ny - h/2, 1)}" width="{round(w, 1)}" height="{h}" rx="6" '
                f'fill="#0d1711" stroke="#1b3523" stroke-width="1.2"/>'
                f'<text class="mono leaf" x="{nx}" y="{ny + 4}" text-anchor="middle">{nlabel}</text>'
                f'</g>'
            )

        bw = max(86, len(blabel) * 8.2 + 24)
        nodes.append(
            f'<g>'
            f'<rect x="{round(bx - bw/2, 1)}" y="{by - 15}" width="{round(bw, 1)}" height="30" rx="7" '
            f'fill="#0e4429" stroke="{bcol}" stroke-width="1.6"/>'
            f'<text class="mono branch" x="{bx}" y="{by + 4}" text-anchor="middle">{blabel}</text>'
            f'</g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 364" width="880" height="364">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .title {{ fill: #f3f4f6; font-size: 14px; font-weight: 700; }}
    .sub {{ fill: #6e7681; font-size: 11px; }}
    .hub {{ fill: #0a110d; font-size: 13px; font-weight: 800; }}
    .branch {{ fill: #f3f4f6; font-size: 11.5px; font-weight: 700; }}
    .leaf {{ fill: #c9d1d9; font-size: 10.5px; font-weight: 600; }}
    .conn {{
      stroke-dasharray: 6 4;
      animation: flow 8s linear infinite;
    }}
    @keyframes flow {{
      0%   {{ stroke-dashoffset: 60; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    .pulse-ring {{
      animation: hubPulse 3.5s ease-in-out infinite;
      transform-origin: 440px 188px;
    }}
    @keyframes hubPulse {{
      0%, 100% {{ opacity: 0.25; transform: scale(1); }}
      50%      {{ opacity: 0.7; transform: scale(1.16); }}
    }}
    .node {{
      animation: nodeGlow 6s ease-in-out infinite;
    }}
    @keyframes nodeGlow {{
      0%, 100% {{ opacity: 0.92; }}
      50%      {{ opacity: 1; }}
    }}
  </style>
  <rect x="1" y="1" width="878" height="362" rx="12" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
  <text class="mono title" x="24" y="28">~/stack $ tree --architecture</text>
  {"".join(lines)}
  {"".join(nodes)}
  <circle class="pulse-ring" cx="440" cy="188" r="40" fill="none" stroke="#39d353" stroke-width="1.5"/>
  <circle cx="440" cy="188" r="34" fill="#39d353" stroke="#0e4429" stroke-width="3"/>
  <text class="mono hub" x="440" y="193" text-anchor="middle">Aaryan</text>
</svg>'''
    return svg


def build_night_city_svg(days):
    # Organize into 52-53 weeks x 7 days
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

    total_contribs = sum(d["count"] for d in days)
    nights_lit = sum(1 for d in days if d["count"] > 0)
    max_count = max((d["count"] for d in days), default=1)

    # Isometric projection vectors (positioned so all 53 weeks fit comfortably inside 880x440)
    origin_x, origin_y = 156.0, 155.0
    wx, wy = 11.0, 4.2
    rx, ry = -11.0, 4.2
    bw, bd = 8.6, 3.3

    rng = random.Random(707)

    # Twinkling stars
    stars = []
    for _ in range(55):
        sx = rng.randint(14, 866)
        sy = rng.randint(12, 240)
        sr = rng.choice([0.7, 1.0, 1.2])
        delay = round(rng.uniform(0, 4.0), 2)
        stars.append(
            f'<circle class="star" cx="{sx}" cy="{sy}" r="{sr}" fill="#e2e8f0" style="animation-delay:{delay}s"/>'
        )

    # Base tiles + buildings in painter's order (back row r=0 to front row r=6, left col to right col)
    tiles = []
    buildings = []
    num_cols = len(weeks)

    for r in range(7):
        for c in range(num_cols):
            d = weeks[c][r]
            if not d:
                continue
            bx = origin_x + c * wx + r * rx
            by = origin_y + c * wy + r * ry

            # Diamond base tile
            p0 = f"{round(bx,1)},{round(by,1)}"
            p1 = f"{round(bx+bw,1)},{round(by+bd,1)}"
            p2 = f"{round(bx+bw-bw,1)},{round(by+bd+bd,1)}"
            p3 = f"{round(bx-bw,1)},{round(by+bd,1)}"
            tiles.append(
                f'<polygon points="{p0} {p1} {p2} {p3}" fill="#1b1138" stroke="#2e1d5c" stroke-width="0.6"/>'
            )

            if d["count"] <= 0:
                continue

            # Building height proportional to sqrt(count)
            h = round(14 + (d["count"] / max_count) ** 0.5 * 74, 1)
            lvl = min(4, max(1, int(d.get("level", 1))))
            roof_col = ["#3b82f6", "#6366f1", "#22d3ee", "#38bdf8"][lvl - 1]
            delay = round((c / max(1, num_cols)) * 2.2 + r * 0.06, 2)

            # Left face (bx-bw, by+bd) -> (bx, by+2*bd) -> up by h
            lf = (
                f"{round(bx-bw,1)},{round(by+bd,1)} "
                f"{round(bx,1)},{round(by+2*bd,1)} "
                f"{round(bx,1)},{round(by+2*bd-h,1)} "
                f"{round(bx-bw,1)},{round(by+bd-h,1)}"
            )
            # Right face (bx, by+2*bd) -> (bx+bw, by+bd) -> up by h
            rf = (
                f"{round(bx,1)},{round(by+2*bd,1)} "
                f"{round(bx+bw,1)},{round(by+bd,1)} "
                f"{round(bx+bw,1)},{round(by+bd-h,1)} "
                f"{round(bx,1)},{round(by+2*bd-h,1)}"
            )
            # Roof
            roof = (
                f"{round(bx,1)},{round(by-h,1)} "
                f"{round(bx+bw,1)},{round(by+bd-h,1)} "
                f"{round(bx,1)},{round(by+2*bd-h,1)} "
                f"{round(bx-bw,1)},{round(by+bd-h,1)}"
            )

            # Tiny lit windows on faces
            wins = []
            num_floors = max(1, int(h // 10))
            for fl in range(num_floors):
                wy_pos = by + bd - 5 - fl * 9
                if rng.random() < 0.65:
                    wcol = rng.choice(["#fde047", "#38bdf8", "#f472b6", "#a855f7"])
                    wins.append(
                        f'<rect x="{round(bx-bw+2.5,1)}" y="{round(wy_pos,1)}" width="2" height="2" fill="{wcol}"/>'
                    )
                if rng.random() < 0.55:
                    wcol = rng.choice(["#fde047", "#38bdf8"])
                    wins.append(
                        f'<rect x="{round(bx+2.5,1)}" y="{round(wy_pos,1)}" width="2" height="2" fill="{wcol}"/>'
                    )

            buildings.append(
                f'<g class="bldg" style="animation-delay:{delay}s; transform-origin:{round(bx,1)}px {round(by+2*bd,1)}px">'
                f'<polygon points="{lf}" fill="#0f172a" stroke="#1e293b" stroke-width="0.4"/>'
                f'<polygon points="{rf}" fill="#080d1a" stroke="#1e293b" stroke-width="0.4"/>'
                f'<polygon points="{roof}" fill="{roof_col}"/>'
                f'{"".join(wins)}'
                f'</g>'
            )

    # Road line along front edge (r = 6, c = 0 .. num_cols)
    road_x1 = round(origin_x + 7 * rx - 12, 1)
    road_y1 = round(origin_y + 7 * ry + 4, 1)
    road_x2 = round(origin_x + num_cols * wx + 7 * rx + 14, 1)
    road_y2 = round(origin_y + num_cols * wy + 7 * ry + 14, 1)
    dx_road = round(road_x2 - road_x1, 1)
    dy_road = round(road_y2 - road_y1, 1)

    cars = []
    car_specs = [
        (0.0, "#ef4444"),
        (1.6, "#fde047"),
        (3.1, "#ef4444"),
        (4.8, "#38bdf8"),
        (6.4, "#fde047"),
        (8.0, "#ef4444"),
    ]
    for c_delay, c_col in car_specs:
        cars.append(
            f'<circle class="car" cx="{road_x1}" cy="{road_y1}" r="2.2" fill="{c_col}" '
            f'style="--tx:{dx_road}px; --ty:{dy_road}px; animation-delay:{c_delay}s"/>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 440" width="880" height="440">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070414"/>
      <stop offset="55%" stop-color="#130829"/>
      <stop offset="100%" stop-color="#2b0d42"/>
    </linearGradient>
    <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fef9c3" stop-opacity="0.95"/>
      <stop offset="45%" stop-color="#fde68a" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#fde68a" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .hud-lbl {{ fill: #9ca3af; font-size: 10px; font-weight: 700; letter-spacing: 1px; }}
    .hud-val {{ fill: #ffffff; font-size: 30px; font-weight: 800; }}
    .hud-sub {{ fill: #cbd5e1; font-size: 11px; }}
    .handle {{ fill: #94a3b8; font-size: 10px; }}
    .star {{
      animation: twinkle 4s ease-in-out infinite;
    }}
    @keyframes twinkle {{
      0%, 100% {{ opacity: 0.25; }}
      50%      {{ opacity: 0.9; }}
    }}
    .bldg {{
      animation: cityWave 10s ease-in-out infinite;
    }}
    @keyframes cityWave {{
      0%, 34%   {{ opacity: 1; transform: scaleY(1); }}
      46%, 56%  {{ opacity: 0.15; transform: scaleY(0.05); }}
      72%, 100% {{ opacity: 1; transform: scaleY(1); }}
    }}
    .car {{
      opacity: 0;
      animation: drive 9.5s linear infinite;
    }}
    @keyframes drive {{
      0%   {{ opacity: 0; transform: translate(0px, 0px); }}
      5%   {{ opacity: 1; }}
      95%  {{ opacity: 1; }}
      100% {{ opacity: 0; transform: translate(var(--tx), var(--ty)); }}
    }}
  </style>
  <rect x="1" y="1" width="878" height="438" rx="14" fill="url(#sky)" stroke="#2e1d5c" stroke-width="1.5"/>
  {"".join(stars)}

  <!-- Full Moon -->
  <circle cx="748" cy="96" r="56" fill="url(#moonGlow)"/>
  <circle cx="748" cy="96" r="24" fill="#fefce8"/>

  <!-- Isometric City -->
  {"".join(tiles)}
  <line x1="{road_x1}" y1="{road_y1}" x2="{road_x2}" y2="{road_y2}" stroke="#4c1d95" stroke-width="2" opacity="0.8"/>
  {"".join(cars)}
  {"".join(buildings)}

  <!-- HUD -->
  <text class="mono hud-lbl" x="48" y="348">NIGHT CITY</text>
  <text class="mono hud-val" x="48" y="382">{total_contribs}</text>
  <text class="mono hud-sub" x="48" y="402">contributions · {nights_lit} nights lit</text>
  <text class="mono handle" x="836" y="416" text-anchor="end">@{USERNAME.lower()}</text>
</svg>'''
    return svg


if __name__ == "__main__":
    out_dir = Path("assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    days = fetch_contributions(USERNAME)
    stats, langs, repo_stars = fetch_github_stats(USERNAME, days)
    (out_dir / "stats.svg").write_text(build_stats_svg(stats), encoding="utf-8")
    (out_dir / "languages.svg").write_text(build_languages_svg(langs), encoding="utf-8")
    (out_dir / "contributions.svg").write_text(build_contributions_svg(days), encoding="utf-8")
    (out_dir / "stack-v2.svg").write_text(build_stack_svg(), encoding="utf-8")
    p_header, p_cards = build_projects_svgs(repo_stars)
    (out_dir / "projects-header.svg").write_text(p_header, encoding="utf-8")
    for idx, c_svg in enumerate(p_cards, 1):
        (out_dir / f"proj-{idx}.svg").write_text(c_svg, encoding="utf-8")
    (out_dir / "night-city-v2.svg").write_text(build_night_city_svg(days), encoding="utf-8")
    print(f"Generated stats.svg, languages.svg, contributions.svg, stack-v2.svg, projects-header.svg, proj-1..4.svg, night-city-v2.svg ({len(days)} days)")
