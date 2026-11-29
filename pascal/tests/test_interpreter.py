import pytest

from src.interpreter import Interpreter


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("begin end.", {}),
        (
            "begin i := +2 + 3 * 4; f := -(i - 14) + 3.0; a := 10 - 3 - 2 end.",
            {"i": 14, "f": 3.0, "a": 5},
        ),
        (
            "begin a := 2 / 2; b := 10 / 4; c := -7 / 2 end.",
            {"a": 1.0, "b": 2.5, "c": -3.5},
        ),
        (
            "begin x := 1; begin x := x + 1; local := x * 10 end; y := x end.",
            {"x": 2, "y": 2},
        ),
    ],
)
def test_eval(source, expected):
    result = Interpreter().eval(source)

    assert result == expected
    for name, value in expected.items():
        assert type(result[name]) is type(value)


@pytest.mark.parametrize(
    ("source", "error"),
    [
        ("begin x := 1 / 0 end.", ZeroDivisionError),
        ("begin x := 1 / 0.0 end.", ZeroDivisionError),
        ("begin x := y end.", RuntimeError),
        (
            "begin begin local := 1 end; x := local end.",
            RuntimeError,
        ),
    ],
)
def test_eval_error(source, error):
    with pytest.raises(error):
        Interpreter().eval(source)


def test_scope_is_discarded_after_error():
    interpreter = Interpreter()

    with pytest.raises(ZeroDivisionError):
        interpreter.eval("begin x := 1; y := 1 / 0 end.")

    with pytest.raises(RuntimeError, match="'x'"):
        interpreter.eval("begin y := x end.")
