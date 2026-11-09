"""Small HTTP client with retries, backoff and a polite pause between requests."""

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request

logger = logging.getLogger(__name__)

USER_AGENT = "spain-grid-pulse/1.0 (+https://github.com/jonathantorresdata/spain-grid-pulse)"
RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    """The API did not return usable data after every retry."""


def get_json(url: str, params: dict, retries: int = 4, backoff: float = 2.0, pause: float = 0.5) -> dict:
    """GET a JSON document, retrying on network errors, rate limits and server errors.

    REE answers some temporary failures with HTTP 400 and an "errors" body
    ("data not available at this moment"), so that case is retried too.
    """
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(full_url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})

    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.load(response)
            time.sleep(pause)
            return payload
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            retryable = error.code in RETRY_STATUS or (error.code == 400 and "disponibles" in body)
            reason = f"HTTP {error.code}: {body[:200]}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            retryable, reason = True, str(error)

        if not retryable or attempt == retries:
            raise FetchError(f"{full_url} failed after {attempt} attempt(s): {reason}")
        wait = backoff ** attempt
        logger.warning("Attempt %d failed (%s); retrying in %.0fs", attempt, reason[:80], wait)
        time.sleep(wait)

    raise FetchError(full_url)  # unreachable, keeps type checkers happy
