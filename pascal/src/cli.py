import argparse
import json
from pathlib import Path
from typing import NoReturn

from .interpreter import Interpreter


class CliArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(
            1,
            f"Проверь аргументы команды. {message}\n"
            f"Пример запуска — python3 {self.prog} demo.pas\n",
        )


def main() -> None:
    parser = CliArgumentParser(
        prog="main.py",
        description="Выполняет программу Pascal и выводит результат в формате JSON.",
    )
    parser.add_argument(
        "file",
        type=Path,
        metavar="ФАЙЛ",
        help="путь к файлу с программой в кодировке UTF-8",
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
        result = Interpreter().eval(source)
        output = json.dumps(result, sort_keys=True, allow_nan=False)
    except (SyntaxError, RuntimeError, ArithmeticError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")

    print(output)
