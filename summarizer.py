import logging
from typing import List, Dict, Optional
from keys import OPENAI_API_KEY

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# OpenAI client 
try:
    from openai import OpenAI  # turn out i just need to update openai to more recent to get this working
    client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
except Exception as exc:
    logger.warning("OpenAI client not available: %s", exc)
    client = None


def _llm_classify_is_ai(article: Dict) -> bool:
    """ Return True if LLM judges article to be AI/ML related -- binary yes/no pass
    """
    if client is None:
        return False
    text = " ".join(filter(None, [article.get("title", ""), article.get("description", "")]))
    if not text.strip():
        return False
    prompt = (
        "You are a strict classifier. Answer only 'YES' or 'NO'.\n"
        "Question: Is the following news article primarily about developments in artificial intelligence or machine learning?\n\n"
        f"Article:\n{text}\n\nAnswer:"
    )
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": "You are a strict yes/no classifier."},
                      {"role": "user", "content": prompt}],
            max_tokens=6,
            temperature=0.0,
        )
        out = resp.choices[0].message.content.strip().lower()
        return out.startswith("yes")
    except Exception as exc:
        logger.exception("LLM classification failed: %s", exc)
        return False

def _llm_classify_is_sports(article: Dict) -> bool:
    """
    LLM-based cutter --> returns True if the article is primarily about sports else no/False.

    """

    if client is None:
        return False

    text = " ".join(filter(None, [article.get("title", ""), article.get("description", "")]))
    if not text.strip():
        return False

    prompt = (
        "You are a strict topic classifier. Answer only 'YES' or 'NO'.\n\n" 
        "Question: Is the following news article primarily about sports (including baseball, NFL, NBA, soccer, tennis, college sports, etc.)?\n\n"
        f"Article:\n{text}\n\nAnswer:"
    )

    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a strict yes/no classifier."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=6, # need to absolutely play with this more and experment #####-----BIGNOTE TO SELF HERE ------#####
            temperature=0.0, 
        )
        out = resp.choices[0].message.content.strip().lower()
        return out.startswith("yes")
    except Exception as exc:
        logger.exception("LLM sports classification failed: %s", exc)
        return False


def summarize_top_stories_three_paragraphs(articles: List[Dict], max_tokens: int = 600) -> str:
    """
    Given a list of articles, generate a 3-paragraph summary of the top stories for
    the opening of a weekly newsletter 
    """

    if not articles:
        return ""
    parts = []
    for a in articles[:5]:
        parts.append(f"Title: {a.get('title','')}\nSummary: {a.get('description','')}\nSource: {a.get('source',{}).get('name','')}\nURL: {a.get('url','')}\n")
    prompt = (
        "You are a concise weekly news editor.  Using the snippets below, write exactly three short paragraphs "
        "for the opening of a weekly newsletter:\n"
        "1) Paragraph 1: Describe the most important/top story and why it matters (2-4 short sentences).\n"
        "2) Paragraph 2: Summarize the other notable top stories this week (2-3 sentences total).\n"
        "3) Paragraph 3: Offer brief implications or 'what to watch' (1-2 sentences).\n\n"
        + "\n\n".join(parts)
    )

    if client is None:
        concat = " ".join([(a.get("description") or a.get("title","")) for a in articles[:5]])
        n = len(concat)
        if n == 0:
            return ""
        part_len = max(200, n // 3)
        p1 = concat[:part_len].strip()
        p2 = concat[part_len:part_len * 2].strip()
        p3 = concat[part_len * 2:part_len * 3].strip()
        return f"{p1}\n\n{p2}\n\n{p3}".strip()
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful news editor producing short newsletter paragraphs."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.0, # again here more time to play around with vars. can likely keep temp for title low then higher for their content
                            )

        text = resp.choices[0].message.content.strip()
        parts_out = [p.strip() for p in text.split("\n\n") if p.strip()]
        if len(parts_out) >= 3:
            return "\n\n".join(parts_out[:3])
        if parts_out:
            return "\n\n".join(parts_out)
        return ""
    except Exception as exc:
        logger.exception("LLM summarize_top_stories failed: %s", exc)
        concat = " ".join([(a.get("description") or a.get("title","")) for a in articles[:5]])
        n = len(concat)
        if n == 0:
            return ""
        part_len = max(200, n // 3)
        p1 = concat[:part_len].strip()
        p2 = concat[part_len:part_len * 2].strip()
        p3 = concat[part_len * 2:part_len * 3].strip()
        return f"{p1}\n\n{p2}\n\n{p3}".strip()


def summarize_articles_short(articles: List[Dict], user_interests: List[str], user_exclude: List[str], max_sentences: int = 3) -> str:
    """
    Given a list of articles, generate a 2-3 sentence summary combining the provided snippets
    this will return: a string summary
    """

    if not articles:
        return ""
    snippet = " ".join([(a.get("title") or "") + ". " + (a.get("description") or "") for a in articles[:6]])
    prompt = (
        "You are a concise newsletter writer. Combine the following snippets into 2-3 short sentences "
        f"focusing on: {', '.join(user_interests)} and excluding: {', '.join(user_exclude)}.\n\n{snippet}"
    )


    if client is None:
        return (snippet[:800] + "...") if len(snippet) > 800 else snippet
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": "You are a helpful newsletter summarizer."},
                      {"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.0,
        )

        
        out = resp.choices[0].message.content.strip()
        sentences = [s.strip() for s in out.split(".") if s.strip()]
        if len(sentences) <= max_sentences:
            return out
        return ". ".join(sentences[:max_sentences]).strip() + "."
    except Exception as exc:
        logger.exception("summarize_articles_short LLM failed: %s", exc)
        return (snippet[:800] + "...") if len(snippet) > 800 else snippet
