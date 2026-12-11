from .token import Token

class Node:
    pass


class Empty(Node):
    pass

class Number(Node):

    def __init__(self, token: Token):
        self.token = token

    def __str__(self):
        return f"Number ({self.token})"

class Variable(Node):

    def __init__(self, token: Token):
        self.token = token

    def __str__(self):
        return f"Variable ({self.token})"

class Assign(Node):

    def __init__(self, target: Variable, expr: Node):
        self.target = target
        self.expr = expr

    def __str__(self):
        return f"Assign ({self.target}) := ({self.expr})"

class BinOp(Node):

    def __init__(self, left: Node, op: Node, right: Node):
        self.left = left
        self.op = op
        self.right = right

    def __str__(self):
        return f"BinOp{self.op.value} ({self.left}, {self.right})"


class UnaryOp(Node):

    def __init__(self, op: Token, operand: Node):
        self.op = op
        self.operand = operand

    def __str__(self):
        return f"UnaryOp{self.op.value} ({self.operand})"

class Print(Node):

    def __init__(self, expr: Node):
        self.expr = expr

    def __str__(self):
        return f"Print ({self.expr})"
    