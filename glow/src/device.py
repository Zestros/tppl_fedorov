import os
from select import select
from time import monotonic

try:
    import termios
except ImportError:
    termios = None


class DeviceError(RuntimeError):
    pass


class Device:

    def __init__(self, port: str, timeout: float = 1.0):
        self._port = port
        self._timeout = timeout
        self._fd: int | None = None
        self._settings = None
        self._first_frame = True

    def open(self) -> int:
        if self._fd is not None:
            return self._fd
        if termios is None:
            raise DeviceError("Для работы с портом требуется posix система")

        try:
            self._fd = os.open(self._port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            self._settings = termios.tcgetattr(self._fd)
            flags = termios.CS8 | termios.CREAD | termios.CLOCAL
            speed = termios.B115200
            controls = self._settings[6].copy()
            controls[termios.VMIN] = 1
            controls[termios.VTIME] = 0
            settings = [0, 0, flags, 0, speed, speed, controls]
            termios.tcsetattr(self._fd, termios.TCSANOW, settings)
            self._first_frame = True
            return self._fd
        except (OSError, termios.error) as exc:
            self.close()
            raise DeviceError(f"Не удалось открыть порт «{self._port}». {exc}") from exc

    def close(self) -> None:
        if self._fd is None:
            return

        fd, self._fd = self._fd, None
        try:
            if self._settings is not None:
                termios.tcsetattr(fd, termios.TCSANOW, self._settings)
        except (OSError, termios.error):
            pass
        finally:
            self._settings = None
            os.close(fd)

    def _wait(self, readers: list[int], writers: list[int], deadline: float) -> None:
        remaining = deadline - monotonic()
        if remaining > 0:
            readable, writable, _ = select(readers, writers, [], remaining)
            if readable or writable:
                return
        raise DeviceError(f"Истекло время ожидания на порту «{self._port}».")

    def _read_response(self, fd: int, deadline: float) -> bytes:
        response = bytearray()
        while len(response) < len(b"READY\r\n"):
            self._wait([fd], [], deadline)
            char = os.read(fd, 1)
            if not char:
                raise DeviceError(f"Соединение с устройством «{self._port}» потеряно.")
            if char == b"\n":
                return bytes(response).removesuffix(b"\r")
            response.extend(char)
        raise DeviceError("Слишком длинный ответ устройства.")

    def send_frame(self, frame: str) -> None:
        fd = self.open()
        data = (frame + "\n").encode("ascii")
        deadline = monotonic() + self._timeout
        try:
            while data:
                self._wait([], [fd], deadline)
                written = os.write(fd, data)
                if written == 0:
                    raise DeviceError("Не удалось отправить кадр.")
                data = data[written:]

            response = self._read_response(fd, deadline)
            if self._first_frame and response == b"READY":
                response = self._read_response(fd, deadline)
            self._first_frame = False
        except OSError as exc:
            raise DeviceError(f"Ошибка обмена через порт «{self._port}». {exc}") from exc

        if response == b"ERR":
            raise DeviceError("Устройство отклонило кадр (ERR).")
        if response != b"OK":
            raise DeviceError(f"Неизвестный ответ устройства: {response!r}.")
