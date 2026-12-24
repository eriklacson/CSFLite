"""Container health check: GET /healthz on this container, with an allowed Host header (G-10, INV-26).

On a network run, `CSFLITE_ALLOWED_HOSTS` holds the operator's domain only, so a request with
`Host: localhost` would get Django's 400. The check sends the first concrete name from that list instead.
It uses only the standard library and does not load Django.
"""

import http.client
import os
import sys


def _host():
    for name in os.environ.get("CSFLITE_ALLOWED_HOSTS", "").split(","):
        name = name.strip()
        if name and not name.startswith(".") and "*" not in name:
            return name
    return "localhost"


def main():
    port = int(os.environ.get("PORT", "8000"))
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        conn.request("GET", "/healthz", headers={"Host": _host()})
        response = conn.getresponse()
        healthy = response.status == 200 and response.read().strip() == b"ok"
    except OSError:
        healthy = False
    finally:
        conn.close()
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main())
