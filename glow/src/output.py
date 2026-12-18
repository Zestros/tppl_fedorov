import time
from typing import Protocol
from time import monotonic
from .device import Device, DeviceError
from .led import Led


class Output(Protocol):

    def emit(self, leds: list[Led], time: int) -> None: ...

    def wait(self, duration: int) -> None: ...

    def finish(self, time: int) -> None: ...


class TraceOutput(Output):

    def emit(self, leds: list[Led], time: int) -> None:
        states = []
        for index, led in enumerate(leds):
            state = "on" if led.is_on else "off"
            color = bytes(led.color).hex().upper()
            states.append(
                f"LED {index} {state}, color #{color}, brightness {led.brightness}%"
            )
        print(f"{time}ms: " + "; ".join(states))

    def wait(self, duration: int) -> None:
        pass

    def finish(self, time: int) -> None:
        print(f"Время завершения программы {time} ms.")


class DeviceOutput(Output):

    LED_COUNT = 8

    def __init__(self, device: Device):
        self._device = device

    def emit(self, leds: list[Led], time: int) -> None:
        if len(leds) > self.LED_COUNT:
            raise DeviceError(f"Устройство поддерживает не более {self.LED_COUNT} светодиодов.")

        colors = [bytes(led.effective_color()).hex().upper() for led in leds]
        colors.extend(["000000"] * (self.LED_COUNT - len(leds)))
        self._device.send_frame("F" + "".join(colors))

    def wait(self, duration: int) -> None:
        time.sleep(duration / 1000)

    def finish(self, time: int) -> None:
        print(f"Виртуальное время: {time} ms.")

        if self._device.started_at is not None:
            elapsed = monotonic() - self._device.started_at
            print(f"Реальное время: {elapsed * 1000:.0f} ms.")
