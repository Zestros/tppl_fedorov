import os
from unittest.mock import patch

import pytest

from src.device import Device, DeviceError


termios = pytest.importorskip("termios")
tty = pytest.importorskip("tty")
FRAME = "F" + "FF0000" + "000000" * 7
FRAME_BYTES = (FRAME + "\n").encode("ascii")


@pytest.fixture
def port():
    master, slave = os.openpty()
    tty.setraw(slave)
    device = Device(os.ttyname(slave), timeout=0.1)
    os.set_blocking(master, False)
    simulator = os.fdopen(master, "r+b", buffering=0)
    try:
        yield device, simulator, slave
    finally:
        device.close()
        simulator.close()
        os.close(slave)


@pytest.fixture
def connection(port):
    device, simulator, _ = port
    simulator.write(b"READY\n")
    device.open()
    return device, simulator


def test_waits_for_ready_after_noise(port):
    device, simulator, _ = port
    simulator.write(b"\xff\nBooting device...\nNOT READY\nnoise\nREADY\r\nOK\n")

    device.send_frame(FRAME)

    assert device.started_at is not None
    assert simulator.readline() == FRAME_BYTES


def test_no_frame_without_ready(port):
    device, simulator, _ = port
    with patch("src.device.select", return_value=([], [], [])) as wait:
        with pytest.raises(DeviceError, match="время ожидания"):
            device.send_frame(FRAME)

    assert 4.9 < wait.call_args.args[-1] <= 5
    assert device.started_at is None
    assert not simulator.read(1)


@pytest.mark.parametrize("reply", [b"OK\n", b"READY\nOK\n", b"READY\r\nOK\r\n", b"READY\nREADY\nOK\n"])
def test_send_frame(connection, reply):
    device, simulator = connection
    simulator.write(reply)

    device.send_frame(FRAME)

    assert simulator.readline() == FRAME_BYTES


def test_second_frame_gets_its_own_reply(connection):
    device, simulator = connection
    simulator.write(b"READY\nOK\nERR\n")

    device.send_frame(FRAME)
    assert simulator.readline() == FRAME_BYTES

    with pytest.raises(DeviceError, match="ERR"):
        device.send_frame(FRAME)
    assert simulator.readline() == FRAME_BYTES


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (b"ERR\n", "ERR"),
        (b"READY\nERR\n", "ERR"),
        (b"NO\n", "Неизвестный ответ"),
        (b"\xff\n", "Неизвестный ответ"),
        (b"1234567", "Слишком длинный ответ"),
        (b"", "время ожидания"),
        (b"READY\n", "время ожидания"),
        (b"OK", "время ожидания"),
    ],
)
def test_reply_errors(connection, reply, error):
    device, simulator = connection
    simulator.write(reply)

    with pytest.raises(DeviceError, match=error):
        device.send_frame(FRAME)


def test_timeout_includes_writing_the_frame(connection):
    device, simulator = connection
    simulator.write(b"OK\n")
    with patch("src.device.monotonic", side_effect=[0, 0.05, 0.15]):
        with pytest.raises(DeviceError, match="время ожидания"):
            device.send_frame(FRAME)


def test_partial_write(connection):
    device, simulator = connection
    simulator.write(b"OK\n")
    original_write = os.write

    def write_in_chunks(fd, data):
        return original_write(fd, data[:7])

    with patch("src.device.os.write", write_in_chunks):
        device.send_frame(FRAME)

    assert simulator.readline() == FRAME_BYTES


@pytest.mark.parametrize(
    ("result", "message"),
    [(0, "отправить кадр"), (OSError("I/O"), "Ошибка обмена")],
)
def test_write_error(connection, result, message):
    device, _ = connection
    with patch("src.device.os.write", side_effect=[result]):
        with pytest.raises(DeviceError, match=message):
            device.send_frame(FRAME)


def test_disconnected_device(connection):
    device, simulator = connection
    simulator.write(b"OK\n")
    with patch("src.device.os.read", return_value=b""):
        with pytest.raises(DeviceError, match="потеряно"):
            device.send_frame(FRAME)


def test_missing_port(tmp_path):
    device = Device(str(tmp_path / "missing"))
    with pytest.raises(DeviceError, match="Не удалось открыть порт"):
        device.open()


def test_regular_file_is_not_a_port(tmp_path):
    path = tmp_path / "file.txt"
    path.write_text("test", encoding="utf-8")

    with pytest.raises(DeviceError, match="Не удалось открыть порт"):
        Device(str(path)).send_frame(FRAME)

    assert path.read_text(encoding="utf-8") == "test"


def test_open_configures_port(port):
    device, simulator, slave = port
    simulator.write(b"READY\n")
    fd = device.open()
    assert device.open() == fd

    _, _, flags, mode, input_speed, output_speed, _ = termios.tcgetattr(slave)
    assert input_speed == output_speed == termios.B115200
    assert flags & termios.CSIZE == termios.CS8
    assert not flags & (termios.PARENB | termios.CSTOPB)
    assert not mode & (termios.ECHO | termios.ICANON)


def test_close_restores_port(port):
    device, simulator, slave = port
    simulator.write(b"READY\n")
    before = termios.tcgetattr(slave)
    fd = device.open()

    device.close()

    with pytest.raises(OSError):
        os.fstat(fd)
    after = termios.tcgetattr(slave)
    assert after[4:6] == before[4:6]
    assert after[3] & termios.ICANON == before[3] & termios.ICANON


def test_can_reopen_after_configuration_error(port):
    device, simulator, _ = port
    with patch("src.device.termios.tcsetattr", side_effect=termios.error("disconnected")):
        with pytest.raises(DeviceError, match="Не удалось открыть порт"):
            device.open()

    simulator.write(b"READY\n")
    device.open()
