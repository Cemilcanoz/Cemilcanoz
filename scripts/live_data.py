"""Fetch public GitHub stats for the live card and save data/live.json.

Uses GITHUB_TOKEN (set automatically in GitHub Actions). Locally it falls
back to `gh auth token`. Only public data is requested.

    python scripts/live_data.py && python scripts/build_svgs.py
"""
from __future__ import annotations

import datetime as dt
import json
import base64
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

USER = "Cemilcanoz"
OUT = Path(__file__).resolve().parent.parent / "data" / "live.json"
WEEKS = 26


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
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-live-card",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def search_count(q: str) -> int:
    return api("/search/issues?" + urllib.parse.urlencode({"q": q, "per_page": 1}))["total_count"]


CARD_REPOS = ["codex-history", "tokenbar", "tupte-sen", "cemo-furki-bitirme"]
GRAPH_REPO = "cemo-furki-bitirme"


def _commit_count(repo: str) -> int:
    req = urllib.request.Request(f"https://api.github.com/repos/{USER}/{repo}/commits?per_page=1", headers={
        "Authorization": f"Bearer {TOKEN}", "User-Agent": "profile-live-card"})
    with urllib.request.urlopen(req, timeout=30) as r:
        link = r.headers.get("Link") or ""
        m = re.search(r'page=(\d+)>; rel="last"', link)
        return int(m.group(1)) if m else len(json.load(r))


def repo_stats() -> dict:
    out = {}
    for name in CARD_REPOS:
        info = api(f"/repos/{USER}/{name}")
        st = {"stars": info["stargazers_count"], "pushed": info["pushed_at"][:10], "release": None, "ci": None}
        try:
            st["release"] = api(f"/repos/{USER}/{name}/releases/latest")["tag_name"]
        except Exception:
            pass
        try:
            runs = api(f"/repos/{USER}/{name}/actions/runs?per_page=1&status=completed")["workflow_runs"]
            st["ci"] = runs[0]["conclusion"] if runs else None
        except Exception:
            pass
        try:
            st["commits"] = _commit_count(name)
        except Exception:
            st["commits"] = None
        out[name] = st
    return out


def upstream_prs() -> list:
    q = urllib.parse.urlencode({"q": f"author:{USER} type:pr is:public -user:{USER}", "per_page": 100})
    items = api("/search/issues?" + q)["items"]
    return sorted(({"repo": it["repository_url"].split("/repos/")[1], "number": it["number"],
                    "state": "merged" if (it.get("pull_request") or {}).get("merged_at") else it["state"]}
                   for it in items), key=lambda x: (x["repo"], x["number"]))


def code_graph() -> dict:
    """Files of the graduation repo plus the imports between its own modules."""
    tree = api(f"/repos/{USER}/{GRAPH_REPO}/git/trees/main?recursive=1")["tree"]
    files = [t["path"] for t in tree if t["type"] == "blob" and not any(p.startswith(".") for p in t["path"].split("/"))]
    py = [f for f in files if f.endswith(".py")]
    mods = {}
    for f in py:
        parts = f[:-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        mods[".".join(parts)] = f
        mods.setdefault(parts[-1], f)
    edges = set()
    for f in py:
        try:
            src = base64.b64decode(api(f"/repos/{USER}/{GRAPH_REPO}/contents/{urllib.parse.quote(f)}")["content"]).decode("utf-8", "replace")
        except Exception:
            continue
        pkg = f.rsplit("/", 1)[0] if "/" in f else ""
        for m in re.finditer(r"^\s*from\s+(\.*)([\w.]*)\s+import\s+([\w, ]+)|^\s*import\s+([\w.]+)", src, re.M):
            dots, base, names, plain = m.groups()
            cands = []
            if plain:
                cands.append(plain)
            else:
                prefix = pkg.replace("/", ".") if dots else ""
                full = ".".join(x for x in (prefix, base) if x)
                cands.append(full)
                cands += [".".join(x for x in (full, n.strip()) if x) for n in names.split(",")]
            for c in cands:
                tgt = mods.get(c)
                if tgt and tgt != f:
                    edges.add((f, tgt))
    return {"files": files, "imports": sorted(edges)}


def main() -> None:
    d: dict = {"updated": dt.date.today().isoformat()}
    d["open_prs"] = search_count(f"author:{USER} type:pr is:open is:public -user:{USER}")
    d["merged_prs"] = search_count(f"author:{USER} type:pr is:merged is:public")
    d["public_repos"] = api(f"/users/{USER}")["public_repos"]
    try:
        d["release"] = api(f"/repos/{USER}/codex-history/releases/latest")["tag_name"]
    except Exception:
        d["release"] = None
    repos = api(f"/users/{USER}/repos?sort=pushed&per_page=5&type=owner")
    repo = next((r for r in repos if r["name"] != USER), repos[0] if repos else None)
    if repo:
        d["last_push"] = f"{repo['name']} · {repo['pushed_at'][:10]}"
    q = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
          totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    cal = api("https://api.github.com/graphql", {"query": q, "variables": {"login": USER}})
    cal = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(day["contributionCount"] for day in w["contributionDays"]) for w in cal["weeks"]]
    d["weeks"] = weeks[-WEEKS:]
    d["total"] = cal["totalContributions"]
    d["calendar"] = [{"start": w["contributionDays"][0]["date"],
                      "days": [day["contributionCount"] for day in w["contributionDays"]]}
                     for w in cal["weeks"]]
    d["repos"] = repo_stats()
    d["upstream"] = upstream_prs()
    d["graph"] = code_graph()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in d.items() if k not in ("weeks", "calendar", "graph", "upstream")}))


if __name__ == "__main__":
    main()
