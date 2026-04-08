"""
Read-only smoke checks for deployed frontend and API services.
"""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import urlopen


def fetch_text(url: str, timeout: int) -> str:
    with urlopen(url, timeout=timeout) as response:
        return response.read().decode("utf-8")


def fetch_json(url: str, timeout: int) -> dict:
    return json.loads(fetch_text(url, timeout))


def parse_config_js(config_js: str) -> dict:
    payload = config_js.split("=", 1)[1].strip().rstrip(";")
    return json.loads(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run read-only smoke checks against deployed services.")
    parser.add_argument("--frontend-url", required=True, help="Public frontend URL")
    parser.add_argument("--api-url", help="Public API URL. If omitted, derive it from /config.js.")
    parser.add_argument("--timeout", type=int, default=10, help="Per-request timeout in seconds")
    args = parser.parse_args()

    frontend_url = args.frontend_url.rstrip("/")

    try:
        index_html = fetch_text(urljoin(f"{frontend_url}/", "/"), args.timeout)
        config_js = fetch_text(urljoin(f"{frontend_url}/", "/config.js"), args.timeout)
        config = parse_config_js(config_js)
        api_url = (args.api_url or config.get("API_BASE", "")).rstrip("/")

        if not api_url:
            raise ValueError("API URL was not provided and could not be derived from /config.js.")

        health = fetch_json(urljoin(f"{api_url}/", "/health"), args.timeout)
        agents = fetch_json(urljoin(f"{api_url}/", "/chat/agents"), args.timeout)
    except (HTTPError, URLError, ValueError, json.JSONDecodeError) as exc:
        print(f"Smoke check failed: {exc}", file=sys.stderr)
        return 1

    checks = [
        ("frontend includes Open Command CTA", "Open Command" in index_html),
        ("frontend includes Pomodoro CTA", "Pomodoro Page" in index_html or "Pomodoro Window" in index_html),
        ("frontend config includes API base", bool(config.get("API_BASE"))),
        ("API health returns status", "status" in health),
        ("API health returns agents", "agents" in health),
        ("API agents endpoint returns agents list", "agents" in agents),
    ]

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}")

    if failed:
        print("Smoke check failed.", file=sys.stderr)
        return 1

    print("Smoke check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
