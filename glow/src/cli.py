import argparse
from contextlib import closing
from pathlib import Path
from typing import NoReturn

from .device import Device
from .interpreter import Interpreter
from .output import DeviceOutput
from .semantic import SemanticError


class CliArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(
            1,
            f"Проверьте аргументы команды. {message}\n"
            f"Пример запуска — python3 {self.prog} demo.glow\n",
        )


def main() -> None:
    parser = CliArgumentParser(
        prog="main.py",
        description="Выполняет программу Glow в режиме симуляции или на устройстве.",
    )
    parser.add_argument(
        "file",
        type=Path,
        metavar="ФАЙЛ",
        help="путь к файлу с программой в кодировке UTF-8",
    )
    parser.add_argument(
        "--port",
        metavar="ПОРТ",
        help="последовательный порт устройства (например, /dev/pts/13). Без порта выводится трасса",
    )
    args = parser.parse_args()

    try:
        source = args.file.read_text(encoding="utf-8")
    except FileNotFoundError:
        parser.exit(1, f"Файл «{args.file}» не найден.\n")
    except IsADirectoryError:
        parser.exit(1, f"Путь «{args.file}» ведёт к каталогу. Укажи файл программы.\n")
    except PermissionError:
        parser.exit(1, f"Нет прав на чтение файла «{args.file}».\n")
    except UnicodeDecodeError:
        parser.exit(1, f"Не удалось прочитать «{args.file}». Сохрани файл в UTF-8.\n")
    except OSError as exc:
        parser.exit(1, f"Не удалось прочитать «{args.file}». {exc.strerror or exc}\n")

    try:
        if args.port is None:
            Interpreter().execute(source)
        else:
            with closing(Device(args.port)) as device:
                Interpreter(DeviceOutput(device)).execute(source)
    except (SyntaxError, SemanticError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
