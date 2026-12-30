"""Write the all-time contribution count into README.md."""
import json
import os
import re
import urllib.request
from pathlib import Path

USER = "BacoJaco"
README = Path(__file__).resolve().parent.parent / "README.md"
YEARS_QUERY = """
query($user: String!) {
  user(login: $user) { contributionsCollection { contributionYears } }
}
"""


def query(text):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": text, "variables": {"user": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def fetch():
    """Return {year: count}. GitHub limits each contributionsCollection to one year."""
    years = query(YEARS_QUERY)["contributionsCollection"]["contributionYears"]
    if not years:
        raise SystemExit("No contributions found; README left unchanged.")
    fields = "\n".join(
        f'y{year}: contributionsCollection(from: "{year}-01-01T00:00:00Z", to: "{year}-12-31T23:59:59Z") '
        "{ contributionCalendar { totalContributions } }" for year in years)
    user = query("query($user: String!) { user(login: $user) {\n" + fields + "\n} }")
    return {year: user[f"y{year}"]["contributionCalendar"]["totalContributions"] for year in years}


def main():
    counts = fetch()
    total = sum(counts.values())
    print(f"{total} contributions: {counts}")
    text = README.read_text(encoding="utf-8")
    new, count = re.subn(
        r"(<!-- contributions:start -->).*?(<!-- contributions:end -->)",
        lambda m: f"{m[1]}<b>{total:,}</b>{m[2]}", text, flags=re.S)
    if count != 1:
        raise SystemExit("Contribution markers not found in README.md.")
    README.write_text(new, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
