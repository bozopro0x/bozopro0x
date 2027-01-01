import json
import os
import urllib.request

token = os.environ["GITHUB_TOKEN"]
login = os.environ.get("GITHUB_REPOSITORY_OWNER", "bozopro0x")

query_str = "{ user(login: \"" + login + "\") { contributionsCollection { contributionCalendar { weeks { contributionDays { date contributionCount weekday } } } } } }"
req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": query_str}).encode("utf-8"),
    headers={"Authorization": "bearer " + token, "User-Agent": "heatmap-gen", "Content-Type": "application/json"},
    method="POST",
)
weeks = json.loads(urllib.request.urlopen(req).read())["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

def render(dark):
    cell, gap = 11, 3
    step = cell + gap
    left, top = 34, 22
    width = left + len(weeks) * step + 10
    height = top + 7 * step + 28
    if dark:
        bg, border, text = "#080808", "#26211b", "#9c907e"
        palette = ["#161514", "#4a3c2a", "#8c6d46", "#cbbba0", "#f3ead8"]
    else:
        bg, border, text = "#f7f2e7", "#dcd2c0", "#5c5244"
        palette = ["#ebe3d3", "#cbbba0", "#9c7a4c", "#5e4628", "#161412"]
    max_c = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=1)
    max_c = max(max_c, 1)

    def color(c):
        if c <= 0:
            return palette[0]
        r = c / max_c
        if r <= 0.25:
            return palette[1]
        if r <= 0.55:
            return palette[2]
        if r <= 0.85:
            return palette[3]
        return palette[4]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" rx="6" fill="{bg}" stroke="{border}" stroke-width="1"/>',
    ]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    last_m = None
    for wi, w in enumerate(weeks):
        if not w["contributionDays"]:
            continue
        m_idx = int(w["contributionDays"][0]["date"][5:7]) - 1
        if m_idx != last_m and wi > 0:
            parts.append(f'<text x="{left + wi * step}" y="15" fill="{text}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10">{months[m_idx]}</text>')
            last_m = m_idx
        elif wi == 0:
            last_m = m_idx
    for row, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        parts.append(f'<text x="8" y="{top + row * step + 9}" fill="{text}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10">{lbl}</text>')
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            parts.append(f'<rect x="{left + wi * step}" y="{top + d["weekday"] * step}" width="{cell}" height="{cell}" rx="2" fill="{color(d["contributionCount"])}"/>')
    lx, ly = width - 140, top + 7 * step + 14
    parts.append(f'<text x="{lx}" y="{ly}" fill="{text}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10">Less</text>')
    for i, col in enumerate(palette):
        parts.append(f'<rect x="{lx + 30 + i * 14}" y="{ly - 9}" width="10" height="10" rx="2" fill="{col}"/>')
    parts.append(f'<text x="{lx + 104}" y="{ly}" fill="{text}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10">More</text>')
    parts.append("</svg>")
    return "\n".join(parts)

os.makedirs("assets", exist_ok=True)
with open("assets/contrib-dark.svg", "w", encoding="utf-8") as f:
    f.write(render(True))
with open("assets/contrib-light.svg", "w", encoding="utf-8") as f:
    f.write(render(False))
