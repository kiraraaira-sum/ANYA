import os
import requests
from collections import Counter
from pathlib import Path
from html import escape

USER = os.environ["GH_USER"]
TOKEN = os.environ["GH_TOKEN"]

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
}

query = """
query($login:String!) {
  user(login:$login) {
    repositories(first:100, ownerAffiliations:OWNER, isFork:false) {
      nodes {
        name
        languages(first:20, orderBy:{field:SIZE, direction:DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

response = requests.post(
    "https://api.github.com/graphql",
    json={
        "query": query,
        "variables": {"login": USER}
    },
    headers=headers
)

response.raise_for_status()

data = response.json()["data"]["user"]["repositories"]["nodes"]

language_commits = Counter()

for repo in data:
    repo_name = repo["name"]

    commits_url = (
        f"https://api.github.com/repos/{USER}/{repo_name}/commits"
        "?per_page=100"
    )

    commits = requests.get(
        commits_url,
        headers=headers
    ).json()

    for commit in commits:
        sha = commit["sha"]

        detail_url = (
            f"https://api.github.com/repos/"
            f"{USER}/{repo_name}/commits/{sha}"
        )

        detail = requests.get(
            detail_url,
            headers=headers
        ).json()

        for file in detail.get("files", []):
            filename = file["filename"].lower()

            if filename.endswith(".py"):
                language_commits["Python"] += 1
            elif filename.endswith((".js", ".jsx")):
                language_commits["JavaScript"] += 1
            elif filename.endswith((".ts", ".tsx")):
                language_commits["TypeScript"] += 1
            elif filename.endswith(".sql"):
                language_commits["SQL"] += 1
            elif filename.endswith(".html"):
                language_commits["HTML"] += 1
            elif filename.endswith(".css"):
                language_commits["CSS"] += 1
            elif filename.endswith(".ipynb"):
                language_commits["Jupyter Notebook"] += 1
            elif filename.endswith(".java"):
                language_commits["Java"] += 1

top = language_commits.most_common(5)

total = sum(language_commits.values()) or 1

colors = {
    "Python": "#F4A261",
    "JavaScript": "#E76F51",
    "TypeScript": "#D96C55",
    "SQL": "#F6BD60",
    "HTML": "#E58A6F",
    "CSS": "#C97B63",
    "Jupyter Notebook": "#EF8354",
    "Java": "#B85C4A",
}

width = 520
height = 270
cx = 135
cy = 135
outer = 85
inner = 52

def polar(cx, cy, r, angle):
    import math
    a = math.radians(angle - 90)
    return cx + r * math.cos(a), cy + r * math.sin(a)

def arc_path(start, end):
    x1, y1 = polar(cx, cy, outer, end)
    x2, y2 = polar(cx, cy, outer, start)
    xi1, yi1 = polar(cx, cy, inner, end)
    xi2, yi2 = polar(cx, cy, inner, start)

    large = 1 if end - start > 180 else 0

    return (
        f"M {x1:.2f} {y1:.2f} "
        f"A {outer} {outer} 0 {large} 0 {x2:.2f} {y2:.2f} "
        f"L {xi2:.2f} {yi2:.2f} "
        f"A {inner} {inner} 0 {large} 1 {xi1:.2f} {yi1:.2f} Z"
    )

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="100%" height="100%" rx="22" fill="#FFF8F3"/>',
    '<text x="28" y="34" font-family="Arial" font-size="18" '
    'font-weight="700" fill="#3A2525">Top Languages by Commits</text>'
]

start = 0

for language, count in top:
    angle = count / total * 360
    end = start + angle

    svg.append(
        f'<path d="{arc_path(start, end)}" '
        f'fill="{colors.get(language, "#E98A5A")}"/>'
    )

    start = end

svg.extend([
    '<circle cx="135" cy="135" r="51" fill="#FFF8F3"/>',
    '<text x="135" y="132" text-anchor="middle" '
    'font-family="Arial" font-size="12" fill="#777">COMMITS</text>',
    '<text x="135" y="151" text-anchor="middle" '
    'font-family="Arial" font-size="19" font-weight="700" fill="#3A2525">'
    f'{sum(language_commits.values())}</text>'
])

y = 78

for language, count in top:
    percentage = count / total * 100

    svg.append(
        f'<circle cx="265" cy="{y-5}" r="6" '
        f'fill="{colors.get(language, "#E98A5A")}"/>'
    )

    svg.append(
        f'<text x="280" y="{y}" font-family="Arial" '
        f'font-size="13" fill="#3A2525">'
        f'{escape(language)} — {percentage:.1f}%</text>'
    )

    y += 32

svg.append("</svg>")

output = Path("assets/language-commits.svg")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text("\n".join(svg), encoding="utf-8")

print("Generated:", output)
