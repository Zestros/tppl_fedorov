import pytest

from src.nodes import Assign, BinOp, UnaryOp
from src.parser import Parser


@pytest.mark.parametrize(
    "source",
    [
        "begin end.",
        "begin ;; end.",
        "begin begin end; begin end end.",
        "begin x := 1 end.",
        "begin x := 1; y := x end.",
        "begin x := +1 - -(2 + 3) * 4 / 5 end.",
    ],
)
def test_valid_program(source):
    assert Parser().parse(source) is not None


@pytest.mark.parametrize(
    ("source", "error_pos"),
    [
        ("end.", 0),
        ("begin begin end.", 15),
        ("begin end", 9),
        ("begin end. end", 11),
        ("begin begin end begin end end.", 16),
        ("begin x end.", 8),
        ("begin x := end.", 11),
        ("begin x := (1 end.", 14),
    ],
)
def test_invalid_program(source, error_pos):
    with pytest.raises(SyntaxError, match=rf"position {error_pos}$"):
        Parser().parse(source)


def test_expression_tree():
    (assignment,) = Parser().parse("begin x := -(2 + 3) * 4 end.")

    assert isinstance(assignment, Assign)
    product = assignment.expr
    assert isinstance(product, BinOp) and product.op.value == "*"
    negative = product.left
    assert isinstance(negative, UnaryOp) and negative.op.value == "-"
    addition = negative.operand
    assert isinstance(addition, BinOp) and addition.op.value == "+"
