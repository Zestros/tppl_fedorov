import pytest

from src.lexer import Lexer
from src.token import TokenType


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("", []),
        (
            "BEGIN Begin begin END End end",
            [
                (TokenType.BEGIN, "BEGIN"),
                (TokenType.BEGIN, "Begin"),
                (TokenType.BEGIN, "begin"),
                (TokenType.END, "END"),
                (TokenType.END, "End"),
                (TokenType.END, "end"),
            ],
        ),
        (
            "begin\t x := -(12 + 0.5) * 2;\n X := x / 12.75 end.",
            [
                (TokenType.BEGIN, "begin"),
                (TokenType.ID, "x"),
                (TokenType.ASSIGN, ":="),
                (TokenType.OPERATOR, "-"),
                (TokenType.LPAREN, "("),
                (TokenType.NUMBER, "12"),
                (TokenType.OPERATOR, "+"),
                (TokenType.NUMBER, "0.5"),
                (TokenType.RPAREN, ")"),
                (TokenType.OPERATOR, "*"),
                (TokenType.NUMBER, "2"),
                (TokenType.SEMI, ";"),
                (TokenType.ID, "X"),
                (TokenType.ASSIGN, ":="),
                (TokenType.ID, "x"),
                (TokenType.OPERATOR, "/"),
                (TokenType.NUMBER, "12.75"),
                (TokenType.END, "end"),
                (TokenType.DOT, "."),
            ],
        ),
        (
            ".5 5.",
            [
                (TokenType.DOT, "."),
                (TokenType.NUMBER, "5"),
                (TokenType.NUMBER, "5"),
                (TokenType.DOT, "."),
            ],
        ),
        (
            "1e3",
            [
                (TokenType.NUMBER, "1"),
                (TokenType.ID, "e"),
                (TokenType.NUMBER, "3"),
            ],
        ),
    ],
)
def test_token_stream(source, expected):
    lexer = Lexer()
    lexer.init(source)

    tokens = [lexer.next() for _ in expected]
    assert [(token.type_, token.value) for token in tokens] == expected

    eof = lexer.next()
    assert (eof.type_, eof.value, eof.pos) == (TokenType.EOF, "", len(source))


@pytest.mark.parametrize(
    ("source", "error_pos"),
    [
        (":", 0),
        (" : =", 1),
        ("@", 0),
        ("{ comment }", 0),
    ],
)
def test_invalid_token(source, error_pos):
    lexer = Lexer()
    lexer.init(source)

    with pytest.raises(SyntaxError, match=rf"position {error_pos}$"):
        lexer.next()
