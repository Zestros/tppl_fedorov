import socket
import sys
from threading import Event, current_thread
from time import monotonic

from .csv_writer import CsvWriter
from .protocol import parse_packet, read_packet, recv_exact
from .recovery import read_tail


DEFAULT_TIMEOUT = 2.0
RETRY_DELAY = 0.2


class Request:
    def __init__(
        self, host: str, port: int, output: CsvWriter, stop: Event, *,
        timeout: float = DEFAULT_TIMEOUT, verbose: bool = False, started: float | None = None,
        dump_hex: bool = False,
    ):
        self.host = host
        self.port = port
        self.layout = output.layout
        self.output = output
        self.stop = stop
        self.timeout = timeout
        self.verbose = verbose
        self.dump_hex = dump_hex
        self.gets = 0
        self.session = 0
        self.packet_no = 0
        self.started = monotonic() if started is None else started
        self.received = 0
        self.valid = 0

    def log(self, stage: str, message: str) -> None:
        if stage != "HEX" and not self.verbose:
            return
        elapsed = monotonic() - self.started
        sys.stderr.write(
            f"[{elapsed:.3f}s] [{current_thread().name}] "
            f"{self.host}:{self.port} {stage} {message}\n"
        )

    def running(self, deadline: float) -> bool:
        return (
            not self.stop.is_set()
            and not self.output.failed.is_set()
            and monotonic() < deadline
        )

    def __call__(self, deadline: float) -> None:
        while self.running(deadline):
            timeout = min(self.timeout, deadline - monotonic())
            if timeout <= 0:
                return
            stage = "CONNECT"
            try:
                with socket.create_connection((self.host, self.port), timeout=timeout) as sock:
                    if not self.running(deadline):
                        return
                    stage = "AUTH"
                    auth_end = self.send(sock, b"isu_pt", deadline)
                    if recv_exact(sock, len(b"granted"), auth_end, self.stop) != b"granted":
                        raise ConnectionError("Сервер не подтвердил доступ")

                    self.session += 1
                    self.packet_no = 0
                    self.log(stage, "granted")

                    stage = "GET"
                    self.poll(sock, deadline)

            except OSError as error:
                if not self.running(deadline):
                    return
                self.log(stage, f"{type(error).__name__} — {error}")
                self.stop.wait(min(RETRY_DELAY, max(0, deadline - monotonic())))

    def poll(self, sock: socket.socket, deadline: float) -> None:
        while self.running(deadline):
            packet_end = self.send(sock, b"get", deadline)
            self.gets += 1
            packet = read_packet(sock, self.layout, packet_end, self.stop)

            if not self.process_packet(packet + read_tail(sock)):
                self.log("RECONNECT", "Некорректный ответ, переподключение")
                return

    def send(self, sock: socket.socket, command: bytes, deadline: float) -> float:
        """Отправка команды и весь ответ делят один лимит времени."""
        now = monotonic()
        timeout = min(self.timeout, deadline - now)
        if timeout <= 0 or self.stop.is_set():
            raise TimeoutError("Сбор остановлен")
        sock.settimeout(timeout)
        sock.sendall(command)
        return now + timeout

    def process_packet(self, packet: bytes) -> bool:
        self.received += 1
        data = parse_packet(packet, self.layout)
        if self.dump_hex:
            self.packet_no += 1
            status = "OK" if data is not None else "BAD"
            self.log(
                "HEX",
                f"session={self.session} n={self.packet_no} len={len(packet)} "
                f"{status} expected={sum(packet[:-1]) % 256:02x} data={packet.hex(' ')}",
            )
        if data is not None:
            self.valid += 1
            self.output.put(data)
        return data is not None
