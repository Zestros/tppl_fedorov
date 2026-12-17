from .nodes import (
    Program, Target, TimeUnit, SetColor, SetBrightness, TurnOn, TurnOff, Wait, Repeat,
)
from .token import Token
from .visitor import NodeVisitor


class SemanticError(Exception):

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


class SemanticAnalyzer(NodeVisitor):

    def __init__(self):
        self._count = 0
        self._errors: list[str] = []

    def check(self, program: Program) -> None:
        self._errors = []
        self.visit(program)
        if self._errors:
            raise SemanticError(self._errors)

    def _error(self, token: Token, message: str) -> None:
        self._errors.append(f"Строка {token.line}, столбец {token.column}: {message}")

    def _integer(self, token: Token) -> int | None:
        try:
            return int(token.value.lstrip("0") or "0")
        except ValueError:
            self._error(token, "слишком длинная запись целого числа")
            return None

    def visit_program(self, node: Program) -> None:
        count = self._integer(node.count)
        if count == 0:
            self._error(node.count, "количество светодиодов должно быть положительным")
        self._count = count or 0
        for statement in node.statements:
            self.visit(statement)

    def visit_target(self, node: Target) -> None:
        if node.is_all or self._count == 0:
            return

        index = self._integer(node.token)
        if index is not None and index >= self._count:
            self._error(
                node.token,
                f"индекс светодиода {index} вне диапазона 0..{self._count - 1}",
            )

    def visit_setcolor(self, node: SetColor) -> None:
        self.visit(node.target)

    def visit_setbrightness(self, node: SetBrightness) -> None:
        self.visit(node.target)
        brightness = self._integer(node.brightness)
        if brightness is not None and brightness > 100:
            self._error(node.brightness, f"яркость {brightness}% вне диапазона 0-100%")

    def visit_turnon(self, node: TurnOn) -> None:
        self.visit(node.target)

    def visit_turnoff(self, node: TurnOff) -> None:
        self.visit(node.target)

    def visit_timeunit(self, node: TimeUnit) -> int:
        return node.milliseconds

    def visit_wait(self, node: Wait) -> None:
        duration = self._integer(node.duration)
        if duration is not None and duration * self.visit(node.unit) > TimeUnit.MAX_WAIT_MS:
            self._error(
                node.duration,
                f"задержка {duration}{node.unit} превышает предел {TimeUnit.MAX_WAIT_MS} мс",
            )

    def visit_repeat(self, node: Repeat) -> None:
        for statement in node.statements:
            self.visit(statement)
