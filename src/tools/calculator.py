"""Calculator tool for safe mathematical operations."""

import math
import operator
import ast
from typing import Union

from langchain_core.tools import tool

from ..utils import get_logger

logger = get_logger(__name__)


# Safe operators for expression evaluation
SAFE_OPERATORS = {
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

# Safe math functions
SAFE_FUNCTIONS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "pow": math.pow,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
    "gcd": math.gcd,
    "pi": math.pi,
    "e": math.e,
}


class SafeExpressionEvaluator(ast.NodeVisitor):
    """AST-based evaluator for safe mathematical expressions."""

    def visit_Expression(self, node):
        return self.visit(node.body)

    def visit_Num(self, node):
        # For Python 3.7 compatibility
        return node.n

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float, complex)):
            return node.value
        raise ValueError(f"Unsupported constant: {node.value}")

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        return SAFE_OPERATORS[op_type](left, right)

    def visit_UnaryOp(self, node):
        operand = self.visit(node.operand)
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        return SAFE_OPERATORS[op_type](operand)

    def visit_Call(self, node):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only direct function calls are supported")

        func_name = node.func.id
        if func_name not in SAFE_FUNCTIONS:
            raise ValueError(f"Unsupported function: {func_name}")

        func = SAFE_FUNCTIONS[func_name]

        # Handle constants like pi and e
        if not callable(func):
            if node.args:
                raise ValueError(f"{func_name} is a constant, not a function")
            return func

        args = [self.visit(arg) for arg in node.args]
        return func(*args)

    def visit_Name(self, node):
        if node.id in SAFE_FUNCTIONS:
            value = SAFE_FUNCTIONS[node.id]
            if not callable(value):
                return value
        raise ValueError(f"Unknown variable: {node.id}")

    def generic_visit(self, node):
        raise ValueError(f"Unsupported syntax: {type(node).__name__}")


@tool
def calculate(expression: str) -> str:
    """Safely evaluate a mathematical expression.

    Supports basic arithmetic operations (+, -, *, /, //, %, **) and
    common math functions (sqrt, sin, cos, tan, log, exp, floor, ceil, etc.).

    Also supports constants: pi, e

    Args:
        expression: Mathematical expression to evaluate.

    Returns:
        String containing the result or error message.

    Examples:
        - "2 + 3 * 4" -> "14"
        - "sqrt(16)" -> "4.0"
        - "sin(pi / 2)" -> "1.0"
        - "log(e)" -> "1.0"
    """
    logger.info("calculate_started", expression=expression)

    try:
        # Parse the expression
        tree = ast.parse(expression, mode="eval")

        # Evaluate safely
        evaluator = SafeExpressionEvaluator()
        result = evaluator.visit(tree)

        # Format result
        if isinstance(result, float) and result.is_integer():
            result_str = str(int(result))
        else:
            result_str = str(result)

        logger.info("calculate_completed", expression=expression, result=result_str)
        return f"Result: {result_str}"

    except SyntaxError as e:
        error_msg = f"Syntax error in expression: {str(e)}"
        logger.warning("calculate_syntax_error", expression=expression, error=str(e))
        return error_msg

    except ValueError as e:
        error_msg = f"Evaluation error: {str(e)}"
        logger.warning("calculate_value_error", expression=expression, error=str(e))
        return error_msg

    except Exception as e:
        error_msg = f"Error evaluating expression: {type(e).__name__}: {str(e)}"
        logger.error("calculate_failed", expression=expression, error=str(e))
        return error_msg


@tool
def calculate_statistics(numbers: str) -> str:
    """Calculate basic statistics for a list of numbers.

    Args:
        numbers: Comma-separated list of numbers.

    Returns:
        String containing statistical measures (mean, median, std dev, etc.).
    """
    import statistics

    try:
        # Parse numbers
        num_list = [float(n.strip()) for n in numbers.split(",")]

        if not num_list:
            return "Error: No numbers provided"

        results = {
            "count": len(num_list),
            "sum": sum(num_list),
            "mean": statistics.mean(num_list),
            "min": min(num_list),
            "max": max(num_list),
        }

        if len(num_list) > 1:
            results["median"] = statistics.median(num_list)
            results["std_dev"] = statistics.stdev(num_list)
            results["variance"] = statistics.variance(num_list)

        output = "Statistics:\n" + "\n".join(
            f"  {key}: {value:.4f}" if isinstance(value, float) else f"  {key}: {value}"
            for key, value in results.items()
        )

        return output

    except ValueError as e:
        return f"Error parsing numbers: {str(e)}"
    except Exception as e:
        return f"Error calculating statistics: {str(e)}"
