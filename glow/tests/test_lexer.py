import pytest

from src.lexer import Lexer
from src.token import TokenType


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("", []),
        (" \t\n// только комментарий", []),
        (
            "leds 8; // лента\n"
            "set all color #fF00aA;\n"
            "set 0 brightness 50%;\n"
            "repeat 3 { on 0; wait 500ms; off all; wait 1 s; }",
            [
                (TokenType.LEDS, "leds"),
                (TokenType.INTEGER, "8"),
                (TokenType.SEMI, ";"),
                (TokenType.SET, "set"),
                (TokenType.ALL, "all"),
                (TokenType.COLOR, "color"),
                (TokenType.COLOR_LITERAL, "#fF00aA"),
                (TokenType.SEMI, ";"),
                (TokenType.SET, "set"),
                (TokenType.INTEGER, "0"),
                (TokenType.BRIGHTNESS, "brightness"),
                (TokenType.INTEGER, "50"),
                (TokenType.PERCENT, "%"),
                (TokenType.SEMI, ";"),
                (TokenType.REPEAT, "repeat"),
                (TokenType.INTEGER, "3"),
                (TokenType.LBRACE, "{"),
                (TokenType.ON, "on"),
                (TokenType.INTEGER, "0"),
                (TokenType.SEMI, ";"),
                (TokenType.WAIT, "wait"),
                (TokenType.INTEGER, "500"),
                (TokenType.MS, "ms"),
                (TokenType.SEMI, ";"),
                (TokenType.OFF, "off"),
                (TokenType.ALL, "all"),
                (TokenType.SEMI, ";"),
                (TokenType.WAIT, "wait"),
                (TokenType.INTEGER, "1"),
                (TokenType.S, "s"),
                (TokenType.SEMI, ";"),
                (TokenType.RBRACE, "}"),
            ],
        ),
        (
            "0ms 300 ms 01s",
            [
                (TokenType.INTEGER, "0"),
                (TokenType.MS, "ms"),
                (TokenType.INTEGER, "300"),
                (TokenType.MS, "ms"),
                (TokenType.INTEGER, "01"),
                (TokenType.S, "s"),
            ],
        ),
        (
            "150%// не проверяем диапазон в лексере\n// @\n#000000// конец",
            [
                (TokenType.INTEGER, "150"),
                (TokenType.PERCENT, "%"),
                (TokenType.COLOR_LITERAL, "#000000"),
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
    assert (eof.type_, eof.value) == (TokenType.EOF, "")


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_token_positions(newline):
    lexer = Lexer()
    lexer.init(f"// начало{newline}  wait 500ms;{newline}\ton 0;")

    tokens = [lexer.next() for _ in range(8)]
    assert [(t.value, t.line, t.column) for t in tokens] == [
        ("wait", 2, 3),
        ("500", 2, 8),
        ("ms", 2, 11),
        (";", 2, 13),
        ("on", 3, 2),
        ("0", 3, 5),
        (";", 3, 6),
        ("", 3, 7),
    ]


@pytest.mark.parametrize(
    ("source", "line", "column"),
    [
        ("", 1, 1),
        ("  // abc", 1, 9),
        ("\n\n", 3, 1),
    ],
)
def test_eof_position(source, line, column):
    lexer = Lexer()
    lexer.init(source)

    for _ in range(2):
        eof = lexer.next()
        assert (eof.type_, eof.line, eof.column) == (TokenType.EOF, line, column)


@pytest.mark.parametrize(
    ("source", "line", "column"),
    [
        ("@", 1, 1),
        (" /", 1, 2),
        ("LEDS 8;", 1, 1),
        ("leds 1;\n  On all;", 2, 3),
        ("unknown", 1, 1),
        ("wait 10min;", 1, 8),
        ("wait 1.5s;", 1, 7),
        ("wait -1s;", 1, 6),
        ("leds ٣;", 1, 6),
        ("// пропуск\n\n  % @", 3, 5),
    ],
)
def test_invalid_token(source, line, column):
    lexer = Lexer()
    lexer.init(source)

    with pytest.raises(SyntaxError, match=rf"Строка {line}, столбец {column}\b"):
        while lexer.next().type_ != TokenType.EOF:
            pass


@pytest.mark.parametrize(
    "literal", ["#", "#123", "#12345", "#1234567", "#FF00GG", "#12 3456", "#ABCDEFZ"]
)
def test_invalid_color(literal):
    lexer = Lexer()
    lexer.init(f"set 0 color {literal};")

    with pytest.raises(SyntaxError, match=r"Строка 1, столбец 13: .*#RRGGBB"):
        while lexer.next().type_ != TokenType.EOF:
            pass


def test_init_resets_lexer():
    lexer = Lexer()
    lexer.init("\n  off all;")
    assert lexer.next().type_ == TokenType.OFF

    lexer.init("on 0;")
    token = lexer.next()
    assert (token.type_, token.line, token.column) == (TokenType.ON, 1, 1)


@pytest.mark.parametrize(
    ("source", "type_"),
    [
        ("0123456789", TokenType.INTEGER),
        ("#012345", TokenType.COLOR_LITERAL),
        ("#6789aB", TokenType.COLOR_LITERAL),
        ("#ABCDEF", TokenType.COLOR_LITERAL),
        ("#abcdef", TokenType.COLOR_LITERAL),
    ],
)
def test_digit_alphabets(source, type_):
    lexer = Lexer()
    lexer.init(source)

    token = lexer.next()
    assert (token.type_, token.value) == (type_, source)
    assert lexer.next().type_ == TokenType.EOF


@pytest.mark.parametrize("source", ["#１２３４５６", "#АВС123", "#12345g"])
def test_color_rejects_non_hex_digits(source):
    lexer = Lexer()
    lexer.init(source)

    with pytest.raises(SyntaxError, match="#RRGGBB"):
        lexer.next()


def test_color_token_representation():
    lexer = Lexer()
    lexer.init("\n  #aBc123")
    token = lexer.next()

    assert str(token) == "Token(COLOR_LITERAL, '#aBc123', line=2, column=3)"
    assert repr(token) == str(token)
