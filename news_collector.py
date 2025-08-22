import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
import requests
from keys import NEWSAPI_KEY, DAYS_BACK

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def _iso_week_range():
    """
    Return a tuple of two ISO-strings reping the start and
    end of the week
    example: ("2022-01-25T00:00:00+00:00", 
    "2022-02-02T00:00:00+00:00")
    """

    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=DAYS_BACK)).isoformat()
    end = now.isoformat()
    return start, end


def fetch_top_headlines_week(country: str = "us", page_size: int = 30) -> List[Dict[str, Any]]:
    """
    Fetch the top news headlines for the given country 
    """
    if not NEWSAPI_KEY: # checking here 
        logger.error("NewsAPI key not set.")
        return []

    url = "https://newsapi.org/v2/top-headlines"
    params = {"apiKey": NEWSAPI_KEY, "pageSize": page_size, "country": country, "language": "en"} # i know i say global then use a contry but will play with later 
    try:
        r = requests.get(url, params=params, timeout=12)
        r.raise_for_status()
        payload = r.json()
        articles = payload.get("articles", []) or []
    except Exception as exc:
        logger.exception("Error fetching top-headlines: %s", exc)
        return []

    # keep only last "DAYS_BACK" days
    start_iso, _ = _iso_week_range()
    filtered = []
    for a in articles:
        published = a.get("publishedAt")
        try:
            if not published:
                continue
            published_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
            if published_dt.isoformat() >= start_iso:
                a["_published_dt"] = published_dt
                filtered.append(a)
        except Exception:
            continue
    logger.info("Top-headlines after date filter: %d", len(filtered))
    return filtered


def fetch_everything_for_query_week(query: str, page_size: int = 50, sort_by: str = "popularity") -> List[Dict[str, Any]]:
    """
    Fetch all articles matching a given query string published within the last 7 days

    """
    if not NEWSAPI_KEY:
        logger.error("NewsAPI key not set.")
        return []
    url = "https://newsapi.org/v2/everything"
    from_iso, to_iso = _iso_week_range()
    params = {
        "apiKey": NEWSAPI_KEY,
        "q": query,
        "language": "en",
        "pageSize": page_size,
        "sortBy": sort_by,
        "from": from_iso,
        "to": to_iso,
    }
    
    try:
        r = requests.get(url, params=params, timeout=12)
        r.raise_for_status()
        payload = r.json()
        articles = payload.get("articles", []) or []
        for a in articles:
            try:
                if a.get("publishedAt"):
                    a["_published_dt"] = datetime.fromisoformat(a["publishedAt"].replace("Z", "+00:00"))
            except Exception:
                pass
        logger.info("Fetched %d for query.", len(articles))
        return articles
    except Exception as exc:
        logger.exception("Error fetching everything for query: %s", exc)
        return []
