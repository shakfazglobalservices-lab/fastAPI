"""Production smoke checks for the Render sync service.

Usage:
    python tools/phase8_smoke_check.py https://fastapi-ytjg.onrender.com

The script deliberately never prints the API key.
"""

import os
import sys
from urllib.parse import urlparse

import httpx


def fail(message: str) -> int:
    print(f"FAIL: {message}")
    return 1


def main() -> int:
    if len(sys.argv) != 2:
        return fail("usage: python tools/phase8_smoke_check.py https://your-service.onrender.com")

    base_url = sys.argv[1].strip().rstrip("/")
    parsed = urlparse(base_url)
    if parsed.scheme != "https" or not parsed.netloc:
        return fail("the service URL must be a valid HTTPS URL")

    api_key = os.getenv("CLOUD_API_KEY") or os.getenv("SYNC_API_KEY")
    if not api_key:
        return fail("set CLOUD_API_KEY or SYNC_API_KEY in the shell before running the check")

    headers = {"Accept": "application/json", "Authorization": f"Bearer {api_key}"}
    try:
        with httpx.Client(timeout=20, trust_env=False) as client:
            health = client.get(f"{base_url}/health")
            if health.status_code != 200:
                return fail(f"/health returned HTTP {health.status_code}")
            health_body = health.json()
            if health_body.get("status") != "ok":
                return fail("/health did not report status=ok")

            pull = client.get(f"{base_url}/api/v1/sync/pull", params={"limit": 1}, headers=headers)
            if pull.status_code != 200:
                return fail(f"authenticated sync pull returned HTTP {pull.status_code}")
            body = pull.json()
            if not isinstance(body.get("events"), list):
                return fail("sync pull response has no events array")
    except (httpx.HTTPError, ValueError) as error:
        return fail(f"request failed: {error}")

    print("PASS: Render health endpoint is OK")
    print("PASS: authenticated cursor pull is available")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
