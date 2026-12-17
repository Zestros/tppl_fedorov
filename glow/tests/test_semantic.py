import pytest

from src.parser import Parser
from src.semantic import SemanticAnalyzer, SemanticError


@pytest.mark.parametrize(
    "source",
    [
        "leds 1;",
        "leds 3; on 0; off 2;",
        "leds 8; set all color #AA00ff; on all; off all;",
        "leds 1; set 0 brightness 0%; set all brightness 100%;",
        "leds 9; on 8;",
        "leds 003; set 02 brightness 0100%;",
        "leds 2; repeat 0 {} repeat 4 { repeat 2 { on 1; } off 0; }",
    ],
)
def test_valid_program(source):
    program = Parser().parse(source)
    SemanticAnalyzer().check(program)


@pytest.mark.parametrize(
    ("command", "column"),
    [
        ("on 3;", 4),
        ("off 3;", 5),
        ("set 3 color #ABCDEF;", 5),
        ("set 3 brightness 50%;", 5),
    ],
)
def test_invalid_target(command, column):
    program = Parser().parse(f"leds 3;\n{command}")

    with pytest.raises(SemanticError) as error:
        SemanticAnalyzer().check(program)

    assert str(error.value) == (
        f"Строка 2, столбец {column}: индекс светодиода 3 вне диапазона 0..2"
    )


def test_collects_errors_in_one_command():
    program = Parser().parse("leds 3;\nset 5 brightness 150%;")

    with pytest.raises(SemanticError) as error:
        SemanticAnalyzer().check(program)

    assert error.value.errors == [
        "Строка 2, столбец 5: индекс светодиода 5 вне диапазона 0..2",
        "Строка 2, столбец 18: яркость 150% вне диапазона 0-100%",
    ]
    assert str(error.value) == "\n".join(error.value.errors)


def test_invalid_count_keeps_independent_errors():
    program = Parser().parse("leds 0;\nset 1 brightness 101%;")

    with pytest.raises(SemanticError) as error:
        SemanticAnalyzer().check(program)

    assert error.value.errors == [
        "Строка 1, столбец 6: количество светодиодов должно быть положительным",
        "Строка 2, столбец 18: яркость 101% вне диапазона 0-100%",
    ]


@pytest.mark.parametrize(
    "duration", ["0ms", "0s", "10799s", "10800 s", "10799999ms", "10800000 ms"]
)
def test_wait_within_three_hours(duration):
    program = Parser().parse(f"leds 1; wait {duration};")
    SemanticAnalyzer().check(program)


@pytest.mark.parametrize("duration", ["10801s", "10800001ms"])
def test_wait_exceeds_three_hours(duration):
    program = Parser().parse(f"leds 1;\nwait {duration};")

    with pytest.raises(SemanticError) as error:
        SemanticAnalyzer().check(program)

    assert str(error.value) == (
        f"Строка 2, столбец 6: задержка {duration} превышает предел 10800000 мс"
    )


def test_wait_limit_applies_to_each_command():
    program = Parser().parse("leds 1; wait 10800s; repeat 2 { wait 10800000ms; }")
    SemanticAnalyzer().check(program)


def test_nested_repeat_checks_each_statement_once():
    program = Parser().parse(
        "leds 2;\n"
        "repeat 3 {\n"
        "  repeat 0 { on 2; }\n"
        "  wait 10801s;\n"
        "}\n"
        "off 3;"
    )

    with pytest.raises(SemanticError) as error:
        SemanticAnalyzer().check(program)

    assert error.value.errors == [
        "Строка 3, столбец 17: индекс светодиода 2 вне диапазона 0..1",
        "Строка 4, столбец 8: задержка 10801s превышает предел 10800000 мс",
        "Строка 6, столбец 5: индекс светодиода 3 вне диапазона 0..1",
    ]


def test_analyzer_resets_between_checks():
    analyzer = SemanticAnalyzer()
    parser = Parser()

    with pytest.raises(SemanticError) as first:
        analyzer.check(parser.parse("leds 1; on 1;"))
    analyzer.check(parser.parse("leds 2; on 1;"))
    with pytest.raises(SemanticError) as second:
        analyzer.check(parser.parse("leds 1; off 1;"))

    assert len(first.value.errors) == len(second.value.errors) == 1
    assert "столбец 12" in str(first.value)
    assert "столбец 13" in str(second.value)


def test_large_duration_reports_position():
    program = Parser().parse("leds 1;\nwait " + "9" * 5000 + "ms;")
    with pytest.raises(SemanticError, match="Строка 2, столбец 6:"):
        SemanticAnalyzer().check(program)
