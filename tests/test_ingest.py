import io
import json
import urllib.error
from datetime import date

import pytest

from gridpulse import http
from gridpulse.ingest import Month, months_between, months_to_fetch, write_json


def test_month_boundaries_include_leap_day():
    feb = Month(2024, 2)
    assert feb.first_day == date(2024, 2, 1)
    assert feb.last_day == date(2024, 2, 29)
    assert Month(2025, 12).next() == Month(2026, 1)


def test_months_between_covers_partial_months():
    months = months_between(date(2025, 11, 20), date(2026, 2, 3))
    assert [m.key for m in months] == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_incremental_run_skips_complete_months_and_refreshes_recent(tmp_path):
    for key in ["2026-01", "2026-02", "2026-03"]:
        (tmp_path / f"{key}.json").write_text("{}")
    months = months_to_fetch(tmp_path, date(2026, 1, 1), date(2026, 4, 10))
    # January and February are complete and stored; March and April are always refreshed.
    assert [m.key for m in months] == ["2026-03", "2026-04"]


def test_first_run_fetches_everything(tmp_path):
    months = months_to_fetch(tmp_path, date(2025, 1, 1), date(2025, 6, 30))
    assert len(months) == 6


def test_write_json_is_atomic_and_leaves_no_temp_file(tmp_path):
    target = tmp_path / "prices" / "2026-01.json"
    write_json(target, {"value": 1})
    assert json.loads(target.read_text()) == {"value": 1}
    assert not list(tmp_path.rglob("*.tmp"))


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _http_error(code: int, body: str) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("url", code, "error", {}, io.BytesIO(body.encode()))


def test_get_json_retries_temporary_failures(monkeypatch):
    calls = []
    answers = [_http_error(503, "busy"), _http_error(400, '{"errors":[{"detail":"no est\\u00e1n disponibles"}]}'),
               FakeResponse(b'{"ok": true}')]

    def fake_urlopen(request, timeout):
        calls.append(request.full_url)
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    assert http.get_json("https://example.org", {"a": 1}) == {"ok": True}
    assert len(calls) == 3


def test_get_json_does_not_retry_client_errors(monkeypatch):
    def fake_urlopen(request, timeout):
        raise _http_error(404, "not found")

    monkeypatch.setattr(http.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    with pytest.raises(http.FetchError, match="after 1 attempt"):
        http.get_json("https://example.org", {})


def test_source_names_list_every_dataset_and_weather_point():
    from gridpulse.ingest import source_names

    names = source_names()
    assert names[:3] == ["prices", "generation", "demand"]
    assert "weather/sevilla" in names and len(names) == 7
