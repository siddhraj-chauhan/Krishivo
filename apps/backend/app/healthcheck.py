"""Docker healthcheck script to verify backend service liveness."""

import os
import sys
import urllib.request


def main() -> None:
    prefix = os.environ.get("API_PREFIX", "api").strip("/")
    version = os.environ.get("API_VERSION", "v1").strip("/")
    port = os.environ.get("PORT", "8000")

    # Construct the path, handling cases where prefix or version might be empty
    parts = []
    if prefix:
        parts.append(prefix)
    if version:
        parts.append(version)
    parts.append("system/health/live")

    path = "/" + "/".join(parts)
    url = f"http://localhost:{port}{path}"

    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                sys.exit(0)
            else:
                sys.exit(1)
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()
