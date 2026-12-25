from collections.abc import Callable
from threading import Event, Thread
from time import monotonic, sleep

from .csv_writer import CsvWriter
from .protocol import ACCEL, TEMP_PRESSURE
from .request import DEFAULT_TIMEOUT, Request


def format_summary(name: str, workers: list[Request], saved: int) -> str:
    received = sum(worker.received for worker in workers)
    valid = sum(worker.valid for worker in workers)
    gets = sum(worker.gets for worker in workers)
    ratio = f"{100 * valid / gets:.2f}%" if gets else "N/A"
    return (
        f"{name}: received={received}, valid={valid}, saved={saved}, "
        f"get={gets}, valid_per_get={ratio}"
    )


def collect(
    host: str, connections: int, duration: float, interrupted: Callable[[], bool],
    *, timeout: float = DEFAULT_TIMEOUT, verbose: bool = False, dump_hex: bool = False,
) -> bool:
    stop = Event()
    weather = CsvWriter(
        "temp_pressure.csv", ("timestamp_us", "temperature", "pressure"), TEMP_PRESSURE
    )
    accel = CsvWriter("accel.csv", ("timestamp_us", "x", "y", "z"), ACCEL)
    servers = [("server1", 5123, weather), ("server2", 5124, accel)]

    writers = []
    readers = []
    requests = {}
    started = monotonic()
    deadline = started + duration
    for name, port, output in servers:
        writers.append(Thread(target=output, name=f"{name}-csv"))
        requests[name] = []
        for number in range(1, connections + 1):
            worker = Request(
                host, port, output, stop,
                timeout=timeout, verbose=verbose, started=started, dump_hex=dump_hex,
            )
            requests[name].append(worker)
            readers.append(Thread(target=worker, args=(deadline,), name=f"{name}-{number}"))

    try:
        for thread in writers:
            thread.start()
        for thread in readers:
            thread.start()

        while not interrupted():
            remaining = deadline - monotonic()
            if remaining <= 0:
                break
            sleep(min(remaining, 0.05))
    finally:
        stop.set()
        for thread in readers:
            if thread.ident is not None:
                thread.join()

        for _, _, output in servers:
            output.put(None)
        for thread in writers:
            if thread.ident is not None:
                thread.join()

    for name, _, output in servers:
        print(format_summary(name, requests[name], output.saved))

    return not any(output.failed.is_set() for _, _, output in servers)
