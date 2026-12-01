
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
