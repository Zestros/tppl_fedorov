import socket
import struct
from threading import Event
from time import monotonic


TEMP_PRESSURE = struct.Struct(">Qfh")
ACCEL = struct.Struct(">Qiii")


def recv_exact(
    sock: socket.socket, size: int, deadline: float | None = None, stop: Event | None = None
) -> bytes:
    data = bytearray()

    while len(data) < size:
        if stop is not None and stop.is_set():
            raise TimeoutError("Сбор остановлен")
        if deadline is not None:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Истекло время чтения ответа, получено {len(data)}/{size} байт")
            sock.settimeout(min(remaining, 0.1) if stop is not None else remaining)

        try:
            chunk = sock.recv(size - len(data))
        except TimeoutError:
            if stop is None or deadline is None:
                raise
            continue

        if not chunk:
            raise ConnectionError(
                f"Соединение закрыто: получено {len(data)} из {size} байт"
            )
        data.extend(chunk)

    return bytes(data)


def read_packet(
    sock: socket.socket, layout: struct.Struct, deadline: float, stop: Event
) -> bytes:
    return recv_exact(sock, layout.size + 1, deadline, stop)


def parse_packet(packet: bytes, layout: struct.Struct) -> tuple | None:
    if len(packet) != layout.size + 1:
        return None

    payload = packet[:-1]
    checksum = packet[-1]
    if sum(payload) % 256 != checksum:
        return None

    return layout.unpack(payload)
