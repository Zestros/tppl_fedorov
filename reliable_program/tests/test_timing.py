import argparse
from contextlib import nullcontext
from threading import Event
from unittest.mock import Mock, call

import pytest

from main import duration_seconds
from src.protocol import ACCEL, recv_exact
from src.request import Request


@pytest.mark.parametrize("value", ["0", "-2", "nan", "inf", "-inf"])
def test_duration_must_be_positive_and_finite(value):
    with pytest.raises(argparse.ArgumentTypeError):
        duration_seconds(value)


def test_duration_can_be_fractional():
    assert duration_seconds("0.25") == 0.25


def test_partial_reads_share_one_deadline(monkeypatch):
    clock = iter([8.0, 9.5, 10.0])
    monkeypatch.setattr("src.protocol.monotonic", lambda: next(clock))
    sock = Mock()
    sock.recv.side_effect = [b"a", b"b"]

    with pytest.raises(TimeoutError):
        recv_exact(sock, 3, deadline=10.0)

    assert sock.settimeout.call_args_list == [call(2.0), call(0.5)]
    assert sock.recv.call_count == 2


def test_short_timeout_keeps_partial_data(monkeypatch):
    monkeypatch.setattr("src.protocol.monotonic", lambda: 5.0)
    sock = Mock()
    sock.recv.side_effect = [b"abc", TimeoutError(), b"def"]

    assert recv_exact(sock, 6, deadline=6.0, stop=Event()) == b"abcdef"


def test_expired_deadline_prevents_connection(monkeypatch):
    connect = Mock()
    monkeypatch.setattr("src.request.socket.create_connection", connect)
    monkeypatch.setattr("src.request.monotonic", lambda: 10.0)
    worker = Request("localhost", 5124, Mock(layout=ACCEL), Event())

    worker(deadline=10.0)

    connect.assert_not_called()


def test_stop_after_full_read_still_enqueues_packet(monkeypatch):
    stop = Event()
    output = Mock(layout=ACCEL)
    output.failed = Event()
    sock = Mock()

    def receive(size):
        if size == 7:
            return b"granted"
        stop.set()
        return ACCEL.pack(1, 2, 3, 4) + b"\x0a"

    sock.recv.side_effect = receive
    monkeypatch.setattr("src.request.socket.create_connection", lambda *a, **kw: nullcontext(sock))
    monkeypatch.setattr("src.request.monotonic", lambda: 1.0)
    monkeypatch.setattr("src.protocol.monotonic", lambda: 1.0)

    worker = Request("localhost", 5124, output, stop)
    worker(deadline=5.0)

    assert sock.sendall.call_args_list == [call(b"isu_pt"), call(b"get")]
    output.put.assert_called_once_with((1, 2, 3, 4))
    assert worker.received == worker.valid == 1
