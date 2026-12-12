"""Refresh the live parts of README.md.

- <!--live--> ... <!--/live-->           one-line stats
- <!--prs--> ... <!--/prs-->             latest upstream pull requests
- <!--releases--> ... <!--/releases-->   latest releases of my public repos
- <!--posts--> ... <!--/posts-->         latest Medium posts

Uses GITHUB_TOKEN (set by GitHub Actions); locally falls back to `gh auth token`.
Only public data is requested and shown.

    python scripts/live_line.py
"""
from __future__ import annotations

import datetime as dt
import email.utils
import html
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

USER = "Cemilcanoz"
MEDIUM = "https://medium.com/feed/@cemilcanoz15"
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


def graphql(query: str, **variables):
    return api("https://api.github.com/graphql", {"query": query, "variables": variables})["data"]


def search(q: str, **extra) -> dict:
    return api("/search/issues?" + urllib.parse.urlencode({"q": q, **extra}))


def esc(text: str) -> str:
    """Keep titles from breaking the Markdown around them."""
    return html.escape(text.strip()).replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;")


def stats_line() -> str:
    review = search(f"author:{USER} type:pr is:open is:public -user:{USER}", per_page=1)["total_count"]
    merged = search(f"author:{USER} type:pr is:merged is:public", per_page=1)["total_count"]
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions}}}}"
    total = graphql(q, l=USER)["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    return (f"{total} contributions in the last year · {review} pull requests in review · "
            f"{merged} merged · updated {dt.date.today().isoformat()}")


def latest_prs(n: int = 5) -> list[str]:
    items = search(f"author:{USER} type:pr is:public -user:{USER}", sort="updated", order="desc", per_page=20)["items"]
    out = []
    for it in items:
        merged = bool(it.get("pull_request", {}).get("merged_at"))
        if it["state"] == "closed" and not merged:
            continue  # closed without merge: not worth a spot
        repo = it["repository_url"].split("/repos/", 1)[1]
        state = "merged" if merged else "in review"
        out.append(f"[{esc(it['title'])}]({it['html_url']})<br><sub>{repo} · {state}</sub>")
        if len(out) == n:
            break
    return out


def latest_releases(n: int = 5) -> list[str]:
    q = """query($l:String!){user(login:$l){repositories(first:50,privacy:PUBLIC,ownerAffiliations:OWNER,
           orderBy:{field:PUSHED_AT,direction:DESC}){nodes{name isPrivate releases(first:1,
           orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName publishedAt url isDraft}}}}}}"""
    rels = []
    for repo in graphql(q, l=USER)["user"]["repositories"]["nodes"]:
        for r in repo["releases"]["nodes"]:
            if repo["isPrivate"] or r["isDraft"] or not r["tagName"] or not r["publishedAt"]:
                continue
            rels.append((r["publishedAt"],
                         f"[{repo['name']} {esc(r['tagName'])}]({r['url']})<br><sub>{r['publishedAt'][:10]}</sub>"))
    return [line for _, line in sorted(rels, reverse=True)[:n]]


def latest_posts(n: int = 5) -> list[str]:
    req = urllib.request.Request(MEDIUM, headers={"User-Agent": "Mozilla/5.0 (profile-feed)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        feed = r.read().decode("utf-8", "replace")
    out = []
    for item in re.findall(r"<item>(.*?)</item>", feed, re.S)[:n]:
        title = re.search(r"<title><!\[CDATA\[(.*?)\]\]></title>", item, re.S)
        link = re.search(r"<link>(.*?)</link>", item, re.S)
        date = re.search(r"<pubDate>(.*?)</pubDate>", item, re.S)
        if not (title and link):
            continue
        url = link.group(1).split("?", 1)[0]
        day = email.utils.parsedate_to_datetime(date.group(1)).date().isoformat() if date else ""
        out.append(f"[{esc(html.unescape(title.group(1)))}]({url})<br><sub>{day}</sub>")
    return out


def replace(text: str, tag: str, body: str) -> str:
    pattern = rf"<!--{tag}-->.*?<!--/{tag}-->"
    if not re.search(pattern, text, flags=re.S):
        return text
    return re.sub(pattern, lambda _: f"<!--{tag}-->{body}<!--/{tag}-->", text, flags=re.S)


def block(lines: list[str]) -> str:
    return "\n\n" + "\n\n".join(lines) + "\n\n" if lines else "\n\n<sub>nothing yet</sub>\n\n"


def main() -> None:
    text = README.read_text(encoding="utf-8")
    text = replace(text, "live", stats_line())
    for tag, fn in (("prs", latest_prs), ("releases", latest_releases), ("posts", latest_posts)):
        try:
            text = replace(text, tag, block(fn()))
        except Exception as exc:  # one dead source must not blank the others
            print(f"skip {tag}: {exc}")
    README.write_text(text, encoding="utf-8")
    print("README refreshed")


if __name__ == "__main__":
    main()
