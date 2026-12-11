from .parser import Parser
from .nodes import Node, Number, BinOp, UnaryOp, Variable, Assign, Empty, Print


class NodeVisitor():

    def visit(self, node: Node):
        method_name = f"visit_{type(node).__name__.lower()}"
        visitor = getattr(self, method_name, None)
        if visitor is None:
            raise ValueError(f"no visitor for {type(node).__name__}")
        return visitor(node)

class Interpreter(NodeVisitor):

    def __init__(self) -> None:
        self.parser = Parser()
        self._scopes = []

    def visit_number(self, node: Number) -> float | int:
        if '.' in node.token.value:
            return float(node.token.value)
        else:
            return int(node.token.value)

    def visit_binop(self, node: BinOp) -> float:
        left = self.visit(node.left)
        right = self.visit(node.right)
        match node.op.value:
            case "+":
                return left + right
            case "-":
                return left - right
            case "*":
                return left * right
            case "/":
                if right == 0:
                    raise ZeroDivisionError(f"division by zero at position {node.op.pos}")
                return left / right
            case "^":
                return left ** right
            case "mod":
                if right == 0:
                    raise ZeroDivisionError(f"division by zero at position {node.op.pos}")
                return left % right
            case _:
                raise ValueError(f"invalid operator {node.op.value!r}")

    def visit_unaryop(self, node: UnaryOp) -> float:
        value = self.visit(node.operand)
        if node.op.value == "-":
            return -value
        if node.op.value == "+":
            return value
        raise ValueError(f"invalid unary operator {node.op.value!r}")

    def visit_variable(self, node: Variable) -> int | float:
        name = node.token.value
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        raise RuntimeError( f"unknow variable {name!r}" f" at position {node.token.pos}"
)

    def visit_list(self, statements) -> dict[str, int | float]:
        scope = {}
        self._scopes.append(scope)
        try:
            for statement in statements:
                self.visit(statement)
        finally:
            self._scopes.pop()
        return scope

    def visit_assign(self, node: Assign) -> None:
        name = node.target.token.value
        value = self.visit(node.expr)

        for scope in reversed(self._scopes):
            if name in scope:
                scope[name] = value
                return

        self._scopes[-1][name] = value

    def visit_empty(self, node: Empty) -> None:
        pass


    def visit_print(self, node: Print) -> None:
        value = self.visit(node.expr)
        print(value)

    def eval(self, code: str) -> float:
        return self.visit(self.parser.parse(code))
    