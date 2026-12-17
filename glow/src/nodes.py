from .token import Token, TokenType


class Node:
    pass


class TokenNode(Node):

    def __init__(self, token: Token):
        self.token = token

    @property
    def type_(self) -> TokenType:
        return self.token.type_

    @property
    def value(self) -> str:
        return self.token.value

    def __str__(self):
        return self.value


class Target(TokenNode):

    @property
    def is_all(self) -> bool:
        return self.type_ == TokenType.ALL


class TimeUnit(TokenNode):

    MAX_WAIT_MS = 3 * 60 * 60 * 1000
    MILLISECONDS = {TokenType.MS: 1, TokenType.S: 1000}

    @property
    def milliseconds(self) -> int:
        return self.MILLISECONDS[self.type_]


class Program(Node):

    def __init__(self, count: Token, statements: list[Node]):
        self.count = count
        self.statements = statements

    def __str__(self):
        body = ", ".join(str(statement) for statement in self.statements)
        return f"Program ({self.count.value}) [{body}]"


class SetColor(Node):

    def __init__(self, target: Target, color: Token):
        self.target = target
        self.color = color

    def __str__(self):
        return f"SetColor ({self.target}, {self.color.value})"


class SetBrightness(Node):

    def __init__(self, target: Target, brightness: Token):
        self.target = target
        self.brightness = brightness

    def __str__(self):
        return f"SetBrightness ({self.target}, {self.brightness.value}%)"


class TurnOn(Node):

    def __init__(self, target: Target):
        self.target = target

    def __str__(self):
        return f"TurnOn ({self.target})"


class TurnOff(Node):

    def __init__(self, target: Target):
        self.target = target

    def __str__(self):
        return f"TurnOff ({self.target})"


class Wait(Node):

    def __init__(self, duration: Token, unit: TimeUnit):
        self.duration = duration
        self.unit = unit

    def __str__(self):
        return f"Wait ({self.duration.value}{self.unit})"


class Repeat(Node):

    def __init__(self, count: Token, statements: list[Node]):
        self.count = count
        self.statements = statements

    def __str__(self):
        body = ", ".join(str(statement) for statement in self.statements)
        return f"Repeat ({self.count.value}) [{body}]"
