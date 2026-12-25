import argparse
import math
import signal

from src.collector import collect
from src.request import DEFAULT_TIMEOUT


def duration_seconds(value: str) -> float:
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("Укажите положительное конечное число секунд")
    return seconds


def main() -> None:
    parser = argparse.ArgumentParser(description="Параллельный опрос двух датчиков")
    parser.add_argument("--host", default="84.237.21.36", help="IP-адрес датчиков")
    parser.add_argument(
        "--connections", type=int, choices=range(1, 5), default=4,
        help="Количество соединений на каждый сервер",
    )
    parser.add_argument(
        "--duration", type=duration_seconds, default=60.0, metavar="SECONDS",
        help="Время сбора в секундах (по умолчанию 60)",
    )
    parser.add_argument(
        "--timeout", type=duration_seconds, default=DEFAULT_TIMEOUT, metavar="SECONDS",
        help="Лимит на подключение и на каждый обмен в секундах (по умолчанию %(default)s)",
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Выводить диагностику соединений в stderr",
    )
    parser.add_argument(
        "--hex", action="store_true", dest="dump_hex",
        help="Показывать полные блоки ответов на get в hex в stderr",
    )
    args = parser.parse_args()

    interrupted = False

    def handle_interrupt(signum, frame):
        nonlocal interrupted
        interrupted = True

    previous = signal.signal(signal.SIGINT, handle_interrupt)
    try:
        if not collect(
            args.host, args.connections, args.duration, lambda: interrupted,
            timeout=args.timeout, verbose=args.verbose, dump_hex=args.dump_hex,
        ):
            raise SystemExit(1)
    finally:
        signal.signal(signal.SIGINT, previous)


if __name__ == "__main__":
    main()
