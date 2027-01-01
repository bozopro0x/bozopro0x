import json
import os
import urllib.request
from calendar import month_abbr
from datetime import date
from pathlib import Path

CALENDAR_QUERY = """
query($login: String!) {
    user(login: $login) {
        contributionsCollection {
            contributionCalendar {
                totalContributions
                weeks {
                    contributionDays { date contributionCount weekday }
                }
            }
        }
    }
}
"""

THEMES = {
    "dark": {
        "background": "#0c0b0a",
        "highlight": "#252019",
        "border": "#40352b",
        "title": "#f4e8d7",
        "label": "#c1ae97",
        "accent": "#b18c5e",
        "levels": ("#211c18", "#62482f", "#94704b", "#c5a37c", "#f1dfc7"),
    },
    "light": {
        "background": "#f6eee0",
        "highlight": "#e5d3b9",
        "border": "#bfa98e",
        "title": "#2b211a",
        "label": "#645140",
        "accent": "#987048",
        "levels": ("#e4d5c0", "#c5a382", "#a07852", "#745438", "#413023"),
    },
}

LABEL_FONT = "ui-monospace,SFMono-Regular,Consolas,monospace"


def fetch_calendar():
    login = os.environ.get("GITHUB_REPOSITORY_OWNER", "bozopro0x")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": CALENDAR_QUERY,
            "variables": {"login": login},
        }).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "User-Agent": "heatmap-gen",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        messages = "; ".join(error["message"] for error in result["errors"])
        raise RuntimeError(f"GitHub could not fetch the contribution calendar: {messages}")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def contribution_level(count, maximum):
    if count == 0:
        return 0
    share = count / maximum
    return 1 + sum(share > threshold for threshold in (0.25, 0.55, 0.85))


def render(calendar, theme):
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    maximum = max((day["contributionCount"] for day in days), default=0)
    cell, step = 11, 14
    left, top = 62, 119
    width = max(470, left + len(weeks) * step + 25)
    height = 258
    colors = theme["levels"]
    title = theme["title"]
    label = theme["label"]
    accent = theme["accent"]
    border = theme["border"]
    total = calendar["totalContributions"]
    contribution_word = "contribution" if total == 1 else "contributions"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub contributions</title>',
        f'<desc id="desc">{total:,} {contribution_word} in the last year, shown in a weekly calendar.</desc>',
        '<defs>',
        '<radialGradient id="surface" cx="88%" cy="0%" r="85%">',
        f'<stop stop-color="{theme["highlight"]}"/>',
        f'<stop offset="1" stop-color="{theme["background"]}"/>',
        '</radialGradient>',
        '<pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse">',
        f'<path d="M-1 1 1-1M0 5 5 0M4 6 6 4" stroke="{accent}" stroke-opacity=".09" stroke-width=".6"/>',
        '</pattern>',
        '</defs>',
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="11" fill="url(#surface)" stroke="{border}"/>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10" fill="url(#hatch)"/>',
        f'<text x="27" y="47" fill="{title}" font-family="Georgia,Times New Roman,serif" font-size="29">GitHub contributions</text>',
        f'<text x="28" y="69" fill="{label}" font-family="{LABEL_FONT}" font-size="12">{total:,} {contribution_word} in the last year</text>',
        f'<g transform="translate({width - 205} 17)" aria-hidden="true">',
        f'<g fill="none" stroke="{accent}" opacity=".73" stroke-linecap="round">',
        '<path d="M2 48C42 49 55 19 94 31S146 41 178 5M35 42C57 40 67 37 79 23M92 30C106 37 111 43 114 50M129 35Q151 29 152 17"/>',
        '<path d="M6 53C52 55 60 29 91 36S146 49 173 20" opacity=".4"/>',
        '</g>',
        f'<g fill="{accent}">',
        '<path d="M79 23Q80 13 93 10Q90 20 79 23ZM114 50Q126 49 131 56Q120 58 114 50ZM152 17Q149 7 160 4Q159 12 152 17ZM173 10Q177 2 186 2Q181 10 173 10Z" opacity=".86"/>',
        '<path d="M35 42Q23 41 18 32Q31 33 35 42Z" opacity=".65"/>',
        '</g>',
        '</g>',
        f'<path d="M27 86.5H{width - 27}M27 222.5H{width - 27}" stroke="{border}"/>',
        f'<path d="M27 86.5h25" stroke="{accent}"/>',
        f'<g font-family="{LABEL_FONT}" font-size="11" fill="{label}">',
    ]

    previous_month = None
    last_month_x = left - 34
    for column, week in enumerate(weeks):
        week_days = week["contributionDays"]
        if not week_days:
            continue
        first_day = date.fromisoformat(week_days[0]["date"])
        x = left + column * step
        if first_day.month != previous_month and x - last_month_x >= 34 and x + 22 <= width - 24:
            parts.append(f'<text x="{x}" y="108">{month_abbr[first_day.month]}</text>')
            previous_month = first_day.month
            last_month_x = x

    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(f'<text x="52" y="{top + row * step + 9}" text-anchor="end">{name}</text>')

    if days:
        first = date.fromisoformat(days[0]["date"])
        last = date.fromisoformat(days[-1]["date"])
        period = f"{month_abbr[first.month]} {first.day}, {first.year} &#8211; {month_abbr[last.month]} {last.day}, {last.year}"
        parts.append(f'<text x="28" y="243">{period}</text>')

    legend_x = width - 165
    parts.append(f'<text x="{legend_x}" y="243">Less</text>')
    parts.append(f'<text x="{width - 27}" y="243" text-anchor="end">More</text>')
    parts.append('</g>')

    for column, week in enumerate(weeks):
        for day in week["contributionDays"]:
            count = day["contributionCount"]
            fill = colors[contribution_level(count, maximum)]
            x = left + column * step
            y = top + day["weekday"] * step
            word = "contribution" if count == 1 else "contributions"
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{fill}">'
                f'<title>{day["date"]}: {count} {word}</title></rect>'
            )

    for level, fill in enumerate(colors):
        x = legend_x + 35 + level * step
        parts.append(f'<rect x="{x}" y="234" width="{cell}" height="{cell}" rx="2" fill="{fill}"/>')

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    calendar = fetch_calendar()
    assets = Path("assets")
    assets.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (assets / f"contrib-{name}.svg").write_text(render(calendar, theme), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
