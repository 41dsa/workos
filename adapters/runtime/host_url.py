"""Rewrite localhost targets when the API runs inside Docker."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse, urlunparse

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def running_in_docker() -> bool:
    if os.getenv("WORKOS_REWRITE_LOCALHOST", "").strip() in {"1", "true", "yes"}:
        return True
    if os.getenv("WORKOS_REWRITE_LOCALHOST", "").strip() in {"0", "false", "no"}:
        return False
    return Path("/.dockerenv").exists()


def docker_host_gateway() -> str:
    return (os.getenv("WORKOS_DOCKER_HOST_GATEWAY") or "host.docker.internal").strip()


def rewrite_localhost_for_container(url: str) -> str:
    """
    Map localhost / 127.0.0.1 to the Docker host gateway so services on the
    developer machine remain reachable from the API container.

    Path and query are preserved — only the host is rewritten when needed.
    """
    if not url or not running_in_docker():
        return url
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    if hostname not in _LOCAL_HOSTS:
        return url
    gateway = docker_host_gateway()
    if not gateway:
        return url
    userinfo = ""
    if parsed.username:
        userinfo = parsed.username
        if parsed.password:
            userinfo += f":{parsed.password}"
        userinfo += "@"
    port = parsed.port
    # Keep explicit non-default ports; omit default 80/443 from netloc.
    if port and not (
        (parsed.scheme == "http" and port == 80) or (parsed.scheme == "https" and port == 443)
    ):
        netloc = f"{userinfo}{gateway}:{port}"
    else:
        netloc = f"{userinfo}{gateway}"
    return urlunparse(
        (parsed.scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment)
    )
