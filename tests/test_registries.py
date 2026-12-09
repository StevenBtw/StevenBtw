"""Registry parsing against trimmed live responses (fetched 2026-10-09), and the HTTP retry rules."""

import http.client
import io
import urllib.error
from datetime import date

import pytest

from downloads.registries import (
    Counts,
    FetchError,
    fetch_crates,
    fetch_docker,
    fetch_conda,
    fetch_github,
    fetch_jsr,
    fetch_npm,
    fetch_pubdev,
    fetch_nuget,
    fetch_pypi,
    NotPublished,
    get_json,
    last30_window,
)

TODAY = date(2026, 10, 9)  # window: 2026-09-09 .. 2026-10-08


def fake_get(responses):
    """A stand-in for get_json that serves canned responses by URL and records the calls."""
    calls = []

    def get(url, headers=None):
        calls.append((url, headers))
        if url not in responses:
            raise AssertionError(f"unexpected request: {url}")
        return responses[url]

    get.calls = calls
    return get


def test_last30_window_is_30_days_ending_yesterday():
    assert last30_window(TODAY) == (date(2026, 9, 9), date(2026, 10, 8))


PYPISTATS_SOLVOR = "https://pypistats.org/api/packages/solvor/overall?mirrors=false"
PEPY_SOLVOR = "https://api.pepy.tech/api/v2/projects/solvor"


def test_pypi_30_days_leave_mirrors_out_and_all_time_comes_from_pepy(monkeypatch):
    monkeypatch.setenv("PEPY_API_KEY", "test-key")
    get = fake_get(
        {
            PYPISTATS_SOLVOR: {
                "data": [
                    {"category": "without_mirrors", "date": "2026-09-08", "downloads": 7},  # before the window
                    {"category": "without_mirrors", "date": "2026-09-09", "downloads": 13},
                    {"category": "with_mirrors", "date": "2026-09-09", "downloads": 40},  # mirrors never count
                    {"category": "without_mirrors", "date": "2026-10-08", "downloads": 20},
                    {"category": "without_mirrors", "date": "2026-10-09", "downloads": 50},  # today, partial
                ],
                "package": "solvor",
                "type": "overall_downloads",
            },
            PEPY_SOLVOR: {"id": "solvor", "total_downloads": 5120},
        }
    )
    assert fetch_pypi("solvor", TODAY, get) == Counts(5120, 33)
    assert get.calls[1] == (PEPY_SOLVOR, {"X-API-Key": "test-key"})


def test_pypi_without_api_key_fails(monkeypatch):
    monkeypatch.delenv("PEPY_API_KEY", raising=False)
    with pytest.raises(FetchError, match="PEPY_API_KEY"):
        fetch_pypi("solvor", TODAY, fake_get({PYPISTATS_SOLVOR: {"data": []}}))


def test_crates_adds_extra_downloads_inside_the_window():
    get = fake_get(
        {
            "https://crates.io/api/v1/crates/gwp": {"crate": {"name": "gwp", "downloads": 1581, "recent_downloads": 410}},
            "https://crates.io/api/v1/crates/gwp/downloads": {
                "version_downloads": [
                    {"version": 2242023, "downloads": 4, "date": "2026-09-08"},
                    {"version": 2242023, "downloads": 2, "date": "2026-09-09"},
                    {"version": 2242023, "downloads": 5, "date": "2026-10-08"},
                    {"version": 2242023, "downloads": 9, "date": "2026-10-09"},
                ],
                "meta": {
                    "extra_downloads": [
                        {"date": "2026-09-01", "downloads": 8},
                        {"date": "2026-09-20", "downloads": 1},
                    ]
                },
            },
        }
    )
    assert fetch_crates("gwp", TODAY, get) == Counts(1581, 8)


def test_npm_sums_yearly_windows_from_creation_date():
    get = fake_get(
        {
            "https://registry.npmjs.org/@grafeo-db/js": {"name": "@grafeo-db/js", "time": {"created": "2024-03-01T10:57:51.698Z"}},
            "https://api.npmjs.org/downloads/point/2024-03-01:2025-02-28/@grafeo-db/js": {"downloads": 100},
            "https://api.npmjs.org/downloads/point/2025-03-01:2026-02-28/@grafeo-db/js": {"downloads": 200},
            "https://api.npmjs.org/downloads/point/2026-03-01:2026-10-09/@grafeo-db/js": {"downloads": 300},
            "https://api.npmjs.org/downloads/point/last-month/@grafeo-db/js": {
                "downloads": 16,
                "start": "2026-09-08",
                "end": "2026-10-07",
                "package": "@grafeo-db/js",
            },
        }
    )
    assert fetch_npm("@grafeo-db/js", TODAY, get) == Counts(600, 16)


def test_npm_package_created_today_still_counts_today():
    get = fake_get(
        {
            "https://registry.npmjs.org/gwp-js": {"time": {"created": "2026-10-09T08:00:00.000Z"}},
            "https://api.npmjs.org/downloads/point/2026-10-09:2026-10-09/gwp-js": {"downloads": 0},
            "https://api.npmjs.org/downloads/point/last-month/gwp-js": {"downloads": 0},
        }
    )
    assert fetch_npm("gwp-js", TODAY, get) == Counts(0, 0)


def test_nuget_matches_package_id_case_insensitively():
    get = fake_get(
        {
            "https://azuresearch-usnc.nuget.org/query?q=packageid:Grafeo&prerelease=true": {
                "totalHits": 1,
                "data": [{"id": "Grafeo", "version": "0.5.44", "totalDownloads": 2776}],
            }
        }
    )
    assert fetch_nuget("Grafeo", TODAY, get) == Counts(2776, None)


def test_nuget_unknown_package_fails():
    get = fake_get({"https://azuresearch-usnc.nuget.org/query?q=packageid:Nope&prerelease=true": {"totalHits": 0, "data": []}})
    with pytest.raises(FetchError, match="Nope"):
        fetch_nuget("Nope", TODAY, get)


def test_docker_reads_pull_count():
    get = fake_get(
        {
            "https://hub.docker.com/v2/repositories/grafeo/grafeo-server/": {
                "namespace": "grafeo",
                "name": "grafeo-server",
                "pull_count": 8038,
            }
        }
    )
    assert fetch_docker("grafeo/grafeo-server", TODAY, get) == Counts(8038, None)


RELEASES = "https://api.github.com/repos/GrafeoDB/grafeo/releases?per_page=100&page={}"


def release(*assets):
    return {"tag_name": "v0.5.44", "assets": [{"name": n, "download_count": c} for n, c in assets]}


def test_github_counts_release_archives_not_checksums(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    get = fake_get(
        {
            RELEASES.format(1): [
                release(("grafeo-v0.5.44-x86_64-unknown-linux-gnu.tar.gz", 40), ("checksums.txt", 30)),
                release(("grafeo-v0.5.43-x86_64-pc-windows-msvc.zip", 2), ("grafeo.tar.gz.sha256", 9), ("grafeo.sig", 4)),
            ]
        }
    )
    assert fetch_github("GrafeoDB/grafeo", TODAY, get) == Counts(42, None)
    assert "Authorization" not in get.calls[0][1]


def test_github_follows_release_pages_and_sends_the_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghs_test")
    full_page = [release(("grafeo.tar.gz", 1))] * 100
    get = fake_get({RELEASES.format(1): full_page, RELEASES.format(2): [release(("grafeo.zip", 5))]})
    assert fetch_github("GrafeoDB/grafeo", TODAY, get) == Counts(105, None)
    assert [url for url, _ in get.calls] == [RELEASES.format(1), RELEASES.format(2)]
    assert get.calls[0][1]["Authorization"] == "Bearer ghs_test"


def test_pubdev_has_only_a_30_day_number():
    get = fake_get(
        {"https://pub.dev/api/packages/grafeo/score": {"grantedPoints": 160, "likeCount": 1, "downloadCount30Days": 408}}
    )
    assert fetch_pubdev("grafeo", TODAY, get) == Counts(None, 408)


def http_error(code, headers=None):
    return urllib.error.HTTPError("https://example.test", code, "error", headers or {}, None)


def scripted_opener(*outcomes):
    """An opener that raises or returns the given outcomes in order."""
    remaining = list(outcomes)

    def opener(request, timeout):
        outcome = remaining.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return io.BytesIO(outcome)

    return opener


def test_conda_reads_the_all_time_total():
    get = fake_get({"https://api.anaconda.org/package/conda-forge/solvor": {"name": "solvor", "ndownloads": 3787}})
    assert fetch_conda("solvor", TODAY, get) == Counts(3787, None)


def test_jsr_sums_both_kinds_inside_the_window():
    get = fake_get(
        {
            "https://api.jsr.io/scopes/kosmeo/packages/view/downloads": {
                "total": [
                    {"timeBucket": "2026-09-08T00:00:00Z", "kind": "jsr_meta", "count": 7},  # before the window
                    {"timeBucket": "2026-09-09T00:00:00Z", "kind": "npm_tarball", "count": 3},
                    {"timeBucket": "2026-09-09T00:00:00Z", "kind": "jsr_meta", "count": 2},
                    {"timeBucket": "2026-10-08T00:00:00Z", "kind": "jsr_meta", "count": 10},
                    {"timeBucket": "2026-10-09T00:00:00Z", "kind": "jsr_meta", "count": 50},  # today, partial
                ],
                "recentVersions": [],
            }
        }
    )
    assert fetch_jsr("@kosmeo/view", TODAY, get) == Counts(None, 15)


def test_get_json_returns_parsed_body():
    assert get_json("https://example.test", opener=scripted_opener(b'{"a": 1}'), sleep=lambda s: None) == {"a": 1}


def test_get_json_retries_once_after_a_short_pause():
    pauses = []
    opener = scripted_opener(urllib.error.URLError("reset"), b'{"ok": true}')
    assert get_json("https://example.test", opener=opener, sleep=pauses.append) == {"ok": True}
    assert pauses == [5.0]


def test_get_json_waits_as_long_as_a_429_asks():
    pauses = []
    opener = scripted_opener(http_error(429, {"X-Rate-Limit-Retry-After-Seconds": "12"}), b"{}")
    get_json("https://example.test", opener=opener, sleep=pauses.append)
    assert pauses == [12.0]


def test_get_json_answers_a_404_as_not_published_without_a_retry():
    pauses = []
    with pytest.raises(NotPublished):
        get_json("https://example.test", opener=scripted_opener(http_error(404, {})), sleep=pauses.append)
    assert pauses == []


def test_get_json_caps_a_429_wait_at_60_seconds():
    pauses = []
    opener = scripted_opener(http_error(429, {"Retry-After": "600"}), b"{}")
    get_json("https://example.test", opener=opener, sleep=pauses.append)
    assert pauses == [60.0]


def test_get_json_retries_a_dropped_connection():
    # urllib only wraps errors from sending the request; a dropped response arrives unwrapped.
    pauses = []
    opener = scripted_opener(http.client.RemoteDisconnected("Remote end closed connection"), b'{"ok": true}')
    assert get_json("https://example.test", opener=opener, sleep=pauses.append) == {"ok": True}
    assert pauses == [5.0]


def test_get_json_turns_a_truncated_body_into_a_fetch_error():
    opener = scripted_opener(http.client.IncompleteRead(b"{"), http.client.IncompleteRead(b"{"))
    with pytest.raises(FetchError):
        get_json("https://example.test", opener=opener, sleep=lambda s: None)


def test_get_json_gives_up_after_the_retry():
    opener = scripted_opener(http_error(500), http_error(500))
    with pytest.raises(FetchError, match="500"):
        get_json("https://example.test", opener=opener, sleep=lambda s: None)


def test_get_json_treats_invalid_json_as_a_failure():
    opener = scripted_opener(b"<html>", b"<html>")
    with pytest.raises(FetchError):
        get_json("https://example.test", opener=opener, sleep=lambda s: None)


def test_get_json_sends_a_user_agent():
    seen = []

    def opener(request, timeout):
        seen.append(request.get_header("User-agent"))
        return io.BytesIO(b"{}")

    get_json("https://example.test", opener=opener, sleep=lambda s: None)
    assert seen[0].startswith("StevenBtw-profile-downloads")
