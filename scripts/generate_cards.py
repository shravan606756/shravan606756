import html
import json
import os
import urllib.request
from collections import Counter

USERNAME = os.environ.get("GH_USERNAME", "shravan606756")
DISPLAY_NAME = os.environ.get("GH_DISPLAY_NAME", "Shravan")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes {
        stargazerCount
        primaryLanguage {
          name
          color
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests(first: 1) {
      totalCount
    }
    issues(first: 1) {
      totalCount
    }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
  }
}
"""


def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-card-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]["user"]


def build_stats_svg(user):
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    commits = (
        user["contributionsCollection"]["totalCommitContributions"]
        + user["contributionsCollection"]["restrictedContributionsCount"]
    )
    prs = user["pullRequests"]["totalCount"]
    issues = user["issues"]["totalCount"]
    contributed = user["repositoriesContributedTo"]["totalCount"]

    rows = [
        ("Total Stars Earned:", stars),
        ("Total Commits (last year):", commits),
        ("Total PRs:", prs),
        ("Total Issues:", issues),
        ("Contributed to (last year):", contributed),
    ]

    row_svg = []
    for i, (label, val) in enumerate(rows):
        y = 56 + i * 24
        row_svg.append(
            f'<text x="0" y="{y}" class="label">{html.escape(label)}</text>'
            f'<text x="245" y="{y}" class="val" text-anchor="end">{val}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="380" height="175" viewBox="0 0 380 175">
  <style>
    .title {{ font: 600 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #a78bfa; }}
    .label {{ font: 400 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #c9d1d9; }}
    .val {{ font: 600 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #e2e8f0; }}
  </style>
  <text x="0" y="24" class="title">{html.escape(DISPLAY_NAME)}'s GitHub Stats</text>
  {"".join(row_svg)}
  <g transform="translate(318, 98)">
    <circle cx="0" cy="0" r="38" fill="none" stroke="#2d2640" stroke-width="6"/>
    <circle cx="0" cy="0" r="38" fill="none" stroke="#a78bfa" stroke-width="6"
            stroke-dasharray="190 240" stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="6" text-anchor="middle" font-family="monospace" font-size="16" font-weight="700" fill="#c4b5fd">&lt;/&gt;</text>
  </g>
</svg>
"""


def build_langs_svg(user):
    repos = user["repositories"]["nodes"]
    lang_counts = Counter()
    lang_colors = {}

    for r in repos:
        pl = r.get("primaryLanguage")
        if pl:
            lang_counts[pl["name"]] += 1
            lang_colors[pl["name"]] = pl.get("color") or "#a78bfa"

    top_langs = lang_counts.most_common(6)
    total = sum(count for _, count in top_langs) or 1

    bar_width = 340
    bar_segments = []
    x_offset = 0.0
    for name, count in top_langs:
        w = (count / total) * bar_width
        color = lang_colors[name]
        bar_segments.append(
            f'<rect x="{x_offset:.2f}" y="42" width="{w:.2f}" height="8" fill="{color}"/>'
        )
        x_offset += w

    legend_items = []
    for i, (name, count) in enumerate(top_langs):
        pct = (count / total) * 100
        col = i // 3
        row = i % 3
        x = col * 175
        y = 78 + row * 24
        color = lang_colors[name]
        legend_items.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{x + 16}" y="{y}" class="label">{html.escape(name)} {pct:.2f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="360" height="175" viewBox="0 0 360 175">
  <defs>
    <clipPath id="bar-clip">
      <rect x="0" y="42" width="{bar_width}" height="8" rx="4" ry="4"/>
    </clipPath>
  </defs>
  <style>
    .title {{ font: 600 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #a78bfa; }}
    .label {{ font: 400 12.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: #c9d1d9; }}
  </style>
  <text x="0" y="24" class="title">Languages by repo count</text>
  <g clip-path="url(#bar-clip)">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def main():
    os.makedirs("cards", exist_ok=True)
    user = fetch_github_data()

    with open("cards/stats.svg", "w", encoding="utf-8") as f:
        f.write(build_stats_svg(user))

    with open("cards/langs.svg", "w", encoding="utf-8") as f:
        f.write(build_langs_svg(user))


if __name__ == "__main__":
    main()
