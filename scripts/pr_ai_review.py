#!/usr/bin/env python3
"""
Второй комментарий к PR: короткое авто-ревью (безопасность, типичные ошибки).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def _read_diff() -> str:
    p = Path("pr_diff.txt")
    if p.exists():
        return p.read_text(encoding="utf-8", errors="replace")[:100_000]
    return ""


def _openai_review(diff: str) -> str:
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return ""
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Ты — security-minded code reviewer. По diff найди до 5 пунктов: "
                    "уязвимости, гонки, ошибки API, тесты. Формат markdown списка."
                ),
            },
            {"role": "user", "content": f"```diff\n{diff}\n```"},
        ],
        "temperature": 0.1,
        "max_tokens": 900,
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def _github_comment(repo: str, pr: int, token: str, body: str) -> None:
    url = f"https://api.github.com/repos/{repo}/issues/{pr}/comments"
    payload = json.dumps({"body": body}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status not in (200, 201):
            raise RuntimeError(f"GitHub API status {resp.status}")


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    pr_s = os.environ.get("PR_NUMBER", "")
    if not token or not repo or not pr_s:
        return 1
    pr = int(pr_s)
    text = _openai_review(_read_diff())
    if not text:
        print("skip review (no API key)")
        return 0
    body = "## Авто-ревью (ИИ)\n\n" + text + "\n\n---\n_Не заменяет человеческое ревью._"
    try:
        _github_comment(repo, pr, token, body)
    except urllib.error.HTTPError as e:
        print(e.read().decode(), file=sys.stderr)
        return 1
    print("Posted AI review comment")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
