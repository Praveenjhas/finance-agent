from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime


NEWS_QUERIES = [
    "India personal finance income tax mutual fund SIP gold investment trending",
    "income tax ITR filing refund new tax regime personal finance India",
    "mutual funds SIP small cap large cap investment India personal finance",
    "gold silver prices investment sovereign gold bond ETF India",
    "fixed deposit bank interest rates RBI personal finance India",
    "credit card UPI banking loan EMI personal finance India",
    "insurance health term plan premium personal finance India",
    "stock market for beginners Nifty Sensex retail investors India",
]


@dataclass(frozen=True)
class Article:
    title: str
    source: str
    url: str
    published_at: str
    query: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _clean_title(title: str) -> str:
    title = html.unescape(title)
    title = re.sub(r"\s+", " ", title).strip()
    return title


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _source_from_item(item: ET.Element, fallback: str) -> str:
    source = item.find("source")
    if source is not None and source.text:
        return _clean_title(source.text)
    title = item.findtext("title", "")
    if " - " in title:
        return _clean_title(title.rsplit(" - ", 1)[-1])
    return fallback


def fetch_google_news_rss(query: str, lookback_hours: int) -> list[Article]:
    cutoff = datetime.now(UTC) - timedelta(hours=lookback_hours)
    rss_query = f"{query} when:{max(1, lookback_hours // 24)}d"
    encoded = urllib.parse.quote_plus(rss_query)
    url = f"https://news.google.com/rss/search?q={encoded}&hl=en-US&gl=US&ceid=US:en"

    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read()

    root = ET.fromstring(raw)
    articles: list[Article] = []
    for item in root.findall("./channel/item"):
        published = _parse_date(item.findtext("pubDate"))
        if published is None or published < cutoff:
            continue

        title = _clean_title(item.findtext("title", ""))
        link = item.findtext("link", "")
        source = _source_from_item(item, "Google News")
        if not title or not link:
            continue

        articles.append(
            Article(
                title=title,
                source=source,
                url=link,
                published_at=published.isoformat(),
                query=query,
            )
        )
    return articles


def collect_recent_finance_sources(lookback_hours: int = 72, max_articles: int = 80) -> list[dict[str, str]]:
    seen: set[str] = set()
    articles: list[Article] = []

    for query in NEWS_QUERIES:
        try:
            for article in fetch_google_news_rss(query, lookback_hours):
                key = re.sub(r"[^a-z0-9]+", " ", article.title.lower()).strip()
                if key in seen:
                    continue
                seen.add(key)
                articles.append(article)
        except Exception:
            continue

    articles.sort(key=lambda item: item.published_at, reverse=True)
    return [article.to_dict() for article in articles[:max_articles]]
