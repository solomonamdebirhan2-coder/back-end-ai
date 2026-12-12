"""Work out which client IP a request really came from.

Behind a reverse proxy, ``request.client.host`` is the *proxy's* address, so a
per-IP rate limit would treat every user as the same person. We therefore accept
a forwarded address only from a caller that proves it is our own trusted proxy
by sending the shared secret. Without that proof anyone could fake the header
and dodge the login throttle, so the header is ignored.
"""

import hmac
import ipaddress

from fastapi import Request

from solomon_chat.config.settings import Settings

PROXY_SECRET_HEADER = "x-proxy-secret"
CLIENT_IP_HEADER = "x-client-ip"


def get_client_ip(request: Request, settings: Settings) -> str:
    direct_ip = request.client.host if request.client else "unknown"
    secret = settings.trusted_proxy_secret
    if not secret:
        return direct_ip

    supplied = request.headers.get(PROXY_SECRET_HEADER, "")
    if not hmac.compare_digest(supplied.encode("utf-8"), secret.encode("utf-8")):
        return direct_ip

    try:
        return str(ipaddress.ip_address(request.headers.get(CLIENT_IP_HEADER, "").strip()))
    except ValueError:
        return direct_ip
