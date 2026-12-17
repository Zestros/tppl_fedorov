from .lexer import Lexer
from .nodes import (
    Node, Program, Target, TimeUnit, SetColor, SetBrightness, TurnOn, TurnOff, Wait, Repeat,
)
from .token import Token, TokenType


TOKEN_NAMES = {
    TokenType.INTEGER: "целое число",
    TokenType.COLOR_LITERAL: "цвет #RRGGBB",
    TokenType.SEMI: "';'",
    TokenType.LBRACE: "'{'",
    TokenType.RBRACE: "'}'",
    TokenType.PERCENT: "'%'",
    TokenType.EOF: "конец файла",
}


class Parser:

    def __init__(self) -> None:
        self._lexer = Lexer()
        self._tokens: list[Token] = []
        self._pos = 0
        self._current_token: Token

    def _tokenize(self, code: str) -> list[Token]:
        self._lexer.init(code)
        tokens = []
        while True:
            token = self._lexer.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens

    def _advance(self) -> None:
        if self._pos < len(self._tokens) - 1:
            self._pos += 1
            self._current_token = self._tokens[self._pos]

    def _error(self, message: str) -> SyntaxError:
        token = self._current_token
        return SyntaxError(f"Строка {token.line}, столбец {token.column}: {message}")

    def check_token(self, *types: TokenType) -> Token:
        token = self._current_token
        if token.type_ not in types:
            expected = " или ".join(
                TOKEN_NAMES.get(type_, repr(type_.name.lower())) for type_ in types
            )
            found = "конец файла" if token.type_ == TokenType.EOF else repr(token.value)
            raise self._error(f"ожидается {expected}, получено {found}")

        self._advance()
        return token

    def parse(self, code: str) -> Program:
        self._tokens = self._tokenize(code)
        self._pos = 0
        self._current_token = self._tokens[0]
        result = self.program()
        self.check_token(TokenType.EOF)
        return result

    def program(self) -> Program:
        self.check_token(TokenType.LEDS)
        count = self.check_token(TokenType.INTEGER)
        self.check_token(TokenType.SEMI)
        return Program(count, self.statement_list())

    def statement_list(self) -> list[Node]:
        statements = []
        while self._current_token.type_ not in (TokenType.RBRACE, TokenType.EOF):
            statements.append(self.statement())
        return statements

    def statement(self) -> Node:
        token = self._current_token

        if token.type_ == TokenType.SET:
            return self.set_statement()
        if token.type_ == TokenType.ON:
            return self.turn_on()
        if token.type_ == TokenType.OFF:
            return self.turn_off()
        if token.type_ == TokenType.WAIT:
            return self.wait()
        if token.type_ == TokenType.REPEAT:
            return self.repeat()

        raise self._error(f"ожидается команда, получено {token.value!r}")

    def target(self) -> Target:
        return Target(self.check_token(TokenType.ALL, TokenType.INTEGER))

    def time_unit(self) -> TimeUnit:
        return TimeUnit(self.check_token(TokenType.MS, TokenType.S))

    def set_statement(self) -> SetColor | SetBrightness:
        self.check_token(TokenType.SET)
        target = self.target()
        property_token = self.check_token(TokenType.COLOR, TokenType.BRIGHTNESS)

        if property_token.type_ == TokenType.COLOR:
            color = self.check_token(TokenType.COLOR_LITERAL)
            self.check_token(TokenType.SEMI)
            return SetColor(target, color)

        brightness = self.check_token(TokenType.INTEGER)
        self.check_token(TokenType.PERCENT)
        self.check_token(TokenType.SEMI)
        return SetBrightness(target, brightness)

    def turn_on(self) -> TurnOn:
        self.check_token(TokenType.ON)
        target = self.target()
        self.check_token(TokenType.SEMI)
        return TurnOn(target)

    def turn_off(self) -> TurnOff:
        self.check_token(TokenType.OFF)
        target = self.target()
        self.check_token(TokenType.SEMI)
        return TurnOff(target)

    def wait(self) -> Wait:
        self.check_token(TokenType.WAIT)
        duration = self.check_token(TokenType.INTEGER)
        unit = self.time_unit()
        self.check_token(TokenType.SEMI)
        return Wait(duration, unit)

    def repeat(self) -> Repeat:
        self.check_token(TokenType.REPEAT)
        count = self.check_token(TokenType.INTEGER)
        opening = self.check_token(TokenType.LBRACE)
        statements = self.statement_list()
        if self._current_token.type_ == TokenType.EOF:
            raise self._error(
                f"незакрытый блок repeat (строка {opening.line}, "
                f"столбец {opening.column}), ожидается '}}'"
            )
        self.check_token(TokenType.RBRACE)
        return Repeat(count, statements)
