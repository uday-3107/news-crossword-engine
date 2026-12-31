"""Fetch one day's news from the Guardian. Usage: python fetch_news.py 2026-12-17"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

SECTIONS = {
    "sports": ["sport", "football"],
    "entertainment": ["film", "music", "culture", "tv-and-radio"],
    "current_affairs": ["politics", "business", "technology", "world"],
}
PER_SECTION = 8


def api_key():
    if os.getenv("GUARDIAN_API_KEY"):
        return os.environ["GUARDIAN_API_KEY"]
    env = Path(".env")
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GUARDIAN_API_KEY" and value.strip():
                return value.strip().strip("\"'")
    sys.exit("Add GUARDIAN_API_KEY=... to a .env file in this folder")


def fetch_section(section, day, key):
    query = urllib.parse.urlencode({
        "section": section, "from-date": day, "to-date": day,
        "page-size": PER_SECTION, "order-by": "relevance",
        "show-fields": "bodyText,trailText", "type": "article", "api-key": key,
    })
    url = f"https://content.guardianapis.com/search?{query}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp)["response"]["results"]


def fetch_day(day):
    date.fromisoformat(day)  # fail early on a bad date
    cache = Path("data") / f"news_{day}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))

    key, articles, seen = api_key(), [], set()
    for topic, sections in SECTIONS.items():
        for section in sections:
            for item in fetch_section(section, day, key):
                body = item.get("fields", {}).get("bodyText", "")
                # published_date in the puzzle must equal news_date
                if item["webPublicationDate"][:10] != day or len(body) < 500 or item["webUrl"] in seen:
                    continue
                seen.add(item["webUrl"])
                articles.append({
                    "topic": topic,
                    "title": item["webTitle"],
                    "url": item["webUrl"],
                    "published_date": day,
                    "summary": item["fields"].get("trailText", ""),
                    "body": body,
                })
            time.sleep(1.1)  # stay under the free-key rate limit

    if not articles:
        sys.exit(f"No articles found for {day}")
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(articles, ensure_ascii=False, indent=1), encoding="utf-8")
    return articles


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python fetch_news.py YYYY-MM-DD")
    found = fetch_day(sys.argv[1])
    for topic in SECTIONS:
        print(topic, sum(a["topic"] == topic for a in found))
