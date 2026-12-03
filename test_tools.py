from tools import calculator, fetch_url


def test_addition():
    result = calculator("10 + 20")
    assert result["success"] is True
    assert result["result"] == 30


def test_division():
    result = calculator("100 / 5")
    assert result["success"] is True
    assert result["result"] == 20


def test_parentheses_and_precedence():
    assert calculator("(15 + 25) * 2")["result"] == 80
    assert calculator("2 + 3 * 4")["result"] == 14


def test_invalid_expression_is_rejected():
    result = calculator("__import__('os')")
    assert result["success"] is False
    assert result["retryable"] is False


def test_division_by_zero():
    result = calculator("10 / 0")
    assert result["success"] is False
    assert "zero" in result["error"].lower()


def test_huge_exponent_blocked():
    assert calculator("9 ** 99")["success"] is False


def test_fetch_url_blocks_private_and_bad_schemes():
    assert fetch_url("file:///etc/passwd")["success"] is False
    assert fetch_url("http://127.0.0.1:8000/")["success"] is False
    assert fetch_url("http://localhost/")["success"] is False
