
from tools import calculator


def test_addition():
    result = calculator("10 + 20")
    assert result["success"] is True
    assert result["result"] == 30


def test_division():
    result = calculator("100 / 5")
    assert result["success"] is True
    assert result["result"] == 20


def test_invalid_expression():
    result = calculator("__import__('os')")
    assert result["success"] is False


def test_division_by_zero():
    result = calculator("10 / 0")
    assert result["success"] is False


def test_web_search_cleans_demo_phrases_and_filters_irrelevant_results(monkeypatch):
    import tools

    captured = {}

    class FakeDDGS:
        def text(self, query, max_results):
            captured["query"] = query
            return [
                {
                    "title": "Adult videos",
                    "href": "https://example-porn.test/",
                    "body": "porn videos"
                },
                {
                    "title": "Java trends and language updates",
                    "href": "https://example.com/java-trends",
                    "body": "Latest Java ecosystem trends and updates."
                }
            ]

    monkeypatch.setattr(tools, "DDGS", FakeDDGS)

    result = tools.web_search(
        "Test recovery: research the latest Java trends and provide a short report."
    )

    assert "test recovery" not in captured["query"].lower()
    assert result["success"] is True
    assert len(result["results"]) == 1
    assert "Java" in result["results"][0]["title"]


def test_web_search_returns_failure_when_no_relevant_results(monkeypatch):
    import tools

    class FakeDDGS:
        def text(self, query, max_results):
            return [
                {
                    "title": "Unrelated speed test",
                    "href": "https://speedtest.example/",
                    "body": "Internet bandwidth testing"
                }
            ]

    monkeypatch.setattr(tools, "DDGS", FakeDDGS)
    result = tools.web_search("Generative AI trends 2026")

    assert result["success"] is False
    assert result["results"] == []
