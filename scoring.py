"""
Compute a semi ramdom score method of (popularity + recency) -- trying to balance out the pop if more recent with its lesser amout of views
likly not linear but so a x/7 is not correct but just playing with it
"""

from datetime import datetime
from typing import Dict
from keys import POPULARITY_WEIGHT, RECENCY_WEIGHT

from datetime import datetime, timezone

def compute_recency_score(published_dt: datetime, now: datetime) -> float:
    # make both tz-aware in UTC if needed
    """
    Calcs a recency score based on the given published datetime and current datetime 0.0 - 1.0 range
    (0.0 and 1.0 are the limits here)
    """
    
    if published_dt.tzinfo is None:
        published_dt = published_dt.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    delta = now - published_dt
    days = delta.total_seconds() / 86400.0
    from keys import DAYS_BACK
    if days < 0:
        return 1.0
    if days >= DAYS_BACK:
        return 0.0
    return max(0.0, 1.0 - (days / DAYS_BACK))



def compute_popularity_score(article: Dict) -> float:
    """
    The "Ian popularity score".  NewsAPI does not return shares popularty scores for free. -- ( can use if i decided to pay for something ) 
    pretty much how we sort it works as the following:
      - longer description/title -> smaller-ish boost
      - prefer articles from larger outlets
      - try to treat multiple appearances as handled by clustering
    This is a placeholder mostly will need to play with later
    """
    source = article.get("source", {}).get("name", "").lower()
    title = article.get("title") or ""
    description = article.get("description") or ""
    score = 0.0
    # semi heuristic: well-known sources get a boost this is arbitary naming of papers and such
    big_sources = ["cnn", "bbc", "nytimes", "the wall street journal", "washington post", "reuters", "ap"]
    if any(s in source for s in big_sources):
        score += 0.6
    # juding by length 
    length = len(title) + len(description)
    if length > 200:
        score += 0.2
    elif length > 80:
        score += 0.1
    # small random-ish breaker based on title
    score += (abs(hash(title)) % 10) / 100.0
    # clamp
    return min(1.0, score)


def combined_score(article: Dict, now: datetime):
    """
    Combines the scores --> Combined score = pop_weight * pop + recent_weight * recency
    Higher = better
    again will fix later quick jerryrig system here
    """
    pop = compute_popularity_score(article)
    rec = compute_recency_score(article.get("_published_dt", now), now)
    return POPULARITY_WEIGHT * pop + RECENCY_WEIGHT * rec
