import sys
from contextlib import nullcontext
from threading import Event
from unittest.mock import Mock, call

import pytest

import main
from src.protocol import ACCEL
from src.request import Request


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "abc"])
def test_invalid_timeout_is_rejected(monkeypatch, value):
    monkeypatch.setattr(sys, "argv", ["main.py", "--timeout", value])
    collect = Mock()
    monkeypatch.setattr(main, "collect", collect)

    with pytest.raises(SystemExit) as error:
        main.main()

    assert error.value.code == 2
    collect.assert_not_called()


@pytest.mark.parametrize(
    "args, timeout, verbose",
    [([], 2.0, False), (["--timeout", "0.8", "--verbose"], 0.8, True)],
)
def test_cli_passes_options(monkeypatch, args, timeout, verbose):
    monkeypatch.setattr(sys, "argv", ["main.py", *args])
    collect = Mock(return_value=True)
    monkeypatch.setattr(main, "collect", collect)

    main.main()

    assert collect.call_args.kwargs == {"timeout": timeout, "verbose": verbose}


@pytest.mark.parametrize("deadline, limit", [(20.0, 0.75), (10.25, 0.25)])
def test_send_respects_timeout_and_deadline(monkeypatch, deadline, limit):
    monkeypatch.setattr("src.request.monotonic", lambda: 10.0)
    worker = Request("localhost", 5124, Mock(layout=ACCEL), Event(), timeout=0.75)
    sock = Mock()

    end = worker.send(sock, b"get", deadline)

    assert end == 10.0 + limit
    sock.settimeout.assert_called_once_with(limit)
    sock.sendall.assert_called_once_with(b"get")


@pytest.mark.parametrize("verbose", [True, False])
def test_partial_timeout_logging(monkeypatch, capsys, verbose):
    now = 10.0
    monkeypatch.setattr("src.request.monotonic", lambda: now)
    monkeypatch.setattr("src.protocol.monotonic", lambda: now)
    stop = Event()
    monkeypatch.setattr(stop, "wait", lambda seconds: stop.set())
    output = Mock(layout=ACCEL, failed=Event())
    sock = Mock()

    def receive(size):
        nonlocal now
        if size == 7:
            return b"granted"
        now += 1.0
        return b"abc"

    sock.recv.side_effect = receive
    connect = Mock(return_value=nullcontext(sock))
    monkeypatch.setattr("src.request.socket.create_connection", connect)
    worker = Request("localhost", 5124, output, stop, timeout=1.0,
                     verbose=verbose, started=10.0)
    worker(deadline=20.0)

    connect.assert_called_once_with(("localhost", 5124), timeout=1.0)
    assert sock.sendall.call_args_list == [call(b"isu_pt"), call(b"get")]
    assert worker.received == worker.valid == 0
    output.put.assert_not_called()
    captured = capsys.readouterr()
    assert captured.out == ""
    if verbose:
        assert "AUTH granted" in captured.err
        assert "[1.000s]" in captured.err
        assert "GET TimeoutError" in captured.err
        assert "3/21" in captured.err
    else:
        assert captured.err == ""
