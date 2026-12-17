from enum import Enum, auto


class TokenType(Enum):
    LEDS = auto()
    SET = auto()
    ON = auto()
    OFF = auto()
    WAIT = auto()
    REPEAT = auto()
    COLOR = auto()
    BRIGHTNESS = auto()
    ALL = auto()
    MS = auto()
    S = auto()
    INTEGER = auto()
    COLOR_LITERAL = auto()
    SEMI = auto()
    LBRACE = auto()
    RBRACE = auto()
    PERCENT = auto()
    EOF = auto()


class Token:

    def __init__(self, type_: TokenType, value: str, line: int = 0, column: int = 0):
        self.type_ = type_
        self.value = value
        self.line = line
        self.column = column

    def __str__(self):
        return f"Token({self.type_.name}, {self.value!r}, line={self.line}, column={self.column})"

    def __repr__(self):
        return self.__str__()
