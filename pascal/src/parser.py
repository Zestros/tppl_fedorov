from .token import Token, TokenType
from .lexer import Lexer
from .nodes import Node, BinOp, Number, Variable, Empty, Assign, UnaryOp, Print

class Parser():

    def __init__(self) -> None:
        self._lexer: Lexer = Lexer()
        self._token: list[Token] = []
        self._pos: int = 0
        self._current_token: Token = None

    def _tokenize(self, code: str) -> list[Token]:
        self._lexer.init(code)
        tokens: list = []
        while True:
            token = self._lexer.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens

    def _advance(self) -> None:
        if self._pos < len(self._tokens) - 1:
            self._pos += 1
            self._current_token = self._tokens[self._pos]

    def check_token(self, type_: TokenType) -> None:
        if self._current_token.type_ != type_:
            raise SyntaxError(f"expected {type_.name}, got {self._current_token.type_.name}"
                              f" at position {self._current_token.pos}"
                              )

        self._advance()

    def parse(self, code: str) -> Node:
        self._tokens = self._tokenize(code)
        self._pos = 0
        self._current_token = self._tokens[0]
        result = self.program()
        if self._current_token.type_ != TokenType.EOF:
            raise SyntaxError(f"unexpected token {self._current_token.value!r}"
                              f" at position {self._current_token.pos}")
        return result

    def program(self) -> Node:
        result = self.complex_statement()
        self.check_token(TokenType.DOT)
        return result

    def complex_statement(self) -> Node:
        self.check_token(TokenType.BEGIN)
        result = self.statement_list()
        self.check_token(TokenType.END)
        return result

    def statement_list(self) -> Node:
        result = []
        stat = self.statement()
        result.append(stat)
        while (self._current_token.type_ == TokenType.SEMI):
            self.check_token(TokenType.SEMI)
            stat = self.statement()
            result.append(stat)
        token = self._current_token
        if token.type_ in (TokenType.ID, TokenType.BEGIN, TokenType.PRINT):
            raise SyntaxError(f"expected ';' at position {token.pos}")

        return result


    def statement(self) -> Node:
        token = self._current_token

        if token.type_ == TokenType.BEGIN:
            return self.complex_statement()

        if token.type_ == TokenType.PRINT:
            return self.print_statement()

        if token.type_ == TokenType.ID:
            return self.assignment()

        if token.type_ == TokenType.SEMI or token.type_ == TokenType.END:
            return self.empty()

        raise SyntaxError(f"invalid statement at position {token.pos}")

    def assignment(self) -> Node:
        target = self.variable()
        self.check_token(TokenType.ASSIGN)
        expr = self.expr()
        return Assign(target, expr)


    def variable(self) -> Node:
        token = self._current_token
        if token.type_ == TokenType.ID:
            self.check_token(TokenType.ID)
            return Variable(token)

    def empty(self) -> Node:
        return Empty()

    def expr(self) -> Node:
        result = self.term()
        while (self._current_token.type_ == TokenType.OPERATOR and 
               self._current_token.value in ("+", "-")):
            token = self._current_token
            self.check_token(TokenType.OPERATOR)
            result = BinOp(result, token, self.term())
        return result

    def term(self) -> Node:
        result = self.factor()
        while (self._current_token.type_ == TokenType.OPERATOR and 
               self._current_token.value in ("*", "/", "mod")):
            token = self._current_token
            self.check_token(TokenType.OPERATOR)
            result = BinOp(result, token, self.factor())
        return result

    def factor(self) -> Node:
        token = self._current_token
        if token.type_ == TokenType.NUMBER:
            self.check_token(TokenType.NUMBER)
            return Number(token)

        if token.type_ == TokenType.ID:
            self.check_token(TokenType.ID)
            return Variable(token)

        if token.type_ == TokenType.OPERATOR and token.value in ("-", "+"):
            self.check_token(TokenType.OPERATOR)
            return UnaryOp(token, self.factor())

        if token.type_ == TokenType.LPAREN:
            self.check_token(TokenType.LPAREN)
            result = self.expr()
            self.check_token(TokenType.RPAREN)
            return result

        raise SyntaxError(f"invalid factor at position {token.pos}")

    def print_statement(self) -> Node:
        self.check_token(TokenType.PRINT)
        expr = self.expr()
        return Print(expr)