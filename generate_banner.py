import random
from pathlib import Path

# ── Customize these ──────────────────────────────────────────────
USERNAME = "AaryanGupta01"
DISPLAY_NAME = "Aaryan Gupta"
SUBTITLE = "Jupyter Notebook developer"
LOCATION = "Earth"
# ─────────────────────────────────────────────────────────────────

# 7-row pixel bitmap font (matches the contribution-grid style)
FONT = {
    "A": [" .###. ", " #...# ", " #...# ", " ##### ", " #...# ", " #...# ", "       "],
    "G": [" .#### ", " #.... ", " #..## ", " #...# ", " #...# ", " .#### ", "       "],
    "a": ["       ", " .###. ", " ....# ", " .#### ", " #...# ", " .#### ", "       "],
    "n": ["       ", " #.##. ", " ##..# ", " #...# ", " #...# ", " #...# ", "       "],
    "p": ["       ", " ####. ", " #...# ", " #...# ", " ####. ", " #.... ", " #.... "],
    "r": ["       ", " #.## ",  " ##.. ",  " #... ",  " #... ",  " #... ",  "      "],
    "t": [" .#. ",   " ### ",   " .#. ",   " .#. ",   " .#. ",   " ..# ",   "     "],
    "u": ["       ", " #...# ", " #...# ", " #...# ", " #...# ", " .#### ", "       "],
    "y": ["       ", " #...# ", " #...# ", " #...# ", " .#### ", " ....# ", " .###. "],
    " ": ["   ",     "   ",     "   ",     "   ",     "   ",     "   ",     "   "],
}

# Symmetrical 15x15 pixel identicon (mirrors left->right)
HALF_AVATAR = [
    "........",
    "..##.###",
    "..#..#..",
    "..#..#..",
    "..#..###",
    "..#....#",
    "..#.####",
    "..#.....",
    ".#####.#",
    "....#..#",
    "....#..#",
    ".####..#",
    ".......#",
    "..#..###",
    "........",
]
AVATAR = [row + row[-2::-1] for row in HALF_AVATAR]

CELL = 6
GAP = 1.5
STEP = CELL + GAP
BG = "#0a110d"
BORDER = "#1b3523"
DIM = "#112217"
GREENS = ["#0e4429", "#006d32", "#26a641", "#39d353"]

rects = []
rng = random.Random(42)

# Left pixel identicon (ripple from center)
av_x, av_y = 24, 24
av_cell, av_gap = 10, 2
av_step = av_cell + av_gap
cx, cy = 7, 7

for r, row in enumerate(AVATAR):
    for c, ch in enumerate(row):
        x = av_x + c * av_step
        y = av_y + r * av_step
        dist = ((c - cx) ** 2 + (r - cy) ** 2) ** 0.5
        delay = round(dist * 0.08, 2)
        if ch == "#":
            rects.append(
                f'<rect class="px" x="{x}" y="{y}" width="{av_cell}" height="{av_cell}" rx="2" '
                f'style="animation-delay:{delay}s; --on:#39d353; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
            )
        else:
            rects.append(
                f'<rect x="{x}" y="{y}" width="{av_cell}" height="{av_cell}" rx="2" fill="{DIM}"/>'
            )

# Build pixel matrix for display name
rows = [""] * 7
for ch in DISPLAY_NAME:
    glyph = FONT.get(ch, FONT[" "])
    for r in range(7):
        rows[r] += glyph[r]

name_x, name_y = 248, 60
for r, row in enumerate(rows):
    for c, ch in enumerate(row):
        if ch != "#":
            continue
        x = round(name_x + c * STEP, 1)
        y = round(name_y + r * STEP, 1)
        delay = round(c * 0.035 + rng.uniform(0, 0.25), 2)
        rects.append(
            f'<rect class="px" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="1.5" '
            f'style="animation-delay:{delay}s; --on:#39d353; --g1:{rng.choice(GREENS)}; --g2:{rng.choice(GREENS)}"/>'
        )

# Less [][][][][] More legend
leg_x, leg_y = 735, 128
legend = f'<text class="mono dim" x="{leg_x - 32}" y="{leg_y + 8}">Less</text>'
for i, col in enumerate([DIM] + GREENS):
    legend += f'<rect x="{leg_x + i * 11}" y="{leg_y}" width="8" height="8" rx="1.5" fill="{col}"/>'
legend += f'<text class="mono dim" x="{leg_x + 58}" y="{leg_y + 8}">More</text>'

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 230" width="880" height="230">
  <style>
    .mono {{ font-family: 'Fira Code', 'JetBrains Mono', ui-monospace, monospace; }}
    .dim {{ fill: #6e7681; font-size: 11px; }}
    .prompt {{ fill: #9ca3af; font-size: 12px; }}
    .sub {{ fill: #f3f4f6; font-size: 20px; font-weight: 700; }}
    .loc {{ fill: #9ca3af; font-size: 13px; }}
    .handle {{ fill: #39d353; font-size: 13px; font-weight: 600; }}
    .px {{
      fill: {DIM};
      animation: matrix 10s ease-in-out infinite;
    }}
    @keyframes matrix {{
      0%, 28%   {{ fill: var(--on); opacity: 1; }}
      36%       {{ fill: var(--g2); opacity: 0.7; }}
      44%, 52%  {{ fill: {DIM};     opacity: 0.15; }}
      60%       {{ fill: var(--g1); opacity: 0.85; }}
      68%       {{ fill: var(--g2); opacity: 0.95; }}
      76%, 100% {{ fill: var(--on); opacity: 1; }}
    }}
  </style>

  <!-- Card background -->
  <rect x="1" y="1" width="878" height="228" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>

  <!-- Left avatar panel -->
  <rect x="14" y="14" width="200" height="202" rx="10" fill="#0d1711" stroke="{BORDER}" stroke-width="1"/>

  <!-- Prompt -->
  <text class="mono prompt" x="248" y="42">~/{USERNAME} $ whoami</text>

  <!-- Animated pixel grids -->
  {"".join(rects)}

  <!-- Contribution legend -->
  {legend}

  <!-- Role / Location / Handle -->
  <text class="mono sub" x="248" y="164">{SUBTITLE}</text>
  <text class="mono loc" x="248" y="188">📍 {LOCATION}</text>
  <text class="mono handle" x="248" y="210">@{USERNAME}</text>
</svg>'''

out = Path("assets/header-v2.svg")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(svg, encoding="utf-8")
print(f"Generated {out} ({len(rects)} pixel squares)")
