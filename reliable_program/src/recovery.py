"""Проверка лишних байтов при одном незавершённом get на соединение."""
import select
import socket


MAX_EXTRA = 4096


def peek_pending(sock: socket.socket, size: int = 1) -> bytes:
    """Проверить наличие данных без ожидания."""
    readable, _, _ = select.select([sock], [], [], 0)
    if not readable:
        return b""
    return sock.recv(size, socket.MSG_PEEK)


def read_tail(sock: socket.socket) -> bytes:
    """Захватить лишние байты для hex-журнала. Сокет после этого закроется."""
    return peek_pending(sock, MAX_EXTRA)
