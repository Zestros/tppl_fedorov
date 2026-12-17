import pytest

from src.led import Led


def test_initial_state():
    led = Led()

    assert led.is_on is False
    assert led.color == (0, 0, 0)
    assert led.brightness == 100
    assert led.effective_color() == (0, 0, 0)


def test_settings_do_not_turn_led_on():
    led = Led()
    led.set_color((255, 0, 0))
    assert led.is_on is False

    led.set_brightness(50)
    assert led.is_on is False
    assert led.color == (255, 0, 0)
    assert led.brightness == 50
    assert led.effective_color() == (0, 0, 0)


@pytest.mark.parametrize(
    ("color", "brightness", "expected"),
    [
        ((0, 0, 0), 100, (0, 0, 0)),
        ((255, 255, 255), 0, (0, 0, 0)),
        ((0, 170, 255), 100, (0, 170, 255)),
        ((255, 0, 0), 50, (128, 0, 0)),
        ((0, 170, 255), 80, (0, 136, 204)),
        ((1, 100, 255), 1, (1, 1, 3)),
        ((4, 5, 6), 25, (1, 2, 2)),
        ((255, 254, 253), 99, (253, 252, 251)),
    ],
)
def test_effective_color(color, brightness, expected):
    led = Led()
    led.set_color(color)
    led.set_brightness(brightness)
    led.turn_on()

    assert led.effective_color() == expected
    assert led.is_on is True
    assert led.color == color
    assert led.brightness == brightness


def test_turn_off_preserves_color_and_brightness():
    led = Led()
    led.set_color((255, 100, 1))
    led.set_brightness(50)
    led.turn_on()
    assert led.effective_color() == (128, 50, 1)

    led.turn_off()
    assert led.is_on is False
    assert led.effective_color() == (0, 0, 0)
    assert led.color == (255, 100, 1)
    assert led.brightness == 50

    led.turn_on()
    assert led.effective_color() == (128, 50, 1)


def test_changes_while_on_use_original_color():
    led = Led()
    led.turn_on()
    led.set_brightness(50)
    led.set_color((255, 0, 100))
    assert led.effective_color() == (128, 0, 50)

    led.set_brightness(0)
    assert led.is_on is True
    assert led.effective_color() == (0, 0, 0)

    led.set_brightness(100)
    assert led.effective_color() == (255, 0, 100)


def test_leds_have_independent_states():
    first = Led()
    second = Led()

    first.set_color((0, 255, 0))
    first.set_brightness(25)
    first.turn_on()

    assert second.is_on is False
    assert second.color == (0, 0, 0)
    assert second.brightness == 100
