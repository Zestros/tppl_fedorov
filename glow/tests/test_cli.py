import runpy
import sys
from pathlib import Path
from unittest.mock import call, patch

import pytest

from src.cli import main
from src.device import DeviceError


@pytest.fixture
def cli_file(tmp_path, monkeypatch):
    path = tmp_path / "input.glow"
    monkeypatch.setattr(sys, "argv", ["main.py", str(path)])
    return path


def test_cli_prints_trace(cli_file, capsys):
    cli_file.write_text(
        "leds 1; // красный\nset 0 color #ff0000; on all; wait 1s; off 0;",
        encoding="utf-8",
    )

    main()

    stdout, stderr = capsys.readouterr()
    assert stdout == (
        "0ms: LED 0 off, color #000000, brightness 100%\n"
        "0ms: LED 0 off, color #FF0000, brightness 100%\n"
        "0ms: LED 0 on, color #FF0000, brightness 100%\n"
        "1000ms: LED 0 off, color #FF0000, brightness 100%\n"
        "Время завершения программы 1000 ms.\n"
    )
    assert stderr == ""


def test_cli_help(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--help"])
    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 0
    assert "Glow" in stdout
    assert "ФАЙЛ" in stdout
    assert "--port" in stdout
    assert stderr == ""


@pytest.mark.parametrize("args", [[], ["one.glow", "two.glow"], ["--unknown"], ["demo.glow", "--port"]])
def test_cli_reports_invalid_arguments(monkeypatch, capsys, args):
    monkeypatch.setattr(sys, "argv", ["main.py", *args])
    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert "python3 main.py demo.glow" in stderr


@pytest.mark.parametrize(
    ("problem", "diagnostic"),
    [
        ("missing", "Файл «{path}» не найден."),
        ("directory", "Путь «{path}» ведёт к каталогу. Укажи файл программы."),
        ("encoding", "Не удалось прочитать «{path}». Сохрани файл в UTF-8."),
    ],
)
def test_cli_reports_invalid_file(cli_file, capsys, problem, diagnostic):
    if problem == "directory":
        cli_file.mkdir()
    elif problem == "encoding":
        cli_file.write_bytes(b"\xff\xfe")

    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert stderr == diagnostic.format(path=cli_file) + "\n"


@pytest.mark.parametrize(
    ("exception", "diagnostic"),
    [
        (PermissionError(), "Нет прав на чтение файла «{path}»."),
        (OSError(5, "Ошибка ввода-вывода"), "Не удалось прочитать «{path}». Ошибка ввода-вывода"),
    ],
)
def test_cli_reports_read_error(cli_file, capsys, exception, diagnostic):
    with patch.object(Path, "read_text", side_effect=exception):
        with pytest.raises(SystemExit) as error:
            main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert stderr == diagnostic.format(path=cli_file) + "\n"


@pytest.mark.parametrize(
    ("source", "diagnostic"),
    [
        ("leds 1;\n  @", "Строка 2, столбец 3: недопустимый символ '@'"),
        ("leds 1;\non 0", "Строка 2, столбец 5: ожидается ';', получено конец файла"),
        (
            "leds 3;\nset 5 brightness 150%;",
            "Строка 2, столбец 5: индекс светодиода 5 вне диапазона 0..2\n"
            "Строка 2, столбец 18: яркость 150% вне диапазона 0-100%",
        ),
    ],
)
def test_cli_reports_source_error(cli_file, capsys, source, diagnostic):
    cli_file.write_text(source, encoding="utf-8")

    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert stderr == diagnostic + "\n"


def test_main_entry_point(tmp_path, monkeypatch, capsys):
    script = Path(__file__).resolve().parents[1] / "main.py"
    monkeypatch.chdir(tmp_path)
    path = Path("моя программа.glow")
    path.write_text("leds 1; wait 25ms;", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(script), str(path)])

    runpy.run_path(str(script))
    assert capsys.readouterr() == ("", "")

    runpy.run_path(str(script), run_name="__main__")
    stdout, stderr = capsys.readouterr()
    assert stdout == (
        "0ms: LED 0 off, color #000000, brightness 100%\n"
        "Время завершения программы 25 ms.\n"
    )
    assert stderr == ""


def test_cli_sends_frames_and_closes_port(cli_file, capsys, monkeypatch):
    cli_file.write_text(
        "leds 1; set 0 color #ff0000; on all; wait 250ms; off all;", encoding="utf-8"
    )
    monkeypatch.setattr(sys, "argv", ["main.py", "--port", "/dev/pts/13", str(cli_file)])

    with patch("src.cli.Device", autospec=True) as device, patch("src.output.time.sleep") as sleep:
        device.return_value.started_at = 10.0
        with patch("src.output.monotonic", return_value=10.26):
            main()

    device.assert_called_once_with("/dev/pts/13")
    black = "F" + "000000" * 8
    red = "FFF0000" + "000000" * 7
    assert device.return_value.method_calls == [
        call.send_frame(black),
        call.send_frame(black),
        call.send_frame(red),
        call.send_frame(black),
        call.close(),
    ]
    sleep.assert_called_once_with(0.25)
    assert capsys.readouterr() == ("Виртуальное время: 250 ms.\nРеальное время: 260 ms.\n", "")


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("leds 1; on 0", "ожидается ';'"),
        ("leds 1; on 1;", "вне диапазона"),
        ("leds 9;", "не более 8"),
    ],
)
def test_cli_rejects_program_before_opening_port(cli_file, capsys, source, message):
    cli_file.write_text(source, encoding="utf-8")
    sys.argv.extend(["--port", "/dev/pts/13"])

    with patch("src.device.Device.open") as open_port:
        with pytest.raises(SystemExit) as error:
            main()

    open_port.assert_not_called()
    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert message in stderr


def test_cli_reports_device_error_and_closes_port(cli_file, capsys):
    cli_file.write_text("leds 1; on 0;", encoding="utf-8")
    sys.argv.extend(["--port", "/dev/pts/13"])

    with patch("src.cli.Device", autospec=True) as device:
        device.return_value.send_frame.side_effect = DeviceError("Ответ ERR")
        with pytest.raises(SystemExit) as error:
            main()

    assert error.value.code == 1
    assert capsys.readouterr() == ("", "Ответ ERR\n")
    device.return_value.send_frame.assert_called_once()
    device.return_value.close.assert_called_once_with()


def test_cli_without_port_allows_more_than_eight_leds(cli_file, capsys):
    cli_file.write_text("leds 9;", encoding="utf-8")

    with patch("src.cli.Device") as device:
        main()

    device.assert_not_called()
    stdout, stderr = capsys.readouterr()
    assert "LED 8 off" in stdout
    assert stderr == ""
