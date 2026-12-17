from .token import Token, TokenType


DIGITS = "0123456789"
HEX_DIGITS = DIGITS + "ABCDEFabcdef"

KEYWORDS = {
    "leds": TokenType.LEDS,
    "set": TokenType.SET,
    "on": TokenType.ON,
    "off": TokenType.OFF,
    "wait": TokenType.WAIT,
    "repeat": TokenType.REPEAT,
    "color": TokenType.COLOR,
    "brightness": TokenType.BRIGHTNESS,
    "all": TokenType.ALL,
    "ms": TokenType.MS,
    "s": TokenType.S,
}

SYMBOLS = {
    ";": TokenType.SEMI,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "%": TokenType.PERCENT,
}


class Lexer:

    def __init__(self):
        self.init("")

    def init(self, text: str):
        self._text = text.replace("\r\n", "\n").replace("\r", "\n")
        self._pos = 0
        self._line = 1
        self._column = 1
        self._current_char = self._text[0] if self._text else None

    def forward(self):
        if self._current_char == "\n":
            self._line += 1
            self._column = 1
        else:
            self._column += 1

        self._pos += 1
        if self._pos >= len(self._text):
            self._current_char = None
        else:
            self._current_char = self._text[self._pos]

    def skip(self):
        while self._current_char is not None:
            if self._current_char.isspace():
                self.forward()
            elif self._text.startswith("//", self._pos):
                self.skip_comment()
            else:
                break

    def skip_comment(self):
        while self._current_char not in (None, "\n"):
            self.forward()

    def number(self) -> str:
        start = self._pos
        while self._current_char is not None and self._current_char in DIGITS:
            self.forward()
        return self._text[start:self._pos]

    def word(self) -> str:
        start = self._pos
        while self._current_char is not None and self._current_char.isalnum():
            self.forward()
        return self._text[start:self._pos]

    def color(self) -> str:
        line, column = self._line, self._column
        self.forward()
        value = self.word()
        if len(value) != 6 or any(char not in HEX_DIGITS for char in value):
            raise SyntaxError(
                f"Строка {line}, столбец {column}: ожидается цвет в формате #RRGGBB"
            )
        return "#" + value

    def next(self) -> Token:
        self.skip()
        line, column = self._line, self._column
        char = self._current_char

        if char is None:
            return Token(TokenType.EOF, "", line, column)
        if char in SYMBOLS:
            self.forward()
            return Token(SYMBOLS[char], char, line, column)
        if char in DIGITS:
            return Token(TokenType.INTEGER, self.number(), line, column)
        if char == "#":
            return Token(TokenType.COLOR_LITERAL, self.color(), line, column)
        if char.isalpha():
            word = self.word()
            if word not in KEYWORDS:
                raise SyntaxError(
                    f"Строка {line}, столбец {column}: неизвестное слово {word!r}"
                )
            return Token(KEYWORDS[word], word, line, column)

        raise SyntaxError(f"Строка {line}, столбец {column}: недопустимый символ {char!r}")
