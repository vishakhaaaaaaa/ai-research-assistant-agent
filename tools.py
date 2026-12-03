"""Tools the agent can call.

Every tool returns a plain dict: ``{"success": bool, ...}``. On failure the dict
carries ``error`` and ``retryable`` so the agent can decide between "retry the
same call" and "change strategy".

Set ``AGENT_MOCK=1`` to swap the network tools for deterministic offline stubs
(see mock_backend.py). This is only for demos/tests without internet.
"""

import ast
import ipaddress
import json
import operator
import os
import socket
import urllib.parse
import urllib.request
from html.parser import HTMLParser

HTTP_TIMEOUT = 10
MAX_PAGE_BYTES = 300_000
USER_AGENT = "StudyBuddyAgent/2.0 (student research project)"

# --------------------------------------------------------------------------
# Calculator (AST-based, never uses eval)
# --------------------------------------------------------------------------

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_calculate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left = _safe_calculate(node.left)
        right = _safe_calculate(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large.")

        result = _OPERATORS[type(node.op)](left, right)

        if isinstance(result, (int, float)) and abs(result) > 10**100:
            raise ValueError("Result is too large.")
        return result

    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_safe_calculate(node.operand))

    raise ValueError("Invalid or unsupported mathematical expression.")


def calculator(expression):
    """Evaluate an arithmetic expression safely."""
    try:
        expression = str(expression).strip()
        if not expression:
            raise ValueError("Expression is empty.")
        if len(expression) > 100:
            raise ValueError("Expression is too long.")

        tree = ast.parse(expression, mode="eval")
        result = _safe_calculate(tree.body)
        return {"success": True, "expression": expression, "result": result}

    except ZeroDivisionError:
        return {"success": False, "expression": expression,
                "error": "Division by zero.", "retryable": False}
    except Exception as error:  # invalid input is never retryable
        return {"success": False, "expression": expression,
                "error": str(error), "retryable": False}


# --------------------------------------------------------------------------
# Web search
# --------------------------------------------------------------------------

def web_search(query, max_results=5):
    """Search the web (DuckDuckGo). Network errors are marked retryable."""
    if os.getenv("AGENT_MOCK") == "1":
        import mock_backend
        return mock_backend.web_search(query)
    try:
        from ddgs import DDGS

        raw = DDGS(timeout=HTTP_TIMEOUT).text(query, max_results=max_results)
        results = [
            {"title": r.get("title"), "url": r.get("href"), "snippet": r.get("body")}
            for r in raw
        ]
        return {"success": True, "query": query, "results": results}
    except Exception as error:
        return {"success": False, "query": query, "error": str(error),
                "retryable": True}


# --------------------------------------------------------------------------
# Page reader
# --------------------------------------------------------------------------

class _TextExtractor(HTMLParser):
    _SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header"}

    def __init__(self):
        super().__init__()
        self.parts, self._skip_depth = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth and data.strip():
            self.parts.append(data.strip())


def _is_public_host(hostname):
    """SSRF guard: refuse localhost / private / link-local addresses."""
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast):
            return False
    return True


def fetch_url(url, max_chars=2000):
    """Download a public web page and return its readable text (truncated)."""
    if os.getenv("AGENT_MOCK") == "1":
        import mock_backend
        return mock_backend.fetch_url(url)

    parsed = urllib.parse.urlparse(str(url))
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return {"success": False, "url": url, "retryable": False,
                "error": "Only http/https URLs are allowed."}
    if not _is_public_host(parsed.hostname):
        return {"success": False, "url": url, "retryable": False,
                "error": "Refusing to fetch a non-public address."}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type and "text" not in content_type:
                return {"success": False, "url": url, "retryable": False,
                        "error": f"Unsupported content type: {content_type}"}
            body = response.read(MAX_PAGE_BYTES).decode("utf-8", errors="ignore")

        extractor = _TextExtractor()
        extractor.feed(body)
        text = " ".join(extractor.parts)
        if not text:
            return {"success": False, "url": url, "retryable": False,
                    "error": "Page had no readable text."}
        return {"success": True, "url": url, "text": text[:max_chars]}
    except Exception as error:
        return {"success": False, "url": url, "error": str(error),
                "retryable": True}


# --------------------------------------------------------------------------
# Wikipedia (fallback knowledge source)
# --------------------------------------------------------------------------

def _get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def wikipedia_summary(topic):
    """Return the Wikipedia summary of the best-matching page for ``topic``."""
    if os.getenv("AGENT_MOCK") == "1":
        import mock_backend
        return mock_backend.wikipedia_summary(topic)
    try:
        q = urllib.parse.quote(str(topic))
        found = _get_json(
            f"https://en.wikipedia.org/w/rest.php/v1/search/page?q={q}&limit=1"
        )
        pages = found.get("pages", [])
        if not pages:
            return {"success": False, "topic": topic, "retryable": False,
                    "error": "No Wikipedia page found."}
        key = urllib.parse.quote(pages[0]["key"])
        page = _get_json(f"https://en.wikipedia.org/api/rest_v1/page/summary/{key}")
        url = page.get("content_urls", {}).get("desktop", {}).get("page", "")
        return {
            "success": True,
            "topic": topic,
            "results": [{
                "title": page.get("title"),
                "url": url,
                "snippet": page.get("extract", ""),
            }],
        }
    except Exception as error:
        return {"success": False, "topic": topic, "error": str(error),
                "retryable": True}


# --------------------------------------------------------------------------
# Registry (the planner is only allowed to use tools listed here)
# --------------------------------------------------------------------------

TOOLS = {
    "calculator": {
        "fn": calculator,
        "args": ["expression"],
        "description": "Evaluate an arithmetic expression, e.g. '(15 + 25) * 2'.",
    },
    "web_search": {
        "fn": web_search,
        "args": ["query"],
        "description": "Search the web; returns titles, urls and snippets.",
    },
    "fetch_url": {
        "fn": fetch_url,
        "args": ["url"],
        "description": "Read the text of a public web page. Use '$top_url' to "
                       "read the best URL found by an earlier search step.",
    },
    "wikipedia_summary": {
        "fn": wikipedia_summary,
        "args": ["topic"],
        "description": "Get the Wikipedia summary for a topic (good fallback).",
    },
}


if __name__ == "__main__":
    print(calculator("10 + 20"))
    print(calculator("__import__('os')"))
