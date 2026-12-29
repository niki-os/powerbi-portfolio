"""Approved API destinations and continuation URL checks."""

from __future__ import annotations

from urllib.parse import urlparse

FAMILY_HOSTS = {
    "powerbi": {"api.powerbi.com"},
    "fabric": {"api.fabric.microsoft.com"},
    "graph": {"graph.microsoft.com"},
}

FAMILY_AUDIENCES = {
    "powerbi": "https://analysis.windows.net/powerbi/api",
    "fabric": "https://api.fabric.microsoft.com",
    "graph": "https://graph.microsoft.com",
}

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class DestinationError(Exception):
    """The request destination is not approved."""


def family_for_host(host: str) -> str | None:
    host = host.lower()
    for family, hosts in FAMILY_HOSTS.items():
        if host in hosts:
            return family
    return None


def validate_destination(url: str, family: str, *, allow_loopback: bool = False) -> None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        raise DestinationError("The request URL has no host.")
    if allow_loopback and host in LOOPBACK_HOSTS:
        return
    expected = FAMILY_HOSTS.get(family)
    if not expected:
        raise DestinationError(f"API family {family or 'unknown'} has no approved host.")
    if host not in expected:
        raise DestinationError(f"Host {host} is not approved for API family {family}.")
    if parsed.scheme != "https":
        raise DestinationError("Authenticated Microsoft requests must use HTTPS.")


def validate_continuation_url(url: str, family: str, *, allow_loopback: bool = False) -> None:
    validate_destination(url, family, allow_loopback=allow_loopback)
    parsed = urlparse(url)
    if parsed.username or parsed.password:
        raise DestinationError("Continuation URLs must not include credentials.")
