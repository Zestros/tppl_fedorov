from .nodes import Node


class NodeVisitor:

    def visit(self, node: Node):
        method_name = f"visit_{type(node).__name__.lower()}"
        visitor = getattr(self, method_name, None)
        if visitor is None:
            raise ValueError(f"no visitor for {type(node).__name__}")
        return visitor(node)
