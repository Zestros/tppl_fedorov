from unittest.mock import Mock, patch

import pytest

from src.device import Device, DeviceError
from src.led import Led
from src.output import DeviceOutput, TraceOutput


@pytest.mark.parametrize(
    ("is_on", "brightness", "expected"),
    [
        (False, 50, "off, color #FF000A, brightness 50%"),
        (True, 50, "on, color #FF000A, brightness 50%"),
        (True, 0, "on, color #FF000A, brightness 0%"),
    ],
)
def test_trace_uses_stored_color(is_on, brightness, expected, capsys):
    led = Led()
    led.set_color((255, 0, 10))
    led.set_brightness(brightness)
    if is_on:
        led.turn_on()

    TraceOutput().emit([led], 125)
    assert capsys.readouterr().out == f"125ms: LED 0 {expected}\n"


def test_trace_shows_all_leds_with_one_timestamp(capsys):
    first, second = Led(), Led()
    second.set_color((0, 170, 255))
    second.turn_on()

    TraceOutput().emit([first, second], 500)
    assert capsys.readouterr().out == (
        "500ms: LED 0 off, color #000000, brightness 100%; "
        "LED 1 on, color #00AAFF, brightness 100%\n"
    )


def test_wait_does_not_sleep_or_print(capsys):
    with patch("time.sleep") as sleep:
        TraceOutput().wait(500)

    sleep.assert_not_called()
    assert capsys.readouterr().out == ""


def test_finish_prints_total_time(capsys):
    TraceOutput().finish(3000)
    assert capsys.readouterr().out == "Время завершения программы 3000 ms.\n"


def test_device_output_uses_effective_colors_and_pads_frame():
    device = Mock(spec=Device)
    leds = [Led(), Led(), Led()]
    leds[0].set_color((255, 0, 1))
    leds[0].set_brightness(50)
    leds[0].turn_on()
    leds[1].set_color((255, 255, 255))
    leds[2].set_color((0, 170, 255))
    leds[2].turn_on()

    DeviceOutput(device).emit(leds, 500)

    device.send_frame.assert_called_once_with("F80000100000000AAFF" + "000000" * 5)


def test_device_output_uses_all_eight_leds():
    device = Mock(spec=Device)
    leds = [Led() for _ in range(8)]
    for led in leds:
        led.set_color((255, 0, 0))
        led.turn_on()

    DeviceOutput(device).emit(leds, 0)

    device.send_frame.assert_called_once_with("F" + "FF0000" * 8)


def test_device_output_rejects_too_many_leds():
    device = Mock(spec=Device)
    with pytest.raises(DeviceError, match="не более 8"):
        DeviceOutput(device).emit([Led() for _ in range(9)], 0)

    device.send_frame.assert_not_called()


@pytest.mark.parametrize(("duration", "seconds"), [(0, 0), (250, 0.25), (1500, 1.5)])
def test_device_output_waits_in_seconds(duration, seconds):
    output = DeviceOutput(Mock(spec=Device))
    with patch("src.output.time.sleep") as sleep:
        output.wait(duration)

    sleep.assert_called_once_with(seconds)


def test_device_finish_preserves_last_frame(capsys):
    device = Mock(spec=Device)
    device.started_at = 10.0
    with patch("src.output.monotonic", return_value=10.525):
        DeviceOutput(device).finish(500)
    device.send_frame.assert_not_called()
    assert capsys.readouterr().out == "Виртуальное время: 500 ms.\nРеальное время: 525 ms.\n"
