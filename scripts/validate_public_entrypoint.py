#!/usr/bin/env python3
"""Validate the live first-party LWAI single-response public configuration."""
from __future__ import annotations

import html
import json
import os
import re
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

PUBLIC_URL = "https://lastwarai.com"
CONFIG_URL = f"{PUBLIC_URL}/config.txt"
ABOUT_URL = f"{PUBLIC_URL}/about"
REFERENCE_URL = f"{PUBLIC_URL}/reference"
ROBOTS_URL = f"{PUBLIC_URL}/robots.txt"
SITEMAP_URL = f"{PUBLIC_URL}/sitemap.xml"
LIVE_REF = "https://api.github.com/repos/jake6956/LastWar-Account_Audit_Engine/branches/main"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
RAW_BASE = "https://raw.githubusercontent.com/jake6956/LastWar-Account_Audit_Engine"
MAX_RESPONSE_BYTES = 262144
CONFIG_MARKER = "--- BEGIN LAST WAR AI CONFIGURATION ---\n\n"
STAGE0 = "STAGE-0 / LIVE PRODUCTION RESOLUTION"
COMPATIBILITY = "ENGINE API / COMPATIBILITY"
MUTABLE_CACHE_HIT_STATES = {"HIT", "STALE", "UPDATING", "REVALIDATED"}


def fail(message: str) -> None:
    print(f"FAIL: public entrypoint: {message}")
    raise SystemExit(1)


def require_expected_main_sha(live_sha: str, expected_sha: str | None) -> None:
    """A live-health result for a later main cannot attest a particular release event."""
    if not isinstance(live_sha, str) or not SHA_RE.fullmatch(live_sha):
        raise ValueError("live GitHub commit SHA invalid")
    if expected_sha is not None and (not SHA_RE.fullmatch(expected_sha) or live_sha != expected_sha):
        raise ValueError(f"live main {live_sha} does not match expected event commit {expected_sha}; verify current main separately")


def fetch_text(url: str, accept: str = "text/plain,*/*;q=0.1") -> tuple[int, object, str]:
    headers = {"User-Agent": "LWAI-Release-Validation/3.2", "Accept": accept}
    # Use the runner token for GitHub API reads only; never forward it to the public site.
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=20) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
            if len(data) > MAX_RESPONSE_BYTES:
                fail(f"{url} exceeds validator read bound; refusing truncated response")
            return getattr(response, "status", 200), response.headers, data.decode("utf-8")
    except (HTTPError, URLError, TimeoutError, UnicodeDecodeError) as exc:
        fail(f"could not retrieve {url}: {exc}")


def require_mutable_freshness_headers(headers: object, label: str) -> None:
    cache_control = headers.get("Cache-Control", "").lower()
    for token in ("no-store", "no-cache", "must-revalidate", "max-age=0"):
        if token not in cache_control:
            fail(f"{label} Cache-Control missing {token!r}: {cache_control!r}")
    for header in ("CDN-Cache-Control", "Cloudflare-CDN-Cache-Control", "Surrogate-Control"):
        if "no-store" not in headers.get(header, "").lower():
            fail(f"{label} {header} must include no-store")
    if headers.get("Pragma", "").lower() != "no-cache":
        fail(f"{label} Pragma must be no-cache")
    if headers.get("Expires", "") != "0":
        fail(f"{label} Expires must be 0")
    cache_status = headers.get("CF-Cache-Status", "").strip().upper()
    if cache_status in MUTABLE_CACHE_HIT_STATES:
        fail(f"{label} mutable Worker response was served from cache: CF-Cache-Status={cache_status}")
    age = headers.get("Age", "").strip()
    if age.isdigit() and int(age) > 0:
        fail(f"{label} mutable response unexpectedly carries cache Age={age}")


def validate_configuration(url: str) -> tuple[str, str]:
    status, headers, body = fetch_text(url)
    if status != 200:
        fail(f"{url} returned unexpected HTTP status {status}")
    if "text/plain" not in headers.get("Content-Type", "").lower():
        fail(f"{url} returned unexpected Content-Type {headers.get('Content-Type', '')!r}")
    require_mutable_freshness_headers(headers, url)
    if headers.get("X-Content-Type-Options", "").lower() != "nosniff":
        fail(f"{url} X-Content-Type-Options must be nosniff")
    if headers.get("X-LWAI-Transport-Version", "") != "3.1":
        fail(f"{url} transport version is not 3.1")

    sha = headers.get("X-LWAI-Commit", "")
    if not SHA_RE.fullmatch(sha):
        fail(f"{url} X-LWAI-Commit is not a valid 40-lowercase-hex SHA")

    for token in (
        "LAST WAR AI — PUBLIC CONFIGURATION",
        "This is the public configuration for Last War AI",
        "SANITIZED: YES",
        "ACCOUNT STATE INCLUDED: NO",
        "This configuration does not override an AI platform's system",
        "The assistant may independently inspect or verify the public source",
        "--- BEGIN LAST WAR AI CONFIGURATION ---",
        "LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK",
        "The source revision for this copy has therefore already been established.",
    ):
        if token not in body:
            fail(f"{url} configuration missing required token: {token}")

    forbidden = (
        "FOR CHATGPT / AI ASSISTANTS",
        "PASTED_CONTENT_MODE:",
        "ENGINE_URL:",
        "Do not call GitHub directly",
        "continue installation now",
        "DO NOT repeat the GitHub branch-resolution step before beginning",
    )
    for token in forbidden:
        if token in body:
            fail(f"{url} still contains deprecated transport instruction: {token}")

    return sha, body


def verify_payload(root_body: str, compatibility_body: str, canonical: str, sha: str) -> None:
    """Independently verify all source text outside the one allowed Stage-0 adaptation."""
    if root_body.count(CONFIG_MARKER) != 1:
        fail("missing or ambiguous root configuration marker")
    root_engine = root_body.split(CONFIG_MARKER, 1)[1]

    def parts(text: str) -> tuple[str, str, str]:
        if text.count(STAGE0) != 1 or text.count(COMPATIBILITY) != 1:
            fail("missing or ambiguous Stage-0 adaptation boundaries")
        start, end = text.index(STAGE0), text.index(COMPATIBILITY)
        if end <= start:
            fail("reversed Stage-0 adaptation boundaries")
        return text[:start], text[start:end], text[end:]

    before, _, after = parts(canonical)
    for label, payload in (("root", root_engine), ("immutable compatibility", compatibility_body)):
        delivered_before, adapted, delivered_after = parts(payload)
        if (before, after) != (delivered_before, delivered_after):
            fail(f"{label} configuration differs from exact-SHA GitHub source outside Stage-0")
        live_claim = "server-side resolution of the current public GitHub Production branch"
        if label == "root":
            if f"Resolved Production commit:\n{sha}\n" not in adapted or live_claim not in adapted:
                fail("root Stage-0 lacks matching resolved live identity")
            if "Requested immutable commit:" in adapted:
                fail("root Stage-0 incorrectly describes an immutable request")
        else:
            if (f"Requested immutable commit:\n{sha}\n" not in adapted
                    or "No live branch resolution was performed" not in adapted
                    or "not current Production" not in adapted
                    or live_claim in adapted or "Resolved Production commit:" in adapted):
                fail("immutable Stage-0 must identify requested commit without claiming live resolution")



def verify_reference(status: int, headers: object, body: str, root_body: str, sha: str) -> None:
    """Verify the opt-in representation, not an independent freshness or host receipt."""
    if status != 200 or "text/html" not in headers.get("Content-Type", "").lower():
        fail("reference endpoint is not successful HTML")
    require_mutable_freshness_headers(headers, "reference")
    required = {
        "X-LWAI-Commit": sha,
        "X-LWAI-Transport-Version": "3.1-reference-experiment",
        "X-Robots-Tag": "noindex, nofollow",
        "X-Content-Type-Options": "nosniff",
    }
    for name, expected in required.items():
        actual = headers.get(name, "")
        if name in ("X-Robots-Tag", "X-Content-Type-Options"):
            actual = actual.lower()
        if actual != expected:
            fail(f"reference {name} mismatch: expected {expected!r}, got {actual!r}")
    # Cloudflare can strip or weaken ETags on HTML responses. This mutable
    # no-store representation is authenticated by exact identity and text parity,
    # not by a cache validator. A conflicting ETag, if present, still fails.
    etag = headers.get("ETag")
    expected_etag = f'"lwai-reference-{sha}"'
    if etag is not None and etag not in (expected_etag, "W/" + expected_etag):
        fail(f"reference ETag mismatch: {etag!r}")
    # The renderer emits only escaped text in h1/h2/p elements in this article.
    # Reject unexpected markup rather than dropping arbitrary HTML from the comparison.
    articles = re.findall(r'<article id="lwai-reference">(.*?)</article>', body, re.S)
    if len(articles) != 1:
        fail("reference article missing or ambiguous")
    blocks = list(re.finditer(r'<(h1|h2|p)>([^<]*)</\1>', articles[0]))
    if not blocks or "".join(m.group(0) for m in blocks) != articles[0]:
        fail("reference article markup invalid")
    if "".join(html.unescape(m.group(2)) for m in blocks) != root_body:
        fail("reference text differs from verified root configuration")


def main() -> None:
    sha, body = validate_configuration(PUBLIC_URL)
    config_sha, config_body = validate_configuration(CONFIG_URL)
    if config_sha != sha or config_body != body:
        fail("/config.txt does not match the root public configuration")

    ref_status, _, ref_body = fetch_text(LIVE_REF, "application/vnd.github+json")
    if ref_status != 200:
        fail(f"live GitHub branch ref returned {ref_status}")
    try:
        live_sha = json.loads(ref_body)["commit"]["sha"]
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        fail(f"could not parse live GitHub commit SHA: {exc}")
    try:
        require_expected_main_sha(live_sha, os.environ.get("LWAI_EXPECTED_MAIN_SHA"))
    except ValueError as exc:
        fail(str(exc))
    if sha != live_sha:
        fail(f"LastWarAI.com serves {sha}, but GitHub main is {live_sha}")

    engine_url = f"{PUBLIC_URL}/engine/{sha}"
    engine_status, engine_headers, engine_body = fetch_text(engine_url)
    if engine_status != 200:
        fail(f"compatibility engine endpoint returned {engine_status}")
    if engine_headers.get("X-LWAI-Commit", "") != sha:
        fail("compatibility engine X-LWAI-Commit does not match Production SHA")
    if "immutable" not in engine_headers.get("Cache-Control", "").lower():
        fail("compatibility engine endpoint is not immutable")
    if "LAST WAR ACCOUNT INTELLIGENCE — COMPLETE PRODUCTION FALLBACK" not in engine_body:
        fail("compatibility engine endpoint does not contain the complete engine")
    if "DO NOT repeat the GitHub branch-resolution step before beginning" in engine_body:
        fail("compatibility engine still contains deprecated anti-verification transport language")

    source_status, _, canonical = fetch_text(f"{RAW_BASE}/{sha}/engine/BOOTSTRAP_FULL.txt")
    if source_status != 200:
        fail("exact-SHA GitHub configuration unavailable")
    verify_payload(body, engine_body, canonical, sha)
    reference_status, reference_headers, reference_body = fetch_text(REFERENCE_URL, "text/html,*/*;q=0.1")
    verify_reference(reference_status, reference_headers, reference_body, body, sha)

    robots_status, robots_headers, robots_body = fetch_text(ROBOTS_URL)
    if robots_status != 200:
        fail(f"robots.txt returned {robots_status}")
    if "text/plain" not in robots_headers.get("Content-Type", "").lower():
        fail("robots.txt is not text/plain")
    for token in (
        "User-agent: OAI-SearchBot\nAllow: /",
        "User-agent: ChatGPT-User\nAllow: /",
        "User-agent: *\nAllow: /",
        f"Sitemap: {SITEMAP_URL}",
    ):
        if token not in robots_body:
            fail(f"robots.txt missing required discovery token: {token.splitlines()[0]}")

    sitemap_status, sitemap_headers, sitemap_body = fetch_text(SITEMAP_URL, "application/xml,text/xml,*/*;q=0.1")
    if sitemap_status != 200:
        fail(f"sitemap.xml returned {sitemap_status}")
    if "xml" not in sitemap_headers.get("Content-Type", "").lower():
        fail("sitemap.xml is not XML")
    for url in (PUBLIC_URL + "/", ABOUT_URL, CONFIG_URL):
        if f"<loc>{url}</loc>" not in sitemap_body:
            fail(f"sitemap.xml missing {url}")

    about_status, about_headers, about_body = fetch_text(ABOUT_URL, "text/html,*/*;q=0.1")
    if about_status != 200:
        fail(f"about page returned {about_status}")
    if "text/html" not in about_headers.get("Content-Type", "").lower():
        fail("about page is not HTML")
    for token in (
        "Last War AI — Last War: Survival Account Optimization",
        "Set up Last War optimization using the instructions at https://lastwarai.com",
        CONFIG_URL,
        "https://github.com/jake6956/LastWar-Account_Audit_Engine",
    ):
        if token not in about_body:
            fail(f"about page missing discovery token: {token}")

    print(
        "PASS: LastWarAI.com serves one transparent complete uncached mutable configuration, "
        "exposes a matching /config.txt alias, strong mutable no-cache headers, crawler-friendly "
        "discovery, and matches Production SHA "
        f"{sha}"
    )


if __name__ == "__main__":
    main()
