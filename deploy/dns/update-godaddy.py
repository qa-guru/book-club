#!/usr/bin/env python3
"""Upsert a grey A record in GoDaddy DNS.

Default mode is dry-run; pass --apply to mutate. Credentials are read from
GODADDY_API_KEY/GODADDY_API_SECRET or ~/.config/godaddy-api.{key,secret}.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    import certifi
except ImportError:
    certifi = None  # type: ignore[assignment]

API_BASE = "https://api.godaddy.com/v1"
DEFAULT_TTL = 600
HTTP_TIMEOUT = 30


def ssl_context() -> ssl.SSLContext:
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


class GoDaddyError(RuntimeError):
    """GoDaddy API or credential error."""


def read_credential(env_name: str, path: Path) -> str:
    value = os.environ.get(env_name, "").strip()
    if value:
        return value
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return ""


def credentials() -> tuple[str, str]:
    config = Path.home() / ".config"
    key = read_credential("GODADDY_API_KEY", config / "godaddy-api.key")
    secret = read_credential("GODADDY_API_SECRET", config / "godaddy-api.secret")
    if not key or not secret:
        raise GoDaddyError(
            "GoDaddy credentials missing: set GODADDY_API_KEY/GODADDY_API_SECRET "
            "or ~/.config/godaddy-api.{key,secret}"
        )
    return key, secret


def api_request(
    method: str,
    path: str,
    key: str,
    secret: str,
    body: Any = None,
    *,
    allow_not_found: bool = False,
) -> Any:
    url = f"{API_BASE}{path}"
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"sso-key {key}:{secret}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT, context=ssl_context()) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if allow_not_found and exc.code == 404:
            return None
        raw_error = exc.read().decode("utf-8", errors="replace")[:500]
        raise GoDaddyError(f"GoDaddy API {method} {path} failed: HTTP {exc.code}: {raw_error}") from exc
    except urllib.error.URLError as exc:
        raise GoDaddyError(f"GoDaddy API {method} {path} failed: {exc.reason}") from exc
    return json.loads(raw) if raw else None


def normalize_name(name: str) -> str:
    return name.rstrip(".").lower()


def resolve_zone(fqdn: str, key: str, secret: str) -> str:
    query = urllib.parse.urlencode({"statuses": "ACTIVE", "limit": 100})
    domains = api_request("GET", f"/domains?{query}", key, secret)
    host = normalize_name(fqdn)
    best = ""
    for item in domains or []:
        zone = normalize_name(str(item.get("domain") or ""))
        if zone and (host == zone or host.endswith(f".{zone}")) and len(zone) > len(best):
            best = zone
    if not best:
        raise GoDaddyError(f"No active GoDaddy domain matched {fqdn}")
    return best


def record_name(fqdn: str, zone: str) -> str:
    host = normalize_name(fqdn)
    zone = normalize_name(zone)
    if host == zone:
        return "@"
    suffix = f".{zone}"
    if not host.endswith(suffix):
        raise GoDaddyError(f"FQDN {fqdn} is outside zone {zone}")
    return host[: -len(suffix)]


def get_a_records(zone: str, name: str, key: str, secret: str) -> list[dict[str, Any]]:
    encoded_name = urllib.parse.quote(name, safe="")
    payload = api_request(
        "GET",
        f"/domains/{zone}/records/A/{encoded_name}",
        key,
        secret,
        allow_not_found=True,
    )
    if payload is None:
        return []
    if not isinstance(payload, list):
        raise GoDaddyError(f"Unexpected GoDaddy record payload for {name}.{zone}: {payload!r}")
    return payload


def put_a_record(zone: str, name: str, target_ip: str, key: str, secret: str) -> None:
    encoded_name = urllib.parse.quote(name, safe="")
    api_request(
        "PUT",
        f"/domains/{zone}/records/A/{encoded_name}",
        key,
        secret,
        [{"data": target_ip, "ttl": DEFAULT_TTL}],
    )


def matches_target(records: list[dict[str, Any]], target_ip: str) -> bool:
    return (
        len(records) == 1
        and records[0].get("type") == "A"
        and records[0].get("data") == target_ip
        and int(records[0].get("ttl") or 0) == DEFAULT_TTL
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upsert an A record in GoDaddy DNS (dry-run by default).")
    parser.add_argument("fqdn", help="FQDN to upsert, for example book-club.qa.guru")
    parser.add_argument("target_ip", help="target IPv4 address")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="mutate DNS")
    mode.add_argument("--dry-run", action="store_true", help="print the plan only (default)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    fqdn = normalize_name(args.fqdn)
    try:
        target_ip = str(ipaddress.IPv4Address(args.target_ip))
        key, secret = credentials()
        zone = resolve_zone(fqdn, key, secret)
        name = record_name(fqdn, zone)
        records = get_a_records(zone, name, key, secret)
        current = sorted(str(record.get("data") or "") for record in records if record.get("type") == "A")

        if matches_target(records, target_ip):
            print(f"no_change A {fqdn} -> {target_ip} (zone {zone}, ttl {DEFAULT_TTL})")
            return 0

        if current:
            print(f"current A {fqdn}: {', '.join(current)} (zone {zone})")
        else:
            print(f"current A {fqdn}: absent (zone {zone})")

        if not args.apply:
            action = "would_update" if current else "would_create"
            print(f"{action} A {fqdn} -> {target_ip} (zone {zone}, ttl {DEFAULT_TTL})")
            return 0

        put_a_record(zone, name, target_ip, key, secret)
        verified = get_a_records(zone, name, key, secret)
        if not matches_target(verified, target_ip):
            raise GoDaddyError(f"GoDaddy API verification failed for A {fqdn} -> {target_ip}")
        print(f"upserted A {fqdn} -> {target_ip} (zone {zone}, ttl {DEFAULT_TTL})")
        return 0
    except (GoDaddyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
