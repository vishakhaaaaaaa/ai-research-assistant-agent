"""Offline stand-ins for the network tools.

ONLY used when AGENT_MOCK=1 (demos / tests without internet). The data below is
invented placeholder text, not real search output. Real runs never touch this.
"""


def web_search(query):
    return {
        "success": True,
        "query": query,
        "results": [
            {"title": f"[MOCK] Overview of {query}",
             "url": "https://example.com/overview",
             "snippet": f"Mock snippet: a short overview about {query}."},
            {"title": f"[MOCK] {query} - key facts",
             "url": "https://example.com/facts",
             "snippet": f"Mock snippet: key facts and recent developments in {query}."},
        ],
    }


def fetch_url(url):
    return {"success": True, "url": url,
            "text": "[MOCK PAGE] Placeholder page text used for offline demos."}


def wikipedia_summary(topic):
    return {
        "success": True,
        "topic": topic,
        "results": [{"title": f"[MOCK] {topic} (Wikipedia)",
                     "url": "https://en.wikipedia.org/wiki/Mock",
                     "snippet": f"Mock encyclopedia summary of {topic}."}],
    }
