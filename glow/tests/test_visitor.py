import pytest

from src.nodes import Node, SetColor
from src.parser import Parser
from src.visitor import NodeVisitor


def test_visit_dispatches_by_node_name():
    class ColorVisitor(NodeVisitor):
        def visit_setcolor(self, node: SetColor):
            return node.color

    (command,) = Parser().parse("leds 1; set all color #ABCDEF;").statements

    assert ColorVisitor().visit(command) is command.color


def test_missing_visitor():
    with pytest.raises(ValueError, match="no visitor for Node"):
        NodeVisitor().visit(Node())
