import socket
import sys
from threading import Event
from time import monotonic

from .csv_writer import CsvWriter
from .protocol import parse_packet, read_packet, recv_exact


IO_TIMEOUT = 2.0
RETRY_DELAY = 0.2


class Request:
    def __init__(self, host: str, port: int, output: CsvWriter, stop: Event):
        self.host = host
        self.port = port
        self.layout = output.layout
        self.output = output
        self.stop = stop
        self.received = 0
        self.valid = 0

    def running(self, deadline: float) -> bool:
        return (
            not self.stop.is_set()
            and not self.output.failed.is_set()
            and monotonic() < deadline
        )

    def __call__(self, deadline: float) -> None:
        while self.running(deadline):
            timeout = min(IO_TIMEOUT, deadline - monotonic())
            if timeout <= 0:
                return
            try:
                with socket.create_connection((self.host, self.port), timeout=timeout) as sock:
                    if not self.running(deadline):
                        return
                    auth_end = self.send(sock, b"isu_pt", deadline)
                    if recv_exact(sock, len(b"granted"), auth_end, self.stop) != b"granted":
                        raise ConnectionError("Сервер не подтвердил доступ")

                    while self.running(deadline):
                        packet_end = self.send(sock, b"get", deadline)
                        packet = read_packet(sock, self.layout, packet_end, self.stop)
                        self.process_packet(packet)

            except OSError as error:
                if not self.running(deadline):
                    return
                print(f"{self.host}:{self.port} — {error}", file=sys.stderr)
                self.stop.wait(min(RETRY_DELAY, max(0, deadline - monotonic())))

    def send(self, sock: socket.socket, command: bytes, deadline: float) -> float:
        """Отправка команды и весь ответ делят один лимит времени."""
        now = monotonic()
        timeout = min(IO_TIMEOUT, deadline - now)
        if timeout <= 0 or self.stop.is_set():
            raise TimeoutError("Сбор остановлен")
        sock.settimeout(timeout)
        sock.sendall(command)
        return now + timeout

    def process_packet(self, packet: bytes) -> None:
        self.received += 1
        data = parse_packet(packet, self.layout)
        if data is not None:
            self.valid += 1
            self.output.put(data)
