
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict
from keys import DAYS_BACK
from example_user import UserProfile 
from news_collector import fetch_top_headlines_week, fetch_everything_for_query_week
from summarizer import summarize_top_stories_three_paragraphs, summarize_articles_short
from scoring import combined_score
from helpers import format_headline_line
from build_newsletter import build_pdf

from helpers import format_headline_line, matches_interest
from summarizer import _llm_classify_is_sports, client


logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def dedupe_by_url_ordered(articles: List[Dict]) -> List[Dict]:
    """
    Returns the input list of articles
    """
    seen = set()
    out = []

    for a in articles:
        url = a.get("url")
        if url and url in seen:
            continue
        if url:
            seen.add(url)
        out.append(a)

    return out

def dedupe_by_url_ordered(articles: List[Dict]) -> List[Dict]:
    """Return articles keeping the input order but removing duplicates by URL

    """
    seen = set()
    out: List[Dict] = []

    for a in articles:
        url = a.get("url")
        if url and url in seen:
            continue
        if url:
            seen.add(url)
        out.append(a)

    return out


def run_weekly_three_section(profile: UserProfile, country: str = "us") -> str:
    """
    This boy does alot. It will produce a 3-section weekly newsletter and write PDF ( basic for now but will like to change to scale and change as news and 
    intrests change for now it will be: 
      -Top News (Global) - 3  paras (removing sport here if possible)
      -Baseball & Sports Highlights 
      lastly --> AI & ML Developments

    this guy will returns the filename of the generated PDF.
    """

    # small local helpers 1 
    def dedupe_by_url_ordered(articles):
        """
        Return articles after removing duplicates by URL

        """
        seen = set()
        out = []

        for a in articles:
            url = a.get("url")
            if url and url in seen:
                continue
            if url:
                seen.add(url)
            out.append(a)

        return out

    def select_top_global_articles(global_articles, merged_sorted, exclude_interests=("sports", "baseball"), top_n=5):
        """
        Prefer top articles from global_articles that are not sports/baseball (so no repeats)
        """
        chosen = []

        # here it pick from global_articles excluding sports
        for a in global_articles:
            if len(chosen) >= top_n:
                break
            try:
                if any(matches_interest(a, ex) for ex in exclude_interests):
                    continue
            except Exception:
                # if matching fails 
                pass
            chosen.append(a)

        #Now it fills from merged_sorted (again trying to leave out sports and baseball)
        if len(chosen) < top_n:
            for a in merged_sorted:
                if len(chosen) >= top_n:
                    break
                if a in chosen:
                    continue
                try:
                    if any(matches_interest(a, ex) for ex in exclude_interests):
                        continue
                except Exception:
                    pass
                chosen.append(a)

        # and this is my backup for adding sports if i didnt pull enough articles 
        if len(chosen) < top_n:
            for a in merged_sorted:
                if len(chosen) >= top_n:
                    break
                if a in chosen:
                    continue
                chosen.append(a)

        return chosen

    logger.info("Starting weekly run for %s", profile.full_name())

    # Here we fetch global snapshot of news
    global_articles = fetch_top_headlines_week(country=country, page_size=30)
    logger.info("Global top-headlines fetched: %d", len(global_articles))

    logger.info(
    "Global non-sports candidates: %d",
    len([a for a in global_articles if not matches_interest(a, 'sports') and not matches_interest(a, 'baseball')])
    )

    non_sports = [a for a in global_articles if not matches_interest(a, 'sports') and not matches_interest(a, 'baseball')]
    logger.debug("Sample non-sports titles (up to 5): %s", [a.get("title") for a in non_sports[:5]])

    # Now we fetch AI articles for the past week
    ai_query = "artificial intelligence OR machine learning OR generative AI OR GPT OR neural network OR LLM OR ChatGPT"
    ai_articles = fetch_everything_for_query_week(ai_query, page_size=50, sort_by="popularity")
    logger.info("AI articles fetched: %d", len(ai_articles))

    # here is the fetching of sports articels with a bias toward baseball 
    sports_query = (
        "(baseball OR MLB OR \"New York Yankees\" OR \"Yankees\" OR \"World Series\" OR \"home run\" OR pitcher) "
        "OR (sports OR tournament OR match OR championship OR NFL OR NBA OR soccer OR tennis OR \"college football\")"
    )
    sports_articles = fetch_everything_for_query_week(sports_query, page_size=60, sort_by="popularity")
    logger.info("Raw sports articles fetched: %d", len(sports_articles))


    # filters sports articles by keyword matching (helpers.matches_interest used) 
    sports_filtered = [
        a for a in sports_articles
        if matches_interest(a, "sports") or matches_interest(a, "baseball")
    ]
    logger.info("Sports keyword-filtered count: %d (from %d fetched)", len(sports_filtered), len(sports_articles))


    # 5) If too few sports hits back up is  LLM fallback classification on top candidates ( if client working)
    if len(sports_filtered) < 4 and client is not None:
        logger.info("Sports filter returned <4 items -> trying LLM fallback classification on top candidates.")
        candidate_pool = sorted(
            sports_articles,
            key=lambda x: x.get("_published_dt", x.get("publishedAt", "")),
            reverse=True
        )[:60]
    

        sports_candidates = []
        for cand in candidate_pool:
            if not (cand.get("title") or cand.get("description")):
                continue
            try:
                if _llm_classify_is_sports(cand):
                    sports_candidates.append(cand)
            except Exception as exc:
                logger.debug("LLM sports classification error: %s", exc)
                continue

        # merge candidates with keyword matches, keeping URL uniqieness
        urls = {a.get("url") for a in sports_filtered if a.get("url")}
        for c in sports_candidates:
            url = c.get("url")
            if url and url not in urls:
                sports_filtered.append(c)
                urls.add(url)

        logger.info("After LLM fallback sports count: %d", len(sports_filtered))

    # now merge priority os --> global first, then sports, then ai  could use a better method but works for now i did like the idea of 1 big paper at first so this 
    # is a bit of an extention of that
    merged = dedupe_by_url_ordered(global_articles + sports_filtered + ai_articles)

    now = datetime.now(timezone.utc)
    for a in merged:
        # keeps the  _published_dt exists if possible
        if "_published_dt" not in a and a.get("publishedAt"):
            try:
                a["_published_dt"] = datetime.fromisoformat(a["publishedAt"].replace("Z", "+00:00"))
            except Exception:
                pass

        # attachs a score
        try:
            a["_score"] = combined_score(a, now)
        except Exception as exc:
            logger.debug("combined_score error for article %s: %s", a.get("title"), exc)
            a["_score"] = 0

    merged_sorted = sorted(merged, key=lambda x: x.get("_score", 0), reverse=True)
    logger.info("Total merged articles after dedupe: %d", len(merged_sorted))


    # --- starting off the Summary for: TOP GLOBAL news ( still pretty mcuh us/uk though)  ---
    top_for_summary = select_top_global_articles(global_articles, merged_sorted, exclude_interests=("sports", "baseball"), top_n=5)
    logger.info("Top-for-summary chosen (titles): %s", [a.get("title") for a in top_for_summary])

    try:
        top_paragraphs = summarize_top_stories_three_paragraphs(top_for_summary)
    except Exception as exc:
        logger.exception("Top summarization failed: %s", exc)
        top_paragraphs = "\n\n".join([(a.get("description") or a.get("title", "")) for a in top_for_summary[:3]])

    # --- now time for SPORTS SECTION  ---
    sports_filtered_unique = dedupe_by_url_ordered(sports_filtered)
    for a in sports_filtered_unique:
        if "_score" not in a:
            try:
                a["_score"] = combined_score(a, now)
            except Exception:
                a["_score"] = 0
    sports_sorted = sorted(sports_filtered_unique, key=lambda x: x.get("_score", 0), reverse=True)

    sports_summary = ""
    sports_headlines = []
    if sports_sorted:
        try:
            sports_summary = summarize_articles_short(sports_sorted[:8], profile.interests, profile.exclude, max_sentences=4)
        except Exception as exc:
            logger.exception("Sports summarization failed: %s", exc)
            sports_summary = " ".join([(a.get("description") or a.get("title", "")) for a in sports_sorted[:4]])
        sports_headlines = [format_headline_line(a) for a in sports_sorted[:6]]
        logger.info("Sports section prepared with %d articles", len(sports_sorted))
    else:
        logger.info("No sports articles after filtering/fallback; sports section will be omitted.")

    # --- Andddd lastly the AI SECTION ---
    ai_unique = dedupe_by_url_ordered(ai_articles)
    for a in ai_unique:
        if "_score" not in a:
            try:
                a["_score"] = combined_score(a, now)
            except Exception:
                a["_score"] = 0
    ai_sorted = sorted(ai_unique, key=lambda x: x.get("_score", 0), reverse=True)

    ai_summary = ""
    ai_headlines = []
    if ai_sorted:
        try:
            ai_summary = summarize_articles_short(ai_sorted[:6], profile.interests, profile.exclude, max_sentences=4)
        except Exception as exc:
            logger.exception("AI summarization failed: %s", exc)
            ai_summary = " ".join([(a.get("description") or a.get("title", "")) for a in ai_sorted[:3]])
        ai_headlines = [format_headline_line(a) for a in ai_sorted[:5]]
        logger.info("AI section prepared with %d articles", len(ai_sorted))
    else:
        logger.info("No AI articles found; AI section will be omitted. ")

    # --- Now PDF time ---
    top_section = {
        "title": "Top News (Global)",
        "summary": top_paragraphs,
        "headlines": [format_headline_line(a) for a in top_for_summary[:3]],
    }

    sections = [top_section]
    if sports_summary:
        sections.append({
            "title": "Baseball & Sports Highlights",
            "summary": sports_summary,
            "headlines": sports_headlines
        })
    if ai_summary:
        sections.append({
            "title": "AI & ML Developments",
            "summary": ai_summary,
            "headlines": ai_headlines
        })


    week_end = datetime.now(timezone.utc).date()
    week_start = (datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)).date()
    filename = f"{profile.first_name.lower()}_{profile.last_name.lower()}_newsletter_{week_start}.pdf"

    try:
        build_pdf(profile.full_name(), str(week_start), str(week_end), sections, top_section, filename=filename)
        logger.info("Saved weekly newsletter to %s", filename)
    except Exception as exc:
        logger.exception("Failed to build PDF: %s", exc)

    return filename



if __name__ == "__main__":
    # This is the demo of a person who is interested in AI and Sports (leaving out local news for now)
    demo = UserProfile(
        first_name="John",
        last_name="Smith",
        location="New York, NY",
        interests=["ai", "sports"],  
        exclude=["pop culture"]
    )
    run_weekly_three_section(demo, country="us")

