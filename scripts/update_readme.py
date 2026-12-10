#!/usr/bin/env python3
"""Regenerate the auto-updated sections of the profile README.

Fills the blocks between <!-- RECENT:START/END --> and <!-- LANGS:START/END -->
using the GitHub API. Only public, non-fork, non-archived repositories are used.
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter

USER = os.environ.get("GH_USER", "sheynor43")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = os.environ.get("README_PATH", "README.md")
RECENT_LIMIT = int(os.environ.get("RECENT_LIMIT", "6"))
LANGS_LIMIT = int(os.environ.get("LANGS_LIMIT", "8"))
# Repos never listed under "Recently updated" (profile repo itself; the "Working on now" ones).
EXCLUDE = {USER.lower(), "slam", "sector43-season2"}
# Non-programming "languages" GitHub detects (build files, localization, markup).
IGNORE_LANGS = {"Fluent", "Just", "Makefile", "Dockerfile", "Batchfile", "CMake", "Meson", "Procfile", "Roff"}

# GitHub language name -> simple-icons slug (https://simpleicons.org)
LOGOS = {
    "Rust": "rust",
    "C++": "cplusplus",
    "C": "c",
    "C#": "dotnet",
    "Java": "openjdk",
    "Kotlin": "kotlin",
    "Python": "python",
    "Lua": "lua",
    "Luau": "lua",
    "JavaScript": "javascript",
    "TypeScript": "typescript",
    "HTML": "html5",
    "CSS": "css",
    "Shell": "gnubash",
    "GLSL": "opengl",
    "WGSL": "webgpu",
    "Go": "go",
    "Nix": "nixos",
    "Dockerfile": "docker",
    "Vue": "vuedotjs",
    "Svelte": "svelte",
    "Ren'Py": "python",
}


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}")
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def public_repos():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r["fork"] and not r["archived"] and not r["private"]]


def esc(text):
    text = (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text.replace("|", "\\|").replace("\n", " ").strip()


def recent_block(repos):
    rows = sorted(
        (r for r in repos if r["name"].lower() not in EXCLUDE),
        key=lambda r: r["pushed_at"],
        reverse=True,
    )[:RECENT_LIMIT]
    lines = ["| Project | Description | Language | Updated |", "| --- | --- | --- | --- |"]
    for r in rows:
        lines.append(
            f"| [**{esc(r['name'])}**]({r['html_url']}) | {esc(r['description']) or '—'} "
            f"| {esc(r['language']) or '—'} | {r['pushed_at'][:10]} |"
        )
    return "\n".join(lines)


def langs_block(repos):
    total = Counter()
    for r in repos:
        total.update(api(f"/repos/{USER}/{r['name']}/languages"))
    for lang in IGNORE_LANGS:
        total.pop(lang, None)
    top = [lang for lang, _ in total.most_common(LANGS_LIMIT)]
    badges = []
    for lang in top:
        label = urllib.parse.quote(lang.replace("-", "--").replace("_", "__"), safe="")
        url = f"https://img.shields.io/badge/{label}-111111?style=flat-square"
        if lang in LOGOS:
            url += f"&logo={LOGOS[lang]}&logoColor=white"
        badges.append(f'  <img src="{url}" alt="{lang}" />')
    return "<p>\n" + "\n".join(badges) + "\n</p>"


def replace_block(text, name, body):
    pattern = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    if not pattern.search(text):
        sys.exit(f"marker {name} not found in {README}")
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def main():
    repos = public_repos()
    with open(README, encoding="utf-8") as f:
        text = f.read()
    text = replace_block(text, "RECENT", recent_block(repos))
    text = replace_block(text, "LANGS", langs_block(repos))
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    main()
