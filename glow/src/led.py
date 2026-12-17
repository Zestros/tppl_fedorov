from math import ceil


RGB = tuple[int, int, int]


class Led:

    def __init__(self):
        self.is_on = False
        self.color: RGB = (0, 0, 0)
        self.brightness = 100

    def turn_on(self) -> None:
        self.is_on = True

    def turn_off(self) -> None:
        self.is_on = False

    def set_color(self, color: RGB) -> None:
        self.color = color

    def set_brightness(self, brightness: int) -> None:
        self.brightness = brightness

    def effective_color(self) -> RGB:
        if not self.is_on:
            return (0, 0, 0)

        return tuple(ceil(component * self.brightness / 100) for component in self.color)
