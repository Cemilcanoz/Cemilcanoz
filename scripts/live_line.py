"""Refresh the live parts of README.md.

- <!--merged--> ... <!--/merged-->   merged upstream pull requests
- <!--review--> ... <!--/review-->   open upstream pull requests

Both are plain Markdown lists on purpose: blank lines inside an HTML table
make GitHub print the table's tags as code.

Uses GITHUB_TOKEN (set by GitHub Actions); locally falls back to `gh auth token`.
Only public data is requested and shown.

    python scripts/live_line.py
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

USER = "Cemilcanoz"
# Team and course repos: real work, but not open source contributions.
NOT_UPSTREAM = {"cahitdogan", "hustle342"}
# Plain-language text for PRs whose titles are hard to read. Others use their title.
NOTES = {
    "openai/codex-security#4357": "Saving findings no longer fails when PowerShell adds a byte order mark to the JSON",
    "openai/codex-security#4329": "Validation sessions accept JSON piped in from PowerShell",
}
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


def search(q: str, **extra) -> dict:
    return api("/search/issues?" + urllib.parse.urlencode({"q": q, **extra}))


def esc(text: str) -> str:
    """Keep titles from breaking the Markdown around them."""
    return html.escape(text.strip()).replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;")


def is_upstream(repo: str) -> bool:
    return repo.split("/", 1)[0].lower() not in NOT_UPSTREAM


def readable(title: str) -> str:
    """'fix(tui): handle null names (#12)' -> 'Handle null names'"""
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", title.strip())
    title = re.sub(r"\s*\(#\d+\)$", "", title)
    return title[:1].upper() + title[1:]


def pull_requests(state: str, n: int) -> list[str]:
    items = search(f"author:{USER} type:pr is:public is:{state} -user:{USER}",
                   sort="updated", order="desc", per_page=50)["items"]
    out = []
    for it in items:
        repo = it["repository_url"].split("/repos/", 1)[1]
        if not is_upstream(repo):
            continue
        text = NOTES.get(f"{repo}#{it['number']}") or esc(readable(it["title"]))
        out.append(f"- **{repo}**: [{text}]({it['html_url']})")
        if len(out) == n:
            break
    return out


def replace(text: str, tag: str, lines: list[str]) -> str:
    body = "\n\n" + "\n".join(lines or ["Nothing right now."]) + "\n\n"
    return re.sub(rf"<!--{tag}-->.*?<!--/{tag}-->",
                  lambda _: f"<!--{tag}-->{body}<!--/{tag}-->", text, flags=re.S)


def main() -> None:
    text = README.read_text(encoding="utf-8")
    for tag, state, n in (("merged", "merged", 5), ("review", "open", 3)):
        try:
            text = replace(text, tag, pull_requests(state, n))
        except Exception as exc:  # keep yesterday's list if GitHub search fails
            print(f"skip {tag}: {exc}")
    README.write_text(text, encoding="utf-8", newline="\n")
    print("README refreshed")


if __name__ == "__main__":
    main()
