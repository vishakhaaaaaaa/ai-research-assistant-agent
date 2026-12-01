
import ast
import operator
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


def _safe_calculate(node):
    # Numbers only
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    # Binary operations: +, -, *, /, //, %, **
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left = _safe_calculate(node.left)
        right = _safe_calculate(node.right)

        # Limit exponent to avoid excessively large calculations
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large.")

        result = _OPERATORS[type(node.op)](left, right)

        if isinstance(result, (int, float)) and abs(result) > 10**100:
            raise ValueError("Result is too large.")

        return result

    # Unary operations: -5, +5
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](
            _safe_calculate(node.operand)
        )

    raise ValueError("Invalid or unsupported mathematical expression.")


def calculator(expression):
    try:
        if len(expression) > 100:
            raise ValueError("Expression is too long.")

        tree = ast.parse(expression, mode="eval")
        result = _safe_calculate(tree.body)

        return {
            "success": True,
            "expression": expression,
            "result": result
        }

    except Exception as error:
        return {
            "success": False,
            "expression": expression,
            "error": str(error)
        }


def web_search(query):
    try:
        results = DDGS().text(query, max_results=5)

        search_results = []

        for result in results:
            search_results.append({
                "title": result.get("title"),
                "url": result.get("href"),
                "snippet": result.get("body")
            })

        return {
            "success": True,
            "results": search_results
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


if __name__ == "__main__":
    print(calculator("10 + 20"))
    print(calculator("100 / 5"))
    print(calculator("15 * 25"))
    print(calculator("__import__('os')"))
