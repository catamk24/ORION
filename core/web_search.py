from datetime import datetime, timedelta, timezone
from ddgs import DDGS
from ddgs.exceptions import DDGSException

def search_web(query, max_results=5):
    query = query.strip()
 

    if not query:
        return []

    try:
        results = DDGS(timeout=10).text(
            query,
            region="ro-ro",
            max_results=max_results,
        )

        cleaned_results = []

        query_words = {
            word.lower()
            for word in query.split()
            if len(word) >= 4
        }

        for result in results:
            title = result.get("title", "").strip()
            url = result.get("href", "").strip()
            snippet = result.get("body", "").strip()

            if title and url.startswith(("http://", "https://")):
                cleaned_results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                    "published": result.get("date") or "",
                    "source": result.get("source") or "",
                })

        return cleaned_results

    except DDGSException:
        raise


def search_news(query, max_results=5):
    query = query.strip()

    if not query:
        return []

    try:
        results = DDGS(timeout=10).news(
            query,
            region="ro-ro",
            max_results=max_results,
        )

        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=7)
        cleaned_results = []

        query_words = {
            word.lower()
            for word in query.split()
            if len(word) >= 4
}
        for result in results:
            title = (result.get("title") or "").strip()
            url = (result.get("url") or "").strip()
            snippet = (result.get("body") or "").strip()
            published = result.get("date") or ""
            

            if not title or not url.startswith(("http://", "https://")):
                continue

            if not published:
                continue

            try:
                published_date = datetime.fromisoformat(
                    published.replace("Z", "+00:00")
                )

                if published_date.tzinfo is None:
                    published_date = published_date.replace(
                        tzinfo=timezone.utc
                    )
                else:
                    published_date = published_date.astimezone(
                        timezone.utc
                    )

            except (ValueError, TypeError):
                continue

            if published_date < cutoff or published_date > now:
                continue

            article_text = f"{title} {snippet}".lower()

            matching_words = sum(
                1 for word in query_words
                if word in article_text
            )

            if query_words and matching_words == 0:
                continue

            cleaned_results.append({
                "title": title,
                "url": url,
                "snippet": snippet,
                "published": published_date.date().isoformat(),
                "source": (result.get("source") or "").strip(),
            })

        cleaned_results.sort(
            key=lambda item: datetime.fromisoformat(
                item["published"].replace("Z", "+00:00")
            ),
            reverse=True,
        )

        return cleaned_results[:max_results]

    except DDGSException:
        raise