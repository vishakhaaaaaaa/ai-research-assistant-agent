import ast
import operator
import re
from urllib.parse import urlparse

from ddgs import DDGS


# Supported mathematical operations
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

# Keep obvious adult-content results out of a general-purpose research report.
_BLOCKED_TERMS = {
    "porn", "pornography", "xxx", "sex video", "adult tube", "nude",
    "redporn", "erotic"
}
_STOP_WORDS = {
    "the", "a", "an", "and", "or", "for", "to", "of", "in", "on",
    "with", "about", "find", "search", "research", "latest", "recent",
    "top", "best", "provide", "give", "make", "create", "explain",
    "summarize", "summary", "report", "short", "concise", "reliable",
    "sources", "source", "url", "urls", "business", "application",
    "applications", "trend", "trends", "information", "test", "recovery"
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
    try:
        if len(expression) > 100:
            raise ValueError("Expression is too long.")
        tree = ast.parse(expression, mode="eval")
        result = _safe_calculate(tree.body)
        return {"success": True, "expression": expression, "result": result}
    except Exception as error:
        return {"success": False, "expression": expression, "error": str(error)}


def _clean_search_query(query):
    """Remove demo/control phrases and generic request wording from search terms."""
    cleaned = re.sub(r"(?i)test\\s+recovery\\s*:?"," ",query or "")
    cleaned = re.sub(r"(?i)simulate\\s+failure"," ",cleaned)
    cleaned = re.sub(r"(?i)\\bofficial documentation\\b"," ",cleaned)
    cleaned = re.sub(r"[^a-zA-Z0-9+.# -]", " ", cleaned)
    words = [word for word in cleaned.split() if word.lower() not in _STOP_WORDS]
    return " ".join(words).strip() or (query or "").strip()


def _is_relevant_result(query, result):
    title = str(result.get("title") or "")
    url = str(result.get("href") or result.get("url") or "")
    snippet = str(result.get("body") or result.get("snippet") or "")
    combined = f"{title} {url} {snippet}".lower()

    if any(term in combined for term in _BLOCKED_TERMS):
        return False

    domain = urlparse(url).netloc.lower()
    if not domain or domain.endswith(".xxx") or "porn" in domain:
        return False

    query_terms = [
        word.lower() for word in _clean_search_query(query).split()
        if len(word) >= 3 and not word.isdigit()
    ]
    # Search engines can return broad matches; require at least one meaningful
    # topic term in the title/snippet/domain before presenting a result.
    return any(term in combined for term in query_terms)


def web_search(query):
    try:
        search_query = _clean_search_query(query)
        raw_results = DDGS().text(search_query, max_results=10)
        results = []

        for item in raw_results:
            if not _is_relevant_result(search_query, item):
                continue
            results.append({
                "title": item.get("title"),
                "url": item.get("href") or item.get("url"),
                "snippet": item.get("body") or item.get("snippet")
            })
            if len(results) == 5:
                break

        if not results:
            return {
                "success": False,
                "error": "No relevant, safe search results found.",
                "results": []
            }

        return {"success": True, "results": results, "query": search_query}

    except Exception as error:
        return {"success": False, "error": str(error), "results": []}


if __name__ == "__main__":
    print(calculator("10 + 20"))
    print(calculator("100 / 5"))
    print(calculator("15 * 25"))
    print(calculator("__import__('os')"))
