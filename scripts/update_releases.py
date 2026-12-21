"""Write the newest release of each public repo into README.md."""
import json
import os
import re
import urllib.request
from html import escape
from pathlib import Path

USER = "BacoJaco"
LIMIT = 3
README = Path(__file__).resolve().parent.parent / "README.md"
QUERY = """
query($user: String!) {
  user(login: $user) {
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes { name latestRelease { tagName url publishedAt } }
    }
  }
}
"""


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"user": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["repositories"]["nodes"]


def render(repos):
    released = [r for r in repos if r["latestRelease"]]
    released.sort(key=lambda r: r["latestRelease"]["publishedAt"], reverse=True)
    released = released[:LIMIT]
    if not released:
        return ""
    cells = []
    for repo in released:
        release = repo["latestRelease"]
        name = re.sub(r"[-_]+", " ", repo["name"]).title()
        cells.append(f'    <td width="{1200 // len(released)}" align="center"><b>{escape(name)}</b><br>'
                     f'<a href="{escape(release["url"])}">{escape(release["tagName"])}</a></td>')
    return "\n".join(["<table>", "  <tr>", *cells, "  </tr>", "</table>"])


def main():
    releases = render(fetch())
    if not releases:
        raise SystemExit("No releases found; README left unchanged.")
    text = README.read_text(encoding="utf-8")
    new, count = re.subn(
        r"(<!-- releases:start -->\n).*?(<!-- releases:end -->)",
        lambda m: f"{m[1]}{releases}\n{m[2]}", text, flags=re.S)
    if count != 1:
        raise SystemExit("Release markers not found in README.md.")
    README.write_text(new, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
