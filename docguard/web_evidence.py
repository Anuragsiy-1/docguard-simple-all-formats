"""Privacy-aware public-web evidence lookup for unsealed-document review."""
from __future__ import annotations

import html
import re
from urllib.parse import quote_plus
from urllib.request import Request, urlopen


def make_query(text: str) -> str:
    """Create a short public-search query without sending the document itself."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    # A compact snippet can find public notices/certificates but avoids sending
    # a complete document or an OCR dump to the search provider.
    return cleaned[:180]


def public_web_lookup(text: str, limit: int = 5) -> dict[str, object]:
    """Search public web results for a short user-approved text snippet.

    Search presence does not prove a document is authentic. Results are merely
    links a reviewer may inspect independently.
    """
    query = make_query(text)
    if len(query) < 12:
        return {"performed": False, "reason": "Not enough readable text was available to create a safe search query.", "query": query, "results": []}
    request = Request("https://html.duckduckgo.com/html/?q=" + quote_plus(query), headers={"User-Agent": "DocGuardResearchPrototype/0.1"})
    try:
        with urlopen(request, timeout=8) as response:
            page = response.read().decode("utf-8", errors="ignore")
        matches = re.findall(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, flags=re.S)
        results = []
        for url, title in matches[:limit]:
            clean_title = re.sub(r"<[^>]+>", "", html.unescape(title)).strip()
            results.append({"title": clean_title or "Untitled result", "url": html.unescape(url)})
        return {"performed": True, "query": query, "results": results, "reason": "Public web results are leads for human review, not authenticity proof."}
    except Exception as error:
        return {"performed": False, "query": query, "results": [], "reason": f"Public lookup was unavailable: {error}"}
