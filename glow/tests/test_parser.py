import pytest

from src.nodes import (
    Program, Target, TimeUnit, SetColor, SetBrightness, TurnOn, TurnOff, Wait, Repeat,
)
from src.parser import Parser
from src.token import TokenType


@pytest.mark.parametrize(
    "source",
    [
        "leds 1;",
        "leds 3; on all; off 0;",
        "leds 2; set 0 color #ff00AA; set all brightness 100%;",
        "leds 1; wait 0ms; wait 300 ms; wait 1s; wait 2 s;",
        "leds 8; repeat 0 {} repeat 2 { repeat 1 {} }",
        "// лента\nleds 3; repeat 2 { // цикл\n on 1; } off all;",
    ],
)
def test_valid_program(source):
    assert isinstance(Parser().parse(source), Program)


@pytest.mark.parametrize(
    ("source", "line", "column", "expected"),
    [
        ("", 1, 1, "'leds'"),
        ("on 0;", 1, 1, "'leds'"),
        ("leds ;", 1, 6, "целое число"),
        ("leds 2", 1, 7, "';'"),
        ("leds 1; leds 2;", 1, 9, "команда"),
        ("leds 1; } on 0;", 1, 9, "конец файла"),
        ("leds 1;\n  on ;", 2, 6, "'all' или целое число"),
        ("leds 1;\noff all\nwait 1s;", 3, 1, "';'"),
        ("leds 1;\nset all on;", 2, 9, "'color' или 'brightness'"),
        ("leds 1;\nset 0 color 123456;", 2, 13, "цвет #RRGGBB"),
        ("leds 1;\nset 0 brightness %;", 2, 18, "целое число"),
        ("leds 1;\nset 0 brightness 10;", 2, 20, "'%'"),
        ("leds 1;\nwait ms;", 2, 6, "целое число"),
        ("leds 1;\nwait 10;", 2, 8, "'ms' или 's'"),
        ("leds 1;\nrepeat {}", 2, 8, "целое число"),
        ("leds 1;\nrepeat 2 on 0;", 2, 10, "'{'"),
        ("leds 1;\nrepeat 0 { on 0 }", 2, 17, "';'"),
        ("leds 1;\nrepeat 1 {};", 2, 12, "команда"),
        ("leds 1;\nrepeat 2 { leds 1; }", 2, 12, "команда"),
    ],
)
def test_invalid_program(source, line, column, expected):
    with pytest.raises(SyntaxError, match=rf"^Строка {line}, столбец {column}:") as error:
        Parser().parse(source)

    assert expected in str(error.value)


@pytest.mark.parametrize(
    ("body", "opening_line", "opening_column"),
    [
        ("repeat 2 {\n", 2, 10),
        ("repeat 2 {\n  repeat 3 {\n", 3, 12),
        ("repeat 2 {\n  repeat 3 {}\n", 2, 10),
    ],
)
def test_unclosed_repeat(body, opening_line, opening_column):
    source = "leds 1;\n" + body
    eof_line = source.count("\n") + 1
    with pytest.raises(SyntaxError, match=rf"^Строка {eof_line}, столбец 1:") as error:
        Parser().parse(source)

    message = str(error.value)
    assert "незакрытый блок repeat" in message
    assert f"строка {opening_line}, столбец {opening_column}" in message


def test_program_tree():
    program = Parser().parse(
        "leds 3;\n"
        "set all color #00aAFF;\n"
        "set 2 brightness 75%;\n"
        "repeat 2 { on 2; wait 500ms; }\n"
        "off all;"
    )

    assert (program.count.value, program.count.line, program.count.column) == ("3", 1, 6)
    color, brightness, repeat, off = program.statements

    assert isinstance(color, SetColor)
    assert color.target.type_ == TokenType.ALL
    assert color.color.value == "#00aAFF"
    assert isinstance(brightness, SetBrightness)
    assert brightness.target.value == "2"
    assert brightness.brightness.value == "75"
    assert (brightness.brightness.line, brightness.brightness.column) == (3, 18)
    assert isinstance(repeat, Repeat) and repeat.count.value == "2"
    on, wait = repeat.statements
    assert isinstance(on, TurnOn) and on.target.value == "2"
    assert isinstance(wait, Wait)
    assert (wait.duration.value, wait.unit.type_) == ("500", TokenType.MS)
    assert isinstance(off, TurnOff) and off.target.type_ == TokenType.ALL

    assert str(program) == (
        "Program (3) [SetColor (all, #00aAFF), SetBrightness (2, 75%), "
        "Repeat (2) [TurnOn (2), Wait (500ms)], TurnOff (all)]"
    )


def test_nested_repeat_keeps_zero_count_body():
    program = Parser().parse(
        "leds 3; repeat 2 { repeat 0 { set 5 brightness 150%; } wait 1s; }"
    )

    (outer,) = program.statements
    inner, wait = outer.statements
    assert isinstance(inner, Repeat) and inner.count.value == "0"
    (command,) = inner.statements
    assert isinstance(command, SetBrightness)
    assert (command.target.value, command.brightness.value) == ("5", "150")
    assert isinstance(wait, Wait) and wait.unit.type_ == TokenType.S


def test_parser_can_be_reused_after_error():
    parser = Parser()
    with pytest.raises(SyntaxError):
        parser.parse("leds 2; repeat 3 {")

    program = parser.parse("leds 1;")
    assert program.count.value == "1"
    assert program.statements == []


@pytest.mark.parametrize(
    ("command", "target", "is_all"),
    [
        ("on all;", "all", True),
        ("off 0;", "0", False),
        ("set 1 color #123456;", "1", False),
        ("set all brightness 0%;", "all", True),
    ],
)
def test_target_node(command, target, is_all):
    (statement,) = Parser().parse(f"leds 2;\n{command}").statements

    assert isinstance(statement.target, Target)
    assert statement.target.is_all is is_all
    token = statement.target.token
    assert (token.value, token.line, token.column) == (target, 2, command.index(target) + 1)


@pytest.mark.parametrize(("unit", "factor"), [("ms", 1), ("s", 1000)])
def test_time_unit_node(unit, factor):
    (wait,) = Parser().parse(f"leds 1;\nwait 10{unit};").statements

    assert isinstance(wait.unit, TimeUnit)
    assert wait.unit.milliseconds == factor
    token = wait.unit.token
    assert (token.value, token.line, token.column) == (unit, 2, 8)
