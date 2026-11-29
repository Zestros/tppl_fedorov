import sys

import pytest

from src.cli import main


@pytest.fixture
def cli_file(tmp_path, monkeypatch):
    path = tmp_path / "input.txt"
    monkeypatch.setattr(sys, "argv", ["main.py", str(path)])
    return path


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("BEGIN END.", "{}"),
        ("BEGIN y := 22 / 2; x := 17 END.", '{"x": 17, "y": 11.0}'),
    ],
)
def test_cli_prints_json(cli_file, capsys, source, expected):
    cli_file.write_text(source, encoding="utf-8")

    main()

    stdout, stderr = capsys.readouterr()
    assert stdout == expected + "\n"
    assert stderr == ""


def test_cli_reports_missing_file(cli_file, capsys):
    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert stderr == f"Файл «{cli_file}» не найден.\n"


def test_cli_reports_missing_argument(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])

    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert "python3 main.py demo.pas" in stderr


@pytest.mark.parametrize(
    ("source", "diagnostic"),
    [
        ("BEGIN\n    x := @\nEND.", "2:10: lexical: bad token '@'"),
        ("BEGIN\n    x := 1\n    y := 2\nEND.", "3:5: syntax: expected ';'"),
        ("BEGIN\n    x := 1 / 0\nEND.", "2:12: runtime: division by zero"),
    ],
)
def test_cli_reports_source_error(cli_file, capsys, source, diagnostic):
    cli_file.write_text(source, encoding="utf-8")

    with pytest.raises(SystemExit) as error:
        main()

    stdout, stderr = capsys.readouterr()
    assert error.value.code == 1
    assert stdout == ""
    assert stderr == f"{cli_file}:{diagnostic}\n"
