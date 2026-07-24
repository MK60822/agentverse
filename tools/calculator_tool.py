import ast
import operator
from typing import Callable

from utils.logger import get_logger


class CalculatorTool:
    """Safe arithmetic calculator for fees, ages, and totals."""

    OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)

    def calculate(self, expression: str) -> float:
        self.logger.info("Calculating expression")
        tree = ast.parse(expression, mode="eval")
        return float(self._evaluate(tree.body))

    def _evaluate(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -self._evaluate(node.operand)
        if isinstance(node, ast.BinOp):
            operator_func = self.OPERATORS.get(type(node.op))
            if operator_func is None:
                raise ValueError("Unsupported calculator operator.")
            return operator_func(self._evaluate(node.left), self._evaluate(node.right))
        raise ValueError("Only arithmetic expressions are allowed.")
