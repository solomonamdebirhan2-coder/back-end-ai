from types import SimpleNamespace

from solomon_chat.api.client_ip import get_client_ip
from solomon_chat.config.settings import Settings

SECRET = "s" * 40


def _request(headers: dict[str, str] | None = None, host: str | None = "10.0.0.5"):
    return SimpleNamespace(
        client=SimpleNamespace(host=host) if host else None,
        headers={key.lower(): value for key, value in (headers or {}).items()},
    )


def test_ignores_forwarded_header_when_no_secret_is_configured():
    request = _request({"x-client-ip": "203.0.113.9", "x-proxy-secret": SECRET})
    assert get_client_ip(request, Settings()) == "10.0.0.5"


def test_uses_forwarded_ip_when_the_secret_matches():
    request = _request({"x-client-ip": "203.0.113.9", "x-proxy-secret": SECRET})
    assert get_client_ip(request, Settings(trusted_proxy_secret=SECRET)) == "203.0.113.9"


def test_ignores_forwarded_ip_when_the_secret_is_wrong_or_missing():
    settings = Settings(trusted_proxy_secret=SECRET)
    wrong = _request({"x-client-ip": "203.0.113.9", "x-proxy-secret": "x" * 40})
    missing = _request({"x-client-ip": "203.0.113.9"})
    assert get_client_ip(wrong, settings) == "10.0.0.5"
    assert get_client_ip(missing, settings) == "10.0.0.5"


def test_ignores_forwarded_value_that_is_not_an_ip_address():
    settings = Settings(trusted_proxy_secret=SECRET)
    request = _request({"x-client-ip": "not-an-ip", "x-proxy-secret": SECRET})
    assert get_client_ip(request, settings) == "10.0.0.5"


def test_supports_ipv6_and_missing_direct_peer():
    settings = Settings(trusted_proxy_secret=SECRET)
    request = _request({"x-client-ip": "2001:db8::1", "x-proxy-secret": SECRET}, host=None)
    assert get_client_ip(request, settings) == "2001:db8::1"
    assert get_client_ip(_request(host=None), settings) == "unknown"


def test_short_secret_is_rejected_by_settings():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(trusted_proxy_secret="too-short")
