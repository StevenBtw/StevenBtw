"""Fetch all-time and last-30-day download counts from each package registry."""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

USER_AGENT = "StevenBtw-profile-downloads (+https://github.com/StevenBtw/StevenBtw)"

# Fetch order. The card sorts registries by downloads; this order only breaks ties.
ORDER = ("pypi", "crates", "docker", "nuget", "npm", "github", "pubdev", "conda", "jsr")
LABELS = {
    "pypi": "PyPI",
    "crates": "crates.io",
    "docker": "Docker",
    "nuget": "NuGet",
    "npm": "npm",
    "github": "GitHub",
    "pubdev": "pub.dev",
    "conda": "conda-forge",
    "jsr": "JSR",
}

# Where each registry chip on the profile links: the publisher's page, or the package where there is none.
PAGES = {
    "pypi": "https://pypi.org/user/StevenBtw/",
    "crates": "https://crates.io/users/StevenBtw",
    "npm": "https://www.npmjs.com/org/grafeo-db",
    "docker": "https://hub.docker.com/r/grafeo/grafeo-server",
    "nuget": "https://www.nuget.org/packages/Grafeo",
    "github": "https://github.com/GrafeoDB/grafeo/releases",
    "pubdev": "https://pub.dev/packages/grafeo",
    "conda": "https://anaconda.org/conda-forge/solvor",
    "jsr": "https://jsr.io/@kosmeo",
}

# Registries that only publish an all-time total; their 30-day number comes from history snapshots.
SNAPSHOT_30D = frozenset({"docker", "nuget", "github", "conda"})

# Release assets that are not installs: checksum lists and signatures.
NOT_DOWNLOADS = (".txt", ".sha256", ".sha512", ".sig", ".asc", ".minisig")

NPM_DATA_START = date(2015, 1, 10)  # npm download statistics begin on this day
NPM_WINDOW = timedelta(days=365)  # npm accepts ranges of up to 18 months per request

GetJson = Callable[..., dict]


class FetchError(Exception):
    """A registry request failed or the registry does not know the package."""


class NotPublished(FetchError):
    """The registry answered 404: the package is listed ahead of its first release there."""


@dataclass(frozen=True)
class Counts:
    total: int | None  # None when the registry has no all-time number (pub.dev)
    last30: int | None  # None when the registry has no 30-day number


def get_json(
    url: str,
    headers: dict[str, str] | None = None,
    *,
    opener: Callable = urllib.request.urlopen,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """GET a JSON document, retrying once. On HTTP 429 the retry waits as long as the server asks (max 60 s)."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
    )
    error: Exception | None = None
    for attempt in range(2):
        if attempt:
            sleep(_retry_wait(error))
        try:
            with opener(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as caught:
            if caught.code == 404:  # a definite answer, so no retry
                raise NotPublished(f"{url}: not published") from caught
            error = caught
        # urllib wraps only send errors in URLError; a dropped or truncated response arrives as a raw
        # OSError or HTTPException. URLError and TimeoutError are OSErrors too.
        except (OSError, http.client.HTTPException, ValueError) as caught:
            error = caught
    raise FetchError(f"{url}: {error}") from error


def _retry_wait(error: Exception | None) -> float:
    if isinstance(error, urllib.error.HTTPError) and error.code == 429:
        header = error.headers.get("X-Rate-Limit-Retry-After-Seconds") or error.headers.get("Retry-After")
        try:
            return min(float(header), 60.0)
        except (TypeError, ValueError):
            return 60.0
    return 5.0


def last30_window(today: date) -> tuple[date, date]:
    """The 30 days ending yesterday, both ends inclusive, so a partial day is never counted."""
    return today - timedelta(days=30), today - timedelta(days=1)


def fetch_pypi(name: str, today: date, get: GetJson = get_json) -> Counts:
    """30 days without mirror traffic from pypistats.org, so mirrors syncing a release never count as users.

    The all-time number still comes from pepy.tech, which only reports totals including mirrors (about a third
    more): it is kept in the history but not shown on the card."""
    start, end = last30_window(today)
    daily = get(f"https://pypistats.org/api/packages/{name.lower()}/overall?mirrors=false")["data"]
    last30 = sum(
        row["downloads"]
        for row in daily
        if row["category"] == "without_mirrors" and start <= date.fromisoformat(row["date"]) <= end
    )
    key = os.environ.get("PEPY_API_KEY")
    if not key:
        raise FetchError("PEPY_API_KEY is not set")
    total = get(f"https://api.pepy.tech/api/v2/projects/{name}", {"X-API-Key": key})["total_downloads"]
    return Counts(int(total), last30)


def fetch_crates(name: str, today: date, get: GetJson = get_json) -> Counts:
    total = get(f"https://crates.io/api/v1/crates/{name}")["crate"]["downloads"]
    daily = get(f"https://crates.io/api/v1/crates/{name}/downloads")
    start, end = last30_window(today)
    rows = daily["version_downloads"] + daily["meta"]["extra_downloads"]
    last30 = sum(row["downloads"] for row in rows if start <= date.fromisoformat(row["date"]) <= end)
    return Counts(int(total), last30)


def fetch_npm(name: str, today: date, get: GetJson = get_json) -> Counts:
    created = date.fromisoformat(get(f"https://registry.npmjs.org/{name}")["time"]["created"][:10])
    total = 0
    start = max(created, NPM_DATA_START)
    while start <= today:
        end = min(start + NPM_WINDOW - timedelta(days=1), today)
        total += get(f"https://api.npmjs.org/downloads/point/{start}:{end}/{name}")["downloads"]
        start = end + timedelta(days=1)
    last30 = get(f"https://api.npmjs.org/downloads/point/last-month/{name}")["downloads"]
    return Counts(total, int(last30))


def fetch_nuget(name: str, today: date, get: GetJson = get_json) -> Counts:
    data = get(f"https://azuresearch-usnc.nuget.org/query?q=packageid:{name}&prerelease=true")
    for package in data["data"]:
        if package["id"].lower() == name.lower():
            return Counts(int(package["totalDownloads"]), None)
    raise FetchError(f"NuGet does not know package {name}")


def fetch_docker(name: str, today: date, get: GetJson = get_json) -> Counts:
    data = get(f"https://hub.docker.com/v2/repositories/{name}/")
    return Counts(int(data["pull_count"]), None)


def fetch_github(name: str, today: date, get: GetJson = get_json) -> Counts:
    """Downloads of a repository's release archives. Uses GITHUB_TOKEN when set, for the higher rate limit."""
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"} | ({"Authorization": f"Bearer {token}"} if token else {})
    total, page = 0, 1
    while True:
        releases = get(f"https://api.github.com/repos/{name}/releases?per_page=100&page={page}", headers)
        for release in releases:
            for asset in release["assets"]:
                asset_name = asset["name"].lower()
                if "checksum" not in asset_name and not asset_name.endswith(NOT_DOWNLOADS):
                    total += int(asset["download_count"])
        if len(releases) < 100:
            return Counts(total, None)
        page += 1


def fetch_pubdev(name: str, today: date, get: GetJson = get_json) -> Counts:
    """pub.dev only publishes the last 30 days, so the all-time number stays unknown."""
    data = get(f"https://pub.dev/api/packages/{name}/score")
    return Counts(None, int(data["downloadCount30Days"]))


def fetch_conda(name: str, today: date, get: GetJson = get_json) -> Counts:
    """conda-forge only publishes an all-time total."""
    return Counts(int(get(f"https://api.anaconda.org/package/conda-forge/{name}")["ndownloads"]), None)


def fetch_jsr(name: str, today: date, get: GetJson = get_json) -> Counts:
    """JSR publishes daily counts for recent days only, so the all-time number stays unknown. Both kinds count:
    `jsr_meta` (installs through JSR) and `npm_tarball` (installs through its npm compatibility layer)."""
    scope, package = name.removeprefix("@").split("/")
    daily = get(f"https://api.jsr.io/scopes/{scope}/packages/{package}/downloads")["total"]
    start, end = last30_window(today)
    last30 = sum(row["count"] for row in daily if start <= date.fromisoformat(row["timeBucket"][:10]) <= end)
    return Counts(None, last30)


FETCHERS: dict[str, Callable[[str, date], Counts]] = {
    "pypi": fetch_pypi,
    "crates": fetch_crates,
    "docker": fetch_docker,
    "nuget": fetch_nuget,
    "npm": fetch_npm,
    "github": fetch_github,
    "pubdev": fetch_pubdev,
    "conda": fetch_conda,
    "jsr": fetch_jsr,
}
