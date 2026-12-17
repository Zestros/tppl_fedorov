import pytest

from src.interpreter import Interpreter
from src.parser import Parser
from src.semantic import SemanticError


class RecordingOutput:

    def __init__(self):
        self.events = []

    def emit(self, leds, time):
        states = [(led.is_on, led.color, led.brightness) for led in leds]
        self.events.append(("emit", time, states))

    def wait(self, duration):
        self.events.append(("wait", duration))

    def finish(self, time):
        self.events.append(("finish", time))


def test_trace_from_specification(capsys):
    Interpreter().execute(
        "leds 1;\n"
        "set 0 color #FF0000;\n"
        "on 0;\n"
        "wait 500ms;\n"
        "off 0;"
    )

    assert capsys.readouterr().out == (
        "0ms: LED 0 off, color #000000, brightness 100%\n"
        "0ms: LED 0 off, color #FF0000, brightness 100%\n"
        "0ms: LED 0 on, color #FF0000, brightness 100%\n"
        "500ms: LED 0 off, color #FF0000, brightness 100%\n"
        "Время завершения программы 500 ms.\n"
    )


def test_all_emits_one_complete_state_per_command():
    output = RecordingOutput()
    program = Parser().parse(
        "leds 3; set all color #00aAfF; set all brightness 80%; on all; off all;"
    )
    Interpreter(output).execute(program)

    black = (0, 0, 0)
    blue = (0, 170, 255)
    assert output.events == [
        ("emit", 0, [(False, black, 100)] * 3),
        ("emit", 0, [(False, blue, 100)] * 3),
        ("emit", 0, [(False, blue, 80)] * 3),
        ("emit", 0, [(True, blue, 80)] * 3),
        ("emit", 0, [(False, blue, 80)] * 3),
        ("finish", 0),
    ]


def test_single_target_preserves_settings_after_off():
    output = RecordingOutput()
    Interpreter(output).execute(
        "leds 2; set 1 color #ff0100; set 1 brightness 50%; on 1; off 1; on 1;"
    )

    first = (False, (0, 0, 0), 100)
    color = (255, 1, 0)
    assert output.events[-4:] == [
        ("emit", 0, [first, (True, color, 50)]),
        ("emit", 0, [first, (False, color, 50)]),
        ("emit", 0, [first, (True, color, 50)]),
        ("finish", 0),
    ]


@pytest.mark.parametrize(
    ("body", "delays"),
    [
        ("", []),
        ("wait 0ms;", [0]),
        ("wait 1s; wait 250 ms; wait 2 s;", [1000, 250, 2000]),
        ("repeat 0 { on all; wait 5s; } repeat 2 {}", []),
        ("repeat 3 { wait 500ms; wait 500ms; }", [500, 500] * 3),
        ("repeat 2 { wait 1s; repeat 3 { wait 5ms; } }", [1000, 5, 5, 5] * 2),
        ("wait 10800s; wait 1ms;", [10800000, 1]),
    ],
)
def test_virtual_time(body, delays):
    output = RecordingOutput()
    Interpreter(output).execute("leds 1; " + body)

    assert output.events == [
        ("emit", 0, [(False, (0, 0, 0), 100)]),
        *(("wait", delay) for delay in delays),
        ("finish", sum(delays)),
    ]


def test_nested_repeats_keep_state_and_time():
    output = RecordingOutput()
    Interpreter(output).execute(
        "leds 1; repeat 2 { on 0; repeat 2 { wait 50ms; } off 0; wait 1s; } on 0;"
    )

    off = [(False, (0, 0, 0), 100)]
    on = [(True, (0, 0, 0), 100)]
    assert [event for event in output.events if event[0] == "emit"] == [
        ("emit", 0, off),
        ("emit", 0, on),
        ("emit", 100, off),
        ("emit", 1100, on),
        ("emit", 1200, off),
        ("emit", 2200, on),
    ]


@pytest.mark.parametrize(
    ("source", "error"),
    [
        ("leds 1; on all; wait 1s", SyntaxError),
        ("leds 1; on all; repeat 0 { off 1; }", SemanticError),
        ("leds 1; wait 100ms; set all brightness 101%;", SemanticError),
    ],
)
def test_invalid_program_produces_no_events(source, error):
    output = RecordingOutput()
    with pytest.raises(error):
        Interpreter(output).execute(source)

    assert output.events == []


def test_execute_resets_time_and_leds():
    output = RecordingOutput()
    interpreter = Interpreter(output)
    interpreter.execute("leds 2; set all color #FFFFFF; on all; wait 1s;")
    output.events.clear()
    interpreter.execute("leds 1;")

    assert output.events == [
        ("emit", 0, [(False, (0, 0, 0), 100)]),
        ("finish", 0),
    ]
