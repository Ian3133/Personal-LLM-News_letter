'''
This is my blackbox of helper functions 

it has some functions and such not currently in but they are there for when i come back to them.
'''


import re
from typing import Dict, List, Optional

# playing with the keywords here for getting the most from the AI call need a better method of creating them some sort of gooogle API synonym 
# could be an interesting way to strech any interest into many subcalls for things very close to it. but then again how to sort word with many meanings 
CATEGORY_KEYWORDS = {
    "ai": [
        r"\bartificial intelligence\b",
        r"\bai\b",
        r"\bmachine learning\b",
        r"\bdeep learning\b",
        r"\bneural network\b",
        r"\bgenerative ai\b",
        r"\blarge language model\b",
        r"\bllm\b",
        r"\bchatgpt\b",
        r"\bgpt[- ]?\d+\b",
        r"\bopenai\b",
        r"\bgoogle deepmind\b",
        r"\bmeta ai\b",
        r"\bmicrosoft ai\b",
    ],
    "sports": [
        r"\bsport\b", r"\bsports\b", r"\bmatch\b", r"\bgame\b",
        r"\bseason\b", r"\btournament\b", r"\bchampionship\b"
    ],
    "baseball": [
        r"\bbaseball\b", r"\bmlb\b", r"\byankees\b", r"\bnew york yankees\b",
        r"\bhome run\b", r"\bpitcher\b"
    ],
}

# will return back to this later this was when i was trying to do local news of a specifc area curently not usinng at the moment
POLICY_KEYWORDS = [
    r"\blaw\b", r"\bbill\b", r"\blegislation\b", r"\bcity council\b", r"\bmayor\b",
    r"\bgovernor\b", r"\bstate senate\b", r"\bassembly\b",
    r"\bpolicy\b", r"\btax\b", r"\bhousing\b", r"\bzoning\b", r"\bcourt\b",
    r"\btrial\b", r"\bjudge\b", r"\bverdict\b",
    r"\bcrime\b", r"\bpolice\b", r"\bsafety\b",
    r"\bbudget\b", r"\bspending\b", r"\binfrastructure\b",
    r"\belection\b", r"\bvote\b", r"\bvoter\b", r"\bcampaign\b",
    r"\bordinance\b"
]

# differnt way to saying newyork if it was "local news" location -- not a scalable method 
CITY_ALIASES = {
    "new york": ["new york", "nyc", "manhattan", "brooklyn", "queens", "bronx", "staten island"],
}


def _normalize_text(s: Optional[str]) -> str:
    """ Normalize a string by converting it to lowercase and returning an empty string if None
    """

    return (s or "").lower()


def _match_keywords(text: str, keywords: List[str]) -> bool:
    
    """ Returns True if any of the keywords match the given text
    """
    for pat in keywords:
        if re.search(pat, text, flags=re.IGNORECASE):
            return True
    return False


def article_text(article: Dict) -> str:
    """ 
    Return a single string containing the text of the article, by combining the title, description, and content. # all also in lower 
    """
    return " ".join(filter(None, [article.get("title", ""), article.get("description", ""), article.get("content", "")])).lower()


def matches_interest(article: Dict, interest: str) -> bool:
    """
    this improved interest matching:
    - woring with the subgroups of sports ---> baseball ---> boston red sox --- not in full use yet
    """
    txt = article_text(article)
    if ":" in interest:
        category, sub = interest.split(":", 1)
        category = category.strip().lower()
        sub = sub.strip().lower()

        # if category has keyword list and that matches
        if category in CATEGORY_KEYWORDS and _match_keywords(txt, CATEGORY_KEYWORDS[category]):
            return True
        
        # otherwise if the subterm appears as a whole word it will accept
        return re.search(r"\b" + re.escape(sub) + r"\b", txt, flags=re.IGNORECASE) is not None

    token = interest.strip().lower()
    if token in CATEGORY_KEYWORDS:
        return _match_keywords(txt, CATEGORY_KEYWORDS[token])
    
    return re.search(r"\b" + re.escape(token) + r"\b", txt, flags=re.IGNORECASE) is not None


def filter_articles_by_interest(articles: List[Dict], interest: str) -> List[Dict]:
    '''Filter articles by interest...
    '''
    return [a for a in articles if matches_interest(a, interest)]


def format_headline_line(article: Dict) -> str:
    """Format a headline line from an article dict: title, and optionally, source."""
    title = (article.get("title") or "").strip()
    source = (article.get("source", {}) or {}).get("name", "")
    line = f"{title} — {source}" if source else title
    if len(line) > 140: # setting the base size and then sorting it. could change to rewriteing it instead of cutting it off
        return line[:137] + "..."
    return line


def get_city_aliases(city: str) -> List[str]:
    """ Return a list of alias strings for the given city name.
    """
    if not city:
        return []
    
    key = city.split(",")[0].strip().lower()
    return CITY_ALIASES.get(key, [key])


def is_local_article(article: Dict, city: str) -> bool:
    """
    Check if an article appears related to city via the website somtnig like: in title/description/content/url/source
    """
    # set to case instenitive

    if not city:
        return False
    aliases = get_city_aliases(city) 
    text = " ".join([
        _normalize_text(article.get("title")),
        _normalize_text(article.get("description")),
        _normalize_text(article.get("content")),
        _normalize_text(article.get("url")),
        _normalize_text((article.get("source") or {}).get("name")),
    ])
    
    for a in aliases:
        if re.search(r"\b" + re.escape(a) + r"\b", text, flags=re.IGNORECASE):
            return True
    return False


def matches_local_policy(article: Dict) -> bool:
    """Return True if article discusses local policy /laws / government ect ... 
    """
    text = article_text(article)
    return _match_keywords(text, POLICY_KEYWORDS)
