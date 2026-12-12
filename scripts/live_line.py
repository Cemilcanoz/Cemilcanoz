"""Refresh the one-line stats in README.md (between <!--live--> markers).

Uses GITHUB_TOKEN (set by GitHub Actions); locally falls back to `gh auth token`.
Only public data is requested.

    python scripts/live_line.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

USER = "Cemilcanoz"
README = Path(__file__).resolve().parent.parent / "README.md"


def _token() -> str:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


TOKEN = _token()


def api(path: str, body: dict | None = None):
    url = path if path.startswith("http") else f"https://api.github.com{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json", "User-Agent": "profile-live-line"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def count(q: str) -> int:
    return api("/search/issues?" + urllib.parse.urlencode({"q": q, "per_page": 1}))["total_count"]


def main() -> None:
    review = count(f"author:{USER} type:pr is:open is:public -user:{USER}")
    merged = count(f"author:{USER} type:pr is:merged is:public")
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions}}}}"
    total = api("https://api.github.com/graphql", {"query": q, "variables": {"l": USER}})
    total = total["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    line = (f"{total} contributions in the last year · {review} pull requests in review · "
            f"{merged} merged · updated {dt.date.today().isoformat()}")
    text = README.read_text(encoding="utf-8")
    new = re.sub(r"<!--live-->.*?<!--/live-->", f"<!--live-->{line}<!--/live-->", text, flags=re.S)
    README.write_text(new, encoding="utf-8")
    print(line)


if __name__ == "__main__":
    main()
