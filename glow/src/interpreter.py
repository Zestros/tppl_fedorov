from .led import Led
from .nodes import (
    Program, Target, TimeUnit, SetColor, SetBrightness, TurnOn, TurnOff, Wait, Repeat,
)
from .output import Output, TraceOutput
from .parser import Parser
from .semantic import SemanticAnalyzer
from .token import Token
from .visitor import NodeVisitor


class Interpreter(NodeVisitor):

    def __init__(self, output: Output | None = None):
        self._output = TraceOutput() if output is None else output
        self._leds: list[Led] = []
        self._time = 0

    def execute(self, program: Program | str) -> None:
        if isinstance(program, str):
            program = Parser().parse(program)
        SemanticAnalyzer().check(program)
        self.visit(program)

    def _integer(self, token: Token) -> int:
        return int(token.value.lstrip("0") or "0")

    def _emit(self) -> None:
        self._output.emit(self._leds, self._time)

    def visit_program(self, node: Program) -> None:
        self._leds = [Led() for _ in range(self._integer(node.count))]
        self._time = 0
        self._emit()
        for statement in node.statements:
            self.visit(statement)
        self._output.finish(self._time)

    def visit_target(self, node: Target) -> list[Led]:
        if node.is_all:
            return self._leds
        return [self._leds[self._integer(node.token)]]

    def visit_setcolor(self, node: SetColor) -> None:
        red, green, blue = bytes.fromhex(node.color.value[1:])
        for led in self.visit(node.target):
            led.set_color((red, green, blue))
        self._emit()

    def visit_setbrightness(self, node: SetBrightness) -> None:
        brightness = self._integer(node.brightness)
        for led in self.visit(node.target):
            led.set_brightness(brightness)
        self._emit()

    def visit_turnon(self, node: TurnOn) -> None:
        for led in self.visit(node.target):
            led.turn_on()
        self._emit()

    def visit_turnoff(self, node: TurnOff) -> None:
        for led in self.visit(node.target):
            led.turn_off()
        self._emit()

    def visit_timeunit(self, node: TimeUnit) -> int:
        return node.milliseconds

    def visit_wait(self, node: Wait) -> None:
        duration = self._integer(node.duration) * self.visit(node.unit)
        self._time += duration
        self._output.wait(duration)

    def visit_repeat(self, node: Repeat) -> None:
        if not node.statements:
            return
        for _ in range(self._integer(node.count)):
            for statement in node.statements:
                self.visit(statement)
